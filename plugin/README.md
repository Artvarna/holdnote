# Holdnote

**The AI agent that does your investing homework.** Holdnote researches
ETFs, stocks and indexes from primary sources (SEC filings, fund
factsheets, KIDs and annual reports), and keeps a journal of why you bought
what you hold.

Read the filing, not the feed.

## What it does

- **Fund and stock briefs** with a Buffett-style scorecard, every figure
  sourced and dated. Say "quick brief on VWCE" for the short version.
- **Head-to-head** comparisons of two funds or two stocks, with no winner
  picked for you
- **Why did it move** and **earnings recaps**, with every reason attributed
  to a named source and date
- **Market context**: where an index or sector stands, policy rates and
  earnings dates
- **Week ahead**: ask what to expect from an index next week and get where
  it stands plus the week's calendar (Fed, GDP, CPI, jobs, market closures),
  never a forecast
- **Thesis journal**: write down why you bought something, saved word for
  word, and check it against new filings later

Holdnote never recommends, forecasts or tells you what to buy or sell. A
figure it could not fetch from a named document prints as `Not available`.
**It is not financial advice.**

Those are defaults, not limits on you. Ask for something else at any point and
Claude does it, tells you which default it left, and doesn't present it as a
standard Holdnote report.

## What it runs

Nothing. This directory edition is instructions for Claude only: it ships
no scripts, programs or fonts, sets nothing up, and has no hooks,
commands, agents or MCP servers.

The full edition adds a portfolio X-ray from your broker export, the
Decision Mirror (your trades against a lazy S&P 500 twin), Thesis Watchdog
tripwires and share cards, which need scripts. It is free and open source
at https://github.com/Artvarna/holdnote.

## What it fetches

Holdnote only reads public documents, through Claude's own web tools. A
request names at most the fund, ticker or ISIN being researched.

- **SEC EDGAR** (sec.gov, data.sec.gov, efts.sec.gov): company filings
- **Fund issuers' own sites**: factsheets, KIDs, annual reports and
  holdings files
- **Exchanges and prices**: London Stock Exchange, Deutsche Börse through
  the Claude desktop app's built-in browser, and Yahoo Finance's public
  chart data
- **ECB** (ecb.europa.eu): exchange rates and policy rate decisions
- **Index providers and companies**: methodology documents and investor
  relations pages
- **justETF**, only as a labelled fallback for a fund fact the issuer's own
  documents do not carry
- **News outlets**, through Claude's web search, only for "why did X move",
  each reason quoted with its outlet and date

## What it sends and stores

Nothing goes to Holdnote: it has no server, account system or analytics.
A thesis is saved only when you ask, and only to the folder or private
GitHub repository you choose.

Privacy policy: https://github.com/Artvarna/holdnote/blob/main/PRIVACY.md

## Support

- Questions and ideas: `hello@holdnote.app`
- Security issues: `security@holdnote.app`
- Source code and issues: https://github.com/Artvarna/holdnote

MIT licensed. Not affiliated with or endorsed by Warren Buffett or Berkshire
Hathaway.
