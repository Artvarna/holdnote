# Portfolio Sync

Reference for Holdnote (`holdnote`). Follow `RULES.md`.

Rewrites `portfolio.md` from a Trading 212 CSV export. The only module that
writes to a file the user maintains by hand, so it is the one with the most
ways to destroy work quietly: a mis-parsed column does not raise an error, it
lands a wrong weight in the file that every other module then reads as fact.

The default mode is arithmetic on rows in the export and nothing else. It
fetches nothing, recalls nothing, and ends at the table.

## What it may not do

- **No fetching in the default mode.** If a number is not reconstructable
  from the export's own columns, it is `Not available`. Market prices are
  available only in Mode M (below), which is opt-in and says so on the
  `Currency / units` line of `CONTEXT` and in `METHOD`.
- **No valuation from memory, in any mode.** A share price that feels right
  is the exact failure `RULES.md` rule 1 exists to prevent.
- **No commentary on the result.** No drift-from-target reading, no
  concentration note, no "the stock pie has grown". The module prints the
  measured allocation and stops. A difference in percentage points printed
  as a number (`Diff (pp)` in portfolio-view → Allocation table) is arithmetic,
  not a reading; a word about it is. Comparing it against target is the user's
  read, and an overlap question goes to `references/portfolio-view.md` (Mode C).
- **No editing of prose.** The Look-through and Watchlist sections and every
  sourced note in `portfolio.md` are carried across unchanged. This module
  owns quantities, cost bases, weights and the `Last updated` stamp. Nothing
  else.

## Step 1 — Read `OWN_FROM` from `portfolio.md`

A shared account can hold positions that predate the user's involvement.
The date from which a transaction is theirs is a field in `portfolio.md`
(for an account that is only theirs, the day it opened):

```
OWN_FROM: 2026-01-05
```

Read it from the file every run. Never hardcode it, never carry it over from
an earlier run in the session, and never infer it from the first deposit in
the export — the export is the thing being checked against it.

If the field is missing, or is not an ISO `YYYY-MM-DD` date, halt. Do not
fall back to a default: a wrong cutoff silently reassigns someone else's
shares to the user, and the output looks entirely normal when it does.

`ownership.md` carries the same date on its `Cutoff:` line, alongside the
narrative of what the cutoff cannot resolve and the declared pre-cutoff ISIN
list. The two dates must agree. On disagreement, report both and halt —
`RULES.md` rule 4: a conflict is surfaced, never resolved by picking one.

## Steps 2–5 — run the engine

`scripts/t212_holdings.py` implements parsing, the lot book and cash
ledger, cost-basis weights and every validation. Run it; never redo its
arithmetic by hand or edit a figure it printed.

```
python3 <skill>/scripts/t212_holdings.py --data-dir <folder of exports> \
    --pies me/pies.md --ownership me/ownership.md -o draft.txt [--proof] \
    --holdings-csv <out dir>/holdnote-holdings-<last trade date>.csv
```

- `<skill>` is the folder this skill's `SKILL.md` is in. An attached export
  is copied into a folder of its own in the workspace, and that folder is
  `--data-dir`. `--proof` only when proof is asked for (a halt prints it
  anyway).
- Its report is the draft. Add `Build:` as `METHOD`'s first line, then
  check and render it exactly as `SKILL.md` → Output says.
- No `pies.md` yet: this is not the route. A first export goes to
  `references/any-broker.md` → Trading 212, first time.
- No `ownership.md` yet: it halts naming the missing file. When the user
  states the date their transactions start, `--cutoff YYYY-MM-DD` runs it
  without an ownership file.
- Weights are on cost basis; market weights only in Mode M (Step 4b).
- **Hand it over.** A completed run also wrote the user's holdings as
  Holdnote's broker-neutral file (`--holdings-csv`), and beside it the
  same holdings as a page, `holdnote-portfolio-<date>.html`: only what is
  theirs — quantities from `OWN_FROM` on, FIFO where a position spans it — each pie
  as its group, and each target as the pie's share × its target in the
  pie. Send both as `references/any-broker.md` → Hand it over says, with the
  same `Holdings file:` line on `METHOD`. Next time they can attach either
  one instead of the export. It answers the portfolio view (Allocation,
  Look-through, Stocks); the Decision Mirror still needs the dated trades
  of the export itself, so say so in the `METHOD` line:
  `Holdings file: holdnote-portfolio-2026-12-18.html and
  holdnote-holdings-2026-12-18.csv — attach either one next time instead of
  your Trading 212 export (the lazy twin still needs the export)`. A halted run writes none. `Needs input` after the report means
  only that file is waiting to learn fund or stock: do as
  `references/any-broker.md` step 3 says and run it again with `--cfi`.

The engine's rules — export schema, FX direction, row kinds, lots, cash
consumption, the indeterminate class, cost-basis weights, Step 5's
validations, precision and this module's output fields — are in
`references/portfolio-sync-spec.md`. Read it only to explain a halt or a
figure the user asks about, or when no shell can run the engine, in which
case follow it by hand and add `Self-check: not run — <reason>`.

