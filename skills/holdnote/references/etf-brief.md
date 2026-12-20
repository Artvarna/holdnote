# ETF & Index Brief

Reference for Holdnote (`holdnote`). Follow `RULES.md`. Read
`references/fund-documents.md` with it: finding, ranking, handling and
checking fund documents (Step 1, Document handling, Validation, Out of
scope) live there, shared with the portfolio view.

## Three modes

| Mode | Trigger | Output |
|---|---|---|
| **A — Fund brief** | Any ETF named, by ticker, ISIN or full name | Per-fund brief |
| **B — Index brief** | An index named without a fund (MSCI World, STOXX 600, S&P 500) | Methodology brief |
| **C — Portfolio view** | 2+ funds supplied, "my portfolio", or one fund asked how it has done, held or not | Performance + comparison table + overlap |

Modes combine. "Compare VWCE against what I own" = A on VWCE, C on the set.

A single fund named splits by what is asked of it. What the fund **is** —
costs, replication, index tracked, risk indicator — is Mode A. How it has
**done** is Mode C on a set of one, held or not: "how's VUSA done since
Monday", "how's iShares Core FTSE 100 done this month" and "how's my S&P
500 tracker doing" all route here rather than to
`references/market-context.md`, even though the last one names an index.
Mode C is where `portfolio.md` is read; the market-wide module never reads
it.

Mode C prints the tables the question asks for (Which tables a question
gets, under Mode C output), and a table it prints keeps its rows when the
set is small: a set of one prints its asked-for tables with their single
row, or `none` where a fund alone has nothing to put in them. A table
dropped because the set is small is a table no reader can tell has run.
A full report prints all twelve Mode C tables.


---

## Mode A — Fund brief

### Fields

**Identity** — legal name · ISIN · ticker(s) and exchange(s) · issuer ·
domicile · UCITS status · inception date · AUM + as-of date · share class
(Acc/Dist) and whether other classes of the same fund exist

**Mandate** — index tracked (full name, and its return version — price,
net or gross — as the KID names it) · number of holdings · replication
method (full physical / sampled / synthetic swap) · counterparty if synthetic
and disclosed · securities lending policy if stated

**Costs** — TER / ongoing charges (annual %) · transaction costs if broken out
in the KID · performance fee if any · tracking difference vs index if
published (label whether the document gives tracking *difference* or tracking
*error* — they are not the same thing) · dividend withholding, fund level
(below)

**Structure** — Acc or Dist · distribution frequency · base currency ·
trading currency if different · currency hedging and to what

**Exposure** — top 10 holdings with weights + as-of date · combined top-10
weight · top 5 sectors · top 5 countries · number of countries

**Risk as stated** — KID summary risk indicator (1–7) · risks the document
itself lists

Report only risks the document states. Adding your own is analysis, which
Rule 6 forbids.

### Dividend withholding (fund level)

A fund that holds dividend-paying shares loses part of each dividend to
tax withheld in the company's country before the fund receives it. How
much depends on where the fund is domiciled — the same US dividends reach
an Irish fund and a Luxembourg fund under different tax treaties — and the
loss never appears in the TER. It is a cost inside the fund, paid by every
holder alike, which is why it is reported here (v2.3; `DECISIONS.md` →
Dividend withholding is a fund cost, in the GitHub repo only).

**The ledger first.** `python3 scripts/ledger.py lookup <ISIN>` prints the
figure where Holdnote's shared ledger already holds it (`ledger/README.md`),
with its working, document and printed pages; it is printed as given and
not fetched again unless flagged `stale`. Where to find each issuer's
report, and which lines to read, is `references/fund-finder.md` → Where
each issuer's figures are.

**Measured, never recalled.** The figure is the fund's own, from the
sub-fund's last audited annual report, statement of comprehensive income
(or statement of operations, or the notes it points to):

```
Withholding rate = withholding tax ÷ gross dividend income
Withholding drag = withholding tax ÷ average net assets
                   (opening + closing net assets of the year ÷ 2)
```

- **Gross** is before withholding. Where the report states dividend
  income net of withholding, gross = net + the withholding line, and
  `METHOD`'s `Withholding basis:` line says the report's basis.
- Rate to one decimal (`13.8%`), drag in pp to two (`0.21pp`), each with
  the fiscal year in brackets: `13.8% (FY to 2026-06)`.
