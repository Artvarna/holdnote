<h1 align="center">
  <picture>
    <source media="(prefers-color-scheme: dark)" srcset="assets/readme/holdnote-logo-paper.svg">
    <img src="assets/readme/holdnote-logo-chocolate.svg" width="300" alt="holdnote">
  </picture>
</h1>

<h3 align="center">Know what you hold.</h3>

**Read the filing, not the feed.** Holdnote is the AI agent that does your
investing homework. It reads the real filings and fund documents, keeps your
reasons on file, and tells you the moment they stop being true. It never
trades, and it has nothing to sell you.

It's a free Claude skill for ETFs, stocks and your own portfolio, from
**any broker**, using **primary sources**: SEC filings, issuer factsheets,
KIDs, annual reports and full fund holdings files. It reports what they say,
with every number traceable.

**Built for European ETF investors.** UCITS funds resolved by ISIN, Acc and
Dist share classes kept apart, the EU KID's risk indicator, and the dividend
withholding each fund pays, measured from its own annual report.

<p align="center">
  <img src="assets/readme/holdnote-overview.png" width="760" alt="Holdnote on its built-in demo portfolio: 5,007 companies looked through across 2 funds and 2 stocks, Amazon at 10.38% through 3 holdings, and the Decision Mirror at -5.70% against a lazy twin">
</p>

## Install in one minute

**Claude Code**

```
/plugin install holdnote --marketplace Artvarna/holdnote
```

On an older Claude Code: `/plugin marketplace add Artvarna/holdnote`, then
`/plugin install holdnote@holdnote`.

