"""Read-only KosMos examples. Python 3 standard library."""
import argparse
import json
import os
import re
import sys
import unicodedata
from datetime import date
from http.client import IncompleteRead
from urllib.error import HTTPError, URLError
from urllib.parse import urlencode
from urllib.request import HTTPRedirectHandler, Request, build_opener

ORIGIN = "https://kos-mos.kr"
VERSION = "2025-11-25"


class NoRedirect(HTTPRedirectHandler):
    def redirect_request(self, req, fp, code, msg, headers, newurl):
        return None


def key_help(path):
    # The examples are often downloaded as single files. Keep links static
    # so request parameters and credentials never appear in the terminal.
    if path.startswith("/market/"):
        access = "Snapshots require real-time access. 실시간 시세 권한이 필요합니다."
    else:
        access = "For personal use, enable Stocks Basic. 개인용 Stocks Basic을 활성화하세요."
    if path.startswith("/api/v1/research/fundamentals"):
        trial = "Compare two sample filings without a key · 키 없이 공시 두 건 비교"
        guide = "/tutorials?utm_source=kosmos_github&utm_campaign=filing_period#compare-filings"
    else:
        trial = "Look up a company without a key · 키 없이 기업 조회"
        guide = "/developers?utm_source=kosmos_github&utm_campaign=stock_starter#try-issuer"
    terminal = "" if path.startswith("/market/") else (
        "zsh / Bash · 키 입력 예제  https://github.com/KosMosData/"
        "kosmos-korean-stocks-examples#compare-companies-and-read-dart-filings\n"
    )
    return (
        "Set KOSMOS_API_KEY privately in your environment. 앱 키를 로컬 환경 변수로 설정하세요.\n"
        f"{access}\n"
        f"Keys   {ORIGIN}/signup?view=keys\n"
        f"키 설정  {ORIGIN}/ko/signup?view=keys\n"
        f"{terminal}{trial}\n"
        f"EN  {ORIGIN}{guide}\n"
        f"KO  {ORIGIN}/ko{guide}"
    )


def request(path, *, private=False, rpc=None):
    headers = {"Accept": "application/json", "User-Agent": "KosMos-Python-Example/1.0"}
    if private:
        key = os.environ.get("KOSMOS_API_KEY", "").strip()
        if not key or not key.isascii() or not key.isprintable():
            raise SystemExit(key_help(path))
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
        if private and path.startswith("/api/v1/") and reply.status != 200:
            raise ValueError("Expected a complete response")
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


def publication_date(day):
    try:
        return isinstance(day, str) and date.fromisoformat(day).isoformat() == day
    except ValueError:
        return False


def financial_notice(data):
    # published_on belongs to the archive. Each statement has its own period_end.
    day, state = data.get("published_on"), data.get("refresh_state")
    explanations = {
        "last_verified": "Last verified copy. Check for newer filings. 마지막 확인본입니다. 새 공시를 확인하세요.",
        "partial": "Partial edition. Some data may be missing. 일부 자료가 누락될 수 있습니다.",
        "verified": "Verified edition. 검증된 자료입니다.",
    }
    if not publication_date(day) or not isinstance(state, str) or state not in explanations:
        return "Financial edition unconfirmed. 재무자료 발행일이나 상태를 확인할 수 없습니다."
    return f"Financials · 재무자료 {day} {state} · {explanations[state]}"


def directory_notices(check, codes, outside):
    # Preserve the table on stdout. Only display locally defined text and validated codes.
    unavailable = ["Exchange list unverified. 거래소 목록과 대조하지 못했습니다."]
    notices = {
        "different": "Check the name or market before comparing. 회사명 또는 시장이 다릅니다.",
        "listing_only": "Only in the exchange list. 거래소 목록에만 있습니다.",
        "filing_only": "Only in the filing archive. 공시 자료에만 있습니다.",
        "unknown": "Absent from both lists. 두 목록에 모두 없습니다.",
    }
    if not isinstance(check, dict):
        return unavailable
    day, items = check.get("checked_on"), check.get("companies")
    if not publication_date(day) or not isinstance(items, list) or len(items) != len(codes):
        return unavailable
    lines = []
    for code, item in zip(codes, items):
        if not isinstance(item, dict) or item.get("code") != code:
            return unavailable
        status = item.get("status")
        allowed = ("listing_only", "unknown") if code in outside else ("matched", "different", "filing_only")
        if status not in allowed:
            return unavailable
        if status != "matched":
            lines.append(f"{code} {status} · {notices[status]}")
    return [f"Exchange list · 거래소 목록 {day}", *lines] if lines else []


