"""Read-only KosMos examples. Python 3 standard library."""
import argparse
import json
import os
import re
import sys
import unicodedata
from datetime import date
from urllib.error import HTTPError, URLError
from urllib.request import HTTPRedirectHandler, Request, build_opener

ORIGIN = "https://kos-mos.kr"
VERSION = "2025-11-25"


class NoRedirect(HTTPRedirectHandler):
    def redirect_request(self, req, fp, code, msg, headers, newurl):
        return None


def request(path, *, private=False, rpc=None):
    headers = {"Accept": "application/json", "User-Agent": "KosMos-Python-Example/1.0"}
    if private:
        key = os.environ.get("KOSMOS_API_KEY", "").strip()
        if not key or not key.isascii() or not key.isprintable():
            raise SystemExit("Set KOSMOS_API_KEY locally before running this example.")
        headers["Authorization"] = "Bearer " + key
    body = None
    if rpc is not None:
        headers.update({"Content-Type": "application/json", "MCP-Protocol-Version": VERSION,
                        "Accept": "application/json, text/event-stream"})
        body = json.dumps(rpc).encode()
    req = Request(ORIGIN + path, data=body, headers=headers)
    with build_opener(NoRedirect).open(req, timeout=30) as reply:
        if rpc and rpc["method"] == "notifications/initialized":
            if reply.status != 202:
                raise ValueError("Expected MCP acknowledgment")
            return None
        if rpc and reply.status != 200:
            raise ValueError("Expected MCP response")
        if private and path.startswith("/api/v1/reference/tickers/") and reply.status != 200:
            raise ValueError("Expected a complete issuer profile")
        return json.load(reply)


def sample():
    data = request("/examples/stock-observations.json")
    print("Fixed sample", data["round"]["session"])
    print("code | name | price (KRW) | change")
    for row in data["results"]:
        price, close = row["price"], row["previous_close"]
        change = "N/A"
        if price is not None and close is not None and float(close) > 0:
            change = f"{(float(price) / float(close) - 1) * 100:+.2f}%"
        print(row["code"], row["name"], price if price is not None else "N/A", change, sep=" | ")


def profile(code):
    """One explicit request to the same issuer overview used by the web trial."""
    data = request("/api/v1/reference/tickers/" + code, private=True)
    row = data.get("result") if isinstance(data, dict) else None
    if (not isinstance(row, dict) or row.get("code") != code
            or row.get("market") not in ("KOSPI", "KOSDAQ")
            or row.get("profile_url") != "/quote/" + code
            or data.get("source_url") != "https://opendart.fss.or.kr/disclosureinfo/fnltt/dwld/main.do"):
        raise ValueError("Unexpected issuer")
    for field in ("name", "industry_name", "period_end"):
        value = row.get(field)
        if not isinstance(value, str) or not value.strip() or not value.isprintable():
            raise ValueError("Missing issuer detail")
    if date.fromisoformat(row["period_end"]).isoformat() != row["period_end"]:
        raise ValueError("Invalid reporting date")
    print("Stock code | Company | Market at filing | Industry | Period end")
    print(code, row["name"], row["market"], row["industry_name"], row["period_end"], sep=" | ")
    print("KosMos", ORIGIN + row["profile_url"])
    print("FSS OpenDART", data["source_url"])


def compare():
    data = request("/api/v1/research/fundamentals?symbols=005930,000660", private=True)
    print("code | name | period end | basis | currency | total assets | balance check")
    for row in data["results"]:
        print(row["code"], row["name"], row["period_end"], row["basis"], row["currency"],
              row["total_assets"], row["balance_check"], sep=" | ")
    if not data["results"]:
        print("No matches in this edition.")


def filings(code):
    page = request("/api/v1/filings/index?ticker=" + code, private=True)
    print("Publication day", page["publication_day"], page["refresh_state"])
    for row in page["results"]:
        if row["ticker"] != code:
            raise ValueError("Unexpected ticker")
        print(code, row["receipt_number"], row["report_name"], row["filing_url"])
    if not page["results"]:
        print("No matches on this publication day.")
    if page.get("next_cursor"):
        print("More results available. This example shows the first page.")


def check_directory(data, code=None, market=None):
    """Validate all candidates before printing links or inviting a selection."""
    source = "https://opendart.fss.or.kr/disclosureinfo/fnltt/dwld/main.do"
    if not isinstance(data, dict):
        raise ValueError("Missing directory")
    rows, total, credit = data.get("results"), data.get("total"), data.get("attribution")
    if (not isinstance(rows, list) or type(total) is not int or len(rows) != min(total, 5)
            or (code and total > 1) or data.get("source_url") != source
            or not isinstance(credit, dict) or credit.get("url") != ORIGIN
            or credit.get("citation") != f"KosMos ({ORIGIN})"):
        raise ValueError("Invalid directory metadata")
    seen = set()
    for row in rows:
        if not isinstance(row, dict):
            raise ValueError("Missing company")
        symbol, name, end = row.get("code"), row.get("name"), row.get("period_end")
        if (not isinstance(symbol, str) or not re.fullmatch("[0-9A-Z]{6}", symbol)
                or symbol in seen or (code and symbol != code)
                or not isinstance(name, str) or not name.isprintable() or not name.strip()
                or row.get("market") not in ("KOSPI", "KOSDAQ") or (market and row["market"] != market)
                or row.get("profile_url") != ORIGIN + "/quote/" + symbol
                or not isinstance(end, str) or date.fromisoformat(end).isoformat() != end):
            raise ValueError("Invalid company or reporting date")
        seen.add(symbol)


