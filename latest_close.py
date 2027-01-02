from datetime import date
from decimal import Decimal, InvalidOperation
import re
import sys

if len(sys.argv) != 1:
    raise SystemExit("Run latest_close.py without arguments. For a specific day, use new_closes.py --stock CODE --date YYYY-MM-DD.")
import json
import os
from urllib.error import HTTPError
from urllib.request import Request, urlopen
from urllib.parse import urlsplit

key = os.getenv("KOSMOS_API_KEY")
if not key:
    raise SystemExit("Set KOSMOS_API_KEY to your app key.")
origin = (os.getenv("KOSMOS_ORIGIN") or "https://kos-mos.kr").rstrip("/")

server = urlsplit(origin)
if not (server.scheme == "https" or
        (server.scheme == "http" and server.hostname == "127.0.0.1")):
    raise SystemExit("Use HTTPS for your trusted KosMos server.")

def get(path, *, not_found="Check the code and available coverage."):
    request = Request(origin + path)
    request.add_unredirected_header("Authorization", "Bearer " + key)
    try:
        with urlopen(request, timeout=30) as response:
            if response.status != 200:
                raise SystemExit("Incomplete response. Check service status.")
            return json.load(response)
    except HTTPError as error:
        if error.fp is not None:
            error.close()
        hints = {401: "Check your app key.", 403: "Check API access in Keys.",
                 404: not_found,
                 422: "Check the date range.", 429: "Wait for the limit to reset."}
        if error.code == 429 and error.headers:
            rows = error.headers.get("X-KosMos-Daily-Rows-Remaining", "")
            wait = error.headers.get("Retry-After", "")
            if rows.isascii() and rows.isdecimal() and len(rows) <= 9:
                hints[429] = f"Daily rows left: {int(rows)}. The allowance resets at midnight KST."
                if int(rows):
                    hints[429] += " A smaller request may fit."
            elif wait.isascii() and wait.isdecimal() and len(wait) <= 9 and int(wait):
                unit = "second" if int(wait) == 1 else "seconds"
                hints[429] = f"Request limit reached. Try again in {int(wait)} {unit}."
        raise SystemExit(f"HTTP {error.code} " + hints.get(error.code, "Check service status.")) from None
    except (OSError, ValueError):
        raise SystemExit("Could not read the API response. Check your connection and service status.")

symbol = os.getenv("KOSMOS_SYMBOL", "005930")
if not re.fullmatch(r"[0-9A-Z]{6}", symbol):
    raise SystemExit("Use a six-character stock code, including leading zeros.")

coverage = get("/api/v1/daily/coverage?edition=recent",
               not_found="Check the server address and recent coverage endpoint.")
if not isinstance(coverage, dict):
    raise SystemExit("Check the coverage response.")
day = coverage.get("last_session")
if (coverage.get("source_edition") != "recent" or not coverage.get("edition")
        or not coverage.get("session_count") or not day):
    raise SystemExit("No published session in this edition.")
try:
    day = date.fromisoformat(day).isoformat()
except (TypeError, ValueError):
    raise SystemExit("Check the published date.") from None
bars = get(f"/api/v1/daily/stocks/{symbol}?edition=recent&frequency=day&from={day}&to={day}",
           not_found=f"{symbol} on {day}. Check KOSMOS_SYMBOL and coverage in the recent edition.")
if not isinstance(bars, dict):
    raise SystemExit("Check the daily response.")
if bars.get("source_edition") != "recent" or bars.get("edition") != coverage["edition"]:
    raise SystemExit("Edition changed. Check coverage again.")
if (bars.get("from") != day or bars.get("to") != day
        or bars.get("frequency") != "day" or bars.get("adjusted") is not True
        or bars.get("currency") != "KRW" or bars.get("volume_unit") != "shares"):
    raise SystemExit("Check the date and units.")
rows = bars.get("results")
excluded = bars.get("excluded")
if (not isinstance(rows, list) or type(bars.get("count")) is not int
        or bars["count"] != len(rows) or len(rows) > 1 or not isinstance(excluded, dict)):
    raise SystemExit("Check the daily response.")
if excluded:
    reason = excluded.get(day)
    if rows or len(excluded) != 1 or not isinstance(reason, str) or not reason.strip():
        raise SystemExit("Check the daily response.")
    raise SystemExit(f"{symbol} was excluded on {day}. Keep your previous date.")
if not rows:
    raise SystemExit(f"No row for {symbol} on {day}. Keep your previous date.")
row = rows[0]
if not isinstance(row, dict) or row.get("symbol") != symbol or row.get("session_date") != day:
    raise SystemExit("Check the stock and date.")
try:
    close, volume = Decimal(row["close"]), Decimal(row["volume"])
except (KeyError, TypeError, ValueError, InvalidOperation):
    raise SystemExit("Check the reported close and volume.") from None
if (not close.is_finite() or not volume.is_finite() or close <= 0 or volume < 0
        or row.get("reported_zero_volume") is not (volume == 0)):
    raise SystemExit("Check the reported close and volume.")
print("Published session · adjusted", symbol, day, close, "KRW", volume, "shares")
