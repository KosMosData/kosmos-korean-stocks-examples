# DART 고유번호로 종목코드 찾기 · OpenDART company lookup

**삼성전자 종목코드 `005930`에 해당하는 DART 고유번호는 `00126380`입니다.** 두 코드는 서로 다른 식별자입니다. 앞에 0 두 개를 붙여서 바꿀 수 없습니다. 공시 하나를 지정하려면 14자리 접수번호를 사용합니다.

## 파일 없이 먼저 확인하기

아래 링크는 2026-12-02 하루의 코스모스 공시 예시입니다. 가입이나 키 없이 응답의 `results`에서 확인할 수 있습니다.

|직접 확인할 항목|예시에서 읽을 값|
|---|---|
|[고유번호 02042949의 공시 두 건](https://kos-mos.kr/ko/docs/rest/korean-filings?corp_code=02042949#sample-response)|두 건 모두 `ticker`가 `0220W0`입니다. 첫 공시의 `receipt_number`는 `20261202800291`입니다.|
|[고유번호 01042429의 공시 두 건](https://kos-mos.kr/ko/docs/rest/korean-filings?corp_code=01042429#sample-response)|두 건 모두 `ticker`가 `null`입니다. 이 자료에서 종목코드 확인이 끝나지 않았으므로 빈 값으로 두세요.|

이 예시의 첫 회사는 분기 자료의 회사명과 시장으로 종목코드를 연결했습니다. 다른 회사를 찾아볼 때는 [고유번호 조건을 풀고 전체 공시 보기](https://kos-mos.kr/ko/docs/rest/korean-filings#filing-browser)에서 시작하세요.

## 내 파일에서 조회하기

[금융감독원 OpenDART 고유번호 안내](https://opendart.fss.or.kr/guide/detail.do?apiGrpCd=DS001&apiId=2019018)에 따라 직접 받은 원본 ZIP이나 압축을 푼 XML과 [lookup.py](lookup.py)를 같은 폴더에 저장하세요. OpenDART에서 파일을 받을 때는 해당 서비스 인증키가 필요합니다. 이 도구는 파일을 로컬에서만 읽으며 키를 요구하지 않습니다.

Python 3.9 이상에서 다음 중 한 줄을 실행하세요. 파일 이름은 실제 이름으로 바꾸세요. 확장자가 XML인 ZIP도 읽을 수 있습니다. Windows에서는 `python3` 대신 `py -3`를 쓸 수 있습니다.

```sh
python3 lookup.py CORPCODE.xml --stock 005930 000660
python3 lookup.py corpCode.zip --corp 00126380
python3 lookup.py CORPCODE.xml --name 삼성전자
```

- `unique`는 이 파일에 일치하는 행이 하나라는 뜻입니다. 회사명은 한글 또는 영문 정식 명칭 전체로 검색하세요.
- `ambiguous`는 여러 후보가 일치할 때 나옵니다. 첫 행을 고르기 전에 고유번호를 확인하세요.
- `not_found`가 나오면 앞자리 0과 파일 기준 시점을 확인하세요. 빈 `stock_code`는 `null`로 남습니다. 과거 공시의 종목코드를 현재 명부로 채우지 마세요.

## Look up a Korean stock code or DART company ID

Samsung Electronics has stock code `005930` and DART company ID `00126380`. Keep both as text. A filing has its own 14-digit receipt number.

Try the **2026-12-02** sample without a key. In the JSON response, find `results` and check the source of each match.

- [Two filings for 02042949](https://kos-mos.kr/docs/rest/korean-filings?corp_code=02042949#sample-response) share ticker `0220W0`. The first receipt is `20261202800291`. The source `quarterly_name_and_market` means KosMos matched the name and market in a quarterly directory.
- [Two filings for 01042429](https://kos-mos.kr/docs/rest/korean-filings?corp_code=01042429#sample-response) have a null ticker. The source is `pending_profile`. Leave the value unset.
- [Clear the company filter](https://kos-mos.kr/docs/rest/korean-filings#filing-browser) before searching for another company. The example covers one day.

For your own directory, download the ZIP from [OpenDART](https://opendart.fss.or.kr/guide/detail.do?apiGrpCd=DS001&apiId=2019018) using your OpenDART key. Save the trusted ZIP or unpacked XML next to [lookup.py](lookup.py). Run one of the commands above in that folder with Python 3.9 or later. Use your actual filename. The script runs offline with the standard library and never asks for a key.

Search by exact stock code, eight-digit company ID or full Korean or English name. Check all candidates for an ambiguous name. A missing code stays null. For a missing match, check leading zeros and the date of your file. A current directory cannot establish a historical ticker.