def issuer(code=None, *, query=None, market=None):
    def call(number, method, params):
        response = request("/mcp/issuers", rpc={"jsonrpc": "2.0", "id": number,
                                                "method": method, "params": params})
        if (not isinstance(response, dict) or response.get("jsonrpc") != "2.0"
                or type(response.get("id")) is not int or response["id"] != number
                or "error" in response or not isinstance(response.get("result"), dict)
                or response["result"].get("isError")):
            raise SystemExit("Issuer lookup failed. Check the MCP endpoint and version.")
        return response["result"]

    if code:
        tool, arguments = "get_korean_issuer", {"code": code}
    else:
        query = re.sub(r"(?i)^KRX:(?=[A-Z0-9]{6}(?:\.K[QS])?$)", "", query)
        tool, arguments = "search_korean_issuers", {"query": query}
        if market:
            arguments["market"] = market
        # A qualified ticker must agree with both the filing market and the returned code.
        match = re.fullmatch(r"([A-Z0-9]{6})(?:\.(KS|KQ))?", query.upper())
        if match and any(c.isdigit() for c in match[1]):
            code = match[1]
            if match[2]:
                suffix_market = "KOSPI" if match[2] == "KS" else "KOSDAQ"
                if market and market != suffix_market:
                    raise SystemExit("The market filter conflicts with the .KS or .KQ suffix.")
                market = suffix_market

    hello = call(1, "initialize", {"protocolVersion": VERSION, "capabilities": {},
                                   "clientInfo": {"name": "stocks-example", "version": "1.0"}})
    if hello.get("protocolVersion") != VERSION:
        raise SystemExit("MCP version mismatch.")
    request("/mcp/issuers", rpc={"jsonrpc": "2.0", "method": "notifications/initialized"})
    result = call(2, "tools/call", {"name": tool, "arguments": arguments})
    data = result.get("structuredContent")
    check_directory(data, code, market)
    rows, total = data["results"], data["total"]
    if total > 1:
        print(f"Showing {len(rows)} of {total}. Refine the name or run python3 stocks.py issuer CODE.")
    if rows:
        print("Stock code | Company | Market at filing | Period end | Company profile")
    for row in rows:
        english = row.get("english_name")
        name = row["name"]
        if isinstance(english, str) and english.isprintable() and english.strip() and english != name:
            name += f" ({english})"
        print(row["code"], name, row["market"], row["period_end"], row["profile_url"], sep=" | ")
    if not rows:
        print("No match in this filing edition. Check the name, market or leading zeros.")
    print(data["attribution"]["citation"], "FSS OpenDART", data["source_url"])
    if total == 1:
        symbol = rows[0]["code"]
        print(f"Optional · Free personal Stocks Basic for {symbol} (sign-in required)")
        print(f"English  {ORIGIN}/signup?view=trial-en-issuer-{symbol}")
        print(f"한국어   {ORIGIN}/ko/signup?view=trial-ko-issuer-{symbol}")

        print("With your app key · 앱 키로 같은 기업 조회 (KOSMOS_API_KEY)")
        print(f"python3 -I stocks.py profile {symbol}")


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    tasks = parser.add_subparsers(dest="task", required=True)
    for task in ("sample", "compare", "issuer", "filings", "snapshot"):
        sub = tasks.add_parser(task)
        if task in ("issuer", "filings", "snapshot"):
            sub.add_argument("code", nargs="?", default="005930")
    detail = tasks.add_parser("profile", help="Look up one filing profile with your Stocks Basic app key")
    detail.add_argument("code", help="Six-character stock code from search or issuer")
    search = tasks.add_parser("search", help="Find a public company by name or stock code (no key)")
    search.add_argument("query", help="Public company name or code only. Do not enter credentials.")
    search.add_argument("--market", choices=("KOSPI", "KOSDAQ"), type=str.upper)
    args = parser.parse_args()
    if hasattr(args, "code") and not re.fullmatch("[0-9A-Z]{6}", args.code):
        parser.error("Use a six-character stock code, preserving leading zeros.")
    if args.task == "sample":
        sample()
    elif args.task == "compare":
        compare()
    elif args.task == "issuer":
        issuer(args.code)
    elif args.task == "profile":
        profile(args.code)
    elif args.task == "search":
        query = unicodedata.normalize("NFKC", args.query).strip()
        if (not any(c.isalnum() for c in query) or len(query.encode("utf-16-le")) > 128
                or any(not c.isprintable() or c in "@/?#=<>" for c in query)
                or re.match(r"(?i)(bearer\s|sk-|km_|kosmos_)", query)
                or (query.isdecimal() and not re.fullmatch("[0-9]{6}", query))):
            parser.error("Enter a public company name or a six-character code, e.g. 005930.")
        issuer(query=query, market=args.market)
    elif args.task == "filings":
        filings(args.code)
    else:
        data = request("/market/kr/v1/snapshot/" + args.code + "?depth=10", private=True)
        print(json.dumps(data, ensure_ascii=False, indent=2))


if __name__ == "__main__":
    try:
        main()
    except HTTPError as error:
        hints = {401: "Check your key.", 403: "Check access for this dataset.",
                 404: "Check the route and data availability.", 429: "Wait before trying again."}
        retry = error.headers.get("Retry-After", "") if error.headers else ""
        if error.code == 429 and re.fullmatch("[0-9]{1,9}", retry):
            hints[429] = f"Try again in {retry} seconds."
        sys.exit(f"HTTP {error.code}. " + hints.get(error.code, "Check service status."))
    except (URLError, TimeoutError, OSError):
        sys.exit("Connection failed. Check network and service status.")
    except (KeyError, TypeError, ValueError):
        sys.exit("Unexpected response. Check the current API reference.")