## Step 4b — Mode M: market weights (opt-in)

Requested explicitly, never the default, and never silently substituted for
cost weights.

Mode M fetches a current price per position, following the `RULES.md` rule 4
hierarchy and stopping at the highest rank that answers:

1. Regulatory filings and KID/KIID — for a fund, the issuer's published NAV
2. Issuer-published data — factsheet or daily NAV/price file
3. Data-provider APIs
4. Financial media

### M1 — Resolve a price per position

**One fetch per position, one price per position.** Resolve the instrument
by ISIN, never by ticker: tickers differ by venue, and the same fund trades
under several. Stop at the highest-ranked source that answers; do not fetch
a second source to compare unless the first is ambiguous, and if two are
fetched and disagree, report both and flag it rather than picking one
(`RULES.md` rule 4).

For a fund, the issuer's published NAV is the primary price. An exchange
price for the same fund is a different number — it carries a premium or
discount to NAV — so never mix NAV for one holding with a market quote for
another in the same column. Choose one basis for the table and state it.

Record per position, and print all of it:

| Field | Note |
|---|---|
| Price | as the source states it, no added precision |
| Currency | may differ from the table currency and from cost currency |
| As-of date | the source's own date, not the date of the fetch |
| Source | the document or endpoint, named |
| Basis | NAV or exchange quote — one basis per table |

### M2 — One as-of date for the whole table

The table's as-of is a single date, and every row in it is priced to that
date. Two ways a row can fail that, and they are handled differently:

- **Priceable, but only at a different date** — the source publishes weekly,
  or its latest is older than the table's as-of. The row is dropped to
  `Not available — priced only at [its date], table as-of is [date]`. It is
  not carried at the stale price with a footnote. A footnote is what
  last-transacted pricing was, and mixed as-of dates are exactly what Mode M
  exists to prevent; recreating them inside Mode M with better labelling is
  the same defect.
- **Not priceable at all** — `Not available — [source attempted] returned no
  data`. Never back-filled from cost basis, never carried over from a
  previous run, never estimated from a related instrument.

Both are named in `Coverage`, and both make **their pie's market weights
`Not available`** — every row of that pie, not only the unpriced one — and
with them the combined pie shares. A weight is a share of a total, and a
total with a missing position is not the pie's total: pricing two of four
ETFs and printing SPPW at 73.3% "of the ETF pie" reads as an allocation and
is a ratio between two holdings. The priced rows keep their price, as-of
date and value; only the weight is withheld. A pie whose every row is priced
to the common date prints its weights in full.

Choosing the table's as-of to be the oldest available date across positions
is permitted and must be stated; it trades freshness for completeness, and
the reader needs to know which was traded. The date must not precede the
last trade in the export: quantities are read after that trade, and pricing
them at an earlier close values shares at a price from before they were
held.

### M3 — FX is fetched, never reused

A price in a currency other than the table's needs a rate, and that rate is
**fetched, with its own source and date, and printed**. Never reuse an
`Exchange rate` from a trade row: that is the rate on the day of that trade,
which is the whole reason this mode exists. A rate whose date differs from
the table's as-of is declared as such.

### M4 — Indeterminate quantity

**Market weights obey the same rule as cost weights: with `indeterminate >
0`, they are ranges, not figures**, computed with the same bounds as cost weights
(`references/portfolio-sync-spec.md` → Step 4).
An unresolved quantity is unresolved whatever it is multiplied by, and a
fetched price does not make it known. Mode M resolves *pricing*, not
*ownership*, and the two are independent — a run can have perfect prices and
still not know whose shares they are.

### M5 — Output

Cost weights are printed alongside market weights, in their own labelled
column, so the two bases are visible together and neither is mistaken for
the other. Both are the answer to the same question — what share of the
portfolio is this — so they stay in one table rather than splitting it.

Print the per-position price, its currency and its as-of date in that table:
a market weight without its price date is the defect this mode was built to
remove, and the date has to travel with the number rather than sit in a
section the reader may not reach. The **source** of each price goes to
`SOURCES`, one row per position, with its retrieval timestamp; the table
carries the figure, not the provenance.

The single as-of date for the whole table also rides on the
`Currency / units` line of `CONTEXT`, since a reader cannot read a market
weight correctly without it.

**Mode C and the look-through require Mode M. Cost weights are not an
acceptable input to either.**

Cost basis records where money went. It is the right basis for the sync
tables, because it is uniform, reproducible and needs nothing fetched. It is
the wrong basis for exposure, and the difference is not a labelling problem
that a column header fixes.