- **One figure per sub-fund**, shared by all its share classes; an
  umbrella report (iShares plc, Vanguard Funds plc) carries a statement per
  sub-fund, and only the briefed sub-fund's is read.
- **Swap-based funds**: the report's withholding is on the substitute
  basket the fund holds, not on the index. The cell is `Not comparable —
  swap-based`, and the swap's own terms are not summarized.
- **No dividend income** (a bond fund): `Not applicable — no dividend
  income`. **A first, part year** (opening net assets of nil): the rate
  prints and the drag is `Not available — first part year`.
- **Not readable** (a PDF too large or not text): `Not available — annual
  report not readable`. Never filled from a treaty table, a database or
  memory. A treaty rate may be quoted only where the fund's own prospectus
  or annual report states it, attributed to that document.
- **Not the investor's tax.** Tax on what the investor receives or sells,
  reclaimability, and any country's treatment of Acc or Dist share classes
  stay out of scope (Out of scope, below).

It prints in `Key numbers` as `Dividend withholding`, and in a
head-to-head's and the fund finder's tables. No scorecard row reads it:
the Buffett scorecard's thresholds are unchanged.

### Output

`RULES.md` Part IV sets the shape: `STATUS`, `CONTEXT`, `RESULT`, `METHOD`,
`PROOF`, `SOURCES`, in that order — `PROOF` only when asked for or on a
halt. The checks it would print run every time.

The subject line sits above `STATUS` and is not a field — it names what is
being briefed, and identity is the one thing a reader resolves before
anything else:

```
=== [TICKER] — [Full legal name] · [ISIN] · [Acc/Dist] ===
```

Share class is on that line because `Acc` and `Dist` of one fund are
different instruments under near-identical names, and a reader who misses
the class misreads every figure below it.

```
STATUS: Complete.
```

```
CONTEXT
Data as of:       [date]
Latest period:    [document date — the newest of the documents used]
Currency / units: [base currency] (trading: [ccy]); TER as annual %;
                  weights as % of fund
Sources used:     [KID, factsheet — named; SOURCES carries their dates]
Not available:    [fields not found]
Coverage:         [n of m fields populated, or n of m funds briefed]
```

`Sources used` is not a mandated field. This module prints it because it
fetches documents a reader cannot identify from the five values, as
`RULES.md` Part IV → CONTEXT allows.

`RESULT` follows `references/brief-layout.md`: the Mode line
(`Mode: Fund brief (Mode A)`), the TL;DR, then `Buffett scorecard` (fund
version, `references/buffett-scorecard.md`), any extra lens tables,
`Key numbers`, `What changed` and `Red flags`. `Key numbers` is the Fund
facts row set:

```
Key numbers    index tracked · holdings count · replication · domicile ·
               UCITS · inception · AUM + as-of · TER · dividend
               withholding (rate and drag) · risk indicator n/7
```

`Red flags` takes its `Filing risk` rows from changes to the KID's risk
section and risk indicator against the previous KID on record.

**Quick brief** (`references/brief-layout.md` → Quick brief). Only the
documents the fund scorecard needs are opened, and nothing else:

1. The fund's factsheet — TER, holdings count, top 10 weights, inception,
   AUM, and the calendar-year or one-year fund and index returns behind
   Tracks its index.
2. The KID, only for a figure the factsheet does not carry (most often the
   TER, or a calendar-year return).
3. The index provider's factsheet — trailing P/E and P/BV for Quality
   underneath.

Not fetched in a quick brief: the previous KID (Red flags), the full
holdings file, the prospectus and annual report unless a scorecard row
needs one, and the run journal. Mode C questions are never quick: a quick
brief is about one fund.

The detail tables are built on every run and print after `Red flags` only
when asked for ("full detail", or a question about one of them):

```
Top 10         name, weight; with the combined top-10 total and its as-of
Sectors        top 5, weight
Countries      top 5, weight, and the count of countries
```

Holdings count sits in `Key numbers` and top-10 concentration in `Top 10`;
on a full-detail run both print, because they answer one question — how
concentrated is this fund — and a reader quoting one should see the
other.

`METHOD` — how the figures were resolved, not what they are:

