"""Check public Korean stock codes against one KosMos filing edition.

    python3 reconcile_issuers.py 005930.KS 000660.KQ 005930 0120G0 99999Z 5930
    python3 reconcile_issuers.py - < symbols.txt

Only send public codes. Market comparisons refer to the filing period.
Exit 0 for a completed audit, 2 for bad usage or an incomplete audit.
"""
import json
import re
import sys
from datetime import date
from http.client import HTTPException

from kosmos_stocks import Client, KosMosError


ORIGIN = "https://kos-mos.kr"
SOURCE = "https://opendart.fss.or.kr/disclosureinfo/fnltt/dwld/main.do"
CREDIT = {"name": "KosMos", "url": ORIGIN, "citation": f"KosMos ({ORIGIN})"}
MARKETS = {"KS": "KOSPI", "KQ": "KOSDAQ"}
TICKER = re.compile(r"([A-Z0-9]{6})(?:\.(KS|KQ))?", re.ASCII | re.IGNORECASE)


def valid_date(text):
    return isinstance(text, str) and date.fromisoformat(text).isoformat() == text


def verified(code, data):
    """Only a verified empty exact lookup establishes absence from this edition."""
    period, published = data["filing_period"], data["archive_published_on"]
    rows, total = data["results"], data["total"]
    if (data["attribution"] != CREDIT or data["source_url"] != SOURCE
            or not re.fullmatch(r"[0-9]{4} Q[1-4]", period) or not valid_date(published)
            or type(total) is not int or total not in (0, 1) or len(rows) != total):
        raise ValueError("Invalid directory response")
    if not rows:
        return (period, published), {"status": "not_in_edition"}
    item = rows[0]
    name, end = item["name"], item["period_end"]
    if (item["code"] != code or item["market"] not in MARKETS.values()
            or item["profile_url"] != f"{ORIGIN}/quote/{code}"
            or not isinstance(name, str) or not name.strip() or not name.isprintable()
            or not valid_date(end) or end > published):
        raise ValueError("Invalid issuer response")
    return (period, published), dict(status="match", filing_market=item["market"],
                                     name=name, period_end=end, profile_url=item["profile_url"])


def reconcile(symbols):
    client = Client(api_key="")
    edition = None
    cache = {}
    limited = False
    rows = []
    counts = dict(match=0, market_mismatch=0, not_in_edition=0, invalid=0,
                  unavailable=0, edition_changed=0, duplicates=0)
    for number, symbol in enumerate(symbols, 1):
        row = dict(row=number, code=None, claimed_market=None, filing_market=None,
                   name=None, period_end=None, profile_url=None, duplicate_of=None, status="invalid")
        match = TICKER.fullmatch(symbol.strip(" \t")) if isinstance(symbol, str) else None
        if match:
            code = row["code"] = match[1].upper()
            claim = row["claimed_market"] = MARKETS.get((match[2] or "").upper())
            if code not in cache:
                info = {"status": "unavailable"}
                if not limited:
                    try:
                        observed, info = verified(code, client.issuer(code))
                        if edition is None:
                            edition = observed
                        elif observed != edition:
                            info = {"status": "edition_changed"}
                    except KosMosError as error:
                        limited = error.status == 429
                    except (HTTPException, OSError, KeyError, TypeError, ValueError, RecursionError):
                        # Never turn transport, parsing or validation errors into zero matches.
                        pass
                cache[code] = number, info
            first, info = cache[code]
            row.update(info)
            if first != number:
                row["duplicate_of"] = first
                counts["duplicates"] += 1
            if claim and row["filing_market"] and claim != row["filing_market"]:
                row["status"] = "market_mismatch"
        counts[row["status"]] += 1
        rows.append(row)

    period, published = edition or (None, None)
    return dict(attribution=CREDIT if edition else None, source_url=SOURCE if edition else None,
                filing_period=period,
                archive_published_on=published, rate_limited=limited, summary=counts, rows=rows)


def main():
    symbols = sys.argv[1:]
    if symbols == ["-"]:
        try:
            symbols = [line.removesuffix("\n").removesuffix("\r") for line in sys.stdin]
            if symbols:
                symbols[0] = symbols[0].removeprefix("\ufeff")
        except (UnicodeError, OSError):
            print("Unable to read the code column.", file=sys.stderr)
            return 2
    elif any(value.startswith("-") for value in symbols):
        symbols = []
    if not symbols:
        print("Pass stock codes or a single - for one public code per line.", file=sys.stderr)
        return 2
    report = reconcile(symbols)
    print(json.dumps(report, ensure_ascii=False, indent=2))
    counts = report["summary"]
    return 2 if counts["unavailable"] or counts["edition_changed"] else 0


if __name__ == "__main__":
    sys.exit(main())
