# Korean issuer lookup for Claude Code

Use the public [KosMos directory](https://kos-mos.kr/docs/ai-tools/quickstart) to identify a company before reading a Korean filing. The plugin connects to the hosted read-only server. It runs no shell commands. No API key is required.

> Call get_korean_issuer for 005930. Cite the returned company, market, period_end, profile_url and source_url. Report an empty result if no company matches.

The server receives the search text or stock code. Enter only public company names or stock codes. Preserve leading zeros. The market and industry refer to the filing edition. Live quotes, advice and trading are outside this tool.

## Install from the KosMos marketplace

```text
/plugin install kosmos-korean-issuers --marketplace KosMosData/kosmos-korean-stocks-examples
```

[Privacy](https://kos-mos.kr/privacy) · [Support](https://kos-mos.kr/contact)
