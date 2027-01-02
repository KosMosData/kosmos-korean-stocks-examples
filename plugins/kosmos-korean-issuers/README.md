# Check stock codes in your editor

Which row has the wrong market? Which rows repeat a code? Check a column before joining it to another dataset. The KosMos skill keeps your row order and gives the reporting period end and source for each matching issuer.

한국 종목코드 열을 다른 자료와 합치기 전에 시장 표기와 중복을 확인하세요. KosMos 플러그인은 원래 순서대로 공시 당시 시장과 보고기간 말일, 기업별 출처를 보여 줍니다.

[GitHub Copilot CLI](#github-copilot-cli) · [Codex CLI](#codex-cli) · [Claude Code](#claude-code) · [Gemini CLI](#gemini-cli) · [Update · 갱신](#update)

**Try the lookup without installing anything** · [Look up a company](https://kos-mos.kr/developers?utm_source=kosmos_github&utm_campaign=stock_starter#try-issuer) · [설치 없이 한국 기업 조회하기](https://kos-mos.kr/ko/developers?utm_source=kosmos_github&utm_campaign=stock_starter#try-issuer)

### Try it · 첫 대조

> Check 005930.KS, 005930.KQ and 5930 in order. Show each row's filing market, reporting date, duplicate and sources.

> 005930.KS, 005930.KQ, 5930을 순서대로 공시 자료와 대조해 줘. 시장 표기가 다른 행과 중복 행, 보고기간 말일과 출처를 보여 줘.

For a KOSPI filing, row 2 is both a market mismatch and a repeat of row 1. Row 3 is short. Check the original code before importing. A missing filing alone cannot establish delisting.

공시 당시 코스피 종목이라면 2행은 시장 표기가 다르고 1행과 중복됩니다. 3행은 자릿수가 부족하므로 원본을 확인하세요. 해당 판본에 없다는 이유만으로 상장 폐지를 판단할 수 없습니다.

For a second check, ask for `0120G0` as text. Confirm that the letter G and leading zero survived. Compare the returned date with the [company profile](https://kos-mos.kr/quote/0120G0). If you see several candidates for a name, ask for the exact code before joining.

`0120G0`도 텍스트로 조회해 보세요. 맨 앞의 0과 영문 G가 유지되는지 확인하고, [기업 정보](https://kos-mos.kr/ko/quote/0120G0)의 보고기간 말일과 대조하세요. 동명이거나 검색 결과가 여럿이면 종목코드를 먼저 확인하세요.

### Set up once · 처음 연결하기

Choose one option per client. If you installed this plugin before, use [Update](#update). If you already added the public server manually, keep that connection and follow the [workflow](skills/reconcile-korean-issuers/SKILL.md) without adding it again. This repository is maintained by KosMos. Review the [configuration](.claude-plugin/plugin.json) and [skill](skills/reconcile-korean-issuers/SKILL.md) first. Your AI client sends public codes or company names to `https://kos-mos.kr/mcp/issuers`. Send only public identifiers. Leave out holdings, account details, and keys.

사용 중인 도구에 맞는 방법 하나만 선택하세요. 기존 플러그인은 [업데이트](#update)하세요. 서버를 직접 등록했다면 중복 설치 없이 [대조 절차](skills/reconcile-korean-issuers/SKILL.md)를 따르세요. KosMos가 직접 관리하는 저장소입니다. 설정과 대조 절차를 확인한 뒤 공개된 종목코드나 회사명만 입력하세요. 계좌 정보, 보유 내역, 인증 키는 입력하지 마세요.

#### GitHub Copilot CLI

Run these commands in a terminal. The first adds the KosMos GitHub marketplace. Skip it if you already have `kosmos-data` from this repository. Review the [marketplace](../../.claude-plugin/marketplace.json) and your organization's policy before installing.

터미널에서 실행하세요. 첫 줄은 KosMos가 관리하는 마켓을 추가합니다. 이 저장소의 `kosmos-data`를 이미 등록했다면 두 번째 줄부터 실행하세요.

```sh
copilot plugin marketplace add KosMosData/kosmos-korean-stocks-examples
copilot plugin install kosmos-korean-issuers@kosmos-data
copilot mcp get kosmos-issuers
copilot skill list
```

Check for `Enabled`, the public URL above and `reconcile-korean-issuers` in the skill list. These commands check configuration. In a new session, try the three rows above and verify the source before using the results. If you see “server not found”, use `copilot plugin list` to check for a disabled plugin. Respect organization restrictions.

`Enabled`와 위의 공개 주소, 스킬 목록의 `reconcile-korean-issuers`를 확인하세요. 새 세션에서 위 세 행을 대조하고 실제 응답의 출처를 확인하세요. 서버를 찾을 수 없으면 `copilot plugin list`로 플러그인이 꺼져 있는지 확인하세요. 조직에서 제한한 경우 관리자 정책을 따르세요.

[GitHub Copilot CLI plugin reference](https://docs.github.com/en/copilot/reference/copilot-cli-reference/cli-plugin-reference) · Setup checked with GitHub Copilot CLI 1.0.129.

#### Codex CLI

Run in a terminal with `codex plugin` support. 해당 명령을 지원하는 버전의 터미널에서 실행하세요.

```sh
codex plugin marketplace add KosMosData/kosmos-korean-stocks-examples --ref main
codex plugin add kosmos-korean-issuers@kosmos-data
codex plugin list --marketplace kosmos-data
```

#### Claude Code

Run inside a Claude Code session. Claude Code 대화창에서 한 줄씩 실행하세요.

```text
/plugin marketplace add KosMosData/kosmos-korean-stocks-examples
/plugin install kosmos-korean-issuers@kosmos-data
```

#### Gemini CLI

Review the [extension settings](../../gemini-extension.json). Choose this installation for the skill and the two lookup tools. Keep `--ref main` because the Python release archive does not include the extension. Skip this step if you already have a KosMos extension.

스킬과 조회 도구 두 개를 함께 설치하는 방법입니다. 파이썬 배포 파일에는 확장 설정이 없으므로 `--ref main`을 유지하세요. 다른 KosMos 확장과 중복 설치하지 마세요.

```sh
gemini extensions install https://github.com/KosMosData/kosmos-korean-stocks-examples.git --ref main
gemini extensions list
gemini mcp list
```

Look for `reconcile-korean-issuers` and a `Connected` server. 연결 상태가 `Disconnected`라면 위의 웹 조회를 이용하세요.

### Check your connection · 연결 확인

Start a new session. Check for `get_korean_issuer` and `search_korean_issuers`. If prompted for a KosMos key, check the full URL including `/issuers` before continuing. The public lookup requires no key.

새 세션에서 두 조회 도구를 확인하세요. 이 공개 조회에는 KosMos 키가 필요하지 않습니다. 키를 요구하면 연결 주소가 `/mcp/issuers`로 끝나는지 확인하세요.

### Update

Already installed from this repository on `main`? Update in a terminal, then restart your client. The Copilot, Codex and Claude plugin includes the skill from 1.1.0. The Gemini extension uses a separate version number.

이 저장소의 `main`에서 설치했다면 해당 도구의 명령을 실행하고 재시작하세요. Copilot, Codex, Claude 플러그인은 1.1.0부터 스킬을 포함합니다. Gemini 확장은 버전 번호가 다릅니다.

**GitHub Copilot CLI**

```sh
copilot plugin marketplace update kosmos-data
copilot plugin update kosmos-korean-issuers@kosmos-data
```

**Gemini CLI**

```sh
gemini extensions update kosmos-korean-issuers
```

Review any requested source or file changes. Check both lists again after updating. 소스나 파일 변경 안내를 확인하고 갱신 뒤 스킬과 연결 상태를 다시 확인하세요.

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

[Privacy · 개인정보 처리](https://kos-mos.kr/privacy#issuer-mcp) · [Support · 문의](https://kos-mos.kr/contact)