def compare(codes):
    path = "/api/v1/research/fundamentals?symbols=" + ",".join(codes)
    # The default page contains only ten companies. Do not spend a second request.
    if len(codes) > 10:
        path += f"&limit={len(codes)}"
    data = request(path, private=True)
    if not isinstance(data, dict):
        raise ValueError("Expected a company list.")
    rows = data.get("results")
    outside = data.get("outside_directory")
    if (not isinstance(rows, list) or not isinstance(outside, list)
            or data.get("next_cursor", False) is not None
            or not all(type(data.get(k)) is int and data[k] == len(rows) for k in ("count", "total"))
            or not all(isinstance(row, dict) and isinstance(row.get("code"), str) for row in rows)
            or not all(isinstance(code, str) for code in outside)):
        raise ValueError("Incomplete company response.")
    received = [row["code"] for row in rows] + outside
    if sorted(received) != sorted(codes):
        raise ValueError("Unexpected company list.")
    by_code = {row["code"]: row for row in rows}
    lines = ["code | name | period end | basis | currency | total assets | balance check"]
    for code in codes:
        if code in outside:
            lines.append(code + " | Outside this edition")
            continue
        row = by_code[code]
        amount = row["total_assets"]
        if (not isinstance(row["name"], str) or not row["name"].strip() or not row["name"].isprintable()
                or not isinstance(row["period_end"], str)
                or date.fromisoformat(row["period_end"]).isoformat() != row["period_end"]
                or row["basis"] not in ("consolidated", "separate")
                or not isinstance(row["currency"], str) or not re.fullmatch("[A-Z]{3}", row["currency"])
                or row["balance_check"] not in ("matched", "incomplete", "source_mismatch")
                or (amount is not None and (not isinstance(amount, str)
                    or not re.fullmatch(r"-?[0-9]+(?:[.][0-9]+)?", amount)))):
            raise ValueError("Unexpected financial statement.")
        lines.append(" | ".join([code, row["name"], row["period_end"], row["basis"], row["currency"],
                                 "N/A" if amount is None else amount, row["balance_check"]]))
    if "refresh_state" in data or "published_on" in data:
        print(financial_notice(data), file=sys.stderr)
    if "directory_check" in data:
        for line in directory_notices(data["directory_check"], codes, outside):
            print(line, file=sys.stderr)
    print("\n".join(lines))


