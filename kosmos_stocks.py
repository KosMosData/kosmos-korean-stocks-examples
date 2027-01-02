"""Official KosMos read-only client. No third-party dependencies."""
import json
import os
import re
from datetime import date
from decimal import Decimal
from http.client import HTTPException
from urllib.error import HTTPError, URLError
from urllib.parse import urlencode
from urllib.request import HTTPRedirectHandler, Request, build_opener

__version__ = "1.1.0"
_ORIGIN = "https://kos-mos.kr"
_PROTOCOL = "2025-11-25"


class KosMosError(Exception):
    """A rejected or incomplete request. Never contains the raw response or key."""

    def __init__(self, message, status=None, retry_after=None):
        self.status = status
        self.retry_after = retry_after
        super().__init__(message)


class _Direct(HTTPRedirectHandler):
    def redirect_request(self, req, fp, code, msg, headers, newurl):
        return None


def _code(value):
    if not isinstance(value, str) or not re.fullmatch("[0-9A-Z]{6}", value):
        raise ValueError("Pass a six-character stock code as text, e.g. '005930'.")
    return value


def _day(value):
    if isinstance(value, str) and re.fullmatch(r"[0-9]{4}-[0-9]{2}-[0-9]{2}", value):
        try:
            return date.fromisoformat(value)
        except ValueError:
            pass
    raise KosMosError("Unexpected session date.")


def _window(data):
    if (data.get("source_edition") != "recent" or not isinstance(data.get("edition"), str)
            or not re.fullmatch("[a-f0-9]{64}", data["edition"])
            or data.get("frequency") != "day" or data.get("adjusted") is not True
            or data.get("currency") != "KRW" or data.get("volume_unit") != "shares"
            or data.get("timezone") != "Asia/Seoul"):
        raise KosMosError("Unexpected daily edition or units.")
    return _day(data.get("from_available")), _day(data.get("to_available"))


def _number(value):
    if not isinstance(value, str) or not re.fullmatch(r"[0-9]+(?:[.][0-9]+)?", value):
        raise KosMosError("Unexpected close or volume.")
    return Decimal(value)


def _check_bars(data, code, first, last):
    start, end = _window(data)
    rows, excluded = data.get("results"), data.get("excluded")
    if (not start <= first <= last <= end
            or data.get("from") != first.isoformat() or data.get("to") != last.isoformat()
            or not isinstance(rows, list) or not isinstance(excluded, dict)
            or type(data.get("count")) is not int or data["count"] != len(rows)):
        raise KosMosError("Incomplete daily response.")
    for day, reason in excluded.items():
        if not first <= _day(day) <= last or not isinstance(reason, str) or not reason.strip():
            raise KosMosError("Inconsistent daily exclusions.")
    previous = None
    for row in rows:
        if not isinstance(row, dict) or row.get("symbol") != code:
            raise KosMosError("Unexpected stock code.")
        day = _day(row.get("session_date"))
        if (not first <= day <= last or row["session_date"] in excluded
                or (previous is not None and day <= previous)):
            raise KosMosError("Unexpected or duplicate session.")
        if (_number(row.get("close")) <= 0
                or row.get("reported_zero_volume") is not (_number(row.get("volume")) == 0)):
            raise KosMosError("Inconsistent close or volume.")
        previous = day


