# Check stock codes in your editor

Which row has the wrong market? Which rows repeat a code? Check a column before joining it to another dataset. The KosMos plugin for Codex CLI and Claude Code keeps the input order and links matches to dated filings.

한국 종목코드 열을 다른 자료와 합치기 전에 시장 표기와 중복을 확인하세요. KosMos 플러그인은 원래 순서대로 공시 당시 시장과 보고기간 말일, 기업별 출처를 보여 줍니다.

### Try it · 첫 대조

> Check 005930.KS, 005930.KQ and 5930 in order. Show each row's filing market, reporting date, duplicate and sources.

> 005930.KS, 005930.KQ, 5930을 순서대로 공시 자료와 대조해 줘. 시장 표기가 다른 행과 중복 행, 보고기간 말일과 출처를 보여 줘.

For a KOSPI filing, row 2 is both a market mismatch and a repeat of row 1. Row 3 is short. Check the original code before importing. A missing filing alone cannot establish delisting.

공시 당시 코스피 종목이라면 2행은 시장 표기가 다르고 1행과 중복됩니다. 3행은 자릿수가 부족하므로 원본을 확인하세요. 해당 판본에 없다는 이유만으로 상장 폐지를 판단할 수 없습니다.

### Set up once · 처음 연결하기

Choose one option per client. If you installed this plugin before, use [Update](#update). If you already added the public server manually, keep that connection and follow the [workflow](skills/reconcile-korean-issuers/SKILL.md) without adding it again. This repository is maintained by KosMos. Review the [configuration](.claude-plugin/plugin.json) and [skill](skills/reconcile-korean-issuers/SKILL.md) first. Your AI client sends public codes or company names to `https://kos-mos.kr/mcp/issuers`. Send only public identifiers. Leave out holdings, account details, and keys.

사용 중인 도구에 맞는 방법 하나만 선택하세요. 기존 플러그인은 [업데이트](#update)하세요. 서버를 직접 등록했다면 중복 설치 없이 [대조 절차](skills/reconcile-korean-issuers/SKILL.md)를 따르세요. KosMos가 직접 관리하는 저장소입니다. 설정과 대조 절차를 확인한 뒤 공개된 종목코드나 회사명만 입력하세요. 계좌 정보, 보유 내역, 인증 키는 입력하지 마세요.

**Codex CLI** · Run in a terminal with `codex plugin` support. 해당 명령을 지원하는 버전의 터미널에서 실행하세요.

```sh
codex plugin marketplace add KosMosData/kosmos-korean-stocks-examples --ref main
codex plugin add kosmos-korean-issuers@kosmos-data
codex plugin list --marketplace kosmos-data
```

**Claude Code** · Run inside a Claude Code session. Claude Code 대화창에서 한 줄씩 실행하세요.

```text
/plugin marketplace add KosMosData/kosmos-korean-stocks-examples
/plugin install kosmos-korean-issuers@kosmos-data
```

Start a new session. Check for `get_korean_issuer` and `search_korean_issuers`. If prompted for a KosMos key, check the full URL including `/issuers` before continuing. The public lookup requires no key.

새 세션에서 두 조회 도구를 확인하세요. 이 공개 조회에는 KosMos 키가 필요하지 않습니다. 키를 요구하면 연결 주소가 `/mcp/issuers`로 끝나는지 확인하세요.

### Update

Already using the KosMos GitHub marketplace on `main`? Run the commands for your client in a terminal, then restart it. Check that the version is 1.1.0 or later.

KosMos GitHub 저장소의 `main`을 등록한 경우에만 사용하세요. 터미널에서 해당 도구의 명령을 실행한 뒤 재시작하고 1.1.0 이상인지 확인하세요.

**Codex CLI**

```sh
codex plugin marketplace upgrade kosmos-data
codex plugin add kosmos-korean-issuers@kosmos-data
codex plugin list --marketplace kosmos-data
```

**Claude Code**

```sh
claude plugin marketplace update kosmos-data
claude plugin update kosmos-korean-issuers@kosmos-data
claude plugin list
```

[Browser lookup · 브라우저 조회](https://kos-mos.kr/developers#try-issuer) · [한국어 기업 조회](https://kos-mos.kr/ko/developers#try-issuer) · [Privacy · 개인정보 처리](https://kos-mos.kr/privacy#issuer-mcp) · [Support · 문의](https://kos-mos.kr/contact)
