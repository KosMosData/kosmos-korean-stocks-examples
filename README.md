# Korean stocks in Python · 한국 주식 데이터 실습

[Install the Python client · Python 설치](#python-install)  ·  [Latest published close · 최근 수정종가](#published-close)  ·  [Postman Runner · 날짜 자동 선택](#postman-close)

**[Get Samsung’s adjusted close in Colab · Colab에서 삼성전자 수정종가 조회하기](https://colab.research.google.com/github/KosMosData/kosmos-korean-stocks-examples/blob/main/daily-close.ipynb)** · Free personal Stocks Basic key required · 개인용 무료 앱 키 필요

**[Look up a company in your browser](https://kos-mos.kr/developers?utm_source=kosmos_github&utm_campaign=stock_starter#try-issuer) · [설치 없이 한국 기업 조회하기](https://kos-mos.kr/ko/developers?utm_source=kosmos_github&utm_campaign=stock_starter#try-issuer)**

Search by company name or stock code. If `SK` returns several matches, enter `034730` for SK or `000660` for SK hynix. Check the filing market, reporting period end and source without installing anything, signing in or using an API key.

기업명이나 종목코드로 검색하세요. `SK`로 검색해 여러 기업이 나오면 SK는 `034730`, SK하이닉스는 `000660`을 입력하세요. 설치나 가입, API 키 없이 공시 당시 시장과 보고기간 말일, 출처를 확인할 수 있습니다.

[OpenDART `corp_code` ↔ `stock_code` · DART 고유번호와 종목코드 찾기](opendart/) · [See two filings](https://kos-mos.kr/docs/rest/korean-filings?corp_code=02042949#sample-response) · [공시 두 건에서 `0220W0` 확인하기](https://kos-mos.kr/ko/docs/rest/korean-filings?corp_code=02042949#sample-response)

[Compare ex-dividend and record dates](https://kos-mos.kr/docs/rest/korean-ex-dividend-dates?ticker=084440#dividend-filings) · [배당락일과 배당기준일 비교하기](https://kos-mos.kr/ko/docs/rest/korean-ex-dividend-dates?ticker=084440#dividend-filings) · [Python walkthrough · 두 공시 읽는 법](dividends/)

**Preview an API request** · [SK `034730`](https://kos-mos.kr/docs/rest/issuer-overview?symbol=034730#request) · [SK hynix `000660`](https://kos-mos.kr/docs/rest/issuer-overview?symbol=000660#request) · [GS Holdings `078930`](https://kos-mos.kr/docs/rest/issuer-overview?symbol=078930#request) · [LS `006260`](https://kos-mos.kr/docs/rest/issuer-overview?symbol=006260#request)

**API 요청 미리보기** · [SK `034730`](https://kos-mos.kr/ko/docs/rest/issuer-overview?symbol=034730#request) · [SK하이닉스 `000660`](https://kos-mos.kr/ko/docs/rest/issuer-overview?symbol=000660#request) · [GS `078930`](https://kos-mos.kr/ko/docs/rest/issuer-overview?symbol=078930#request) · [LS `006260`](https://kos-mos.kr/ko/docs/rest/issuer-overview?symbol=006260#request)

Read a three-stock sample, look up a Korean issuer with MCP and compare financial statements with [KosMos](https://kos-mos.kr/developers?utm_source=kosmos_github&utm_campaign=stock_starter). Python 3.9+ works without extra packages.

[Open the Postman collection · Postman에서 삼성전자 조회하기](https://www.postman.com/kosmosdata-5261276/kosmos-korean-stocks/collection/eg8rnle/kosmos-korean-stocks) · [Set up an AI tool](https://kos-mos.kr/korean-stocks/mcp) · [AI 도구 연결 방법](https://kos-mos.kr/ko/korean-stocks/mcp)

**[Check stock codes with GitHub Copilot CLI, Codex CLI, Claude Code or Gemini CLI · AI로 종목코드 대조](plugins/kosmos-korean-issuers/README.md)** · [VS Code / Cursor](#connect-an-editor)

[Daily closes for 1 to 4 stocks · 관심 종목 1~4개의 종가만 받기](#few-stocks) · Stocks Basic

[Check a watchlist in two requests · 관심 종목 일봉을 두 번의 요청으로 확인하기](#one-market-day) · [Skip unchanged downloads · 바뀐 자료만 받기](#check-for-updates) · Stocks Basic

[Get only newer daily closes · 이전 조회일 이후의 종가 받기](#pick-up-after-a-break--마지막-조회일-이후의-일봉만-받기) · Stocks Basic

[Compare up to 20 companies in Python · 관심 기업 20곳까지 재무 비교하기](#compare-a-watchlist) · Stocks Basic

### Did Excel turn `000660` into `660`? · 엑셀에서 종목코드 앞의 0이 사라졌나요?

**[엑셀 종목코드 양식 받기 · Download the Excel template (.xlsx)](https://raw.githubusercontent.com/KosMosData/kosmos-korean-stocks-examples/main/excel/korean-stock-codes.xlsx)** · [사용법과 예제 · Instructions](excel/)

[엑셀 관심 종목을 Python에서 바로 확인하기 · Check an Excel watchlist in Python](https://github.com/KosMosData/kosmos-korean-stocks-examples/tree/main/excel#from-excel-to-python)

[Check a column of Korean stock codes](https://kos-mos.kr/developers?utm_source=kosmos_github&utm_campaign=stock_starter#code-checker) in your browser. Paste one column without a header. Open a suggested match to check the company, then copy the column into cells formatted as text. This also protects codes like `0127E0` that spreadsheets can read as numbers.

[한국 종목코드 한 열 검사하기](https://kos-mos.kr/ko/developers?utm_source=kosmos_github&utm_campaign=stock_starter#code-checker)에서 제목을 빼고 한 열을 붙여 넣으세요. 복원 후보를 눌러 기업명을 확인하고, 붙여 넣을 열을 먼저 텍스트로 설정하세요. `0127E0` 같은 코드가 숫자로 바뀌는 것도 막을 수 있습니다.

### Check a list before a join · 데이터 결합 전 종목코드 대조

Does `000660.KQ` match the market in its filing? Save [reconcile_issuers.py](reconcile_issuers.py) and [kosmos_stocks.py](kosmos_stocks.py) in the same folder and run the command there. Python 3.9+ needs no packages, account or API key.

`000660.KQ`가 공시 당시 시장과 맞는지 확인해 보세요. [대조 예제](reconcile_issuers.py)와 [조회 모듈](kosmos_stocks.py)을 같은 폴더에 저장하고 그 안에서 실행하세요. Python 3.9 이상에서 가입이나 키 없이 사용할 수 있습니다.

```bash
python3 reconcile_issuers.py 005930.KS 000660.KQ 005930 0120G0 99999Z 5930
```

- **Row 2** · `.KQ` claims KOSDAQ. A KOSPI filing flags a market mismatch. Check the reporting date before editing the row. **2행** · 공시는 코스피인데 입력은 코스닥이면 불일치로 표시합니다. 수정 전에 보고기간 말일을 확인하세요.
- **Row 3** · `duplicate_of: 1` preserves the row for your join. **3행** · 첫 행의 코드가 다시 나와도 원래 순서를 유지합니다.
- **Row 6** · `5930` stays invalid. **6행** · 앞자리에 0을 임의로 붙이지 않습니다.

For a public code column, use `python3 reconcile_issuers.py -` with one code per line on standard input. Only distinct, valid six-character codes go to KosMos. Keep account and position data out. A missing entry in a filing edition does not establish delisting. Exit 2 means the run is incomplete or the command was invalid. Review flagged rows even on exit 0.

공개 코드만 한 줄에 하나씩 표준 입력으로 전달할 때는 `python3 reconcile_issuers.py -`를 사용하세요. 유효한 여섯 자리 코드를 중복 없이 한 번씩만 조회합니다. 계좌와 보유 내역은 넣지 마세요. 해당 판본에 없어도 상장 폐지로 판단할 수 없습니다. 종료 코드 2는 검사 미완료 또는 명령 오류입니다. 0이어도 표시된 행은 확인하세요.

**Using an AI assistant? · AI로 확인하려면** [Connect the public tools](https://kos-mos.kr/korean-stocks/mcp) · [공개 도구 연결](https://kos-mos.kr/ko/korean-stocks/mcp) · [Reconciliation skill and output rules · 대조 절차와 결과 형식](skills/reconcile-korean-issuers/SKILL.md)

> Check 005930.KS, 005930.KQ and 5930 in order. Show duplicate rows, market conflicts, filing dates and sources.
>
> 005930.KS, 005930.KQ, 5930을 순서대로 대조해 중복, 시장 불일치, 보고기간 말일과 출처를 보여 줘.

### [Compare reporting dates in Colab · 공시 기준일 비교하기](https://colab.research.google.com/github/KosMosData/kosmos-korean-stocks-examples/blob/main/quickstart.ipynb)

Compare two companies you follow. Run the first three code cells and enter two stock codes in the third. Try Samyang Biopharm (`0120G0`) and NAVER (`035420`). Keep the leading zeros. Leave `peer_code` blank for a sample comparison. Check both markets at filing, reporting period ends and sources without a KosMos account or key.

관심 기업 두 곳의 보고기간 말일을 비교해 보세요. 첫 세 코드 셀을 실행하고 세 번째 셀에 삼양바이오팜(`0120G0`)과 네이버(`035420`)처럼 종목코드 두 개를 입력하세요. `peer_code`를 비우면 예시 기업과 비교합니다. KosMos 가입이나 키 없이 공시 당시 시장, 보고기간 말일과 출처를 확인할 수 있습니다.

**Know the names but not the codes?** In the third code cell, check `search_names`. Enter `SK` and `SK hynix` in `code` and `peer_code`, then run the cell. Only enter public company names. Pick the codes from the results, replace the names, uncheck `search_names` and run the cell again.

**회사 이름만 아시나요?** 세 번째 코드 셀에서 `search_names`를 체크하세요. `code`와 `peer_code`에 `SK`와 `SK하이닉스`처럼 공개된 기업명만 넣고 실행하세요. 결과를 보고 이름을 종목코드로 바꾼 뒤 `search_names`를 해제하고 같은 셀을 다시 실행하세요.

Open **Daily closes** for either verified company. If the dates match, **Compare both companies** keeps your selection in order. Sign in and activate free personal Stocks Basic to run the web queries.

확인된 기업마다 **일별 종가**에서 조회 가능 기간을 확인하세요. 두 회사의 보고기간 말일이 같으면 **두 회사 비교**에서 입력한 순서 그대로 이어서 볼 수 있습니다. 웹 조회는 로그인 후 개인용 무료 Stocks Basic을 활성화하면 됩니다.

### Why did yfinance skip the last day? · 한국 주식 일봉에서 마지막 날이 빠졌나요?

To request Samsung Electronics (`005930.KS`) through December 15, use December 16 as the **end date** in `Ticker.history`. A date can be in range even when no row is available. [Change the dates in your browser](https://kos-mos.kr/compare/python-korean-stocks#python-prices) to compare yfinance, pykrx, FinanceDataReader and KosMos.

삼성전자 일봉을 12월 15일까지 받으려면 yfinance의 **종료일**에 12월 16일을 넣습니다. [종목과 날짜를 바꿔 네 도구의 코드 보기](https://kos-mos.kr/ko/compare/python-korean-stocks#python-prices)에서 종료일을 비교해 보세요. 날짜가 범위에 들어가도 그날의 일봉이 없을 수 있습니다.

To request December 14 and 15 in the examples above, enter these dates. 아래 값은 12월 14일과 15일 이틀을 조회할 때 쓰는 날짜입니다.

| Tool · 도구 | Start · 시작일 | End · 종료일 |
|---|---|---|
| yfinance · `Ticker.history` | `2026-12-14` | `2026-12-16` |
| pykrx · `get_market_ohlcv` (`adjusted=True`) | `20261214` | `20261215` |
| FinanceDataReader · `NAVER:005930` | `2026-12-14` | `2026-12-15` |
| KosMos · `Client.daily` | `2026-12-14` | `2026-12-15` |

[Check your returned dates in Colab · 받은 날짜 대조하기](https://colab.research.google.com/github/KosMosData/kosmos-korean-stocks-examples/blob/main/yfinance-dates.ipynb) · [Jupyter notebook · 노트북 원본](yfinance-dates.ipynb)

### What’s the latest published close? · 마지막 발행일의 종가 조회

[Enter a key for one session in zsh or Bash · zsh 또는 Bash에서 키를 일시적으로 입력하기](#compare-companies-and-read-dart-filings)

[Open Samsung Electronics in your browser](https://kos-mos.kr/research?price=005930&price_period=1#price-history) or follow the [Python guide](https://kos-mos.kr/korean-stocks/daily-prices). The script checks the last published session, then requests its adjusted closing price and volume. The published session can lag the market.

[삼성전자 일봉을 웹에서 열거나](https://kos-mos.kr/ko/research?price=005930&price_period=1#price-history) [Python 안내](https://kos-mos.kr/ko/korean-stocks/daily-prices)를 따라 마지막 발행일의 조정 종가와 거래량을 확인하세요. 발행이 늦어지면 최근 거래일과 다를 수 있습니다.

1. Enable personal Stocks Basic and set `KOSMOS_API_KEY` privately. Leave `KOSMOS_ORIGIN` unset. 개인용 Stocks Basic을 활성화하고 앱 키는 환경 변수로만 설정하세요. 서버 주소는 기본값을 사용합니다.
2. Save [latest_close.py](latest_close.py) and run `python3 -I latest_close.py`. 파일을 저장한 폴더에서 실행하세요. 별도 패키지가 필요 없습니다.
3. For SK hynix, set `KOSMOS_SYMBOL` to `000660` and run again. SK하이닉스는 `000660`으로 다시 실행하세요. 종목코드는 영문자와 앞자리 0을 그대로 유지합니다.

No row means the response contained neither a price nor an exclusion for that date. An excluded date was explicitly left out. In both cases, keep your last verified date.

No row는 해당 날짜에 가격과 제외 기록이 모두 없다는 뜻입니다. excluded는 해당 날짜의 자료가 명시적으로 제외됐다는 뜻입니다. 두 경우 모두 마지막으로 확인한 날짜를 유지하세요.

<a id="few-stocks"></a>

### Daily closes for 1 to 4 stocks · 관심 종목 1~4개의 종가만 받기

Save [new_closes.py](new_closes.py) and activate [Stocks Basic](https://kos-mos.kr/signup?view=keys). Set your app key only in the `KOSMOS_API_KEY` environment variable. Leave `KOSMOS_ORIGIN` unset.

위 파일을 저장하고 [개인용 무료 Stocks Basic](https://kos-mos.kr/ko/signup?view=keys)을 활성화하세요. 앱 키는 환경 변수 `KOSMOS_API_KEY`에만 넣고 `KOSMOS_ORIGIN`은 비워 두세요.

```sh
python3 -I new_closes.py --stocks 005930 000660 0120G0
```

This checks the latest published date once, then sends each code to KosMos for its adjusted close and volume. **Three stocks use four requests and at most three rows.** To keep codes on your computer, [download the full session](#one-market-day) instead. All rows in that download count.

마지막 발행일을 한 번 확인한 뒤 종목코드를 하나씩 KosMos에 보내 같은 날의 조정 종가와 거래량을 받습니다. **세 종목이면 요청 4회, 최대 3행입니다.** 코드를 외부로 보내지 않으려면 [하루치 시장 전체 자료](#one-market-day)를 받아 내 컴퓨터에서 고르세요. 받은 행 전체가 차감됩니다.

Add `--date YYYY-MM-DD` to choose a trading day. Four codes use all five requests in a fresh 60-second Basic window. The script prints prices only after verifying every row. If it stops early, rows already received still count.

원하는 거래일이 있으면 `--date YYYY-MM-DD`를 붙이세요. 네 종목을 조회하면 Basic의 60초당 요청 5회를 모두 씁니다. 모든 종목이 확인되면 가격을 표시합니다. 도중에 멈춰도 이미 받은 행은 차감됩니다.

### One market day

**Which stocks in my list have a close for the same day?** Save [new_closes.py](new_closes.py). Activate [personal Stocks Basic](https://kos-mos.kr/signup?view=keys) and set `KOSMOS_API_KEY` in your local environment. Keep the key out of commands and leave `KOSMOS_ORIGIN` unset.

**내 관심 종목에 같은 날의 종가가 모두 있을까?** 위 파일을 저장하고 [개인용 무료 Stocks Basic](https://kos-mos.kr/ko/signup?view=keys)을 활성화하세요. 앱 키는 로컬 환경 변수 `KOSMOS_API_KEY`에만 설정하고 서버 주소는 기본값으로 두세요.

**One stock, one day · 한 종목의 하루치 일봉**

```sh
python3 -I new_closes.py --stock 005930 --date 2026-12-23
```

This checks Samsung Electronics on the date you choose. For the latest published session, omit `--date` and its value. The script checks coverage, then requests at most one row. If there’s no row on the chosen date, it stops.

삼성전자의 조정 종가와 거래량을 확인하는 예제입니다. 원하는 날짜를 입력하세요. `--date`와 날짜를 함께 빼면 마지막 발행일을 조회합니다. 제공 범위 확인 후 최대 1행을 요청하며, 지정일에 자료가 없으면 그대로 종료합니다.

**Whole market, selected results · 시장 전체에서 관심 종목 찾기**

[Use a column from Excel · 엑셀에서 목록 가져오기](https://github.com/KosMosData/kosmos-korean-stocks-examples/tree/main/excel#from-excel-to-python)

```sh
python3 -I new_closes.py --market --symbols 005930 000660 0120G0
```

Both commands use two requests when the date is in range. `--market` downloads the entire session. `--symbols` or `--symbols-file` filters the output on your computer. All returned rows count, even if you display one stock. The latest published session can lag the market.

두 명령 모두 제공 범위 안의 날짜를 조회할 때 총 2회 요청합니다. `--market`은 그날의 시장 전체 자료를 받습니다. `--symbols` 또는 `--symbols-file`은 내 컴퓨터에서 표시할 종목을 고르므로 한 종목만 표시해도 받은 행 전체가 차감됩니다. 발행 시점에 따라 최근 거래일이 아직 수록되지 않았을 수 있습니다.

| Stocks Basic | What to do after HTTP 429 · 한도 초과 시 |
| --- | --- |
| 5 requests per 60 seconds · 60초당 5회 | Wait the indicated number of seconds. 안내된 시간만큼 기다린 뒤 다시 실행하세요. |
| 60,000 rows per day · 하루 60,000행 | If one row remains, try `--stock`. The allowance resets at midnight in Korea. 1행이 남았다면 `--stock`으로 한 종목을 확인하세요. 한국 시간 자정에 초기화됩니다. |

The daily allowance is shared across your account’s keys, web queries and connected tools. Rejected requests use no rows. Neither command retries automatically.

하루 한도는 계정의 API 키, 웹 조회, 연결 도구가 함께 사용합니다. 거절된 요청은 행을 차감하지 않습니다. 두 명령 모두 자동으로 재시도하지 않습니다.

| Output · 출력 | How to read it · 읽는 법 |
| --- | --- |
| `Close vs open` | All returned stocks with positive volume, compared with that day's open. 거래량이 양수인 전체 수록 종목의 종가를 당일 시가와 비교합니다. |
| `KRW` · `shares` | Adjusted close and volume, including reported zeros. 조정 종가와 거래량입니다. 거래량이 0인 행도 그대로 표시합니다. |
| `excluded` | The source explicitly withheld this row. 이날 자료에서 명시적으로 제외한 종목입니다. |
| `no row` | No row or exclusion was returned. 자료와 제외 내역 모두 없습니다. 사유는 알 수 없습니다. |

Omit `--symbols` and the codes for totals only. To pick a date, put `YYYY-MM-DD` after `--market`. If the date is unavailable, the script stops without switching dates.

전체 집계만 보려면 `--symbols`부터 뒤를 지우세요. 날짜를 지정하려면 `--market` 바로 뒤에 `YYYY-MM-DD` 형식으로 입력하세요. 해당 날짜에 자료가 없으면 다른 날짜로 바꾸지 않고 종료합니다.

### Check for updates

**같은 목록을 자주 확인하시나요?** 첫 조회부터 아래 명령을 사용하세요. `--symbols 005930 000660` 대신 `--symbols-file watchlist.txt`를 써도 됩니다.

**Checking the same watchlist often?** Start with this command. You can replace `--symbols 005930 000660` with `--symbols-file watchlist.txt`.

```sh
python3 -I new_closes.py --market --if-changed daily.kosmos --symbols 005930 000660
```

| When you run it · 실행 시점 | Requests · 요청 | Rows counted · 차감 행 |
| --- | ---: | --- |
| First check · 첫 조회 | 2 | Whole session · 시장 전체 |
| Same published day, edition and ordered list · 거래일·발행판·종목 순서까지 동일 | 1 | 0 |
| New day, revised edition or different list · 새 거래일·정정판·목록 변경 | 2 | Whole session · 시장 전체 |

`unchanged`이면 새로 출력할 행이 없습니다. 이 옵션은 최신 발행일 하루만 확인합니다. `daily.kosmos`에는 날짜와 대조용 해시만 남습니다. 결과를 다시 받거나 날짜를 지정하려면 `--if-changed daily.kosmos`를 빼세요. 강제 종료 후 `.part` 파일이 남으면 이전 작업이 끝났는지 확인한 뒤 남은 임시 파일만 지우세요.

An unchanged check prints a notice to stderr and no rows to stdout. This checks only the latest published day. The local file holds a date and a fingerprint. Omit `--if-changed daily.kosmos` to see results again or to request a specific date. Only remove a leftover `.part` file after confirming the earlier run has stopped.

### Pick up after a break · 마지막 조회일 이후의 일봉만 받기

Set `KOSMOS_SYMBOL` for the stock you want to follow. It defaults to `005930`. This command does not carry over the code from `--stock` or `--symbols`.

`KOSMOS_SYMBOL`에 이어서 확인할 종목코드를 설정하세요. 기본값은 `005930`입니다. 앞서 `--stock`이나 `--symbols`에 입력한 코드는 자동으로 이어지지 않습니다.

Suppose you checked Samsung Electronics through Friday, December 18. Save [new_closes.py](new_closes.py), keep the same stock code and key, and replace the example date with the **last date you checked** for that stock. Use Python 3.9 or later.

금요일까지 삼성전자를 확인했다면 주말을 건너뛰어 월요일 날짜를 계산할 필요가 없습니다. [new_closes.py](new_closes.py)를 저장하고 종목코드와 키는 그대로 두세요. 아래 날짜를 **이 종목에서 마지막으로 확인한 거래일**로 바꾸세요.

```sh
python3 -I new_closes.py --since 2026-12-18
```

The script checks the latest published session first. If nothing newer is available, it stops after one request. Otherwise it makes one more request for the adjusted closes in KRW and volumes in shares after your date, in Seoul time. It prints observations in date order and does not fill gaps. A reported zero volume stays zero.

새로 발행된 거래일이 없으면 제공 범위 확인 1회로 끝납니다. 새 거래일이 있으면 한 번 더 요청해 입력일 다음 날부터 발행된 조정 종가(원)와 거래량(주)을 날짜순으로 출력합니다. 자료가 없는 날짜는 채우지 않으며 거래량 0은 그대로 표시합니다.

**제외일이 있으면** 기본 명령은 날짜를 알려주고 멈춥니다. 나머지 행도 보려면 처음부터 아래 옵션을 쓰세요. 제외일이 있으면 종료 코드가 1이므로 마지막 확인일을 그대로 두세요. 재실행하면 반환된 행이 다시 차감됩니다.

**If a date is excluded**, the default command lists the date and stops. Use the option below from the start to see the other verified rows. An incomplete range still exits with code 1. Keep your previous date. Each run counts all returned rows.

```sh
python3 -I new_closes.py --since 2026-12-18 --show-available
```

For the next run, use the last date you verified in the output. Keep your previous date if you receive no rows or an error. To check earlier price revisions, request those dates separately. The `--since` command saves nothing and does not retry.

다음 조회에는 출력된 행 중 마지막으로 확인한 날짜를 쓰세요. 결과가 없거나 오류가 나면 기존 날짜를 유지하세요. 과거 조정주가가 정정됐는지 보려면 해당 기간을 따로 조회하세요. `--since`는 파일을 저장하거나 자동으로 재시도하지 않습니다.

<a id="python-install"></a>

## Run the Python examples · Python 실습

Open a **new, empty folder**. If you already use `StocksClient`, keep its environment. Both clients import as `kosmos_stocks`, so install this example’s `Client` in a separate environment. In Colab, run the install cell in the notebook you choose. The reporting dates notebook uses v1.0.0. For the latest published close, use the v1.1.0 notebook linked above.

새 빈 폴더에서 시작하세요. 기존 SDK의 `StocksClient`와 이 실습의 `Client`는 모듈 이름이 같습니다. 기존 설치를 그대로 두고 아래처럼 실습용 가상환경을 만드세요. Colab에서는 선택한 노트북의 설치 셀을 실행하세요. 공시 기준일 비교는 v1.0.0을 사용합니다. 최근 수정종가 조회는 위에 연결된 v1.1.0 노트북에서 실행하세요.

**macOS · Linux**

```sh
python3 -m venv .venv-kosmos
. .venv-kosmos/bin/activate
python3 -m pip install --no-index --no-deps https://github.com/KosMosData/kosmos-korean-stocks-examples/releases/download/v1.1.0/kosmos_korean_stocks-1.1.0-py3-none-any.whl#sha256=e4f2d53753e27653e6e561846586edfc04865133fa3404cd177db7fb8c87ab15
```

**Windows · PowerShell**

Download `kosmos_korean_stocks-1.1.0-py3-none-any.whl` from [Release v1.1.0](https://github.com/KosMosData/kosmos-korean-stocks-examples/releases/tag/v1.1.0) into the same folder. 배포 페이지의 Assets에서 위 파일을 실습 폴더에 내려받으세요.

```powershell
py -3 -m venv .venv-kosmos
.\.venv-kosmos\Scripts\python.exe -I -m pip install --no-index .\kosmos_korean_stocks-1.1.0-py3-none-any.whl
```

**First request · 첫 조회**

Save the next block as `example.py`. In the same terminal, run `python3 -I example.py` on macOS or Linux, or `.\.venv-kosmos\Scripts\python.exe -I example.py` on Windows. On macOS or Linux, use the activation line again when opening a new terminal.

아래 예제를 `example.py`로 저장하고 같은 터미널에서 운영체제에 맞는 명령으로 실행하세요. 가입이나 키 없이 삼성전자의 공시 당시 시장, 보고기간 말일과 OpenDART 출처를 확인합니다. [한국어 설치 안내](https://kos-mos.kr/ko/developers?utm_source=kosmos_github&utm_campaign=stock_starter#python-setup)

Check Samsung Electronics by code without an account or key. Compare the market and period end with the [company profile](https://kos-mos.kr/quote/005930) · [삼성전자 기업 정보](https://kos-mos.kr/ko/quote/005930).

```python
from kosmos_stocks import Client, KosMosError

code = "005930"
try:
    packet = Client(api_key="").issuer(code)
except KosMosError as error:
    print(error)
    if error.status == 429:
        print("Retry-After", error.retry_after)
else:
    rows = packet["results"]
    row = rows[0] if len(rows) == 1 else {}
    if (isinstance(row, dict) and row.get("code") == code
            and all(row.get(k) for k in ("name", "market", "period_end", "profile_url"))
            and packet.get("source") and packet.get("source_url")):
        print(code, row["name"], row["market"], row["period_end"])
        print(packet["source"], packet["source_url"])
        print(row["profile_url"])
    else:
        print("Check the stock code and filing source. 종목코드와 공시 출처를 확인하세요.")
```

**Optional · 선택 실습** — Search by name and read the fixed three-stock sample. 회사명으로 검색하고 고정 예제 3종목을 확인하세요.

```python
from kosmos_stocks import Client
client = Client(api_key="")
print(client.search("삼성전자", market="KOSPI")["results"])
print([r["code"] for r in client.sample()["results"]])
```

The sample and issuer directory work without a key. For personal use, [get a free key](https://kos-mos.kr/signup?view=trial-en-005930&utm_source=kosmos_github) and activate Stocks Basic. Set `KOSMOS_API_KEY` privately in your environment before starting Python. Keep stock codes as text.

```python
from kosmos_stocks import Client, KosMosError

client = Client()
try:
    for row in client.fundamentals("005930", "000660")["results"]:
        print(row["code"], row["period_end"], row["basis"], row["balance_check"])
except KosMosError as error:
    print(error, error.retry_after)
```

**Compare up to 20 companies in one request · 한 번에 최대 20종목 비교**

Pass distinct codes as text. Check `results` for matches and `outside_directory` for the others. If you still use v1.0.0, its first page stops at 10 matches. Install v1.1.0 above in a new environment or use the [standalone comparison](#compare-a-watchlist).

중복 없이 종목코드를 문자열로 전달하세요. 명부에 있는 종목은 `results`에, 없는 종목은 `outside_directory`에 표시됩니다. v1.0.0은 첫 10건까지만 반환합니다. 위 안내에 따라 새 가상환경에 v1.1.0을 설치하거나 [단독 실행 예제](#compare-a-watchlist)를 사용하세요.

<a id="published-close"></a>

### Get the latest published close · 최근 게시된 수정종가 확인

With v1.1.0 and your private Stocks Basic key, run this in the same environment. The client checks the latest published market session, then asks for Samsung Electronics on that date. This uses two requests. Check the date alongside the price.

v1.1.0을 설치한 환경에서 개인용 Stocks Basic 키로 실행하세요. 먼저 최근 게시된 거래일을 확인하고, 그 날짜의 삼성전자 일봉을 조회합니다. 두 번의 요청을 사용하며 가격 옆에 표시된 거래일은 오늘보다 이전일 수 있습니다.

```python
from kosmos_stocks import Client, KosMosError

try:
    row = Client().latest_close("005930")
except KosMosError as error:
    print(error)
else:
    print(row["symbol"], row["session_date"], row["close"], "KRW", row["volume"], "shares")
```

**HTTP 422?** Read `Client().daily_coverage()` once. Choose dates between `from_available` and `to_available`. Use `last_session` for the latest published market date. If the stock has no row or the edition changes, keep your previous date. The client never substitutes a different session.

**HTTP 422가 나오면** `Client().daily_coverage()`로 제공 범위를 확인하세요. `from_available`부터 `to_available` 사이에서 날짜를 선택하세요. 가장 최근에 게시된 거래일은 `last_session`입니다. 해당 종목의 값이 없거나 조회 중 판본이 바뀌면 이전에 저장한 날짜를 유지하세요. 다른 날의 가격으로 대체하지 않습니다.

| Call | Result |
| --- | --- |
| `client.filings("005930")` | First page from the publication day |
| `client.daily("005930", start, end)` | Recent daily bars with ISO dates inside the available window |
| `client.snapshot("005930")` | Real-time access required. Observations can expire. |

When a request returns 429, check the retry interval before trying again. A 403 indicates an access decision. Check [plans](https://kos-mos.kr/pricing?utm_source=kosmos_github). The client does not purchase access or replay requests automatically.

### API clients and coding assistants

* Run folder 01 in Postman without credentials. Import into a private workspace before trying the other folders. Keep the API key in a local environment value and leave its shared value empty.
* Review [VS Code](https://github.com/KosMosData/kosmos-korean-stocks-examples/blob/main/mcp-vscode.json) or [Cursor](https://github.com/KosMosData/kosmos-korean-stocks-examples/blob/main/mcp-cursor.json) settings. Merge the server entry with existing MCP configuration. The issuer lookup uses public filing data. Only send a company name or code. [VS Code guide](https://code.visualstudio.com/docs/copilot/reference/mcp-configuration) · [Cursor guide](https://cursor.com/docs/context/mcp)
* [한국어 실습](https://kos-mos.kr/ko/developers?utm_source=kosmos_github&utm_campaign=stock_starter) · 종목코드 앞의 0과 관측되지 않은 값을 그대로 유지하세요. 기준일과 연결·별도 기준을 확인한 뒤 회계 수치를 비교하세요.

## Try Postman without a key · 키 없이 Postman으로 시작하기

**One company** · [Find a company and download its Postman file](https://kos-mos.kr/developers?utm_source=kosmos_github&utm_campaign=stock_starter#try-issuer). Select **Download for Postman** next to the matching code. Import the file into a private workspace. It keeps that code for all four requests, even if your environment has a different `code`. No key is included.

**종목 하나로 시작하기** · [기업을 검색한 뒤](https://kos-mos.kr/ko/developers?utm_source=kosmos_github&utm_campaign=stock_starter#try-issuer) 원하는 종목의 **Postman용 파일 받기**를 누르고 개인 비공개 워크스페이스에 가져오세요. 이 파일은 선택한 종목으로 고정되며 01과 02의 요청 네 개만 들어 있습니다. API 키는 포함되지 않습니다.

**Full collection** · The steps below use the full JSON. Every fresh import starts with **Samsung Electronics (005930)**. For SK hynix, set the collection’s local `code` to `000660` again. Keep both leading zeros. If Postman reports a conflicting code, select an environment without a `code` override and check the collection value before resending.

**전체 컬렉션** · 아래 JSON을 새로 가져올 때마다 삼성전자(`005930`)로 시작합니다. 이전에 SK하이닉스를 조회했다면 컬렉션의 로컬 변수 `code`에 `000660`을 다시 입력하세요. 충돌 안내가 나오면 `code`가 겹치지 않는 환경을 선택하고 컬렉션 값을 확인한 뒤 다시 보내세요.

[Import the JSON](https://raw.githubusercontent.com/KosMosData/kosmos-korean-stocks-examples/main/KosMos.postman_collection.json) into a private workspace. In folder 01, send **Initialize MCP → Ready → Get Korean issuer**. Open **Visualize** on the last response. Check the reporting period and use the English or Korean link to try the same issuer in Stocks Basic.

비공개 워크스페이스로 가져온 뒤 01에서 **Initialize MCP → Ready → Get Korean issuer** 순서로 보내고 마지막 응답의 **Visualize**를 여세요. 종목코드와 보고기간 말일을 확인한 뒤 같은 기업으로 무료 API를 시작할 수 있습니다.

### Check the same company with Stocks Basic · 같은 기업을 무료 API로 확인하기

1. In **Visualize**, open the English link under **Try the free company API** and sign in. Activate free personal Stocks Basic in **Keys**. Use an existing app key or create one if needed.
2. In your private Postman workspace, select an environment and set `KOSMOS_API_KEY` as a local value. Keep it unshared and out of the collection.
3. Keep `code` exactly as in folder 01, including letters and leading zeros. In folder 02, send only **Get issuer with Stocks Basic**. Check the name, market at filing and reporting period end in **Visualize**.

1. **Visualize**에서 **같은 기업으로 무료 API 시작** 아래 한국어 링크를 열어 로그인하고 **Keys**에서 무료 개인용 Stocks Basic을 활성화하세요. 기존 앱 키를 사용하고 없을 때만 하나 만드세요.
2. 비공개 Postman 워크스페이스에서 환경을 선택하고 `KOSMOS_API_KEY`를 로컬 값으로만 저장하세요. 키를 공유하거나 컬렉션에 넣지 마세요.
3. `code`는 01에서 쓴 그대로 두세요. `0120G0`처럼 영문자와 앞자리 0도 그대로 유지합니다. 02에서 **Get issuer with Stocks Basic** 하나만 보내고 **Visualize**에서 기업명, 공시 기준 시장과 보고기간 말일을 확인하세요.

**Compare balance sheets** always compares Samsung Electronics and SK hynix. **Filings by stock code** can be empty for a given publication date. For HTTP 429, wait for the time in `Retry-After` before resending.

**Compare balance sheets**는 삼성전자와 SK하이닉스를 고정 비교합니다. **Filings by stock code**는 해당 게시일에 공시가 없으면 0건으로 나옵니다. HTTP 429가 뜨면 `Retry-After`에 표시된 시간만큼 기다렸다가 다시 보내세요.

<a id="postman-close"></a>

### Latest close in Postman · Postman으로 최근 수정종가 조회하기

[Import the two-request collection · 요청 2개짜리 실습 파일 가져오기](https://raw.githubusercontent.com/KosMosData/kosmos-korean-stocks-examples/main/daily-close.postman_collection.json)

1. Import the link above into a private workspace. In [Keys](https://kos-mos.kr/signup?view=keys), enable free personal Stocks Basic. Use your existing app key or create one if needed. Keep it in the selected environment’s local `KOSMOS_API_KEY` value. Never share it.
2. Keep `code` as `005930` for Samsung Electronics or set it to another six-character stock code. In Collection Runner, run both requests in order for **one iteration**. Each request counts toward your limit.
3. After both checks pass, open **Daily bar by stock code** in the run results. Read `session_date` and `close` in `results[0]`. This is the adjusted close in KRW on the latest published market date, which can lag the market.

1. 위 링크를 비공개 워크스페이스로 가져오세요. [키 관리](https://kos-mos.kr/ko/signup?view=keys)에서 무료 개인용 Stocks Basic을 활성화하세요. 기존 앱 키를 쓰고, 없을 때만 발급하세요. 선택한 환경의 `KOSMOS_API_KEY` 로컬 값에만 넣고 공유하지 마세요.
2. 삼성전자는 기본값 `005930`을 그대로 쓰세요. 다른 종목은 `code`에 앞자리 0과 영문자를 포함해 여섯 글자로 입력하세요. Collection Runner에서 요청 두 개를 순서대로 **한 번** 실행하세요. 각각 호출 한도에 포함됩니다.
3. 두 검사가 모두 통과하면 실행 결과에서 **Daily bar by stock code**를 열고 `results[0]`의 `session_date`와 `close`를 확인하세요. 마지막으로 발행된 시장 거래일의 원화 수정종가이며, 가장 최근 거래일보다 늦을 수 있습니다.

The market date comes from **Daily coverage** in this run. If the stock has no row, leave the close blank. If the edition changes, rerun both requests. For HTTP 429, wait for `Retry-After` first.

실행할 때마다 **Daily coverage**에서 거래일을 가져옵니다. 해당 종목의 일봉이 없으면 종가를 비워 두세요. 판본이 바뀌면 두 요청을 다시 실행하세요. HTTP 429가 뜨면 `Retry-After`에 표시된 시간이 지난 뒤 실행하세요.

### Get one daily close in Postman · Postman으로 하루치 종가 조회하기

Use the [full collection](https://raw.githubusercontent.com/KosMosData/kosmos-korean-stocks-examples/main/KosMos.postman_collection.json) in a private workspace with the local key above. In folder 02, send these two requests separately. Each counts toward your Basic limit.

1. Send **Daily coverage**. Copy `last_session` to the collection’s local `session` value (YYYY-MM-DD). This is the last published market date, which can lag the market.
2. Check `code` and send **Daily bar by stock code** once. Open **Visualize** to check the stock, date, adjusted close in KRW and volume in shares. If the two `edition` IDs differ, check coverage again. An empty result means no bar for that date. Zero volume on a reported bar is valid.

위에서 설정한 로컬 키와 [전체 컬렉션](https://raw.githubusercontent.com/KosMosData/kosmos-korean-stocks-examples/main/KosMos.postman_collection.json)을 비공개 워크스페이스에서 사용하세요. 02 폴더의 두 요청을 따로 보냅니다. 각각 Basic 한도에 포함됩니다.

1. **Daily coverage**를 보내고 `last_session` 날짜를 컬렉션 변수 `session`의 로컬 값에 YYYY-MM-DD 형식으로 넣으세요. 마지막으로 발행된 시장 거래일이므로 실제 최근 거래일보다 늦을 수 있습니다.
2. `code`를 확인한 뒤 **Daily bar by stock code**를 한 번 보내세요. **Visualize**에서 종목, 날짜, 조정 종가(원), 거래량(주)을 확인합니다. 두 응답의 `edition` ID가 다르면 제공 범위를 다시 확인하세요. 결과가 비어 있으면 해당 날짜의 일봉이 없는 것입니다. 일봉에 기록된 거래량이 0인 경우도 있습니다.

## Run the command line example without an account

```sh
git clone https://github.com/KosMosData/kosmos-korean-stocks-examples.git
cd kosmos-korean-stocks-examples
python3 stocks.py search "SK hynix" --market KOSPI
python3 stocks.py search "오리콤" --market KOSDAQ
python3 stocks.py issuer 005930
python3 stocks.py sample
```

Run these from a checkout of the repository. The standalone `stocks.py` script uses the Python standard library. It is separate from the wheel.

- **Find a code.** `search` sends a public name or code and an optional filing market to KosMos. Use only public search terms. `SK hynix` gives `000660` and `오리콤` gives `010470`. A broad search such as `삼성` shows up to five matches and the total count.
- **Choose a company.** With several matches, narrow the name or run `python3 stocks.py issuer 000660` with the code you want. Keep letters and leading zeros, as in `0120G0`. A single result includes optional links to try the same company after signing in and activating free personal Stocks Basic.
- **Check the source.** Each search or exact lookup makes three MCP requests to the [issuer directory](https://kos-mos.kr/docs/ai-tools/quickstart#issuer-call). The market is the one recorded in the filing. A missing result says only that the filing directory has no match.

The sample is a **fixed file**. Two rows have a price and one has no observation. The last row stays in the result with `N/A`. The percentage uses the previous close as the denominator.

### Use your app key for the company you found · 같은 기업을 앱 키로 조회하기

If your search finds one company, open the English or Korean preview link in the terminal. For example, [preview the SK hynix request](https://kos-mos.kr/docs/rest/issuer-overview?symbol=000660#request) and check that the path ends in `000660`. You can inspect the code examples without signing in.

검색 결과가 한 곳이면 터미널에서 한국어 또는 영어 미리보기 링크를 여세요. [SK하이닉스 요청 미리보기](https://kos-mos.kr/ko/docs/rest/issuer-overview?symbol=000660#request)에서는 주소 끝에 종목코드 `000660`이 표시됩니다. 로그인 없이 예제 코드를 확인할 수 있습니다.

To request the industry and reporting period, activate free personal Stocks Basic, set `KOSMOS_API_KEY` locally and run the printed `profile` command. It makes one API request. The public search never sends your key.

업종과 보고기간 말일을 조회하려면 개인용 무료 Stocks Basic을 활성화하고 앱 키를 로컬 환경 변수 `KOSMOS_API_KEY`에 설정하세요. 검색 결과의 `profile` 명령을 실행하면 해당 기업을 한 번 조회합니다. 공개 검색에는 키가 전송되지 않습니다.

```sh
python3 -I stocks.py profile 000660
```

[Enter your key once in zsh or Bash · zsh·Bash에서 키 입력하기](#compare-companies-and-read-dart-filings) — Replace both Python lines in that block with the single `profile` command above. 위 `profile` 명령만 실행하려면 링크의 두 Python 명령을 이 한 줄로 바꾸세요.

Check that the returned code is `000660` for SK hynix. For a missing profile (404), check the code and filing coverage. Never paste your key into the command or a public issue.

SK하이닉스라면 결과 첫 열이 `000660`인지 확인하세요. 404가 나오면 코드와 공시 수록 범위를 확인하세요. 키를 명령이나 공개 문의에 붙여 넣지 마세요.

### Connect an editor

Open your editor’s setup screen, check the address `https://kos-mos.kr/mcp/issuers`, and confirm only if you want to connect. Already connected? Skip this step. These links configure the two public lookup tools.

사용 중인 편집기에서 위 서버 주소를 확인한 뒤 연결을 선택하세요. 이미 연결했다면 건너뛰세요. 아래 링크는 기업 검색과 코드 조회 도구를 연결합니다.

| Editor · 편집기 | Open setup · 설정 열기 | Manual setup · 직접 설정 |
| --- | --- | --- |
| VS Code | [Open in VS Code · VS Code에서 열기](https://vscode.dev/redirect?url=vscode%3Amcp%2Finstall%3F%257B%2522name%2522%253A%2522kosmos-korean-stocks%2522%252C%2522type%2522%253A%2522http%2522%252C%2522url%2522%253A%2522https%253A%252F%252Fkos-mos.kr%252Fmcp%252Fissuers%2522%257D) | [VS Code JSON](mcp-vscode.json) |
| Cursor | [Open in Cursor · Cursor에서 열기](https://cursor.com/install-mcp?name=kosmos-korean-stocks&config=eyJ1cmwiOiJodHRwczovL2tvcy1tb3Mua3IvbWNwL2lzc3VlcnMifQ%3D%3D) | [Cursor JSON](mcp-cursor.json) |

### Connect an MCP client

Add `https://kos-mos.kr/mcp/issuers` as a Streamable HTTP server. This directory requires no key. Try this prompt.

> Look up 005930 with get_korean_issuer. Give the company, market at the reporting date, period_end, profile_url, attribution.citation and source_url. If there is no match, say so.

### Check stock codes in your editor

**[GitHub Copilot CLI, Codex CLI, Claude Code and Gemini CLI · 설치와 첫 대조](plugins/kosmos-korean-issuers/README.md)**

> Check 005930.KS, 005930.KQ and 5930. Which rows have conflicting markets, repeated codes or missing digits?
>
> 005930.KS, 005930.KQ, 5930을 대조해서 공시 시장이 다른 행, 중복 행, 자릿수가 부족한 행을 알려 줘.

### Claude Code, Gemini CLI and Codex

Use one setup per client. The two read-only tools send stock codes or search terms to KosMos. Never put an API key in a prompt. Review the configuration before installing. [Privacy](https://kos-mos.kr/privacy)

**Claude Code** · Add the company marketplace and install its issuer plugin.

```text
/plugin marketplace add KosMosData/kosmos-korean-stocks-examples
/plugin install kosmos-korean-issuers@kosmos-data
```

**Gemini CLI** · Choose one installation. For company lookup alone, use the [two-tool extension](https://github.com/KosMosData/korean-stocks-mcp). To also get the reconciliation skill, keep `--ref main` in the command below. The Python release archive does not contain the extension.

기업 조회만 필요하면 [조회 전용 확장](https://github.com/KosMosData/korean-stocks-mcp)을 사용하세요. 종목코드 대조 스킬도 쓰려면 아래 명령에 `--ref main`을 포함하세요. 두 가지 중 하나만 설치하세요.

```sh
gemini extensions install https://github.com/KosMosData/kosmos-korean-stocks-examples.git --ref main
```

Already installed from this repository? Run `gemini extensions update kosmos-korean-issuers`, then `gemini mcp list`. Look for `Connected` next to `kosmos-issuers`. Version 1.0.1 sets the protocol header used in the Gemini CLI 0.74.1 connection check.

이미 이 저장소에서 설치했다면 `gemini extensions update kosmos-korean-issuers`로 갱신하세요. `gemini mcp list`에서 `kosmos-issuers` 옆에 `Connected`가 표시되는지 확인하세요.

**Codex without the plugin · 플러그인 없이 Codex 연결** · Merge [this TOML entry](https://github.com/KosMosData/kosmos-korean-stocks-examples/blob/main/mcp-codex.toml) into your local MCP settings. Keep your other server entries. Restart your client and check for `search_korean_issuers` and `get_korean_issuer`. A client may discover the separate paid stock server's OAuth settings. Skip that sign-in when using the public directory.

Try asking in Korean or English. “Find 삼성전자 with search_korean_issuers on KOSPI, then check 005930 with get_korean_issuer. Cite the period end and original source.” If you see a different company, check the six-character code and market before continuing.

## Compare a watchlist

**Up to 20 companies in one request · 관심 기업 최대 20곳을 한 번에 비교하세요**

Choose 1–20 distinct codes. Save the current [stocks.py](https://github.com/KosMosData/kosmos-korean-stocks-examples/blob/main/stocks.py) from `main` and set your personal Stocks Basic key as shown below. This standalone script uses the Python standard library.

최신 [stocks.py](https://github.com/KosMosData/kosmos-korean-stocks-examples/blob/main/stocks.py)를 저장하고 아래 안내에 따라 개인용 Stocks Basic 키를 설정하세요. 원하는 종목코드 1~20개를 중복 없이 띄어 쓰면 입력 순서대로 비교표가 나옵니다. 앞자리 0과 영문자를 그대로 두세요.

```sh
python3 -I stocks.py compare 000660 005930 0120G0
```

Read the period end, statement basis, currency and balance check before comparing assets. `N/A` means the amount is unavailable. `Outside this edition` means the code is absent from this set of statements. Running `compare` without codes keeps the Samsung Electronics and SK hynix example.

총자산을 비교하기 전에 보고기간 말일, 연결·별도 기준, 통화와 재무상태표 검산 결과를 확인하세요. `N/A`는 금액 미확인, `Outside this edition`은 해당 공시 자료에 없는 코드입니다. 종목을 생략하면 삼성전자와 SK하이닉스를 비교합니다.

The **balance check** applies to the financial statement. A separate `different` warning means the exchange list has a different name or market for that code. Check the issuer before comparing figures. `filing_only`, `listing_only` and `unknown` describe coverage in those two lists. `unverified` means the comparison could not be confirmed.

**balance check**는 재무제표 검산 결과입니다. 별도로 `different`가 표시되면 같은 종목코드의 회사명이나 시장이 공시와 거래소 목록에서 다릅니다. 수치를 비교하기 전에 기업을 확인하세요. `filing_only`는 공시에만, `listing_only`는 거래소 목록에만 있고 `unknown`은 양쪽에 모두 없다는 뜻입니다. `unverified`는 대조하지 못한 상태입니다.

## Compare companies and read DART filings

Activate [free personal Stocks Basic](https://kos-mos.kr/signup?view=keys) and create an app key. Save [stocks.py](stocks.py), then paste the whole block into **zsh or Bash** from that folder. Enter the key only at the hidden prompt. The first request compares three companies. The second looks up Samsung filings and runs only if the comparison succeeds.

[무료 개인용 Stocks Basic](https://kos-mos.kr/ko/signup?view=keys)을 활성화하고 앱 키를 만드세요. [stocks.py](stocks.py)를 저장한 폴더에서 **Mac의 zsh 또는 Bash**에 아래 코드 전체를 붙여 넣으세요. `KosMos API key`가 뜨면 키만 입력하세요. 입력한 글자는 화면에 표시되지 않습니다. 세 기업의 재무 비교가 성공하면 삼성전자 공시를 한 번 더 조회합니다.

```bash
(
  set +x
  [[ -t 0 ]] || exit 1
  unset KOSMOS_API_KEY || exit 1
  printf 'KosMos API key: ' >&2
  IFS= read -r -s KOSMOS_API_KEY || exit 1
  printf '\n' >&2
  [[ -n "$KOSMOS_API_KEY" && "$KOSMOS_API_KEY" != *[[:space:]]* ]] || exit 1
  export KOSMOS_API_KEY
  python3 -I stocks.py compare 000660 005930 0120G0 &&
  python3 -I stocks.py filings 005930
)
```

Press Enter with an empty prompt to cancel. The new key is scoped to this block. Keep it out of commands, source files and issue reports. If only the second request fails, remove the entire `compare` line, including `&&`, before trying again.

빈칸에서 Enter를 누르면 조회를 취소합니다. 입력한 키는 이 코드 안에서만 사용합니다. 키를 명령어나 소스 코드, 공개 문의에 붙여 넣지 마세요. 공시 조회만 실패했다면 `&&`를 포함한 `compare` 줄 전체를 지우고 다시 실행하세요.

**Only need a daily close?** Save [latest_close.py](latest_close.py) and replace both Python lines above with the two lines below. The script checks coverage first, then requests one day. The commands use the official server and set Samsung Electronics as the example.

**일봉만 필요하다면** [latest_close.py](latest_close.py)를 저장하고 위의 두 Python 명령을 아래 두 줄로 교체하세요. 공식 서버에서 수록 범위를 확인한 다음 삼성전자 일봉을 요청합니다.

```sh
unset KOSMOS_ORIGIN || exit 1
KOSMOS_SYMBOL=005930 python3 -I latest_close.py
```

Keep the balance check next to each figure. [Follow a DART receipt](https://kos-mos.kr/tutorials?utm_source=kosmos_github&utm_campaign=filing_period#compare-filings) to check the report name and original filing. The command shows the first page for one publication day.

**No confirmed ticker matches?** Some companies across KOSPI and KOSDAQ are still being matched to codes. To look up Samsung Electronics by name, replace the last command inside the zsh or Bash block with `python3 -I stocks.py filings --name "삼성전자"`. Check the issuer and the DART link for each result. A report title can match, too. If you see `last_verified`, check the publication date before using the results.

**종목코드 대조 중이라면** 공시가 있어도 코드로 찾지 못할 수 있습니다. 위 zsh·Bash 예제의 마지막 명령을 `python3 -I stocks.py filings --name "삼성전자"`로 바꿔 보세요. 보고서 제목에도 검색어가 들어갈 수 있으니 회사명과 DART 원문을 확인하세요. `last_verified`는 마지막으로 확인한 자료입니다. 발행일을 확인하세요.

## Optional real-time data

With **Stocks Advanced or Stocks Business** and an eligible key in the environment, run `python3 stocks.py snapshot 005930`. This reads one snapshot from the [customer market API](https://kos-mos.kr/docs/kr-market). Check the exchange session and timestamps before using any observation. A missing price should stay missing.

If a request fails, check the key for 401, dataset access for 403 and data availability for 404. For 429, let the rate limit reset. The examples do not retry or change your plan.

## 한국어 빠른 시작

저장소를 내려받은 폴더에서 `stocks.py`를 실행하세요. 이 파일은 Python 표준 라이브러리만 사용하며 설치용 휠과 별도로 제공합니다.

- `python3 stocks.py search "오리콤" --market KOSDAQ`으로 종목코드 `010470`을 찾을 수 있습니다. 공개된 기업명이나 종목코드만 입력하세요.
- `삼성`처럼 여러 기업이 검색되면 전체 건수와 최대 5개 후보가 나옵니다. 이름을 더 입력하거나 원하는 종목의 코드로 조회하세요. 한 곳으로 좁혀지면 해당 기업의 무료 실습 링크가 나옵니다. 실습은 로그인 후 개인용 Stocks Basic을 활성화하면 됩니다.
- 공시 당시 시장과 현재 상장 상태는 다를 수 있습니다. 검색 결과가 없으면 먼저 공시 수록 범위와 코드 앞자리의 0을 확인하세요.
- 오리콤을 찾았다면 앱 키를 설정한 뒤 `python3 -I stocks.py profile 010470`으로 같은 기업의 업종과 공시 기준일을 조회하세요.
- `sample`로 고정 예시 3종목의 등락률을 계산합니다. 전일 종가나 관측값이 없으면 해당 행을 남기고 `N/A`를 표시합니다.
- `issuer 005930`으로 삼성전자의 공시 기준 시장, 보고 기준일, 회사 페이지와 금융감독원 OpenDART 출처를 확인합니다. 검색, 코드 조회, 고정 예시는 모두 가입이나 키 없이 실행할 수 있습니다.
- [무료 개인용 키](https://kos-mos.kr/ko/signup?view=keys)를 설정한 뒤 [위 zsh·Bash 예제](#compare-companies-and-read-dart-filings)를 실행하면 `compare`로 세 기업의 재무 기준을 대조하고 `filings 005930`으로 해당 발행일의 공시 원문을 찾습니다. [Python과 공시 조회](https://kos-mos.kr/ko/docs/rest/quickstart#python-filings)에서 요청과 응답을 확인하세요.
- `snapshot 005930`은 [유료 시세 권한](https://kos-mos.kr/ko/docs/kr-market)이 필요합니다. 거래 시각과 영업일을 먼저 확인하세요.

[REST quickstart](https://kos-mos.kr/docs/rest/quickstart) · [MCP 연결](https://kos-mos.kr/ko/docs/ai-tools/quickstart#issuer-call) · [Service status](https://kos-mos.kr/system)
