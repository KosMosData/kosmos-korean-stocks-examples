# 엑셀에서 한국 종목코드 확인하기

[엑셀 양식 받기 · Download workbook (.xlsx)](https://raw.githubusercontent.com/KosMosData/kosmos-korean-stocks-examples/main/excel/korean-stock-codes.xlsx) · [한국어 웹 검사기](https://kos-mos.kr/ko/developers?utm_source=kosmos_github&utm_campaign=stock_starter#code-checker) · [Check codes online](https://kos-mos.kr/developers?utm_source=kosmos_github&utm_campaign=stock_starter#code-checker)

`5930`과 `005930`을 따로 세면 같은 회사가 두 번 들어갈 수 있습니다. 양식에는 두 입력을 그대로 남기고, 결과가 겹치는 두 행에 각각 **2**를 표시합니다. 먼저 원본에서 같은 회사인지 확인하세요.

| 원문 · Input | 결과 · Code | 횟수 · Count |
|---|---|---:|
| `5930` | `005930` 후보 · Candidate | 2 |
| `005930` | `005930` | 2 |
| `000660` | `000660` | 1 |
| `0120G0` | `0120G0` | 1 |
| `0127E0` | `0127E0` | 1 |
| `005930.KQ` | 원문 확인 · Check input | — |

1. **예제로 시작하세요.** 양식에서 한국어 링크를 열고 B12부터 B17까지 한 열만 웹 검사기에 붙여 넣으세요. 마지막 값 `005930.KQ`는 형식 오류를 보여 주는 예제입니다. 처음 다섯 행만 다시 검사하고 첫 행의 `005930`을 열어 삼성전자가 맞는지 확인하세요.
2. **내 목록을 검사하세요.** 사본에서 B12부터 B17까지 예제 값만 지우세요. B12부터 숫자와 영문 대문자로 된 코드를 한 번에 100개까지, 한 셀에 한 줄씩 일반 텍스트로 붙여 넣으세요. C열은 여섯 자리 결과, D열은 형식 판정, E열은 해당 행을 포함해 같은 결과가 나온 횟수입니다.
3. **원문을 대조하세요.** 제목과 빈 행을 빼고 **B열**을 웹 검사기에 붙여 넣으세요. C열을 복사하면 0을 채운 후보가 처음부터 여섯 자리였던 것처럼 보입니다. 웹은 공시 명부와 대조하고 첫 번째 이후에 다시 나온 행만 중복으로 셉니다.

[엑셀의 자동 변환](https://support.microsoft.com/ko-kr/excel/data-import-and-analysis-options-in-excel)으로 `0127E0`이 `127`이 됐다면 원본 파일에서 해당 열을 텍스트로 다시 가져오세요. 앞에 0을 붙이면 `000127`이 되어 원문과 달라집니다.

## Check Korean stock codes in Excel

The first two rows show how one company can appear twice in your list. Both rows return `005930`, so each has a count of **2**. Check the suggested match before merging records.

1. **Try the sample.** Open the English link in the workbook and paste B12 through B17 into the web checker. The last entry, `005930.KQ`, shows a format error. Check the first five rows again and open the first `005930` to verify the company name, Samsung Electronics.
2. **Check your list.** Clear the six example values in a copy. Paste up to 100 codes as plain text starting in B12, one line per cell. Use digits and uppercase letters. Column C shows the six-character result. Column D flags inputs for review. Column E counts all rows with the same result, including the current row.
3. **Verify the originals.** Paste **column B** into the web checker without a header or blank rows. Pasting C would hide which values needed leading zeros. The checker compares codes with the filing directory and counts repeats after the first occurrence.

If [Excel converted](https://support.microsoft.com/en-us/excel/data-import-and-analysis-options-in-excel) `0127E0` to `127`, import the original column again as text. Adding zeros gives `000127`, a different code.

## From Excel to Python

**관심 종목을 다시 입력하지 않고 같은 날의 종가를 확인하세요.** [new_closes.py](https://raw.githubusercontent.com/KosMosData/kosmos-korean-stocks-examples/main/new_closes.py)와 [watchlist.txt](https://raw.githubusercontent.com/KosMosData/kosmos-korean-stocks-examples/main/excel/watchlist.txt)를 같은 폴더에 저장하세요. 예제 파일은 위 양식의 **B13부터 B16까지** 네 종목입니다. Python 3.9 이상에서 아래 명령을 실행하세요.

**Check a full column without retyping the codes.** Save the two files above in one folder. The sample uses cells **B13 through B16**. Run this command in that folder with Python 3.9 or later.

```sh
python3 -I new_closes.py --symbols-file watchlist.txt
```

**1. 오프라인 검사** · 계정이나 키 없이 형식과 중복만 확인합니다. 예제는 `4 codes`로 시작합니다. 내 목록은 원문을 확인한 B열을 복사해 UTF-8 텍스트로 저장하세요. 한 줄에 한 종목씩 최대 100개까지 넣을 수 있습니다. 제목과 빈 줄은 빼세요. 오류가 나면 표시된 줄을 원본과 대조하세요. 앞자리 0은 자동으로 채우지 않습니다.

**1. Check offline** · Expect `4 codes`. No key or account is needed. For your own list, save the verified column as UTF-8 text with up to 100 distinct codes, one per line. Omit headers and blank rows. Check flagged lines against the original. The script checks format and duplicates only. It never guesses missing zeros.

**2. 종가 조회** · [개인용 무료 Stocks Basic](https://kos-mos.kr/ko/signup?view=keys)을 활성화하고 앱 키를 환경 변수 `KOSMOS_API_KEY`에만 설정하세요. 다음 명령은 제공 범위 확인을 포함해 2회 요청하며, 마지막 발행일의 **시장 전체 행**을 차감합니다. 목록은 내 컴퓨터에서만 사용합니다. 삼성전자 한 종목만 필요하면 `python3 -I new_closes.py --stock 005930`으로 최대 1행만 받으세요.

**2. Get closing prices** · Activate [personal Stocks Basic](https://kos-mos.kr/signup?view=keys) and set `KOSMOS_API_KEY` privately in your local environment. The list stays local. The command below checks coverage and downloads the latest published session in two requests. **Every returned market row counts.** For just Samsung Electronics, use `python3 -I new_closes.py --stock 005930` for at most one row.

```sh
python3 -I new_closes.py --market --symbols-file watchlist.txt
```

**같은 목록을 다시 확인할 때** · 처음부터 아래 명령을 쓰면 거래일·발행판·목록이 같을 때 제공 범위만 확인합니다. 이때 요청 1회, 차감 0행입니다. 처음이거나 변경이 있으면 시장 전체 행이 차감됩니다.

**Repeat checks** · Use this command from the first run. An unchanged session, edition and list take one request and zero rows. The first run and changes count the full session. [기록 파일 안내 · How the local file works](https://github.com/KosMosData/kosmos-korean-stocks-examples#check-for-updates)

```sh
python3 -I new_closes.py --market --if-changed daily.kosmos --symbols-file watchlist.txt
```

[특정 날짜 선택, 누락과 한도 확인 · Dates, missing rows and limits](https://github.com/KosMosData/kosmos-korean-stocks-examples#one-market-day)

---

양식은 매크로 없이 형식만 검사합니다. 웹에서 기업이나 비교 화면을 열면 선택한 종목코드가 주소에 포함됩니다.

The workbook checks format offline without macros. Opening a company or comparison on the website puts the selected codes in the URL.
