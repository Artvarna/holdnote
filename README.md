# Holdnote

**The AI agent that does your investing homework.** Holdnote researches
ETFs, stocks, indexes and your own portfolio from primary sources (SEC
filings, fund factsheets, KIDs, annual reports and full fund holdings
files), and keeps a journal of why you bought what you hold.

Read the filing, not the feed.

## Install

Add Holdnote from the Claude directory, or download `holdnote.zip` from the
[latest release](https://github.com/Artvarna/holdnote/releases/latest) and
upload it under Settings → Capabilities → Skills. Then say "show me a demo".

## What it does

- **Fund and stock briefs** with a Buffett-style scorecard, every figure
  sourced and dated
- **Portfolio X-ray**: what you really own across your funds, overlap,
  hidden bets, countries and sectors
- **Fund finder**: every UCITS ETF tracking an index, listed A–Z, never
  ranked
- **Head-to-head** comparisons of two funds or two stocks, with no winner
  picked for you
- **Why did it move** and **earnings recaps**, with every reason attributed
  to a named source
- **Thesis journal**, **Thesis Watchdog** tripwires and the **Decision
  Mirror** (your trades against a lazy S&P 500 twin)
- A **demo** with nothing to set up: say "show me a demo"

Holdnote never recommends, forecasts or tells you what to buy or sell. A
figure it could not fetch from a named document prints as `Not available`.
**It is not financial advice.**

## What it runs

The skill bundles Python scripts in `skills/holdnote/scripts/`, all
readable source. Claude runs them in its own workspace to read your broker
export, do the portfolio arithmetic, check each answer against the output
contract before it prints, and draw share cards. They use the Python
standard library, plus Pillow for share cards and openpyxl for Excel
exports when those are available. Nothing is installed when you add the
plugin, and it has no hooks, commands, agents or MCP servers.

## What it fetches

Holdnote only reads public documents. A request names at most the fund,
ticker or ISIN being researched, never your holdings, amounts or account
details.

- **SEC EDGAR** (sec.gov, data.sec.gov, efts.sec.gov): company filings
- **Fund issuers**: holdings files from ishares.com, blackrock.com,
  vanguard.co.uk, amundietf.de and ssga.com only, and factsheets and KIDs
  from each fund's own issuer site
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

- **Your files** stay in your Claude session, or in the folder or private
  GitHub repository you choose at setup. Holdnote writes there only when you
  ask it to save something.
- **holdnote.app links** (Portfolio X-ray, Thesis builder) carry your funds
  after the `#`, which browsers never send to the site.
- **"Report a problem"** builds a pre-filled GitHub issue link that you open
  and submit yourself. Amounts, quantities and account numbers are removed
  first.

Privacy policy: https://github.com/Artvarna/holdnote/blob/main/PRIVACY.md

## Support

- Questions and ideas: hello@holdnote.app, or say "report a problem" to
  Holdnote
- Security issues: security@holdnote.app
- Source code and issues: https://github.com/Artvarna/holdnote

MIT licensed. Not affiliated with or endorsed by Warren Buffett or Berkshire
Hathaway.
