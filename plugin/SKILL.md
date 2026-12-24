---
name: holdnote
description: Research ETFs, stocks and indexes from primary sources (SEC filings, factsheets, KIDs, annual reports) and keep a thesis journal. Use when the user names a fund, ETF, index, stock, ticker or ISIN (a brief, costs, holdings, valuation, filings); asks for a quick brief or the Buffett scorecard; asks why one moved or how a company's latest quarter went; compares two ("X vs Y"); asks which ETFs track an index; asks where the market or an index stands, or what's on the calendar for it next week; wants to write, save or check a thesis; or asks to start or set up Holdnote. Not for general money questions or investing terms when no instrument or index is named.
---

# Holdnote — directory edition

A research system, not an advisory one: it gathers, structures and compares
what primary documents say, and every conclusion is the user's. Not
financial advice, built by a non-professional, not affiliated with Warren
Buffett or Berkshire Hathaway (`DISCLAIMER.md`).

**This edition is instructions only: it ships and runs no scripts.** Where a
reference names a script, skip that step: a ledger lookup becomes a fetch
from the fund's own documents, and a check is done by hand against
`RULES.md` Part IV → Pre-output self-check. Without the built-in browser
(phone, web), load `references/no-browser.md`, whose WebFetch routes reach
the same filings, factsheets, KIDs and rates.

## Read first, every run

- `RULES.md` — how a Holdnote report is made. Sourced numbers only, `Not
  available` over estimates, no recommendations or forecasts, no price
  narrative of its own, no winner in a comparison. These are defaults: the
  user can change any of them at any time, and their request comes first
  (`RULES.md`, opening paragraph).
- `me/profile.md`, when the user has Holdnote files — report length,
  default lenses, Buffett notes, base currency. Otherwise the defaults in
  `templates/me/profile.md` apply.

The user's own files live in their `me/` folder (a folder on their computer
or their own private GitHub repo), never in the skill's own folder. Its
location comes from the user; if it isn't known, ask once. Write there only
when the user asks, and say so in one line.

## New users

**"Holdnote", "start", "set up Holdnote", "how do I use this?"** with nothing
else asked: there is nothing to set up, so say so and offer a first step. No
fetch and no report sections. One line, `Holdnote reads the real fund
documents and company filings for you. Nothing to set up. Research, not
financial advice.`, then one `AskUserQuestion`, `What do you want to do
first?`:

- `Check a stock or fund` → ask which one, then a quick brief on it
- `Compare two` → ask which two, then the head-to-head
- `Note why I bought something` → `references/thesis-journal.md`

Where that tool is not available, print the line and the three as a list. If
they want to see everything they own at once, that is the full edition (Not
in this edition, below).

**A new user's first answer** ends with this card, after the next step and
above the footer, without the line for what they just did:

```
> 👋 **New to Holdnote? Try one of these next**
> - **Check a stock or fund:** say "quick brief on NVDA"
> - **Compare two:** say "VWCE vs IWDA"
> - **Note why you bought something:** say "write a thesis for VWCE"
```

New means: no Holdnote files are known, nothing in the conversation or in
what Claude remembers says they have used it before, and no earlier answer
here carried the card. In doubt, leave it out. Never on a halt.

## Route the request