A look-through multiplies a portfolio weight by an issuer's holdings weight
to state single-company exposure — `Apple: 15.13% of portfolio`. That
sentence is a claim about what the user is exposed to *now*. A cost weight
answers a different question: what share of contributed capital went to that
position at the time it was bought. The two diverge by the price drift since
purchase, position by position, and the drift is largest exactly where the
look-through matters most — a holding that has run up is understated by cost
weighting at the same time as its issuer weight has grown.

So a cost-weighted look-through misstates issuer exposure in a direction
that is systematic, not random, and it produces a concentration figure that
reads as measured and is not. Mode M's single as-of date is a hard
requirement for both.

If Mode M cannot price every position, the look-through is `Not available —
[positions] could not be priced to [date]` for the affected names, per
`RULES.md` rule 9. It is not computed on cost weights as a fallback, and it
is not computed on a partial set without saying which names are missing.

## What a halt is

A halt is a defined output shape, not an absence of output, and not a
licence to improvise. `RULES.md` Part IV sets the shape; this is what it
means here.

**A halt withholds exactly three things — the whole of `RESULT`:**

1. The position tables — the two pie tables and the combined table.
2. Weights, on any basis, as figures or as ranges.
3. The rewrite of `portfolio.md`. A halted run never writes.

**A halt still prints five sections:**

1. `STATUS` — the check that fired, the measured value, and the threshold
   or condition it failed against, on one line, followed by the withheld
   items.
2. `CONTEXT` — the five mandated fields. `Not available` and `Coverage`
   carry the most information precisely on a halt.
3. `METHOD` — the policies in force. The measured value that fired the
   check is a different number under each cash policy, so a halt without
   them cannot be reproduced or compared against the run that fixes it.
4. `PROOF` — the evidence the diagnostic rests on: the owner-split
   breakdown, contributing rows, shortfall rows, failed reconstructions.
   **These are diagnostics, not position tables.** A halt exists to explain
   itself, and an explanation without its evidence is an assertion.
5. `SOURCES` — what was read.

The distinction is ownership-split versus allocation. An owner-split
breakdown says *this is what the export can and cannot attribute* — it is
the finding, and under the section contract it sits in `PROOF` — on every
halt, and on a completed run whenever `PROOF` is asked for. A position table says *this is your portfolio* — it is the
conclusion the halt has declined to reach, and it is the section that goes
missing.

**Say what was withheld, not "no output".** A halt line reading `no tables
printed` above a printed breakdown is a contract contradicting itself in
public, and the reader learns to trust neither half. The correct form names
the withheld items:

```
STATUS: Halted - [check]: [measured] against [threshold].
Withheld: position tables, weights, portfolio.md rewrite.
```

`RESULT` is then absent from the output entirely. It is not printed empty,
and it is not replaced by a note standing in for it — the sections that
follow say everything a reader needs, and a placeholder where the tables
would be invites the reader to imagine them.

## Step 6 — Rewrite `portfolio.md`

Preserve the existing structure. The file keeps its headings, its section
order, its table columns and its prose. This module replaces measured values
inside the existing tables, adds measured columns beside the target one, and
stamps the date. It does not restructure, reorder or reword.

- `Last updated:` → today's date.
- `OWN_FROM:` → unchanged. This module reads that field and never writes it.
- **Pie 1 — ETFs** and **Pie 2 — Individual stocks** stay separate
  groupings, each with its own in-pie weights summing to 100%, and each with
  its measured share of the combined total. Then one combined line for the
  whole portfolio. The two pies are never merged into a single ranked table:
  they are separate allocations with separate targets, and flattening them
  discards the only structure the file has.
- Each pie table prints quantity and cost basis, and the in-pie percentage
  beside them derives from the cost-basis column as printed. No column in
  the table is computed on a basis other than the one printed next to it.
- Target and measured weights sit in adjacent columns, both labelled, and
  neither overwrites the other. Targets are a decision, not an observation,
  and are the one set of numbers in this project allowed to be unsourced.
  Measured weights are arithmetic on a dated export. Losing that distinction
  makes the file unauditable.
- Attributed income and realised result are their own labelled lines, per
  position and per pie, never netted into cost basis. Netting a dividend
  against cost basis silently changes the weighting basis of that one row.
- **Look-through** and **Watchlist** carry across unchanged. Their figures
  came from issuer holdings files, not from this export, and the default
  mode has fetched nothing. If the sync changes a direct weight the
  look-through table depends on, add one line under that table —
  `Look-through computed 2026-09-16 against direct weights this sync
  changed; stale until recomputed` — and leave its numbers alone.

Show the diff before writing. Overwriting a hand-maintained file on the
strength of a parse the user has not seen is the failure this whole module
is shaped around.

## Two things to remember

**Today's date comes from the environment, not from the export.** The last
row in the file is the last transaction, which is not the date of the sync.
Stamping the export's last date as `Last updated` makes a stale file look
fresh.

**A sync is not a review.** The user asked for the file to be updated. What
the new allocation means is a separate question they did not ask, and
`RULES.md` rules 6 and 11 land on the same answer: print the table, stop.
