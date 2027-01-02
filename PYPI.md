# KosMos Korean Stocks

Look up KOSPI and KOSDAQ companies, check the reporting period for a filing and try a fixed three-stock sample in Python 3.9 or later. The client uses the Python standard library.

## Look up Samsung Electronics without a key

```python
from kosmos_stocks import Client

client = Client(api_key="")
for row in client.issuer("005930")["results"]:
    print(row["name"], row["market"], row["period_end"], row["profile_url"])

for row in client.sample()["results"]:
    price = row["price"]
    print(row["code"], price if price is not None else "N/A")
```

Keep the six-character code as text. The issuer directory uses [OpenDART filings](https://opendart.fss.or.kr/disclosureinfo/fnltt/dwld/main.do) and reports the market at the filing date. The sample is fixed. A missing price means there was no observation.

## Compare financial statements

For personal use, [start with Stocks Basic](https://kos-mos.kr/product?symbol=005930&utm_source=pypi). Store your key privately in the environment variable `KOSMOS_API_KEY` before starting Python. A new `Client()` reads that variable.

```python
from kosmos_stocks import Client

for row in Client().fundamentals("005930", "000660")["results"]:
    print(row["code"], row["period_end"], row["basis"], row["balance_check"])
```

Compare the reporting date, currency and consolidation basis before using the amounts. For a 403 response, check the [data included in your plan](https://kos-mos.kr/pricing). For 429, wait for the interval in `KosMosError.retry_after` when present. For a list of up to 20 companies, check both `results` and `outside_directory`.

## Get the latest published adjusted close · 최근 게시된 수정종가

Use your private Stocks Basic key. The first request finds the latest published market session. The second asks for that date only. Check the returned date before using the result.

```python
from kosmos_stocks import Client, KosMosError

try:
    row = Client().latest_close("005930")
except KosMosError as error:
    print(error)
else:
    print(row["symbol"], row["session_date"], row["close"], "KRW", row["volume"], "shares")
```

To choose a range yourself, read `Client().daily_coverage()` and pass dates within `from_available` and `to_available` to `Client().daily(code, start, end)`. Review `excluded` before advancing your saved date. The client never retries automatically.

`latest_close`는 개인용 Stocks Basic 키로 최근 게시 거래일과 해당 날짜의 일봉을 차례로 조회합니다. 두 번의 요청을 사용합니다. 종목에 따라 해당 날짜의 관측값이 없을 수 있습니다. 거래일을 확인하고 조회가 실패하면 이전에 저장한 날짜를 유지하세요.

## 한국어 빠른 시작

첫 예제는 가입 없이 실행할 수 있습니다. 삼성전자의 공시 기준 시장과 보고 기준일을 조회하고 고정된 세 종목의 예시 가격을 출력합니다. 종목코드의 앞자리 0을 유지하고 관측하지 못한 가격은 `N/A`로 표시합니다.

[개인용 Stocks Basic 무료 체험](https://kos-mos.kr/ko/product?symbol=005930&utm_source=pypi)에서 키를 발급한 뒤 두 번째 예제로 삼성전자와 SK하이닉스의 재무 기준을 확인하세요. 수치를 비교할 때는 통화, 기준일, 연결·별도 구분과 검증 결과를 함께 확인하세요. 최대 20종목을 조회할 수 있습니다. 명부에 없는 코드는 `outside_directory`에 표시됩니다.

[Python examples](https://github.com/KosMosData/kosmos-korean-stocks-examples) · [한국어 공시 조회](https://kos-mos.kr/ko/korean-stocks/dart-filings) · [Public MCP tools](https://kos-mos.kr/korean-stocks/mcp) · [Service status](https://kos-mos.kr/system)
