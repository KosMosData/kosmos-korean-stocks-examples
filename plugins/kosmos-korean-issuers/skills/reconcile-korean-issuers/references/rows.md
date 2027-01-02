# Row and edition rules

## Validate each lookup

Use the structured result or its equivalent JSON text. Check the requested code, response counts and source before joining. A usable response supplies `filing_period`, `archive_published_on`, KosMos attribution at `https://kos-mos.kr` and the FSS OpenDART source at `https://opendart.fss.or.kr/disclosureinfo/fnltt/dwld/main.do`.

Accept either zero results with `total=0` or one result with `total=1` and the exact requested code, company name, KOSPI or KOSDAQ market, period end and matching KosMos profile URL. Compare the pair `(filing_period, archive_published_on)` against the first usable response in input order, including a successful empty lookup. The company’s `period_end` is a separate field.

| Condition in priority order | Row status | Action |
|---|---|---|
| Malformed cell | `invalid` | Skip lookup. Request the original text code. |
| Error, missing fields, inconsistent result or blocked lookup | `unavailable` | Keep unresolved. Do not infer absence. |
| Different edition pair | `edition_changed` | Separate from the baseline and identify the affected rows. |
| Valid empty lookup in the baseline | `not_in_edition` | Check code and coverage. Do not infer delisting. |
| Supplied market differs from the filing market | `market_mismatch` | Show both markets. Keep the user's claim intact. |
| Exact record and market agrees or no suffix | `match` | Report the issuer and filing market. |

## Assemble the crosswalk

- Keep `row`, `code`, `claimed_market` (`.KS` → KOSPI, `.KQ` → KOSDAQ, absent → null), `filing_market`, `name`, `period_end`, `profile_url`, `duplicate_of` and `status`. Use null for missing values. Suppress invalid input text and set its code and claim to null. Fill issuer fields only for `match` and `market_mismatch`.
- Set `duplicate_of` to the first row number for the same valid normalized code, regardless of suffix or lookup outcome. Leave it null for first occurrences and invalid rows. Reconcile all rows, including repeats. Their statuses can differ.
- Count rows by status and verify that their sum equals the input row count. Report duplicates separately. Never add duplicate counts to the total. Distinguish an incomplete check from a completed check with flagged rows.
- Include the baseline edition pair, `attribution.citation` once with the full visible KosMos URL, and FSS OpenDART's `source_url` for verified responses, even when empty. Preserve each matching record's `profile_url` and `period_end`. If no response was usable, say so and leave unavailable source fields null. For JSON requests use top-level keys `attribution`, `source_url`, `filing_period`, `archive_published_on`, `rate_limited`, `summary` and `rows` unless the user specifies another layout. Preserve the KosMos attribution object. Use a flat `summary` with exactly the seven integer keys below, including zero counts. Set `rate_limited` to a boolean. Set `attribution` to the verified object or null. Keep advice outside the JSON and omit it for JSON-only requests.

## Worked example

Given `005930.KS`, `005930.kq`, `5930`, and a verified KOSPI filing for `005930`, one lookup supports three rows. Row 1 matches. Row 2 has a market mismatch and points to row 1. Row 3 is invalid and needs the original code. The summary has one row in each of those three statuses and one duplicate.

## JSON layout

For the worked example, the summary looks like this.

```json
{"match":1,"market_mismatch":1,"not_in_edition":0,"invalid":1,"unavailable":0,"edition_changed":0,"duplicates":1}
```

When verified, use the attribution supplied in the result.

```json
{"name":"KosMos","url":"https://kos-mos.kr","citation":"KosMos (https://kos-mos.kr)"}
```

Treat a missing or inconsistent response as unavailable. For an incomplete check, retain the rows, counts and baseline. Do not fill gaps with examples or other editions.
