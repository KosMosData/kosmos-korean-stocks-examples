"""Check a stock, a market session or new daily observations after a date."""
import argparse
from datetime import date, timedelta
from decimal import Decimal
from http.client import HTTPException
import json
import os
from pathlib import Path
import re
import sys
from urllib.error import HTTPError
from urllib.request import HTTPRedirectHandler, Request, build_opener


class NoRedirect(HTTPRedirectHandler):
    def redirect_request(self, req, fp, code, msg, headers, newurl):
        return None


def parse_day(text):
    if not isinstance(text, str) or not re.fullmatch(r"[0-9]{4}-[0-9]{2}-[0-9]{2}", text):
        raise ValueError("Expected YYYY-MM-DD.")
    return date.fromisoformat(text)


def get(path):
    origin = os.getenv("KOSMOS_ORIGIN", "").rstrip("/") or "https://kos-mos.kr"
    if origin != "https://kos-mos.kr" and not re.fullmatch(r"http://127\.0\.0\.1:[0-9]{1,5}", origin):
        raise SystemExit("Unset KOSMOS_ORIGIN to use the official API.")
    key = os.getenv("KOSMOS_API_KEY", "").strip()
    if not key or not key.isascii() or not key.isprintable():
        raise SystemExit("Set KOSMOS_API_KEY privately in your environment.")
    req = Request(origin + path, headers={"Accept": "application/json"})
    req.add_unredirected_header("Authorization", "Bearer " + key)
    with build_opener(NoRedirect).open(req, timeout=30) as response:
        if response.status != 200:
            raise SystemExit("Incomplete response. Keep your previous date.")
        data = json.load(response)
    if (not isinstance(data, dict) or data.get("source_edition") != "recent"
            or not isinstance(data.get("edition"), str)
            or not re.fullmatch("[a-f0-9]{64}", data["edition"])
            or data.get("adjusted") is not True or data.get("frequency") != "day"
            or data.get("timezone") != "Asia/Seoul" or data.get("currency") != "KRW"
            or data.get("volume_unit") != "shares"):
        raise ValueError("Unexpected edition or units.")
    return data


def valid_code(value):
    return isinstance(value, str) and re.fullmatch("[0-9A-Z]{6}", value) is not None


def decimal_value(value):
    if not isinstance(value, str) or not re.fullmatch(r"[0-9]+(?:\.[0-9]+)?", value):
        raise ValueError("Expected decimal text.")
    return Decimal(value)


def close_and_volume(row):
    close = decimal_value(row["close"])
    volume = decimal_value(row["volume"])
    if close <= 0 or row.get("reported_zero_volume") is not (volume == 0):
        raise ValueError("Invalid close or volume.")
    return close, volume


def published_range():
    coverage = get("/api/v1/daily/coverage?edition=recent")
    count = coverage.get("session_count")
    if type(count) is not int or count <= 0:
        raise SystemExit("No published sessions confirmed. Keep your previous date.")
    first = parse_day(coverage["first_session"])
    end = parse_day(coverage["last_session"])
    if (not parse_day(coverage["from_available"]) <= first <= end <= parse_day(coverage["to_available"])
            or count > (end - first).days + 1 or (count == 1) != (first == end)):
        raise ValueError("Inconsistent coverage.")
    return coverage, first, end


def new_closes(code, since):
    coverage, first, end = published_range()
    if since > end:
        raise SystemExit(f"Your date is ahead of the published range ending {end}. Check it before retrying.")
    if since == end:
        print(f"No newer published session after {end}.", file=sys.stderr)
        return []
    start = since + timedelta(days=1)
    if start < parse_day(coverage["from_available"]):
        raise SystemExit("Requested history starts before the available range. Check coverage first.")

    return stock_rows(code, coverage, first, start, end)


def stock_rows(code, coverage, first, start, end):
    bars = get(f"/api/v1/daily/stocks/{code}?edition=recent&frequency=day&from={start}&to={end}")
    if bars["edition"] != coverage["edition"]:
        raise SystemExit("Edition changed. Run the same command again with your previous date.")
    rows = bars.get("results")
    if (bars.get("from") != start.isoformat() or bars.get("to") != end.isoformat()
            or not isinstance(rows, list) or type(bars.get("count")) is not int
            or bars["count"] != len(rows) or len(rows) > coverage["session_count"]):
        raise ValueError("Unexpected series.")
    excluded = bars.get("excluded")
    if excluded != {}:
        if (not rows and start == end and isinstance(excluded, dict)
                and list(excluded) == [str(start)] and isinstance(excluded[str(start)], str)
                and excluded[str(start)].strip()):
            raise SystemExit(f"{code} was excluded on {start}. Keep your previous date.")
        raise SystemExit("Check exclusions in this date range. Keep your previous date.")
    if not rows:
        if start == end:
            raise SystemExit(f"No row for {code} on {start}. Keep your previous date.")
        raise SystemExit("No observations for this stock in the new range. Keep your previous date.")

    # Validate every observation before printing any of them.
    previous = None
    lines = []
    for row in rows:
        if not isinstance(row, dict) or row.get("symbol") != code:
            raise ValueError("Wrong stock.")
        day = parse_day(row["session_date"])
        if not (max(start, first) <= day <= end) or (previous is not None and previous >= day):
            raise ValueError("Unexpected or duplicate session.")
        close_and_volume(row)
        close, volume = row["close"], row["volume"]
        lines.append(f"Published session · adjusted {code} {day} {close} KRW {volume} shares")
        previous = day
    if previous < end:
        print(f"Last observation is {previous}. No row for {end}.", file=sys.stderr)
    return lines