def filings(code, name=None):
    """Read one page. A name search never establishes a ticker match."""
    query = {"q": name} if name else {"ticker": code}
    page = request("/api/v1/filings/index?" + urlencode(query), private=True)
    if not isinstance(page, dict):
        raise ValueError("Unexpected filing response")
    day, state = page["publication_day"], page["refresh_state"]
    pending, rows = page["pending_ticker_companies"], page["results"]
    if (date.fromisoformat(day).isoformat() != day
            or state not in ("published", "ticker_lookup_pending", "last_verified", "refreshing")
            or type(pending) is not int or pending < 0
            or (state == "ticker_lookup_pending" and not pending)
            or not isinstance(rows, list) or type(page["count"]) is not int or page["count"] != len(rows)
            or type(page["total"]) is not int or page["total"] < len(rows)
            or bool(page.get("next_cursor")) != (page["total"] > len(rows))
            or (not rows and page["total"])):
        raise ValueError("Incomplete filing page")

    lines = []
    for row in rows:
        ticker, receipt = row["ticker"], row["receipt_number"]
        waiting = row["ticker_source"] == "pending_profile"
        if ((not name and ticker != code) or (waiting and (not pending or ticker is not None))
                or (ticker is not None and not re.fullmatch("[A-Z0-9]{6}", ticker))
                or not re.fullmatch("[0-9]{14}", receipt)
                or row["filing_url"] != "https://dart.fss.or.kr/dsaf001/main.do?rcpNo=" + receipt):
            raise ValueError("Unexpected filing")
        fields = [receipt, row["report_name"], row["filing_url"]]
        if name:
            label = "code pending" if waiting else "no code listed"
            fields = [row["issuer_name"], ticker or label] + fields
        else:
            fields.insert(0, code)
        if not all(isinstance(v, str) and v.strip() and v.isprintable() for v in fields):
            raise ValueError("Unexpected filing text")
        lines.append(" ".join(fields))

    print("Publication day", day, state)
    if state == "last_verified":
        print("Last verified edition. A newer publication may be missing. 마지막 확인본입니다.")
    if name:
        print("Search includes report titles. Check each issuer and the original filing. 회사명과 공시 원문을 확인하세요.")
    if pending:
        print(f"Ticker checks pending across both markets ({pending}). 종목코드 대조 중")
    if lines:
        for line in lines:
            print(line)
    elif pending and not name:
        print("No confirmed ticker matches. 공시가 없다고 단정할 수 없습니다.")
    else:
        print("No matches on this publication day.")
    if pending and not name:
        print("Search by Korean company name · 회사명으로 재검색")
        print('python3 -I stocks.py filings --name "회사명"')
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
        guide = f"/docs/rest/issuer-overview?symbol={symbol}#request"
        print(f"Preview the request · 요청 미리보기 · {symbol}")
        print(f"English  {ORIGIN}{guide}")
        print(f"한국어   {ORIGIN}/ko{guide}")
        print(f"Optional · Free personal Stocks Basic for {symbol} (sign-in required)")
        print(f"English  {ORIGIN}/signup?view=trial-en-issuer-{symbol}")
        print(f"한국어   {ORIGIN}/ko/signup?view=trial-ko-issuer-{symbol}")

        print("With your app key · 앱 키로 같은 기업 조회 (KOSMOS_API_KEY)")
        print(f"python3 -I stocks.py profile {symbol}")


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    tasks = parser.add_subparsers(dest="task", required=True)
    for task in ("sample", "compare", "issuer", "snapshot"):
        sub = tasks.add_parser(task)
        if task == "compare":
            sub.add_argument("codes", nargs="*", metavar="CODE", default=["005930", "000660"],
                             help="1 to 20 distinct six-character codes (default: 005930 000660)")
        if task in ("issuer", "snapshot"):
            sub.add_argument("code", nargs="?", default="005930")
    reports = tasks.add_parser("filings", help="Read one publication day by code or company name")
    selector = reports.add_mutually_exclusive_group()
    selector.add_argument("code", nargs="?", help="Six-character stock code (default: 005930)")
    selector.add_argument("--name", help="Public company name only. Report titles can also match.")
    detail = tasks.add_parser("profile", help="Look up one filing profile with your Stocks Basic app key")
    detail.add_argument("code", help="Six-character stock code from search or issuer")
    search = tasks.add_parser("search", help="Find a public company by name or stock code (no key)")
    search.add_argument("query", help="Public company name or code only. Do not enter credentials.")
    search.add_argument("--market", choices=("KOSPI", "KOSDAQ"), type=str.upper)
    args = parser.parse_args()
    code = getattr(args, "code", None)
    if code is not None and not re.fullmatch("[0-9A-Z]{6}", code):
        parser.error("Use a six-character stock code, preserving leading zeros.")
    if args.task == "sample":
        sample()
    elif args.task == "compare":
        if (not 1 <= len(args.codes) <= 20 or len(set(args.codes)) != len(args.codes)
                or any(not re.fullmatch("[0-9A-Z]{6}", code) for code in args.codes)):
            parser.error("Use 1 to 20 distinct six-character codes, e.g. 000660 005930.")
        compare(args.codes)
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
        if args.name is not None:
            name = unicodedata.normalize("NFKC", args.name).strip()
            if (not any(c.isalnum() for c in name) or len(name.encode("utf-16-le")) > 200
                    or any(not c.isprintable() or c in "@/?#=<>" for c in name)
                    or re.match(r"(?i)(bearer\s|sk-|km_|kosmos_)", name)):
                parser.error("Use a public company name, e.g. 삼성전자.")
            filings(None, name)
        else:
            filings(code or "005930")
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
    except IncompleteRead:
        sys.exit("Incomplete response. Check service status. 응답을 끝까지 받지 못했습니다.")
    except (URLError, TimeoutError, OSError):
        sys.exit("Connection failed. Check network and service status.")
    except (KeyError, TypeError, ValueError):
        sys.exit("Unexpected response. Check the current API reference.")
