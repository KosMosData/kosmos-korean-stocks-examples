"""Read-only KosMos examples. Python 3 standard library."""
import argparse
import json
import os
import re
import sys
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
        if reply.status == 202:
            return None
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


def issuer(code):
    def call(number, method, params):
        response = request("/mcp/issuers", rpc={"jsonrpc": "2.0", "id": number,
                                                "method": method, "params": params})
        if (not response or response.get("id") != number or response.get("error")
                or response.get("result", {}).get("isError")):
            raise SystemExit("Issuer lookup failed. Check the MCP endpoint and version.")
        return response["result"]

    hello = call(1, "initialize", {"protocolVersion": VERSION, "capabilities": {},
                                   "clientInfo": {"name": "stocks-example", "version": "1.0"}})
    if hello["protocolVersion"] != VERSION:
        raise SystemExit("MCP version mismatch.")
    request("/mcp/issuers", rpc={"jsonrpc": "2.0", "method": "notifications/initialized"})
    result = call(2, "tools/call", {"name": "get_korean_issuer", "arguments": {"code": code}})
    data = result["structuredContent"]
    for row in data["results"]:
        print(row["code"], row["name"], row["market"], row["period_end"], row["profile_url"])
    if not data["results"]:
        print("No match in this filing edition.")
    print(data["attribution"]["citation"], "FSS OpenDART", data["source_url"])


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    tasks = parser.add_subparsers(dest="task", required=True)
    for task in ("sample", "compare", "issuer", "filings", "snapshot"):
        sub = tasks.add_parser(task)
        if task in ("issuer", "filings", "snapshot"):
            sub.add_argument("code", nargs="?", default="005930")
    args = parser.parse_args()
    if hasattr(args, "code") and not re.fullmatch("[0-9A-Z]{6}", args.code):
        parser.error("Use a six-character stock code, preserving leading zeros.")
    if args.task == "sample":
        sample()
    elif args.task == "compare":
        compare()
    elif args.task == "issuer":
        issuer(args.code)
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
        sys.exit(f"HTTP {error.code}. " + hints.get(error.code, "Check service status."))
    except (URLError, TimeoutError, OSError):
        sys.exit("Connection failed. Check network and service status.")
    except (KeyError, TypeError, ValueError):
        sys.exit("Unexpected response. Check the current API reference.")