**Claude app, one click**:
[Add to Claude](https://claude.ai/plugins/id/4795b48a-58f1-43aa-a590-85000e5ca915%40anthropic-plugin-directory).
The directory edition: fund and stock briefs, comparisons, earnings recaps
and the thesis journal. It does not read portfolios.

**Claude app, full edition**: download
[`holdnote.zip`](../../releases/latest/download/holdnote.zip). In Claude,
open *Settings → Capabilities* and turn on *Code execution and file
creation*. Then open *Plugins*, click *Add → Upload plugin* and pick the zip.
If you see *Customize* instead of *Plugins*, upload it under *Skills* there.
Works best on a paid plan (see [Needs](#get-started), below).

**Agensi**: [agensi.io/skills/holdnote](https://agensi.io/skills/holdnote)

Then say **"I'm thinking of buying CSPX"**, or any stock or ETF you have your eye
on. Or **"show me a demo"**. No account, no files, no setup.

> Holdnote is a research tool, not a financial adviser. It describes what
> filings and fund documents say; it never says buy, sell or hold. It can be
> wrong — check anything important in the original documents. It is not
> affiliated with or endorsed by Warren Buffett or Berkshire Hathaway.
> See [DISCLAIMER.md](DISCLAIMER.md).

## What it does

| Ask | You get |
|---|---|
| `I'm thinking of buying CSPX` · `Should I buy AAPL?` | **Before you buy:** one short answer. What it is, what it costs (an ETF's fee next to others on the same index, a stock's price against its own past), and two or three facts worth knowing, each with its source. Say what you own ("I have VWCE") and it shows how much of the new one you already have. Then three questions to tap (why, what you own, how much) and one reply: what €500 costs a year, which companies it goes into, what you already own of them. Skip any. You also get a page to keep: attach it next time and Holdnote remembers what you own and what you said, so it asks less. The reason you tap sets up its own check: ask `anything changed?` later and it reads the newest report or fund document and tells you only what did. Never a verdict, never an amount |
| `Show me a demo` | A full portfolio report on a sample portfolio, in seconds, with no setup: a few plain sentences first, every table on `show the tables` |
| `Quick brief on KO` | Just the Buffett scorecard: the fastest brief, and the lightest on your plan's limits |
| `Brief me on NVDA` | A Buffett scorecard (moat, returns on capital, debt, owner earnings, margin of safety), key numbers, what changed since your last run, and red flags from the filings |
| `What are NVDA's margins?` | Five years of gross, operating, EBITDA, pretax, net and FCF margins, plus R&D, SG&A, stock-based pay, capex and tax as a share of revenue. Ask about `returns` or `growth` for ROE, ROIC, ROA and cash conversion, or YoY growth and CAGR. Every figure from the filings, every formula stated |
| `Brief me on VWCE with the Graham and Lynch lenses` | The same for a fund or stock, plus any of 7 investor lenses: Graham, Lynch, Greenblatt, Piotroski, Terry Smith, Munger, Bogle |
| `What do I own?` + your broker export or a screenshot | Weights for every holding, from any app or website. On the web or your phone they come from the values in your export, with nothing to set up. You get back two files, a Holdnote page that opens on any phone or computer and a spreadsheet: attach either one next time instead of the export |
| `What do I actually own by sector and currency?` | Look-through of every company inside your funds, not just their top 10 (full holdings files with the free GitHub option: 23 popular ETFs such as VWCE, IWDA and CSPX are set up for you, and any other SSGA, iShares, Vanguard UK or Amundi fund in one step; the factsheet top 10 otherwise) |
| `Why did NVDA drop today?` | **Price move:** how far it moved against its benchmark, what happened to it in that window (results, filings, dividends, rate decisions), and the reasons named outlets reported, each with its source and date and a check of the fact it cites. Holdnote never adds a reason of its own |
| `What can I expect from the S&P 500 next week?` | **Week ahead:** no forecast, said plainly. Then where the index stands (last week, month to date, year to date), the policy rate, and the week's calendar: Fed decisions, GDP, PCE, CPI, jobs, market closures and early closes, in your time zone |
| `How did Netflix's earnings go?` | **Earnings recap:** the quarter from the company's own release against the prior and year-ago quarters, segments, the analyst estimate with its provider and outlet named, the company's outlook beside what it said last quarter, what management said, and the share price either side of the release. No "beat", no "miss": every gap is a signed number |
| `VWCE vs IWDA` · `AAPL vs MSFT` | **Head-to-head:** two funds or two stocks on the same Buffett scorecard, their facts side by side with the difference between them, and for funds how much of one is the other. It never names a winner |
| `Which ETFs track MSCI World?` | **Fund finder:** every UCITS share class tracking that index, each from its own KID, factsheet and annual report: TER, tracking difference, the dividend withholding the fund pays, replication, domicile, size and age. Listed by issuer, never ranked, with every candidate left out and why (ESG and hedged versions, closing funds). Say `continue` for more than 8 |
| `How much do CSPX and VWCE overlap?` · `How much do my ETFs overlap?` | Shared companies and shared weight for each pair of funds. 23 popular ETFs answer at once, even on your phone |
| `What am I really betting on?` | **Hidden bets:** every company you own through two or more holdings, and how much more of it you own than any one of them shows |
| `Make a card` | A one-page factsheet of what your portfolio looks through to: composition, key figures, top 10 companies with each fund's part, countries, sectors. Percentages only, never amounts |
| Any ticker, ISIN or name | About 100,000 listed stocks and ETFs, however your broker writes them, Bulgarian companies included. When a ticker means two things (JEDI, BA, TSCO) it asks which one; anything newer it looks up |
| `Check it like Graham` | **Investor check:** the same stock or ETF against one investor's published tests: Buffett, Graham, Lynch, Greenblatt, Piotroski, Terry Smith, Munger or, for ETFs, Bogle |
| `Checklist for AAPL` | Buffett's four filters, answered from the scorecard and two questions to you — never a recommendation |
| `Me vs my lazy twin` | **Decision Mirror:** your own trades against a twin who put the same money into the S&P 500 on the same days and never touched it. The gap, split into what you picked and cash you left waiting, holding by holding, with every sale against today's price. Locked benchmark, no annualising, no verdict. `Demo the Mirror` shows it with no setup |
| `Watch AAPL` · `Tell me if VUSA's fee goes up` | **Thesis Watchdog:** a tripwire in your own words, checked every week against the newest filing or fund document. Silent until a condition you wrote comes true; then once, with the figure, its source and date. ETF tripwires too: fee, index, fund closure. Never a price alarm |
| `Write a thesis for GOOGL` | A dated thesis in your words, with a pre-mortem, checked against later reports, and watchable by the Watchdog |

Portfolio answers read as a few short sentences, every figure copied from
the checked tables; say **"show the tables"** for the tables themselves.
Every report ends with one line of sources; say **"show proof"** for the
full evidence: every source, its date, and the arithmetic behind each figure.

### What an answer looks like

Every answer has the same clean shape: one header line, the answer in a
box, then short sections with an icon each. Numbers print in bold, and a
change shows ▲ or ▼ for its direction. It is plain text, so it reads the same on a phone, on the
web and in Claude Code. A fund finder, cut short:

```
🔎 HOLDNOTE · Fund finder · 2026-12-10
## FTSE All-World · UCITS ETFs tracking it
> 🔎 Found 6 share classes of 4 funds from 4 issuers
> 💸 TER range 0.07% to 0.15%

| Fund      | 💸 Fee       | 🎯 vs index 2025 | 🧾 Div. tax |
| Invesco   | ▰▰▰▰▰ 0.15% | ▼ 0.09 pts       | —           |
| iShares   | ▰▰▱▱▱ 0.07% | new              | new         |
| Vanguard  | ▰▰▰▰▰ 0.14% | ▼ 0.06 pts       | 11.4%       |
| Xtrackers | ▰▰▱▱▱ 0.07% | new              | new         |

🔖 ISINs · Vanguard · Dist IE00B3RBWM25 · Acc IE00BK5BQT80 …
🤝 No pick — your call
```

Funds are listed A to Z. A bar shows only how big a fee is, so nothing
marks a winner. Say "show the tables" for every detail.

## How it works

- **Any broker.** Give it your app's export (CSV or Excel, positions or a
  buy/sell history), a screenshot of your holdings, or just type them. It
  finds the columns in most languages, checks every ISIN, and asks rather
  than guesses when something is missing. Its tests cover exports in the
  formats of Degiro, Interactive Brokers, Trading 212, Revolut, Scalable
  Capital, Comdirect, Hargreaves Lansdown, XTB, Schwab and Fidelity, among
  others.
- **Your data stays yours.** Your holdings, targets and theses live in a
  `me/` folder **you** choose: a folder on your computer, your own private
  GitHub repo, or nowhere (attach your file when you ask). The skill itself
  ships with no personal data.
- **Fund holdings come from the issuers.** With the GitHub option, a daily
  Action in your copy downloads each fund's full holdings file (SSGA,
  iShares, Vanguard UK and Amundi are supported) and keeps a weekly history
  so Holdnote can say what changed. Without it, funds are looked through
  from their factsheet top 10.
- **Trading 212 history exports get a full sync**, including shared accounts
  (an ownership cutoff, FIFO across it) and the 2026 BGN → EUR switch.
- **A shared ledger of measured figures.** A fund's dividend withholding and
  calendar-year tracking never change once the year is closed, so each is
  read once from the issuer's own annual report or factsheet and kept in
  `ledger/`, with the document, printed pages and dates. Every user gets
  them instantly. Dividends lost to withholding, latest fiscal years, by
  fund name: HSBC MSCI World 12.0%, iShares Core MSCI World 12.1%, iShares
  MSCI World 12.2%, State Street SPDR ACWI IMI 12.7%, State Street SPDR MSCI
  World 12.6%, Vanguard FTSE All-World 11.4%, Vanguard S&P 500 14.0%
  (`python3 scripts/ledger.py table` prints the current list). Found a
  figure in a report? [Add a reading](../../issues/new?template=ledger.yml).
- **A checker holds every report to its rules** before you see it: no
  recommendations, no forecasts, no number without a source and a date.

## What it connects to

Holdnote only **reads public documents**. It never sends your holdings,
amounts or account data anywhere: a request names at most the fund, ticker
or ISIN being researched. The one that can name several is the ESMA register
lookup below: up to six ISINs, never how much you hold. Your own files stay in the `me/` folder you chose.

- **SEC EDGAR** (sec.gov, data.sec.gov, efts.sec.gov): company filings and
  financial data
- **Fund issuers** (ssga.com, ishares.com, vanguard.co.uk, amundietf.de):
  factsheets, KIDs and full holdings files
- **Exchanges and prices**: London Stock Exchange (londonstockexchange.com),
  Deutsche Börse through the Claude desktop app's built-in browser, and
  Yahoo Finance's public chart data for price history
- **ESMA's instrument register** (registers.esma.europa.eu): whether an ISIN
  is a fund or a stock
- **ECB** (ecb.europa.eu): exchange rates and policy rate decisions
- **Index providers and companies**: index methodology documents (e.g.
  spglobal.com) and companies' own investor-relations pages
- **News outlets**, through Claude's web search, only in "why did X move"
  questions, where every reason is quoted with its outlet and date
- **GitHub**, only if you set up full look-through: the daily Action
  in *your own* copy downloads fund holdings files and commits them to your
  repo. The demo-data workflow in this repo (maintainer only) also reads
  Nasdaq's public price data to refresh the demo snapshot.

## Get started

1. Install it ([Install in one minute](#install-in-one-minute), above).
2. Say **"show me a demo"** to see a full report on a sample portfolio.
   Then ask anything: **"Brief me on NVDA"** works straight away, with no
   setup.
   For your portfolio, attach your broker's export (or a screenshot) and ask
   **"What do I own?"**
3. To keep your portfolio for next time, say **"set up Holdnote"**: attach a
   screenshot or export, a couple of taps, done. You get a file to attach next time,
   or it saves to a folder on your computer.

Not sure where to begin? Say **"start Holdnote"**.

**Want full fund look-through?** Say "set up full look-through". It walks you
through **Use this template** → a private repo; full look-through starts
after its Action's first run, and week-on-week changes a week after that.

**Needs:**
- **A paid Claude plan (Pro or higher) for full reports.** Skills work on
  every plan, but one report makes dozens of searches and fetches, and the
  Free plan's limits usually stop it early.
- **Code execution and file creation** turned on in Claude's settings.
- **Works on your phone.** Stock and fund briefs, earnings recaps,
  head-to-heads and price moves run in full on the web and the phone:
  filings, factsheets, KIDs and ECB rates are read without a browser, and
  every figure is checked against a second document or the document's own
  totals before it prints.
- **The Claude desktop app, for today's fund prices.** Live closes from the
  London Stock Exchange and Deutsche Börse are read through the desktop
  app's built-in browser. Without it, the portfolio view uses the values in
  your export, as of its date.
- GitHub is optional.

## Troubleshooting

| Problem | Fix |
|---|---|
| Claude answers without Holdnote | Check *Code execution and file creation* is on and the skill is enabled, then mention Holdnote by name in your message |
| Runs stop early or hit limits | Ask for a **quick brief** ("quick brief on KO"), which fetches only what the scorecard needs. The Free plan's limits usually stop a full report early |
| Fund prices show `Not available` | Today's closes need the Claude desktop app's built-in browser. Without it, the portfolio view uses the values in your export |
| Look-through only covers each fund's top 10 | Full holdings need the free GitHub option ("set up full look-through"); without it, funds are looked through from their factsheet top 10 |
| My broker's export isn't recognised | Attach it anyway: Holdnote asks rather than guesses. If it still fails, open an issue with the column headers (no amounts) |
| Something looks wrong | Say **"show proof"** for every source and calculation, and **"which build is this?"** for the version to quote in an issue |

## Support, privacy and security

- **Website:** [holdnote.app](https://holdnote.app), with a free Portfolio X-ray, ETF overlap checker and Thesis builder that run in your browser
- **Contact:** [hello@holdnote.app](mailto:hello@holdnote.app)
- **Help and bug reports:** say **"Holdnote, report a problem"** and it fills in a GitHub issue for you, or open one yourself: [GitHub issues](https://github.com/Artvarna/holdnote/issues/new/choose)
- **Privacy:** Holdnote collects nothing. See [PRIVACY.md](PRIVACY.md)
- **Security problems:** report them privately at [security@holdnote.app](mailto:security@holdnote.app) or see [SECURITY.md](SECURITY.md)

## Repo layout

```
SKILL.md, RULES.md      what the skill does and the rules every report follows
.claude-plugin/         Claude Code plugin + marketplace manifests (one-command install)
references/             one file per mode (stock brief, fund brief, portfolio, ...)
scripts/                any-broker importer, Trading 212 sync, market weights, fund holdings, ledger, checker, renderer
ledger/                 measured withholding and tracking figures, each with its source (ledger/README.md)
templates/me/           the blank files setup copies into me/
tests/                  pytest suite (python3 -m pytest -q)
DECISIONS.md            why things are the way they are
site/                   the holdnote.app website (site/README.md)
```

Build the skill from a checkout with `python3 scripts/build_zip.py`.

## License

[MIT](LICENSE)