class Client:
    """Reads only. The key is used exclusively for authenticated KosMos REST routes."""

    def __init__(self, api_key=None, *, timeout=30):
        self._key = api_key if api_key is not None else os.environ.get("KOSMOS_API_KEY")
        self._http = build_opener(_Direct())
        self.timeout = timeout

    def _request(self, path, *, auth=False, rpc=None):
        headers = {"Accept": "application/json", "User-Agent": "KosMos-Python/" + __version__}
        if auth:
            if not isinstance(self._key, str) or not re.fullmatch(r"[!-~]+", self._key):
                raise KosMosError("Set KOSMOS_API_KEY locally or pass api_key=.")
            headers["Authorization"] = "Bearer " + self._key
        body = None
        if rpc is not None:
            headers.update({"Content-Type": "application/json", "MCP-Protocol-Version": _PROTOCOL,
                            "Accept": "application/json, text/event-stream"})
            body = json.dumps(rpc).encode()
        request = Request(_ORIGIN + path, headers=headers, data=body)
        try:
            with self._http.open(request, timeout=self.timeout) as response:
                if response.status == 202 and rpc and "id" not in rpc:
                    return None
                if response.status != 200 and path.startswith(("/api/v1/research/fundamentals?", "/api/v1/daily/")):
                    raise KosMosError("Incomplete API response.", response.status)
                result = json.load(response)
                if not isinstance(result, dict):
                    raise KosMosError("Unexpected response format.")
                return result
        except HTTPError as exc:
            retry = exc.headers.get("Retry-After") if exc.headers else None
            exc.close()
            if not isinstance(retry, str) or not re.fullmatch("[1-9][0-9]{0,8}", retry):
                retry = None
            action = {401: "Check your API key.", 403: "Check your plan and access.",
                      404: "No matching resource.", 410: "The observation window has expired.",
                      429: "Wait for the rate limit to reset."}.get(exc.code, "Request rejected.")
            if path.startswith("/api/v1/daily/stocks/"):
                if exc.code == 422:
                    action = ("Check daily_coverage() for from_available, to_available and last_session. "
                              "Choose dates inside the published range.")
                elif exc.code == 404:
                    action = "Check the six-character stock code and its presence in the recent archive."
            raise KosMosError(f"HTTP {exc.code}. {action}", exc.code, retry) from None
        except (HTTPException, URLError, ValueError, OSError):
            raise KosMosError("Connection or response failed. Check https://kos-mos.kr/system.") from None

    def sample(self):
        """Fixed public teaching sample. Prices can be missing."""
        return self._request("/examples/stock-observations.json")

    def _issuers(self, tool, arguments):
        def call(i, method, params):
            packet = self._request("/mcp/issuers", rpc={"jsonrpc": "2.0", "id": i,
                                                        "method": method, "params": params})
            if not packet or packet.get("id") != i or packet.get("error"):
                raise KosMosError("Issuer request failed.")
            data = packet.get("result")
            if not isinstance(data, dict) or data.get("isError"):
                raise KosMosError("Issuer operation unavailable.")
            return data

        hello = call(1, "initialize", {"protocolVersion": _PROTOCOL, "capabilities": {},
                                       "clientInfo": {"name": "kosmos-python", "version": __version__}})
        if hello.get("protocolVersion") != _PROTOCOL:
            raise KosMosError("MCP version mismatch.")
        self._request("/mcp/issuers", rpc={"jsonrpc": "2.0", "method": "notifications/initialized"})
        data = call(2, "tools/call", {"name": tool, "arguments": arguments}).get("structuredContent")
        if not isinstance(data, dict) or not isinstance(data.get("results"), list):
            raise KosMosError("Missing issuer results.")
        return data

    def issuer(self, code):
        return self._issuers("get_korean_issuer", {"code": _code(code)})

    def search(self, query, market=None):
        if not isinstance(query, str) or not 1 <= len(query.strip()) <= 64:
            raise ValueError("Enter a company name or stock code.")
        params = {"query": query.strip()}
        if market is not None:
            if market not in ("KOSPI", "KOSDAQ"):
                raise ValueError("market must be KOSPI or KOSDAQ.")
            params["market"] = market
        return self._issuers("search_korean_issuers", params)

    def fundamentals(self, *codes):
        """Return one complete page for 1–20 codes. See outside_directory for absent codes."""
        if not 1 <= len(codes) <= 20 or len(set(map(_code, codes))) != len(codes):
            raise ValueError("Supply 1 to 20 distinct stock codes.")
        path = "/api/v1/research/fundamentals?symbols=" + ",".join(codes)
        # The default page contains only ten companies. Do not spend a second request.
        if len(codes) > 10:
            path += f"&limit={len(codes)}"
        data = self._request(path, auth=True)
        rows = data.get("results")
        outside = data.get("outside_directory")
        if (not isinstance(rows, list) or not isinstance(outside, list)
                or data.get("next_cursor", False) is not None
                or not all(type(data.get(k)) is int and data[k] == len(rows) for k in ("count", "total"))
                or not all(isinstance(row, dict) and isinstance(row.get("code"), str) for row in rows)
                or not all(isinstance(code, str) for code in outside)):
            raise KosMosError("Incomplete company response.")
        for row in rows:
            _day(row.get("period_end"))
            if (row.get("basis") not in ("consolidated", "separate")
                    or not isinstance(row.get("balance_check"), str) or not row["balance_check"].strip()):
                raise KosMosError("Incomplete financial statement.")
        received = [row["code"] for row in rows] + outside
        if sorted(received) != sorted(codes):
            raise KosMosError("Unexpected company list.")
        return data

    def filings(self, code):
        return self._request("/api/v1/filings/index?ticker=" + _code(code), auth=True)

    def daily_coverage(self):
        """Read the available window and published sessions for the recent edition."""
        data = self._request("/api/v1/daily/coverage?edition=recent", auth=True)
        start, end = _window(data)
        count = data.get("session_count")
        if type(count) is not int or count <= 0:
            raise KosMosError("No published sessions confirmed in the recent edition.")
        first, last = _day(data.get("first_session")), _day(data.get("last_session"))
        if (not start <= first <= last <= end or count > (last - first).days + 1
                or (count == 1) != (first == last)):
            raise KosMosError("Inconsistent daily coverage.")
        return data

    def latest_close(self, code):
        """Return the adjusted row on the latest published market date. Uses two requests."""
        _code(code)
        coverage = self.daily_coverage()
        day = coverage["last_session"]
        bars = self.daily(code, day, day)
        if bars["edition"] != coverage["edition"]:
            raise KosMosError("Edition changed. Check coverage again.")
        if bars["excluded"]:
            raise KosMosError(f"{code} was excluded on {day}. Keep your previous date.")
        if not bars["results"]:
            raise KosMosError(f"No row for {code} on {day}. Keep your previous date.")
        return bars["results"][0]

    def daily(self, code, start, end):
        """Read the exact recent range. Empty results and explicit exclusions are preserved."""
        first, last = date.fromisoformat(start), date.fromisoformat(end)
        if first > last:
            raise ValueError("Dates must be in chronological order.")
        params = urlencode({"edition": "recent", "from": first.isoformat(), "to": last.isoformat()})
        data = self._request("/api/v1/daily/stocks/" + _code(code) + "?" + params, auth=True)
        _check_bars(data, code, first, last)
        return data

    def snapshot(self, code):
        """Requires real-time access. An expired or missing observation is possible."""
        return self._request("/market/kr/v1/snapshot/" + _code(code) + "?depth=10", auth=True)