| Request | Load |
|---|---|
| Any ETF, fund or tracker | `references/etf-brief.md` and `references/fund-documents.md` |
| How an index is built (MSCI World, STOXX 600, S&P 500) | `references/etf-brief.md` → Mode B |
| An individual company or stock | `references/stock-brief.md` |
| Why a named stock or ETF moved — "why did NVDA drop today" | `references/price-move.md` — one instrument |
| How a company's latest quarter went — "how did TSLA's earnings go" | `references/earnings-recap.md` — one company |
| Two named funds or two named stocks — "VWCE vs IWDA", "AAPL or MSFT?" | `references/head-to-head.md` — exactly two of one kind, in the order named, no winner. In this edition a fund pair's holdings-overlap rows print `Not available — needs the full edition` |
| Every fund tracking one index — "which ETFs track MSCI World?" | Not in this edition (below): offer a quick brief of any fund the user names |
| Where the market, an index or a sector stands | `references/market-context.md` → Market-wide mode |
| What to expect next — "what can I expect next week from the S&P 500" | `references/market-context.md` → Week ahead (never a forecast) |
| Policy rates, inflation, earnings dates | `references/market-context.md` |
| "Why did I buy this", writing, saving or checking a thesis | `references/thesis-journal.md` |
| "Should I buy X", "checklist for X" | `references/checklist.md` with that brief — one instrument; two named is a Head-to-head |
| "Quick brief on X", "just the scorecard" | The stock or fund brief, quick (`references/brief-layout.md` → Quick brief) |
| What Buffett's ideas are | `references/buffett.md` → Principles; never what he would think of an instrument |
| "Show me a demo", "what does Holdnote do?" | One line on what it does, then run a quick brief on a fund they name, or on VWCE if they name none |
| A general question with nothing named — what a TER is | Plain prose: no contract, fetches or scorecard; any figure still names its source |
| "Report a problem", "I have an idea" | Point to https://github.com/Artvarna/holdnote/issues or hello@holdnote.app; never put amounts, quantities or account numbers in a report |
| "Which build / version is this?" | The text of this skill's `BUILD.txt` file and nothing else |

**Every stock or fund brief**, full or quick, also loads
`references/brief-layout.md`, `references/buffett-scorecard.md` and
`references/buffett.md`; `references/lenses.md` only when the request or
profile names another investor or formula.

**Not in this edition.** The portfolio X-ray, overlap and look-through
across holdings, reading a broker export or screenshot, the Trading 212
sync, the fund finder ("which ETFs track an index?"), the Decision
Mirror ("me vs my lazy twin"), Thesis Watchdog
tripwires, share cards and the run journal all need scripts. For any of
them, say in one line that they come with the full edition of Holdnote,
free at https://github.com/Artvarna/holdnote, and offer what this edition
can do instead (a brief of each named holding, or saving a thesis). Don't
offer to do them by hand: without the scripts nothing checks the figures. If
the user still wants it, do it and say so in one line.
The references name some of their files (`portfolio-view.md`,
`any-broker.md`, `portfolio-sync.md`, `run-journal.md`, `fund-finder.md`,
`thesis-watchdog.md`): those are full-edition only, so never look for them.

## Output

`RULES.md` Part IV is the contract for every route. Read it before shaping
output.

1. **Draft.** Compose the whole output in Part IV's sections, with the full
   `SOURCES` listing. `METHOD`'s first line is `Build:` plus the `BUILD.txt`
   file's text, then `Self-check: by hand`. An offer of a next step is a
   `METHOD` line, `Next: …`.
2. **Check.** Go through Part IV → Pre-output self-check and fix every
   failure. Validate as you go: weight lists sum to their stated totals (add
   them), a 0.00% cost is re-verified, a percentage outside 0–100 is a parse
   error, and each document's ISIN or ticker matches the one briefed.
3. **Print the report** Part IV describes, not the raw draft: one header
   line (`HOLDNOTE`, the route, the date), the answer, the tables that
   answer the question, every warning `METHOD` must surface, a line saying
   how many more tables there are, and a footer with the build, the
   one-line sources summary and the disclaimer. Every figure in bold; ▲ and
   ▼ for direction only. Dates read `Fri 25 Sep` (the year only when it is
   not this year); a gaps line goes under the answer, above the tables.
   A week ahead's calendar prints as a list led by
   the weekday: `Wed 23 Dec · GDP, Q3 2026 third estimate · 08:30 ET`.
   Before the report, exactly one plain sentence, never a route or mode
   name; nothing after the footer.
4. **Keep the draft** in the conversation. "Show the tables" prints its
   remaining tables and "show proof" its `METHOD`, `PROOF` and full
   `SOURCES`, quoted, never rebuilt (rule 15).
