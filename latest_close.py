from datetime import date
from decimal import Decimal, InvalidOperation
import re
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

def get(path):
    request = Request(origin + path)
    request.add_unredirected_header("Authorization", "Bearer " + key)
    try:
        with urlopen(request, timeout=30) as response:
            return json.load(response)
    except HTTPError as error:
        hints = {401: "Check your app key.", 403: "Check API access in Keys.",
                 404: "Check the code and available coverage.",
                 422: "Check the date range.", 429: "Wait for the limit to reset."}
        raise SystemExit(f"HTTP {error.code} " + hints.get(error.code, "Check service status."))
    except (OSError, ValueError):
        raise SystemExit("Could not read the API response. Check your connection and service status.")

symbol = os.getenv("KOSMOS_SYMBOL", "005930")
if not re.fullmatch(r"[0-9A-Z]{6}", symbol):
    raise SystemExit("Use a six-character stock code, including leading zeros.")

coverage = get("/api/v1/daily/coverage?edition=recent")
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
bars = get(f"/api/v1/daily/stocks/{symbol}?edition=recent&frequency=day&from={day}&to={day}")
if not isinstance(bars, dict):
    raise SystemExit("Check the daily response.")
if bars.get("source_edition") != "recent" or bars.get("edition") != coverage["edition"]:
    raise SystemExit("Edition changed. Check coverage again.")
rows = bars.get("results")
if bars.get("count") != 1 or not isinstance(rows, list) or len(rows) != 1:
    raise SystemExit("No unique bar for this stock on the published date.")
row = rows[0]
if (not isinstance(row, dict) or row.get("symbol") != symbol or row.get("session_date") != day
        or bars.get("from") != day or bars.get("to") != day
        or bars.get("frequency") != "day" or bars.get("adjusted") is not True
        or bars.get("currency") != "KRW" or bars.get("volume_unit") != "shares"):
    raise SystemExit("Check the stock, date and units.")
try:
    close, volume = Decimal(row["close"]), Decimal(row["volume"])
except (KeyError, TypeError, ValueError, InvalidOperation):
    raise SystemExit("Check the reported close and volume.") from None
if not close.is_finite() or not volume.is_finite() or close <= 0 or volume < 0:
    raise SystemExit("Check the reported close and volume.")
print("Published session · adjusted", symbol, day, close, "KRW", volume, "shares")