def session_range(requested):
    coverage, first, last = published_range()
    day = requested or last
    if not first <= day <= last:
        raise SystemExit(f"Choose a published session from {first} through {last} (Seoul).")
    return coverage, first, day


def market_day(requested, symbols):
    coverage, _, day = session_range(requested)
    stamp = day.isoformat()
    try:
        data = get(f"/api/v1/daily/sessions/{stamp}?edition=recent")
    except HTTPError as error:
        if error.code == 429 and symbols:
            # Keep the exact requested day, even when a new session is published later.
            http_failure(error, f"python3 -I new_closes.py --stock {symbols[0]} --date {stamp}")
        if error.code != 404:
            raise
        if error.fp is not None:
            error.close()
        raise SystemExit(f"HTTP 404. No published session found for {stamp}. Check the date.") from None

    if data["edition"] != coverage["edition"]:
        raise SystemExit("Edition changed. Check coverage again before comparing stocks.")
    rows, excluded = data["results"], data["excluded"]
    if (data["from"] != stamp or data["to"] != stamp or not isinstance(rows, list)
            or type(data["count"]) is not int or data["count"] != len(rows)
            or not isinstance(excluded, dict) or not rows):
        raise ValueError("Incomplete session.")
    for code, reason in excluded.items():
        if not valid_code(code) or not isinstance(reason, str) or not reason.strip():
            raise ValueError("Invalid exclusion.")

    # Validate the entire session before showing any totals or requested prices.
    by_code = {}
    above = below = equal = zero = 0
    for row in rows:
        code = row["symbol"]
        if (row["session_date"] != stamp or not valid_code(code)
                or code in by_code or code in excluded):
            raise ValueError("Invalid session row.")
        by_code[code] = row
        close, volume = close_and_volume(row)
        opening = decimal_value(row["open"])
        if opening <= 0:
            raise ValueError("Invalid open.")
        if volume == 0:
            zero += 1
        elif close > opening:
            above += 1
        elif close < opening:
            below += 1
        else:
            equal += 1

    lines = [f"{stamp} Seoul | adjusted | {len(rows)} rows | {len(excluded)} excluded | {zero} zero volume",
             f"Close vs open (positive volume): {above} above, {below} below, {equal} equal"]
    for code in symbols:
        if code in by_code:
            row = by_code[code]
            lines.append(f"{code} {row['close']} KRW {row['volume']} shares")
        elif code in excluded:
            lines.append(f"{code} excluded")
        else:
            lines.append(f"{code} no row")
    return lines


def http_failure(error, smaller_request=None):
    if error.fp is not None:
        error.close()
    hints = {401: "Check your key.", 403: "Check access in Keys.",
             404: "Check the code and available coverage.", 422: "Check the date range.",
             429: "Wait for the request limit to reset."}
    retry = error.headers.get("Retry-After", "") if error.headers else ""
    remaining = error.headers.get("X-KosMos-Daily-Rows-Remaining", "") if error.headers else ""
    if error.code == 429 and re.fullmatch(r"0|[1-9][0-9]{0,8}", remaining):
        unit = "row" if remaining == "1" else "rows"
        hint = f"{remaining} daily {unit} left. The allowance resets at midnight KST. Keep your previous date."
        if remaining != "0" and smaller_request:
            hint += f" For one stock on the same day, run\n{smaller_request}"
        hints[429] = hint
    elif error.code == 429 and re.fullmatch(r"[1-9][0-9]{0,8}", retry):
        unit = "second" if retry == "1" else "seconds"
        hints[429] = f"Request limit reached. Try again in {retry} {unit}."
    raise SystemExit(f"HTTP {error.code}. " + hints.get(error.code, "Check service status."))


# The Excel template accepts 100 rows of six ASCII characters, plus CRLF and a UTF-8 BOM.
LIST_SIZE = 100
LIST_BYTES = LIST_SIZE * (6 + 2) + 3


