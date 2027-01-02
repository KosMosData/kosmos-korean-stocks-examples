"""Read adjusted daily closes after a date, up to the latest published session."""
import argparse
from datetime import date, timedelta
from decimal import Decimal
from http.client import HTTPException
import json
import os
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


def new_closes(code, since):
    coverage = get("/api/v1/daily/coverage?edition=recent")
    count = coverage.get("session_count")
    if type(count) is not int or count <= 0:
        raise SystemExit("No published sessions confirmed. Keep your previous date.")
    first = parse_day(coverage["first_session"])
    end = parse_day(coverage["last_session"])
    if (not parse_day(coverage["from_available"]) <= first <= end <= parse_day(coverage["to_available"])
            or count > (end - first).days + 1 or (count == 1) != (first == end)):
        raise ValueError("Inconsistent coverage.")
    if since > end:
        raise SystemExit(f"Your date is ahead of the published range ending {end}. Check it before retrying.")
    if since == end:
        print(f"No newer published session after {end}.", file=sys.stderr)
        return []
    start = since + timedelta(days=1)
    if start < parse_day(coverage["from_available"]):
        raise SystemExit("Requested history starts before the available range. Check coverage first.")

    bars = get(f"/api/v1/daily/stocks/{code}?edition=recent&frequency=day&from={start}&to={end}")
    if bars["edition"] != coverage["edition"]:
        raise SystemExit("Edition changed. Run the same command again with your previous date.")
    rows = bars.get("results")
    if (bars.get("from") != start.isoformat() or bars.get("to") != end.isoformat()
            or not isinstance(rows, list) or type(bars.get("count")) is not int
            or bars["count"] != len(rows) or len(rows) > count):
        raise ValueError("Unexpected series.")
    if bars.get("excluded") != {}:
        raise SystemExit("Check exclusions in this date range. Keep your previous date.")
    if not rows:
        raise SystemExit("No observations for this stock in the new range. Keep your previous date.")

    # Validate every observation before printing any of them.
    previous = since
    lines = []
    for row in rows:
        if not isinstance(row, dict) or row.get("symbol") != code:
            raise ValueError("Wrong stock.")
        day = parse_day(row["session_date"])
        if not (previous < day <= end and day >= first):
            raise ValueError("Unexpected or duplicate session.")
        close, volume = row["close"], row["volume"]
        if not all(isinstance(v, str) and re.fullmatch(r"[0-9]+(?:\.[0-9]+)?", v)
                   for v in (close, volume)):
            raise ValueError("Expected decimal text.")
        if Decimal(close) <= 0 or row.get("reported_zero_volume") is not (Decimal(volume) == 0):
            raise ValueError("Invalid close or volume.")
        lines.append(f"Published session · adjusted {code} {day} {close} KRW {volume} shares")
        previous = day
    if previous < end:
        print(f"Last observation is {previous}. No row for {end}.", file=sys.stderr)
    return lines


def main():
    parser = argparse.ArgumentParser(description=__doc__, allow_abbrev=False)
    parser.add_argument("--since", action="append", required=True, metavar="YYYY-MM-DD",
                        help="Last date already checked for this stock, excluded (Seoul time)")
    args = parser.parse_args()
    if len(args.since) != 1:
        parser.error("Specify --since once.")
    try:
        since = parse_day(args.since[0])
    except ValueError:
        parser.error("Use a calendar date such as 2026-12-18.")
    code = os.getenv("KOSMOS_SYMBOL", "005930")
    if not re.fullmatch("[0-9A-Z]{6}", code):
        parser.error("Set KOSMOS_SYMBOL to a six-character stock code.")
    for line in new_closes(code, since):
        print(line)


if __name__ == "__main__":
    try:
        main()
    except HTTPError as error:
        hints = {401: "Check your key.", 403: "Check access in Keys.",
                 404: "Check the code and available coverage.", 422: "Check the date range.",
                 429: "Wait for the request limit to reset."}
        retry = error.headers.get("Retry-After", "") if error.headers else ""
        if error.code == 429 and re.fullmatch(r"[0-9]{1,9}", retry):
            hints[429] = f"Try again in {retry} seconds."
        sys.exit(f"HTTP {error.code}. " + hints.get(error.code, "Check service status."))
    except (ValueError, KeyError, TypeError, OSError, HTTPException):
        sys.exit("Cannot verify the response. Keep your previous date and check service status.")
