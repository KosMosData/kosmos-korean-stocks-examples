"""Official KosMos read-only client. No third-party dependencies."""
import json
import os
import re
from urllib.error import HTTPError, URLError
from urllib.parse import urlencode
from urllib.request import HTTPRedirectHandler, Request, build_opener

__version__ = "1.0.1"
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
                if path.startswith("/api/v1/research/fundamentals?") and response.status != 200:
                    raise KosMosError("Incomplete company response.", response.status)
                result = json.load(response)
                if not isinstance(result, dict):
                    raise KosMosError("Unexpected response format.")
                return result
        except HTTPError as exc:
            retry = exc.headers.get("Retry-After") if exc.headers else None
            exc.close()
            action = {401: "Check your API key.", 403: "Check your plan and access.",
                      404: "No matching resource.", 410: "The observation window has expired.",
                      429: "Wait for the rate limit to reset."}.get(exc.code, "Request rejected.")
            raise KosMosError(f"HTTP {exc.code}. {action}", exc.code, retry) from None
        except (TimeoutError, URLError, ValueError, OSError):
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
        received = [row["code"] for row in rows] + outside
        if sorted(received) != sorted(codes):
            raise KosMosError("Unexpected company list.")
        return data

    def filings(self, code):
        return self._request("/api/v1/filings/index?ticker=" + _code(code), auth=True)

    def daily(self, code, start, end):
        """Read the recent completed archive with ISO calendar dates."""
        from datetime import date
        first, last = date.fromisoformat(start), date.fromisoformat(end)
        if first > last:
            raise ValueError("Dates must be in chronological order.")
        params = urlencode({"edition": "recent", "from": first.isoformat(), "to": last.isoformat()})
        return self._request("/api/v1/daily/stocks/" + _code(code) + "?" + params, auth=True)

    def snapshot(self, code):
        """Requires real-time access. An expired or missing observation is possible."""
        return self._request("/market/kr/v1/snapshot/" + _code(code) + "?depth=10", auth=True)