def read_symbols(filename):
    try:
        if filename == "-":
            if sys.stdin.isatty():
                raise SystemExit("Pipe a text column to stdin, or give --symbols-file a UTF-8 text file.")
            data = sys.stdin.buffer.read(LIST_BYTES + 1)
        else:
            source = Path(filename)
            if not source.is_file():
                raise SystemExit("Choose a UTF-8 text file containing one stock code per line.")
            with source.open("rb") as stream:
                data = stream.read(LIST_BYTES + 1)
    except OSError:
        raise SystemExit("Cannot read the list. Check the file and its permissions.") from None
    hint = f"Use 1 to {LIST_SIZE} codes in a UTF-8 text file, one per line. Do not pass the workbook."
    if not data or len(data) > LIST_BYTES or data.startswith(b"PK\x03\x04"):
        raise SystemExit(hint)
    try:
        text = data.decode("utf-8-sig").replace("\r\n", "\n").replace("\r", "\n")
    except UnicodeDecodeError:
        raise SystemExit(hint) from None
    rows = text.removesuffix("\n").split("\n")
    if len(rows) > LIST_SIZE:
        raise SystemExit(hint)

    # Never guess dropped zeros, interpret formulas, echo invalid content or silently deduplicate.
    seen = {}
    problems = []
    for line, code in enumerate(rows, 1):
        if not valid_code(code) or not re.search("[0-9]", code):
            problems.append(f"line {line}: check the original six-character code")
        elif code in seen:
            problems.append(f"line {line}: repeats line {seen[code]}")
        else:
            seen[code] = line
    if problems:
        raise SystemExit("No request sent. Remove headers and blank rows. Check the source column.\n"
                         + "\n".join(problems))
    return rows


def main():
    parser = argparse.ArgumentParser(description=__doc__, allow_abbrev=False)
    mode = parser.add_mutually_exclusive_group()
    mode.add_argument("--since", action="append", metavar="YYYY-MM-DD",
                      help="Last date already checked for KOSMOS_SYMBOL, excluded (Seoul time)")
    mode.add_argument("--market", nargs="?", const=True, action="append", metavar="YYYY-MM-DD",
                      help="Summarize one session. Defaults to the latest published date. Ignores KOSMOS_SYMBOL.")
    mode.add_argument("--stock", action="append", metavar="CODE",
                      help="One stock for one day. Returns at most one row. Ignores KOSMOS_SYMBOL.")
    parser.add_argument("--date", action="append", metavar="YYYY-MM-DD",
                        help="Day for --stock (Seoul time). Defaults to the latest published date.")
    inputs = parser.add_mutually_exclusive_group()
    inputs.add_argument("--symbols", nargs="+", action="append", metavar="CODE",
                        help="Also check these codes locally within the --market response.")
    inputs.add_argument("--symbols-file", action="append", metavar="FILE",
                        help="Check a text column locally (- for stdin). Add --market to request the whole session.")
    args = parser.parse_args()
    if args.symbols_file:
        if len(args.symbols_file) != 1 or args.since or args.stock or args.date:
            parser.error("Use --symbols-file once, alone or with --market [YYYY-MM-DD].")
        if not args.market:
            codes = read_symbols(args.symbols_file[0])
            if len(codes) == 1:
                print("One code. Format checked offline. Request at most one row with:")
                print(f"python3 -I new_closes.py --stock {codes[0]}")
            else:
                print(f"{len(codes)} codes. Format checked offline. No request sent.")
                print("Add --market to download one full session. All codes stay local, but all returned rows count.")
            return
    if len(args.since or args.market or args.stock or []) != 1:
        parser.error("Specify one mode once.")
    if args.date and (not args.stock or len(args.date) != 1):
        parser.error("Use --date once with --stock.")
    if args.symbols and not args.market:
        parser.error("--symbols requires --market.")
    value = (args.since or args.market or args.date or [True])[0]
    try:
        day = None if value is True else parse_day(value)
    except ValueError:
        parser.error("Use a calendar date such as 2026-12-18.")
    if args.stock:
        code = args.stock[0]
        if not valid_code(code):
            parser.error("Use a six-character stock code, e.g. 005930.")
        coverage, first, chosen = session_range(day)
        lines = stock_rows(code, coverage, first, chosen, chosen)
    elif args.market:
        if args.symbols and len(args.symbols) != 1:
            parser.error("Specify --symbols once.")
        codes = args.symbols[0] if args.symbols else []
        if args.symbols_file:
            codes = read_symbols(args.symbols_file[0])
        if not all(map(valid_code, codes)) or len(set(codes)) != len(codes):
            parser.error("Use distinct six-character codes, e.g. 005930 000660.")
        lines = market_day(day, codes)
    else:
        code = os.getenv("KOSMOS_SYMBOL", "005930")
        if not valid_code(code):
            parser.error("Set KOSMOS_SYMBOL to a six-character stock code.")
        lines = new_closes(code, day)
    for line in lines:
        print(line)


if __name__ == "__main__":
    try:
        main()
    except HTTPError as error:
        http_failure(error)
    except (ValueError, KeyError, TypeError, OSError, HTTPException):
        sys.exit("Cannot verify the response. Keep your previous date and check service status.")