```
Documents ranked:  KID > factsheet > prospectus > annual report > page
Risk regime:       [EU PRIIPs SRI | UK KIID SRRI] — never mixed
Replication basis: [as the document states it]
Costs basis:       [annual % | cumulative in currency] — never conflated
Withholding basis: [Mode A: annual report FY to [date], dividends stated
                   gross | net of withholding | swap-based: not comparable
                   | not readable]
Columns suppressed: [named, or none]
Detail tables:     [Mode A only: held back: named | printed: full detail asked]
```

`PROOF` — the validation of the Validation section, with addends:

```
top-10 sum       5.9+4.1+3.2+... = 24.8% against stated 24.8%   PASS (0.0pp)
sector sum       ... = 99.4%, residual 0.6% (cash/other)        PASS
country sum      ... = 100.0%                                   PASS
0.00% costs      none                                           PASS
risk indicator   6/7 vs universe (global DM equity)             PASS
ISIN match       document IE00BFY0GT14 == briefed                PASS
```

Conflicts between documents are reported here, in full, both values named,
neither resolved.

`SOURCES` — one row per document:

| URL or path | Title as the document names itself | Published | Retrieved (UTC) |

Publication date and retrieval timestamp are different facts and both are
required. A factsheet published 2026-06-30 and fetched 2026-09-19 is three
months stale, and only the pair shows it — which is `RULES.md` rule 5 made
checkable.


---

## Mode B — Index brief

For when the user asks about an index itself rather than a fund tracking it.
Source from the **index provider's** own documents — MSCI, FTSE Russell,
S&P Dow Jones, STOXX, Solactive — never from a fund's KID, factsheet or
marketing page. A fund document describes what one fund does with the
index, which is a Mode A question.

Fields:

- Full index name and provider
- **Universe** — which markets, which size segments. State explicitly whether
  it covers developed only, emerging only, or both; large/mid only, or small
  caps too. This single line explains most overlap between funds.
- Number of constituents
- Weighting method (free-float market cap, equal, factor-tilted, capped)
- Any cap applied to single issuers or countries
- Rebalance and review schedule
- Top 10 constituents + weights + as-of date
- Country and sector breakdown
- Return versions the provider publishes — price, net, gross — as the
  fetched document lists them

Which return version a given fund tracks is not a Mode B field. It can be
answered only from the fund's own documents, which Mode B does not use;
it is in Mode A, from the KID's statement of the index tracked.

Index families matter: a provider's "IMI", "Standard", "Small Cap" and "All
Cap" variants of the same region differ substantially. Always state which
variant, and never treat one as a proxy for another.

### Source ladder for Index facts

Methodology PDFs are the best source and the one most often unreadable to
a fetch. Each Index facts field is resolved down this ladder, stopping at
the first rung that yields it:

1. **Provider methodology document** (PDF) — the index's own rulebook
2. **Provider HTML methodology or index page** — the provider's web page
   for the index or its methodology, on the provider's own domain
3. **Provider factsheet "Quick Facts"** — or the factsheet's equivalent
   facts block, however the provider titles it

The ladder is walked **per field**, not per brief: an unreadable PDF sends
each field down to the next rung, and a field one rung answers does not
wait on a rung that failed for another. A field no rung yields is
`Not available — [rungs tried]`. Every rung tried and what it returned —
fetched, unreadable, not found — is a `METHOD` line.

**Each Index facts row names the document it came from**, in a `Source`
column: `MSCI methodology (PDF, 2026-05)`, `STOXX index page (HTML)`,
`factsheet Quick Facts (2026-08-31)`. A reader has to be able to see that
the weighting method came from the rulebook and the constituents count from
a factsheet, because those two carry different dates.

**Staleness is per row.** A field taken from a document published more
than 12 months before the retrieval date carries a `stale` flag on its own
row — `stale: published 2025-06-30` — in a `Stale` column. One note for
the whole brief hides which fields are old; the flag goes where the figure
is. The column is suppressed, and named in `METHOD`, when no row is stale.

### Mixed dates: the dated factsheet wins

Providers often publish both a dated factsheet and an undated live list —
a constituents page, a country weights widget. The two are different
snapshots, so:

