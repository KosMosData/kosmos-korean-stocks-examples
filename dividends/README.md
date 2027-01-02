# 배당락일과 배당기준일 비교하기 · Korean stock dividends

[유비온 배당락 공지 열기](https://kos-mos.kr/ko/docs/rest/korean-ex-dividend-dates?ticker=084440#dividend-filings) · [Open the ex-dividend notice](https://kos-mos.kr/docs/rest/korean-ex-dividend-dates?ticker=084440#dividend-filings)

**유비온 보통주 `084440`의 배당락일은 11월 30일, 배당기준일은 12월 1일입니다.** 두 날짜는 어디에서 왔을까요? 가입이나 API 키 없이 2026년 공시 예제로 확인해 보세요.

1. 거래소 공지의 유비온 행에서 `Ex-dividend date`를 찾으세요. 거래소가 배당락을 적용한 날입니다.
2. 같은 행의 [발행사 공시](https://kos-mos.kr/ko/docs/rest/korean-dividends?ticker=084440#dividend-filings)를 누르세요. 회사가 배당받을 주주를 정하는 기준일이 `Record date`입니다. **거래소 공지**를 누르면 앞의 공지로 돌아갑니다.
3. 각 화면에서 **유비온**을 누르면 해당 공시의 DART 원문으로 연결됩니다. 아래 표에서 공시일과 두 날짜를 구분해 보세요.

|공시 · Filing|공시일 · Filed|확인할 날짜 · Date to read|
|---|---|---|
|거래소 공지 · Exchange notice|2026-11-27|`ex_dividend_date` **2026-11-30**|
|발행사 배당 결정 · Issuer declaration|2026-11-16|`record_date` **2026-12-01**|

**지급일도 알 수 있을까요?** 이 예제에서 지급 예정일을 나타내는 `scheduled_pay_date` 값은 `null`입니다. 이 자료만으로 실제 지급 여부와 날짜를 알 수 없습니다. 2026년 12월 3일 판본은 한국 시간 11월 2일부터 12월 2일까지의 공시를 다룹니다. 다른 종목이 검색되지 않으면 먼저 수록 기간을 확인하세요.

## Which date goes in your spreadsheet?

For 유비온 ordinary shares (`084440`, KOSDAQ), the exchange notice lists an ex-dividend date of **November 30, 2026**. The issuer set **December 1, 2026** as the record date for determining eligible shareholders.

1. Open the [exchange notice](https://kos-mos.kr/docs/rest/korean-ex-dividend-dates?ticker=084440#dividend-filings) and find **Ex-dividend date**.
2. Follow [Issuer declarations](https://kos-mos.kr/docs/rest/korean-dividends?ticker=084440#dividend-filings) in the same row and look for **Record date**. Choose **Exchange notices** to go back. Select **유비온** on either page for its DART filing.
3. Keep the filing dates in a separate column, as in the table above. A `null` scheduled payment date leaves the payment date and outcome unknown.

The December 3, 2026 example covers filings from November 2 through December 2, Korean time. If another stock returns no rows, check the filing window first. No login or API key is needed for these examples.

## Python으로 두 날짜 읽기 · Read both dates in Python

두 화면에서 **예제 복사**로 JSON을 저장하세요. 거래소 공지는 `notice.json`, 발행사 공시는 `declaration.json`입니다. 버튼이 보이지 않으면 예제 응답의 JSON 전체를 선택해 복사하세요. 두 파일과 같은 폴더에서 Python 3.9 이상으로 아래 코드를 실행하세요.

On each page, use **Copy sample** or select the full JSON under **Sample response**. Save the exchange notice as `notice.json` and the issuer declaration as `declaration.json`. Run this code in the same folder with Python 3.9 or later. It only reads those two files.

```python
import json
from pathlib import Path


def read_filing(filename, receipt):
    sample = json.loads(Path(filename).read_text(encoding="utf-8-sig"))
    rows = [
        row for row in sample["results"]
        if row["receipt_number"] == receipt
        and row["corp_code"] == "00531078"
        and row["ticker"] == "084440"
        and row["share_class"] == "ordinary"
    ]
    if sample["as_of"] != "2026-12-03" or len(rows) != 1:
        raise ValueError(f"Check the edition and filing in {filename}")
    return rows[0]


notice = read_filing("notice.json", "20261127900946")
declaration = read_filing("declaration.json", "20261116901405")
print(notice["ticker"], notice["ex_dividend_date"], declaration["record_date"])
```

```text
084440 2026-11-30 2026-12-01
```

종목코드는 앞자리 0을 보존하도록 문자열로 두세요. 이 예제는 접수번호 두 개를 따로 확인합니다. 다른 종목에 적용할 때는 종목코드만으로 공시를 짝짓거나 두 날짜의 간격을 고정하지 마세요.

Keep the leading zero in the ticker. This example checks two specific receipt numbers. For other filings, verify the share class and the distribution covered by each source. A ticker alone cannot identify the event, and you should read each date directly from its source.
