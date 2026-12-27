# Korean stocks in Python · 한국 주식 데이터 실습

Read a three-stock sample, look up a Korean issuer with MCP and compare financial statements with [KosMos](https://kos-mos.kr/docs/client-libraries?utm_source=kosmos_github&utm_campaign=stock_starter). Python 3.9+ works without extra packages.

## Start without an account

```sh
git clone https://github.com/balgun1051/kosmos-korean-stocks-examples.git
cd kosmos-korean-stocks-examples
python3 stocks.py sample
python3 stocks.py issuer 005930
```

The sample is a **fixed file**. Two rows have a price and one has no observation. The last row stays in the result with `N/A`. The percentage uses the previous close as the denominator.

The second command sends an MCP initialization, a notification and a read-only `get_korean_issuer` call to the public [issuer directory](https://kos-mos.kr/docs/ai-tools/quickstart#issuer-call). The result includes the reporting period end, a profile link and the FSS OpenDART source. The market belongs to that filing edition. Keep codes such as `005930` and `0120G0` as text.

### Connect an MCP client

Add `https://kos-mos.kr/mcp/issuers` as a Streamable HTTP server. This directory requires no key. Try this prompt.

> Look up 005930 with get_korean_issuer. Give the company, market at the reporting date, period_end, profile_url, attribution.citation and source_url. If there is no match, say so.

## Compare companies and read DART filings

Get a [free personal Stocks Basic key](https://kos-mos.kr/signup?view=keys). Use your local secret manager to set the environment variable `KOSMOS_API_KEY`. Keep it out of source files, issue reports, prompts and command history. This Bash example reads it without echoing it and discards it when the subshell exits.

```bash
(
  read -rs -p 'KosMos API key: ' KOSMOS_API_KEY
  echo
  export KOSMOS_API_KEY
  python3 stocks.py compare
  python3 stocks.py filings 005930
)
```

Compare the period end, consolidation basis and currency before comparing total assets. Keep the balance check next to each figure. [Follow a DART receipt](https://kos-mos.kr/tutorials?utm_source=kosmos_github&utm_campaign=filing_period#compare-filings) to check the report name and original filing. The filings command reads one published day and the first page. A company can have no filing that day.

## Optional real-time data

With **Stocks Advanced or Stocks Business** and an eligible key in the environment, run `python3 stocks.py snapshot 005930`. This reads one snapshot from the [customer market API](https://kos-mos.kr/docs/kr-market). Check the exchange session and timestamps before using any observation. A missing price should stay missing.

If a request fails, check the key for 401, dataset access for 403 and data availability for 404. For 429, let the rate limit reset. The examples do not retry or change your plan.

## 한국어 빠른 시작

- `sample`로 고정 예시 3종목의 등락률을 계산합니다. 전일 종가나 관측값이 없으면 해당 행을 남기고 `N/A`를 표시합니다.
- `issuer 005930`으로 삼성전자의 공시 기준 시장, 보고 기준일, 회사 페이지와 금융감독원 OpenDART 출처를 확인합니다. 위 두 명령은 가입이나 키 없이 실행할 수 있습니다.
- [무료 개인용 키](https://kos-mos.kr/ko/signup?view=keys)를 발급한 뒤 위 Bash 예제를 실행하면 `compare`로 삼성전자와 SK하이닉스의 재무 기준을 대조하고 `filings 005930`으로 해당 발행일의 공시 원문을 찾습니다. [Python과 공시 조회](https://kos-mos.kr/ko/docs/rest/quickstart#python-filings)에서 요청과 응답을 확인하세요.
- `snapshot 005930`은 [유료 시세 권한](https://kos-mos.kr/ko/docs/kr-market)이 필요합니다. 거래 시각과 영업일을 먼저 확인하세요.

[REST quickstart](https://kos-mos.kr/docs/rest/quickstart) · [MCP 연결](https://kos-mos.kr/ko/docs/ai-tools/quickstart#issuer-call) · [Service status](https://kos-mos.kr/system)