- **The dated factsheet wins for every table it covers.** Where the
  factsheet has a top 10, a country breakdown or a sector breakdown, that
  table prints from the factsheet, at the factsheet's as-of date, even
  where the live list is deeper or looks newer.
- **An undated list may only add depth the factsheet lacks** — countries
  beyond the factsheet's top 5, say. It prints as its own table, never as
  rows mixed into a dated one, and that table's heading says so:
  `Countries (undated)`. Its as-of column reads `undated`.
- **Nothing reconciles across the two.** An undated table is summed on its
  own in `PROOF` and never checked against, or used to split, a dated
  figure such as the factsheet's `Other`.

`METHOD` names which table came from which document.

### Mode B output

Same sections. `RESULT` opens with `Mode: Index construction (Mode B)`
— or `Mode: Index construction (Mode B) + Market-wide` when the request
also asks where the index closed — and then carries four tables and no prose
between them, plus any `(undated)` depth table the rule above allows:

```
Index facts    field · value · source document · stale flag — full name
               and provider · variant · universe (DM/EM, size segments) ·
               constituents count · weighting method · caps · rebalance
               and review schedule · return versions published
Top 10         constituent, weight; with the combined top-10 total and its
               as-of date
Countries      one row per country, weight, as-of date
Sectors        one row per sector, weight, breakdown scheme, as-of date
```

**Countries depth.** One row per country comes from the provider's
constituent or country file. An index factsheet usually prints only its
largest countries and an `Other` line; when that is all that could be
fetched, print those rows and `Other` as the document states it, name how
many countries `Other` covers where the document's universe list makes that
countable, and name the depth — `factsheet top 5 + Other` — in `METHOD`.
Never split `Other` into countries from memory, or from an undated list.

**Sector scheme.** Print the breakdown scheme (GICS, ICB, …) only where the
fetched document names it. Sector names that look like a known scheme are
not the document naming it: where the text does not say, the scheme is
`Not available`, and `METHOD` says so.

Constituents count and combined top-10 weight answer one question — how
concentrated is the index — so the count is in `Index facts` and the
combined weight closes `Top 10`, and neither is printed without the other.
Countries and sectors are separate tables for the same reason as in Mode A:
each sums to its own 100%, and `PROOF` checks each sum on its own.

`CONTEXT` → `Latest period` carries the methodology document's date and
the factsheet's as-of date. `METHOD` names the variant briefed, the sector
scheme, the return version whose figures are shown, the ladder rung each
Index facts field came from and every rung that failed, which table came
from which document, and any column suppressed. `PROOF` carries the top-10
sum against the stated total, and the country and sector sums, with their
addends.


---

## Mode C — Portfolio view

In `references/portfolio-view.md`: the Comparison, Overlap, Allocation,
Holdings, Look-through, Holdings changes and Stocks tables, Which tables a
question gets, Where fund prices come from, Fund facts and Which weights are
admissible. Read it for any portfolio, overlap, look-through or "what do I
own" question; a fund or index brief does not need it. Older pointers of the
form "etf-brief.md → Mode C → X" mean section X of that file.

---

## Self-check

`references/fund-documents.md` → Self-check, plus:

- [ ] Sections present, in order (`PROOF` when asked for or halted), with the subject line above
      `STATUS` carrying ticker, legal name, ISIN and share class
- [ ] Holdings count and top-10 concentration in the same table
- [ ] Dividend withholding from the sub-fund's annual report with its
      fiscal year, its two addends in `PROOF`; `Not comparable —
      swap-based` or `Not available — <reason>` otherwise; never a treaty
      rate from memory, never the investor's own tax
- [ ] Index universe stated in plain terms for each fund
- [ ] Mode B prints its four tables — index facts, top 10, countries,
      sectors — with the country depth named in `METHOD` and the sector
      scheme either quoted from the document or `Not available`
- [ ] Mode B uses provider documents only; each Index facts row names its
      source document, down the ladder methodology PDF → provider HTML
      page → factsheet Quick Facts, with every failed rung in `METHOD`
- [ ] Mode B flags `stale` per row for a field from a document over 12
      months old — not one note for the brief
- [ ] Mode B lists the return versions the provider publishes, and no
      claim about which one funds track
- [ ] Mode B tables the dated factsheet covers print from it; undated
      depth is its own table headed `(undated)`, and `METHOD` names which
      table came from which document
