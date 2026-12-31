# Decisions

Follow RULES.md.

Last updated: 2026-12-09

Policies that have been decided but are not implemented. **Nothing in this
file is read by any code, now or ever.** `scripts/t212_holdings.py` parses
`ownership.md` and `pies.md`, and every key in those two files is honoured
by the importer; a key it does not implement halts the run rather than being
skipped. This file is where a decision waits until that is true of it.

Each entry states what was decided, why, and what the script would have to
grow before the decision could move a number.

Entries headed **DECIDED** are in force already, in the reference files
they name. Those entries record the reasoning behind a rule, so it is not
lost when the rule is reworded.

## Cash consumption: pro-rata across the pooled balance

**NOT IMPLEMENTED.** The script has no cash ledger, no pooled balance and no
fourth ownership class. No run is affected by this decision.

Declared until 2026-09-20 in `ownership.md` as `CASH_CONSUMPTION: pro-rata`,
where it was read by nothing.

`CASH_CONSUMPTION` decides which pool a purchase draws on: `pro-rata`
(default), `fifo`, `mine-first` or `holder-last`. It is the largest lever in
the importer, which is why it is a declaration rather than an assumption.
`references/portfolio-sync.md` states each option's bias and the measured
sensitivity of each to the seed below: on the worked example, the user's
attributed cost basis swings 224.47 under `pro-rata` against 369.75 under
`fifo` and 594.10 under `holder-last`, as the seed moves from `unknown` to
1000.00 EUR.

Pro-rata is the choice because it is what a pooled cash account actually
does. A balance of 1000.00 of my money and 500.00 of the holder's is one
balance of 1500.00; a 630.00 purchase from it takes two thirds and one
third, because that is the composition of what was spent. No ordering is
invented, and no euro is claimed to be older than another.

### Why FIFO-on-cash was rejected

Cash is fungible and has no lots. Ordering it is therefore an invented
convention, not a fact about the money: nothing in the account records which
euro arrived first, because no euro is distinguishable from any other. A
FIFO rule over cash does not recover a hidden truth — it manufactures one and
then reports the result as a measurement.

This is the point where the cash policy and the share policy part company,
and the distinction is easy to lose. Lot FIFO over *shares* is defensible
because shares do have lots: an acquisition order exists in the account, the
export records it, and `docs/fifo-attribution.md` argues the case and gives
the bound. None of that argument transfers to cash. Reusing the word FIFO
across both would suggest the same standing for two rules with nothing in
common beyond a name, and that is precisely the kind of borrowed authority
this project is supposed to refuse.

The measured cost is the second reason. Cash FIFO dates any declared seed at
the cutoff and so always draws it first, biasing toward the holder, and it
carries the largest seed sensitivity of the three non-degenerate options. On
the worked example in `references/portfolio-sync.md` it moves a position
from 3.0000 shares to 0.6190 — 38.6% of the portfolio to 13.0% — on shares
bought seven months after the cutoff, on the strength of one estimated
figure.

`mine-first` was rejected for the opposite reason. Its zero sensitivity to
the seed is not robustness: it is insensitive because it refuses to let
holder cash fund anything until mine is gone, which is the same fact as its
maximal bias toward me. Insensitivity earned by ignoring the input is not a
virtue.

## HOLDER_CASH_AT_OWN_FROM: unknown

**NOT IMPLEMENTED.** The script has no cash ledger, no pooled balance and no
fourth ownership class. Declaring a figure here would change nothing.

Declared until 2026-09-20 in `ownership.md` as
`HOLDER_CASH_AT_OWN_FROM: unknown`, where it was read by nothing.

The field was to carry the account holder's uninvested cash balance on the
cutoff date. The export is a window of transactions, not a statement, so it
does not contain an opening balance — this field is where that figure would
be declared if I ever obtain it from a statement, and it would be dated and
sourced like any other number when I do.

It is `unknown` because I do not have it. `unknown` is a valid value and is
the default, and it seeds nothing: a purchase that exhausts every inflow the
export accounts for then draws on cash of unknown ownership, and its shares
are classed `indeterminate` rather than attributed to either side.

A declared figure would seed the holder pool at the cutoff date. It narrows
the indeterminate class, and it moves shares toward the holder — by how much
depends entirely on the cash consumption policy above. Under `fifo` the seed
is the oldest cash in the ledger and so is drawn first, which is the most
aggressive reading; under `pro-rata` it is drawn only in proportion to its
share of the balance. Declaring a balance never moves shares toward me under
any of the four policies, which is worth stating plainly: obtaining this
number can only reduce what I claim.

## INDETERMINATE_HALT_ABOVE: 5%

**NOT IMPLEMENTED.** The script has no cash ledger, no pooled balance and no
fourth ownership class, so there is no indeterminate quantity to measure and
no threshold that could fire.

Declared until 2026-09-20 in `ownership.md` as
`INDETERMINATE_HALT_ABOVE: 5%`, where it was read by nothing.

The threshold is the share of my maximum claim — `indeterminate ÷ (mine +
indeterminate)`, by cost — beyond which a run should refuse to print
attributed weights at all. Above 5%, the tables stop being worth reading:
a weight built on a denominator that is more than a twentieth unallocated
describes the arithmetic rather than the portfolio, and a reader cannot tell
the two apart from the figure alone. Refusing to print is the honest
response; a footnote on a printed number is not, because the number will be
read and the footnote will not.

It is a judgement about when a report stops being worth reading, not a
measurement. Like the target weights in `pies.md`, it is allowed to be
unsourced because it is a decision.

### What the indeterminate class was to cover

Shares whose purchase cannot be traced to either owner's cash. The cash
provenance ledger was to hold two pools, mine and the holder's, credited by
the inflows the export records from the cutoff onward. A purchase draws from
those pools under the policy above. A purchase that exhausts them both draws
on money the export does not account for — deposits before the window,
interest, or the holder's opening balance while it stays `unknown` — and the
shares it bought belong to neither side on the evidence available.

`indeterminate` is the class for exactly those shares. It is a fourth
ownership state alongside the three the script has today (`mine`,
`spans_cutoff`, `pre_cutoff_only`), and it differs from `spans_cutoff` in
what is unknown: `spans_cutoff` is a position whose *opening* predates the
cutoff, while `indeterminate` is a position opened after it whose *funding*
cannot be attributed. Both are gaps, but they are different gaps, and
collapsing them would hide which one a given figure suffers from.

## Corporate actions: no discontinuity detector

**NOT IMPLEMENTED.** The script has no model of corporate actions and no
check that reads a share movement against the position it moves. No run is
affected. Nothing is declared for it anywhere, and nothing should be: this
is a missing check rather than a deferred policy, and a key in `ownership.md`
that the importer does not implement halts the run.

A detector would cover the events a Trading 212 export does not record as
rows of their own: splits, reverse splits, consolidations, share-class
conversions, in-specie transfers in or out, and the ticker or ISIN changes
that follow them. Each moves the share count without a buy or a sell behind
it, so the quantity in the export steps against nothing — and every figure
derived from quantity, net position and FIFO attribution and cost weights
alike, is wrong from that row onward by the ratio of the event.

The concrete case that escapes is a 2:1 split on a holding of 1 share,
recorded by the broker as a buy of 1. Net quantity goes from 1 to 2, which
is exactly what those rows would mean if a share had been bought: the
position stays positive, the running total stays consistent, and no check
has anything to object to. The extra share then enters the weights as though
it were funded, and FIFO dates it at the row's own timestamp, so it counts
as mine even where the split acted on a lot inherited before the cutoff. The
report says 2 shares, which is true, and attributes both to me, which is
not, and prints no marker distinguishing that figure from a measured one.

What exists today is narrower and is not a substitute.
`check_no_negative_quantity` halts when a position nets below zero, which
catches the loud half of this class: `tests/fixtures/quantity_discontinuity.csv`
sells 10 shares of a 1-share position and halts there, naming that check.
But that is a halt on a consequence, not a detection of a cause. It fires
only when an unrecorded event removes more shares than the export accounts
for. An event that leaves net quantity positive — which every forward split
does — passes in silence, and the test that covers the fixture asserts the
check by name precisely so the difference stays visible.

Before the gap could close, the script would need a per-instrument
continuity check — each trade row read against the position standing before
it, flagging a step no row explains — and a declared way to record an event
and its ratio once identified. Without the second half the first halts on
every legitimate transfer in, and a check that cries wolf on ordinary
activity gets switched off, which is worse than the gap it was meant to
close.

## Cost weights across BGN and EUR: restated at the declared fixed rate

**DECIDED 2026-09-28, superseding the refusal of 2026-09-25 below.** The
account owner declared the rate. `ownership.md` now carries
`Fixed rate: 1 EUR = 1.95583 BGN (Council Regulation (EU) 2025/1409 of
8 July 2025, <EUR-Lex URL>)` in its policy block, and
`scripts/t212_holdings.py` honours it: when the surviving lots are costed in
both BGN and EUR, each BGN amount is divided by 1.95583 and the weights are
taken in EUR.

Why this is not the "remembered rate" rule 3 forbids: the BGN/EUR rate is
not an observation. It was the currency-board peg from 1999 and became the
irrevocable conversion rate when Bulgaria joined the euro on 2026-01-01, so
there is no date on which a different rate was the right one for these lots.
A floating rate — USD/EUR for Mode M prices, say — still has to be fetched
with its date, and this key is not the place for it.

What the output owes the reader, and the tests assert:

- the original per-currency `Cost basis` stays in the table, with a
  `Cost basis (EUR)` column beside it that the weights are taken from;
- `CONTEXT` `Currency/units` names the rate and the file that declares it,
  `METHOD` repeats it with its source, and `SOURCES` carries the regulation
  as a row with its URL;
- `PROOF` restates every BGN amount (`41.30 BGN / 1.95583 = 21.12 EUR`) and
  re-adds the EUR column as printed;
- the grammar is strict — `1 EUR = <rate> <CCY> (<source>)`, source
  required — and a malformed value halts at its line;
- a currency the declared rate does not join is still refused, with the
  weights `Not available` and the uncovered currency named;
- a single-currency book never touches the rate.

### Superseded: Not available, no rate declared

**DECIDED 2026-09-25.** `scripts/t212_holdings.py` weights positions on cost
basis — each surviving lot's remaining quantity × its unit cost, FIFO — as
`references/portfolio-sync.md` Step 4 specifies. It replaces the
`Value (last px)` column and the `Actual` and `Drift` columns built on it,
which the spec had already retired and the engine had kept printing: a
last-transacted price dates every row differently, and a drift-from-target
reading is the commentary the module is forbidden to make.

This account's 2025 lots settled in BGN and later lots in EUR. A cost basis
spanning both cannot be summed without a rate, and the module fetches none,
so while a BGN lot survives the weights print `Not available — cost bases
denominated in BGN, EUR, no rate fetched`, with each position's cost shown
per currency. They print in full once every surviving lot is in one
currency; the real-export test asserts whichever of the two holds.

The BGN is fixed to the EUR at 1.95583, so a declared conversion would be
defensible. It is not declared here, deliberately: a rate belongs in a
policy block with its source and date, and adding one is a decision for the
account owner, not a default the engine should assume. Until one is
declared, the refusal is correct behaviour, not a gap.

## Market-wide and Mode B after the live tests of 2026-09-27

**DECIDED 2026-09-27.** In force in `references/market-context.md`,
`references/etf-brief.md`, `RULES.md` v7 and `SKILL.md`. Nothing here is
read by code; `tests/contract.py` checks the parts a parser can check.

Five live runs on 2026-09-27, across Market-wide and Mode B, routed
correctly and got the arithmetic right. They also surfaced ten defects, and
each decision below answers one of them. The runs' text is not reproduced
here, and nothing below quotes it (rule 15); the defects are described as
the fix request stated them.

### 1. Contribution is opt-in

The Contribution table printed empty in the live runs, on requests that
had not asked for it. It now runs only when the request asks what moved
an index ("which stocks drove the S&P"), the same pattern as
`portfolio-sync.md` → Mode M: explicit, never the default, and `METHOD`
says `Contribution: on (requested)` or `off (not requested)` on every run.
The formula and the 0.10pp threshold are unchanged.

A request that names no index ("which stocks drove the market") runs the
table for each index in the default set, because the scope rule (5) gives
the default set whenever no index is named.

### 2. Sectors are the provider's own sector indexes

The GICS sector table printed empty in the live runs, and the rule
forbade relabelling any other breakdown as GICS. It is replaced by sector
index closes the providers publish themselves — the S&P 500 sector indices
and the STOXX Europe 600 supersector indices — each an index with its own
closes, so its period % is computed from its own base and end close and
prints in the same Performance row as the Indexes table. The scheme is
printed only as the provider names it, and it moves from a column to a
`METHOD` line because the Performance row format has no column for it.

A sector named without a parent ("how's tech done") is matched to both
providers' sector indexes by the providers' own index names, and `METHOD`
names each match. A phrase no provider index name matches is asked about,
because mapping everyday words to a classification is a judgement.

### 3. Breadth is removed

The advancer and decliner table printed empty in the live runs. It is
removed
from Market-wide, and `Coverage` now counts indexes, sector indexes and
rates & FX rows.

### 4. Times are exact or absent

`Data as of` printed `13:1x EEST` in five of five runs: a time that was
never recorded, printed in the shape of one that was. Every time printed is
now an exact `HH:MM` with zone or is left off in favour of the date. This is
a `RULES.md` Part IV rule, not a Market-wide one, because the failure does
not depend on the module, and it has a self-check line.

### 5. Mode B source ladder, per field

Both methodology PDFs failed to read. Index facts now walk a ladder per
field — methodology PDF, then the provider's HTML methodology or index page,
then the factsheet's Quick Facts — so an unreadable PDF sends each field
down a rung instead of leaving the table empty. Each row names the document
it came from in a `Source` column, and a field from a document over 12
months old flags `stale` on its own row, because one note for the whole
brief hid which fields were old. The `Stale` column follows the usual
suppression rule.

### 6. The tracked-version field leaves Mode B

The Index facts field for which return version funds track was
`Not available` in every run, and has to be: it can be answered only from
fund documents, and Mode B uses provider documents only. Mode B now lists
the return versions the provider publishes. The fund's tracked version is
stated in Mode A, from the KID, where the Mandate field now says so
explicitly.

### 7. Scope: named indexes only

A request that names one or more indexes reports only those, and `METHOD`
says `Scope: named indexes only`. The full default set, the sector indexes
and Rates & FX run only when no index is named ("the market", "markets").
Under the named scope the Sectors and Rates & FX tables do not print at all;
`METHOD` names them under `Tables not run`, so a table left out by scope is
distinguishable from one a module forgot. This differs from Mode C, which
prints all five tables on a set of one: Mode C's tables answer one question
about one set, while Market-wide's answer different questions, and the
user asked only one.

Named sector indexes, or a named index's sectors, count as named indexes:
they bring the Sectors table back for that parent only. An index outside
the default set ("FTSE 100") prints when named — the rule removes rows the
user did not ask for and never adds any.

### 8. Variant and currency on every index row

The Instrument cell states variant and currency: `MSCI World (price, USD)`.
A source that does not state the variant gives `variant not stated`, listed
in `Not available`. Two sources more than 0.5% apart on the same date and
variant are a conflict: `PROOF` prints both with the gap, marked
`CONFLICT`, and the row's Level and Period % print `Not available — sources
conflict`. Withholding the row was chosen over printing the higher-ranked
figure. Rule 4 permits neither silent choice, and a figure in `RESULT` with
its conflict only in `PROOF` would be read without the conflict. The gap is
measured against the higher-ranked source.

### 9. Mode B mixed dates

The dated factsheet wins for every table it covers. An undated live list
may add only depth the factsheet lacks, and does so as **its own table**,
headed `(undated)`, never as rows merged into a dated table. Mixing the two
would give one table two as-of dates, one of them unknown, and would invite
splitting the factsheet's `Other` line with undated figures. An undated
table is summed on its own in `PROOF` and reconciled against nothing dated.
`METHOD` names which table came from which document.

### 10. Nothing outside the six sections

A run printed a loose note after `SOURCES`. `RULES.md` Part IV now says
nothing prints outside the six sections, such notes go in `METHOD`, and the
self-check carries it. One exception is kept: Mode A's subject line above
`STATUS`, which its reference specifies as identity and which carries no
note. Removing it was out of scope for this fix and would take away the
share class from the first line a reader sees. `SKILL.md`'s instruction to
flag a stale `portfolio.md` "at the top of the output" was text outside the
sections under the new rule, and it now rides on `CONTEXT` → `Latest
period`.

### 11. Base dates and single sources in PROOF

`PROOF` prints one line per row of every table, Rates & FX included, with
the base date on each and the sources of each close in brackets. A close
confirmed by only one source ends the row `single source`, never `PASS`.
The rule applies to the **end** close as well as the base close. The fix
request named the base close, but the period % depends on both, and a
`PASS` over an unconfirmed end close makes the same unsupported claim.

### 12. Reused fetches

A close fetched earlier in the session may be reused only if no new session
has closed on that instrument's exchange since. `METHOD` names each reused
figure and its fetch time. A reused figure keeps its original retrieval
timestamp in `SOURCES`. When the fetch time is not known to the minute, the
figure is re-fetched, because the reuse note would otherwise need exactly
the placeholder time that decision 4 forbids.

### Left open

The contribution formula measures a constituent's share of the index's
**session** move. A request over a period ("which stocks drove the S&P this
week") needs a rule for which weight date and which move to use across
several sessions. No such rule is decided here. Until one is, the table
keeps its session definition: over a longer period it covers the period's
last session only, and `METHOD` says so.

## Follow-ups to 8a94eba: conflicts, multi-day contribution, run journal

**DECIDED 2026-09-27.** In force in `references/market-context.md` and
`references/run-journal.md`. These amend decision 8 and the open item of
the entry above. Neither is edited: the reasoning there is what was decided
at the time.

### Conflicts are within one instrument

Decision 8 compared any two sources "on the same date and variant". It
also noted that a gap over 0.5% between two closes of "the same" index is
usually two variants, and left that as an observation instead of a rule.
It is now a rule. Closes are compared, for confirmation or for conflict,
only when both are for the same index, variant, currency and session. A
price close against a net total return close is two instruments. The figure
that is not the row's variant is not a source for that row: it neither
confirms the row nor conflicts with it. A source that does not state its
variant cannot be matched, so it cannot confirm either. That can leave a
row `single source` where it would otherwise have been `PASS`, and that is
the honest result.

A row withheld from `RESULT` on a conflict is not withheld from the output.
`PROOF` prints both figures, each as `date figure (variant, currency)
[source]`, and the gap. Rule 5 requires every figure to be declared with
its date. A conflict whose figures appear nowhere cannot be told apart from
a failed fetch. The per-figure variant tag is what lets `tests/contract.py`
check that the two figures were the same instrument.

### Multi-day contribution is flagged in CONTEXT

The open item above stays open: no rule attributes a multi-session move.
Until one is decided, a Contribution table over a period longer than one
session covers the last session only. Saying so in `METHOD` was not
enough. A reader who stops at `CONTEXT` sees a table under a week-long
`Latest period` and reads it as the week's attribution. `CONTEXT` →
`Not available` now carries `contribution for multi-day periods; last
session shown`. It rides on `Not available` and not on `Latest period`:
the missing figure is a multi-day attribution, while the period itself is
correctly bounded.

### Run journal: five CONTEXT fields

`references/run-journal.md` still told the journal to copy "all six
fields" of `CONTEXT`, two versions after v5 reduced them to five. It now
says five. The stale-reference test in `tests/test_market_contract.py`
fails on "six fields" in any reference, `SKILL.md` or `RULES.md`, so the
count cannot drift again unnoticed. `references/portfolio-sync.md`'s "on
top of Part IV's six" referred to the same count and now reads "Part IV's
own".

## From the first v7 live run: variant convention, SOURCES links, Period % cells

**DECIDED 2026-09-27.** In force in `references/market-context.md` and
`RULES.md` v8. This entry follows the first live run under v7 (S&P 500
since Monday). That run's text is not quoted here (rule 15).

### Headline convention for unlabelled levels

This amends the entry above, which said a source that states no variant
cannot confirm a close. For S&P 500, Dow Jones Industrial Average, Nasdaq
Composite and STOXX Europe 600, the level quoted without qualification is
the price index, and treating every unlabelled quote as unmatched turned
ordinary confirmations into `single source`. For those four, a source
quoting a headline level without naming a variant now counts as the price
version, for confirmation and for conflict. Only a source that explicitly
states net or total return is a different instrument.

MSCI keeps the strict rule. Its price and net levels are both widely quoted
without a label, so an unlabelled MSCI level could be either. The
convention names the four and nothing else: their sector indexes and any
named index outside the default set ("FTSE 100") stay strict. Extending it
to another index is a decision to add to this list, not a judgement made
during a run.

Three limits keep the convention visible:

- **It settles confirmation only.** The Instrument cell still states the
  variant a source actually named, and reads `variant not stated` when none
  did. The convention decides whether two figures are the same
  instrument. It does not decide what a source said.
- **It is marked where it was used.** A source it matched carries
  `(variant not stated)` in its `PROOF` source list, so a reader can see
  which `PASS` rests on the convention, and `METHOD` has a `Variant rule`
  line.
- **It confirms price only.** On a net or gross row an unlabelled headline
  level is still the price index, so it matches nothing there.

### URLs live on SOURCES rows

The run printed its links as a separate list after `SOURCES`. Each
`SOURCES` row now carries its own URL, and nothing follows the section.
`RULES.md` Part IV's outside-sections rule names the trailing link list
explicitly. A separate list duplicates the section without the dates, and
a link that is not on the row with its publication and retrieval dates
cannot be matched back to them. A local file carries its name or path in
place of a URL. The importer prints file names, which satisfies this as
written.

### Period % cells are bare signed numbers

The cell prints `+1.21`, `-0.40`, or `0.00` for no move. It carries no `%`
sign, because the `Period %` header carries the unit. Positive moves are
signed so that a column of moves reads the same way down its length. Zero
is unsigned, because it has no direction. Withheld cells still read
`Not available — …` and are not numbers.

## Sector and STOXX closes: a reachability table, a staleness check

**DECIDED 2026-09-28.** In force in `references/market-context.md` →
Where the closes come from. Nothing here is read by code.

The live runs of 2026-09-27 printed every S&P 500 sector and STOXX 600
supersector row `Not available`: the S&P DJI pages load their data by
script, and nothing else had been tried. A source check on 2026-09-28 found
that `stoxx.com/index/<symbol>/` (without `www`) serves every supersector
page, and Investing.com history pages serve both families — the STOXX ones
with `PR` in the name, the S&P ones with no variant stated, so those rows
fall under the strict rule and print `single source`. That is a weaker row
than a checked one, and a better one than `Not available` when the close
exists.

Investing.com also served snapshots up to thirteen days old, so the module
now requires the page's latest row to be the latest complete session before
it supplies an end close. The ~0.5% STOXX 600 gap of 2026-09-27 came from
comparing a close backed out of `last − change` with a fetched one; backed-out
closes are now named as derived and never compared.

### Amended 2026-09-28, after the first live sector run

The live run the same evening read both providers' own data through the
built-in browser on the user's computer: the S&P DJI index-data endpoint
(variant and currency stated per index) and the daily series behind each
`stoxx.com/index/<symbol>/` page. Those are rank-1 sources and now head the
table; Investing.com is the fallback when the computer is not reachable.
Where both were read they agreed exactly (S&P 500 IT 7074.89 / 7295.25,
STOXX 600 Banks 424.64).

The run reported `19 of 20` STOXX supersectors. It had found all of them:
STOXX still calculates the legacy supersector indexes on the pre-2019 ICB
names — 19, `SX…P` — beside the ICB 2019 set of 20, and every index page,
legacy included, carries the "20 Supersectors" boilerplate. The module now
names the family, defaults to the legacy 19, and counts coverage against
the family's own total. It also stops calling a post-close, pre-publication
point `in progress`, and requires the whole URL on every `SOURCES` row —
the run had written `…?indexId=` and `[a|b|c]` patterns in their place.

## PROOF on request

**DECIDED 2026-09-28.** In force in `RULES.md` v9 and every module
reference; `scripts/t212_holdings.py` takes `--proof`.

The user reads `RESULT` and does not use `PROOF` on a completed run, and
said so. A section printed on every run that its reader skips is length
without a reader, so it now prints on request and on every halt — a halt
is the one output whose answer is its working.

What stays unconditional is the checking. Every validation runs every time
and a failing one halts exactly as before; `--proof` changes what prints,
not what is verified, and a test asserts that the other five sections are
byte-identical with and without it. The three things `PROOF` used to be the
only home for, and that a reader needs whether or not they asked for the
working — a conflict's two figures, which rows rest on one source, and any
fallback or stale source — move to `METHOD` on a run without `PROOF`. A
figure withheld for a conflict with its evidence hidden would be the
undeclared data rule 5 exists to prevent.

### Amended again 2026-09-28: the ICB 2019 twenty are the default

**DECIDED 2026-09-28, by the user, superseding the legacy-19 default
above.** A second live run found all twenty current supersector indexes
through STOXX's own index search, including the four with new symbols
(`S600FOP`, `S600ENP`, `S600CPP`, `S600PDP`). The "legacy 19" of the v9
run was not a clean older scheme either: sixteen of its indexes are the
current ones, and three (`SX3P`, `SXEP`, `SXQP`) are the indexes STOXX still
publishes under pre-2019 names. The twenty are now written into
`market-context.md` with their symbols; the three old-name indexes print
only when named. The same pass made Investing.com's `PR` history a second
source that confirms STOXX closes, stopped Coverage counting tables that
did not run (`0 of 0`), and required each `SOURCES` row to carry its own
dates rather than inherit them from a heading.

## Full account history, and what the importer prints of it

**DECIDED 2026-09-28.** A one-year export ended one position's history
mid-stream: an inherited lot was sold soon after the cutoff, the window saw
more sold than bought, and that position's quantity was a floor — which
turned every other weight into an upper bound. The user added exports back
to the account's first trade. FIFO now settles every cutoff-spanning
position exactly: that one with no floor, and three others at zero shares
of the user's.

Three output changes follow from the wider window:

- A spanning position FIFO settles at exactly zero is **known**, not a gap.
  It no longer prints under `Not available` as an unknown owner split, and
  the `METHOD` line claiming every weight is larger than its share of the
  account no longer fires for it — that claim was false, since those
  positions hold nothing of the user's. It gets its own `METHOD` line.
- The **Pre-cutoff only** table — the account holder's instruments, dozens of
  them over the full history — moves from `RESULT` to `PROOF`. It answers
  no question the user asks; its count stays on `Coverage` and a `METHOD`
  line says where it is.
- The **cash-flow table** lists only instruments with activity on or after
  the cutoff, instead of a row of zeros for each of those.

The report shrank to under a third of its length on the full history, with nothing
the user's weights depend on removed. `ownership.md`'s evidence column was
rewritten against the full history.

## ETF prices: the listing from the export, and a route per listing

**DECIDED 2026-09-28.** In force in `references/etf-brief.md` → Where fund
prices come from, and `SKILL.md`.

A Mode C run printed every held ETF's Performance row `Not available`:
Yahoo Finance returned 404s and stale pages for the four UCITS lines, and
the run had resolved MEUD to Euronext Paris when the export prices it in
GBX on London. A source check the same evening, through the built-in
browser, found a working route for each listing's latest close:
Deutsche Börse's dated Xetra history for SPPW (confirmed by SSGA's own
closing price, 47.17 on 2026-09-25), and the LSE's instrument data —
last close with its date, and the exchange's previous reference price —
for VUSA, EIMI and MEUD. Vanguard publishes VUSA's full price history.

Longer periods for EIMI and MEUD are left open rather than filled: the
only series found for them, justETF's, states no venue, converts
currencies on request and was up to ~0.5% off Xetra closes, so it is
recorded as not a close. An issuer NAV history is the candidate, printed
as a NAV row if used.

Two routing and format fixes ride along. An attached Trading 212 export is
always read, whatever the question (a "what do I own?" run with exports
went to Mode C alone). And `STATUS` opens every output while a next-step
offer is a `METHOD` line, after live runs opened at `CONTEXT` and printed a
question below `SOURCES`.

### Amended 2026-09-28: exchange first, Yahoo's chart data to confirm

A second Mode C run filled all four Performance rows from Yahoo's chart
data (`query1.finance.yahoo.com/v8/finance/chart/…`, through the built-in
browser), skipping the exchange routes above. Checked against them the same
evening, Yahoo's figures matched to the last digit — SPPW on seven Xetra
sessions, EIMI, MEUD and VUSA on the LSE's and Vanguard's closes. So the
chart data is kept, as the confirming source behind each exchange, and as
the only dated history for EIMI and MEUD, which closes the gap left open
above. The same check showed the Deutsche Börse overview's
`Schlusspreis des letzten Handelstages` is the latest session's close, not
a figure that fails to reconcile; the earlier note said otherwise and is
corrected. That run also took VUSA's and MEUD's facts from justETF where
the previous run had read the factsheets, printing VUSA's AUM as a
different measure in a different currency; factsheets now come first and
AUM names what it measures.

## Distributions inside the period

A distributing fund's price falls by the payout on its ex-date, and
`Period %` printed that fall as a move. VUSA, the one distributing fund
held, pays quarterly (ex-date in the third week of March, June, September,
December), so any period that crosses one understated it by about 0.2 pp —
and "last month" or "YTD" always does. The stocks pay too.

`Period %` stays the price move, because that is what the listing's closes
say and what every other row prints. Beside it, only when some row's period
holds an ex-date, `Incl. dist %` adds the distribution back, and a
`METHOD` line names the ex-date and amount. Rejected: replacing `Period %`
with a total-return figure (the column would then mean two things across
rows), and a METHOD line alone (the table would still read as a loss).

Issuer first for dates and amounts. Yahoo's `&events=div` confirms the date
and supplies the amount in the listing's currency, which the issuer does
not when it declares in another (VUSA: USD declared, GBP traded). Two
things the 2026-09-28 run took as evidence are ruled out: the LSE's `XD`
flag, which was still up eleven days after VUSA's ex-date, and third-party
dividend tables, one of which had a quarter's amount wrong against
Vanguard's.

## Without the computer, the run goes on and the closes stay empty

On 2026-09-29 a session that could not reach the user's computer answered
"how did my ETFs do since 2026-09-16?" outside the skill. It priced all four
funds from their Xetra EUR listings through an aggregator, measured from
the wrong base close, and left VUSA's distribution as a maybe. Against the
held listings the same period read EIMI +1.56 where it printed +3.15, and
MEUD +1.05 where it printed +0.30 — right-looking numbers for instruments
the user does not own.

The skill's files travel with it, so the computer's absence is a missing
route, not a missing skill. The rows the browser would have filled print
`Not available`, the rest of Mode C runs, and `METHOD` says what to reopen.
No cloud-reachable page was found that carries the held listings' closes,
so there is no fallback to name.

The same check found two gaps in Yahoo's chart data — a `null` for a
completed session and an intraday row for the open one — and that the
LSE endpoint works when fetched from a page on the LSE's own site. The end
close now comes from the exchange; Yahoo confirms where it has a number.

## Stocks table in Mode C: earnings dates and newest filings

**DECIDED 2026-10-01.** In force in `references/portfolio-view.md` → Stocks table, checked by `tests/contract.py` → `stocks_table_problems` and
`tests/test_stocks_table.py`.

Mode C's Performance table already prints a row for each stock in the set,
and the earnings calendar already existed in `references/market-context.md`,
but neither answered "what is about to happen to the stocks I own, and what
have they filed". Mode C gains a sixth table, one row per individual stock in
the set: next earnings date, latest 10-K or 10-Q, and the 8-Ks filed in the
last 30 days.

- **A sixth table, not more columns on Performance.** Performance is a
  question about price (Part IV: one table per question). Dates and filings
  are a different question with different sources.
- **Company-announced earnings dates only.** A date only a data provider
  shows is `Not available — not confirmed by the company`; a date inferred
  from last year's pattern is a forecast (rule 8). A date before `Data as of`
  is the last report, so it is never printed as the next.
- **Newest filings, facts only.** Form, period and filing date for the latest
  periodic report, and a count with dates for 8-Ks. Item numbers and what an
  8-K announces are left in the filing: summarising them is the causal story
  rule 7 forbids, and a count cannot be wrong in that way. Figure deltas
  (revenue, EPS against the prior period) and insider transactions were
  offered and not chosen; either can be a later column or table.
- **A fixed 30-day window, not "since the last run".** "Since last run" makes
  the table depend on the journal and not reproducible from the data date.
- **A set with no stocks prints `none`**, like the overlap tables, so a reader
  can tell the table ran. `Coverage` never counts it then.
- **The CIK is resolved from the ticker through SEC's own ticker file and the
  entity name must match `portfolio.md`.** No CIK or ISIN is written into the
  spec from memory; the run fetches it and prints the match in `PROOF`.

**Checked live 2026-10-01.** EDGAR's submissions record answers only from a
browser tab on `data.sec.gov`; both shells are refused at the proxy, and
WebFetch summarised the JSON wrongly (a Form 4 offered as the latest periodic
report), so it is ruled out as a route. All three company pages loaded and none
had announced its next date. The route table is in
`references/portfolio-view.md` → Stocks table.

## STATUS is `Complete.` alone; the Stocks table names its METHOD lines

The first live Mode C run with the Stocks table (2026-10-03) filled every
table, with two contract slips that no check caught.

- **A tally on the STATUS line.** It printed `STATUS: Complete - 4 of 6
  Performance rows rest on a single source…` over a Performance table of seven
  rows. The tally was already on METHOD's `Confirmation:` line, correctly; the
  copy on STATUS disagreed with it. RULES.md Part IV now says `Complete.` is
  the whole line, and `contract.status_problems` holds it there. A halt line
  may still wrap, as RULES.md's own example does.
- **The parser missed the one-line form.** `split_sections` matched only a
  bare `STATUS` header, so `STATUS: …` on one line — a form RULES.md allows —
  fell outside every section and nothing looked at it. Both forms now parse.
- **`8-K window:` in METHOD.** The `Stocks window:` and `Earnings dates:`
  labels were listed only in Mode A's METHOD template, so the run fell back
  to the PROOF check's name. The Stocks table section now prints both lines
  as `stocks_table_problems` reads them.

## Holdnote checks its own draft; overlap rules tightened

The second live Mode C run of 2026-10-03 passed STATUS and still broke the
contract in four places, one of them a wrong fact.

- **MEUD · EIMI printed `disjoint`.** The spec said a developed and an
  emerging index never intersect. That holds inside one provider's
  classification only: the STOXX Europe 600 includes Poland, which MSCI
  classifies as emerging. Across providers the country lists decide, and a
  list not fetched makes the row `Not available`. The run before had it right
  for that reason. `structural_problems` checks the wording.
- **Fund facts came from WebFetch summaries.** Two runs were given two
  different, unprinted SPDR top-10 totals. Factsheet figures now come from the
  PDF's text only, as EDGAR's do.
- **Shared weight had no definition**, so one run printed one figure and the
  next printed one per fund. It is now one figure: the sum of the smaller
  weight in each shared name. `holdings_problems` checks it.
- **The METHOD labels were missed again** with the spec naming them. The
  checks existed but only the tests ran them. SKILL.md now has the run write
  its draft to a file and run `scripts/check_output.py` on it, fixing what it
  lists before printing. `contract.py` ships in the zip as
  `scripts/contract.py`; `scripts/build_zip.py` holds the file list, which
  until now lived only in one-off build commands.

**Follow-up, same evening.** The third live run carried none of the rules
above, and no `Self-check:` line, most likely an older zip still installed;
nothing in an output said which build made it. Each zip now carries a `BUILD`
file (commit hash and date, written by `build_zip.py`), and `METHOD` opens with
`Build:` and that text; the checker requires the line. The same run joined its
pairs with `×`, which `structural_problems` did not split on, so the check
missed three wrong `disjoint` rows. It reads `×` now.

## MSCI country lists come from the factsheet footnote

The 2026-10-03 scheduled test run printed VUSA · EIMI and MEUD · EIMI as
`Not available` with `MSCI Emerging Markets IMI country list not fetched`,
though the browser was up. The spec said a missing list makes the row
`Not available` but never said where the list comes from, and the country
weights on a factsheet stop at the top five and `Other`.

- **Source.** MSCI's index factsheets carry the full list in a footnote
  (`* EM countries include: …`, `* DM countries include: …`). The EM IMI
  net factsheet 404s; the gross one (dated SEP 30, 2026) carries the same
  list, which belongs to the index, not the return variant. Read in the
  built-in browser with pdf.js; msci.com refuses both shells. Checked
  2026-10-05: 24 EM countries (United States not among them, Poland among
  them), 23 DM countries.
- **What it settles.** VUSA · EIMI is `disjoint` (the United States is not
  in MSCI EM's list); MEUD · EIMI is `overlapping` (Poland is in both).
- **Check.** A Structural `Not available` must say `(browser route down)`
  or which document returned which status. `structural_problems` flags any
  other wording; the saved 2026-10-03 brief now fails the self-check on
  exactly those two rows.

## Allocation table: market weight vs target, numbers only

Mode C now prints an Allocation table: each pie holding's value in EUR at
the brief's own closes, its market weight, its `pies.md` target, and
`Diff (pp)` = Weight − Target. The look-through takes its weights from it,
so it is computed instead of `Not available`.

- **Reverses part of the 2026-09-25 decision.** That decision dropped the
  `Actual` and `Drift` columns for two reasons. The first, last-transacted
  pricing that dated every row differently, still holds and is why the
  table prices every holding at one close date with ECB rates for that same
  date. The second called any drift-from-target reading commentary. The
  user chose (2026-10-05) to see the difference as a number: a signed figure in
  pp is arithmetic; a word about it ("overweight", "rebalance") is still
  forbidden, and `allocation_problems` checks the column.
- **One engine for quantities.** `scripts/market_weights.py` imports
  `t212_holdings` rather than re-reading the CSVs, so the cutoff and FIFO
  split are the sync's. It fetches nothing: closes and ECB rates come in a
  JSON the run writes from what it already fetched. It runs in the repo
  through the device shell; the ECB is reachable only from the built-in
  browser (both shells refused, checked 2026-10-05).
- **Quantities are as of the last export.** A user who buys manually gets
  a table as current as their last T212 export; `METHOD` names the last
  trade the exports contain.

## Whole-skill review, 2026-10-05

A read of every module after the Allocation table landed. The code was clean
(pyflakes, 314 tests); the defects were in the spec, where newer rules had not
reached older text.

- **Look-through still asked the user for weights.** Mode C told a run to ask
  for portfolio weights and to say "not computed" when none were given. Its
  weights are now Allocation's `Weight (market)`; a named set still asks.
  `lookthrough_problems` checks each Total against its cells and that no
  `via <fund>` cell exceeds that fund's own weight.
- **Allocation's as-of was the Performance end, always.** That date can lack
  a close (Monday evening, Nasdaq still open) or ECB rates (TARGET
  holidays). It is now the latest date with all closes and the rates; the
  2026-10-05 live run already did this unprompted.
- **stock-brief had no EDGAR route rule.** The browser-only rule and the
  WebFetch Form-4 misread lived only in etf-brief's Stocks table, so a stock
  brief could still WebFetch `data.sec.gov`. stock-brief now carries it.
- **"No target language" in RULES' checklist** meant price targets. With a
  `Target` column from `pies.md` in every Mode C run it read as a ban on the
  user's own allocation; the line now says price-target.
- **SKILL.md called portfolio.md "holdings and weights".** They are targets.
  portfolio.md's own 2026-09-16 look-through, computed on targets, is marked
  superseded rather than deleted (it is the record of that day).
- **The scheduled run logged outside the journal's rules**: bare output,
  `*-weekly-brief.md`, written over any same-day file. It now appends a
  run-journal entry to `log/<date>-etf-brief.md`. The two earlier files stay.

## Full holdings files for overlap and look-through, 2026-10-09

Holdings overlap and look-through ran on factsheet top 10s, so both were
floors: MEUD · EIMI read `0` although MEUD holds the Polish and Greek banks
EIMI holds, and a company outside a fund's top 10 vanished from the
look-through.

- **`scripts/fund_holdings.py` reads every row.** SSGA's daily xlsx (1,263
  rows on 2026-10-08), Amundi's product API (614), iShares' UK CSV (~3,000)
  and Vanguard's holdings API (512). All four were confirmed in the built-in
  browser on 2026-10-09 before any code was written.
- **The script fetches, not the browser.** ~5,000 rows a run cannot go
  through the conversation and stay checkable, so the four hosts go in the
  shell's allowed domains. Until they are, `fetch` names each refused host;
  on 2026-10-09 all four still returned 403 from the PC's shell, so the
  parsers are tested on fixtures in each file's observed shape and the first
  live `fetch` is the check that they read the real files. Raw files are saved unchanged under
  `data/holdings/`, which `.gitignore` already keeps out of the repo.
- **One company per issuer.** US/CA ISINs group by the CUSIP's first six
  characters (Alphabet A + C); other ISINs exactly. iShares publishes no
  ISINs, so EIMI matches MEUD through ticker + exchange mapped to the
  Bloomberg code MEUD's file carries. Name matching across issuers was
  rejected: the same company is spelled differently by each.
- **Look-through re-uses `market_weights`** on the same `prices.json`, so its
  fund weights are Allocation's printed `Weight (market)`, to the cent.
  Total is the sum of printed cells, so `lookthrough_problems` re-adds every
  row exactly.
- **Vanguard is month-end.** No daily file exists for VUSA; the heading
  prints each fund's as-of instead of pretending the files share one date.
- **stdlib only.** The xlsx is read with `zipfile` + `ElementTree`, so the
  script needs nothing installed on the PC.

## Holdings files fetched by GitHub Actions, 2026-10-10

The allowlist route above cannot work on a Claude Pro plan: Pro has only a
network on/off switch, and "on" reaches package registries and GitHub. Adding
domains is a Team/Enterprise owner setting. Both the PC shell and Claude's
workspace got a policy 403 from all four issuers on 2026-10-10.

- **A GitHub Actions job fetches instead.** `.github/workflows/holdings.yml`
  runs `fund_holdings.py fetch` daily on a GitHub runner, which has open
  internet, and force-pushes the raw files plus `fetch.log` to the
  `holdings-data` branch. One commit, replaced each run, so the repo does not
  grow by ~1 MB a day. A fund that fails makes the run fail, and GitHub
  emails the owner.
- **First live run (1514ec0) read all four.** SPPW 1,255 rows, MEUD 614, EIMI
  2,995, VUSA 512; every file passed the checks, so the parsers built on
  fixtures read the real files. No issuer blocked GitHub's servers.
- **The brief carries the files across as files.** Claude clones the branch
  in its workspace and `device_commit_files` them into `data/holdings/` on
  the PC, where `report` runs with the T212 data and `prices.json`. The PC's
  git cannot pull the private repo, so it is not asked to.
- **Real files showed one matching fault.** `name_key` dropped "Holdings",
  folding PSK Inc into PSK Holdings and Youngone into Youngone Holdings —
  different companies. It now drops legal-form words only. EIMI's 0.01
  rounding leaves 1,227 of 2,957 equity rows at `0.00`; METHOD now counts
  them.

- **A failed fund keeps its last good file (2026-10-10).** The branch is one
  commit replaced each run, so a single issuer being down used to erase that
  fund's previous file and push the brief back to top-10 depth. The job now
  copies the last good file across from the previous branch and logs
  `carried over` in `fetch.log`; the run still fails, so GitHub still emails.

## Country look-through, 2026-10-10

`portfolio.md` carried "US exposure, all sources: ~62%" from 2026-09-16:
target weights, a June factsheet, top 10s. With full holdings files and
market weights the figure can be measured.

- **A Countries table from the same `report` run.** Every holding in the four
  issuer files carries a country; via cell = fund weight × the fund's % in
  that country ÷ 100. Direct stocks take the country the fund files give the
  same company, so no country is looked up anywhere else. First live run:
  United States 64.25 of 99.82 (2026-10-09 market weights).
- **The four country fields are not the same measurement.** SSGA: trading
  country; Amundi: country of risk; iShares: location; Vanguard: Bloomberg
  ISO. Spellings are aligned (`Korea (South)` → South Korea, `UAE`, ISO
  codes); the difference in basis is printed in METHOD, not normalised away.
- **Fold small countries, keep the sums.** Countries under 0.50 total fold
  into one Other row cell by cell, and a Total row closes the columns, so the
  table re-adds across and down. `contract.countries_problems` checks both.
- **Half-up rounding in both scripts.** `fund_holdings` used Python's default
  half-even; `market_weights` rounds half up. They now agree, so a 0.045
  cell is 0.05 in both. Today's Look-through printed the same either way.

## Any broker, and setup without GitHub, 2026-10-13

Before launch, setup took six steps and a GitHub repo, and "my portfolio"
worked only from Trading 212 exports. Most people who would try Holdnote use
another app, and many have never made a repo.

- **One broker-neutral file, `me/holdings.csv`.** ISIN, quantity, kind
  (fund or stock), optional group and target %. Every broker can produce
  what it needs: a positions export, a buy/sell history, a screenshot, or a
  typed list. `scripts/import_holdings.py` writes it; Allocation,
  Look-through and Stocks read it, and it wins over a Trading 212 sync when
  both exist. Trading 212's full sync stays for cutoff and FIFO.
- **Columns by header, ISINs by check digit.** Headers are matched in
  several languages; an ISIN is also found in any cell when its check digit
  passes, so a `Symbol/ISIN` or `Product` column still yields it. A wrong
  check digit is refused, including one the run supplies.
- **Ask, don't guess, where a guess would be a wrong number.** A row without
  an ISIN, a file without a quantity column, a history with splits or
  transfers, or sells exceeding buys stops the write with what is needed. A
  quantity is never value ÷ price. `kind` is the one guess, from the name,
  and the summary marks it for the user to confirm.
- **Re-import keeps decisions.** Kind, group and target come from the
  existing file by ISIN, so a fresh export only moves quantities.
- **Any ECB currency.** Prices in CHF, PLN, SEK and so on are valued when the
  run supplies that ECB rate, not refused.
- **No targets is a valid portfolio.** Target and Diff print `-`, and the
  contract checks a `-` target carries a `-` diff.
- **GitHub is optional.** Files live in a folder on the user's computer, in
  their own repo, or nowhere (attach each time). Only the repo brings full
  holdings files; without it a fund falls back to its factsheet top 10, as
  before when the branch could not be read.
- **Setup is one screen.** Disclaimer, where files live, how to add holdings.
  Currency, length, lenses and circle of competence default and are changed
  on request. Briefs never wait for setup.
- **Any-broker scripts run in Claude's workspace**, from the skill's own
  `scripts/`, so they no longer need the computer's shell; the zip now
  carries `import_holdings`, `market_weights` and `fund_holdings`.

## Demo portfolio and quick briefs, 2026-10-15

Both for the 1 November launch: a newcomer should see a full report before
they set anything up, and a brief should not spend a large part of a Pro
plan's usage when the user only wants the scorecard.

- **The demo is frozen data, not a live run.** A live demo needs the
  desktop browser for fund closes and GitHub for full holdings files, which
  a newcomer on the web or a phone has neither of, and it would spend the
  most usage at the moment a user is deciding whether to keep the skill.
  `scripts/demo.py` reads a snapshot shipped in the zip and fetches
  nothing. `Data as of` is the snapshot's date with `frozen — not today's
  prices` beside it, so rule 5 holds: stale is acceptable when labelled.
- **The snapshot is fetched on GitHub's runners**, the same reason as the
  holdings files (2026-10-10): `.github/workflows/demo-data.yml` runs
  `scripts/demo_snapshot.py` monthly and commits `demo/data/`, and each
  release ships the latest. The runner reaches SSGA, the London Stock
  Exchange, Nasdaq, Yahoo, the ECB and EDGAR directly (checked 2026-10-15);
  Actions logs are not readable from Claude's session, so a failed run
  leaves its output on the `demo-data-log` branch.
- **Two SSGA funds and two US stocks.** SSGA's files carry an ISIN, country,
  sector and currency on every row, so the demo's look-through, overlap,
  sector and currency tables come out complete; an iShares file has no ISINs
  and would only match through a third fund, and Vanguard's carries no
  sector. ACWI IMI and the S&P 500 overlap by most of the latter, and
  Amazon and Coca-Cola sit in both, so Look-through shows a company owned
  three ways. The portfolio is synthetic and none of it is the author's.
- **Closes from the exchange, checked against Yahoo.** Yahoo's chart data
  leaves some completed LSE sessions null (2026-10-14 for both funds); such
  a close is used from the exchange alone and said so on the Confirmation
  line, never filled from another day. Two sources that disagree by more
  than 0.10% stop the refresh.
- **When the exchange refuses, Yahoo alone, said so (2026-11-24).** The
  London Stock Exchange's API has answered GitHub's runners with 403 since
  November 2026. That is the exchange's choice about who it serves, so the
  snapshot does not get around it (no browser disguise, no scraping its
  pages). The London closes then come from Yahoo Finance alone, for the
  newest session both funds have that London has finished, each marked as
  one source on the Confirmation line. Nasdaq still answers for the stocks,
  and they keep two sources.
- **Earnings dates only from the company's page.** Coca-Cola's events page
  lists dated event links; Amazon's renders its events by script, which the
  runner does not run, so its cell says that rather than `not announced`.
- **A quick brief is a mode, not a shorter render.** `Mode: Stock brief
  (quick)` and `Mode: Fund brief (Mode A, quick)` print the scorecard and
  any named lenses, and the references list the only documents they open,
  because the saving is in fetches, not in printed rows. The scorecard is
  the same scorecard, so a quick `Met` is a full `Met`. The contract checks
  the layout and that `METHOD` names what was skipped and offers the rest.
  `Report length: quick` in the profile makes it the default.
- **The issuers' holdings files are not shipped (same day, before v1.2.0).**
  SSGA's files say no part may be reproduced or passed to third parties
  without its written consent, and the first version committed them to the
  repo and the zip. The snapshot job now reads them on the runner, runs
  `fund_holdings.py report` on the demo portfolio there, and keeps only its
  output (`demo/data/fund_report.txt`) — the weights of the largest
  companies and the country, sector and currency splits, the depth a
  factsheet publishes — plus each file's as-of and row counts. `demo.py`
  pastes that report and refuses it if `demo/holdings.csv` or `prices.json`
  changed since it was computed. Tests fail if an `.xlsx` is tracked under
  `demo/` or reaches the zip. A check on 2026-10-18 found no issuer file in
  any commit on any branch or tag, no force pushes, and no pull requests left
  in the repo, so nothing remains to purge before it goes public.

## Hidden bets and the portfolio card, 2026-10-18

**DECIDED 2026-10-18.** Two features for the 1 November launch, chosen
because they rest on what no other free tool has — every holding of every
fund — and because a card people post is how others find the skill.

- **Hidden bets is read from every company the cells reach**, not the rows
  Look-through prints, so `--top` never changes it. A company counts when it
  is reached through two or more holdings (a direct stock and a fund, or two
  funds) and its Total is 1.00 or more. The columns are arithmetic only:
  each route, the largest, the Total, and `Added by the others` = Total −
  Largest part — the exposure a single holding's page never shows. The name
  says what the table finds; no word of judgement goes beside it (rule 6).
- **The demo reads it back from its snapshot's Look-through table** until
  the next Demo data run prints the table itself. That is complete only when
  1.00 is above the smallest fund-only Total printed there (0.57 in the
  2026-10-15 snapshot), and `demo.py` prints `Not available` rather than a
  partial list otherwise.
- **The card draws a checked draft, nothing else.** `scripts/card.py` runs
  the output contract first, then lays out cells of the draft's tables as a
  1080×1350 image (LinkedIn, X and Instagram show that shape whole). One
  layout is written two ways — SVG always, PNG through Pillow when installed —
  so long names are cut identically in both.
- **Percentages only.** No quantity, close, value or currency amount is
  drawn, so a card can be posted without saying what anyone has; a test
  checks every bare number on the demo card is a count or the date. A demo
  card says `DEMO · SYNTHETIC PORTFOLIO`.
- **The card's look is an annual letter** (revised the same day, at the
  user's ask): cream paper, ink, hairline rules, Fraunces for the title and
  the large figures, Inter for labels, one green and one ochre. The
  signature is a split bar under the hero figure: in ink, what a single
  holding shows; in ochre, what the others add. The two faces ship in
  `assets/fonts/`, subset to Latin (about 140 KB, SIL OFL 1.1, licence
  beside them), so the PNG and the SVG look the same wherever the skill
  runs; the SVG carries them inline.
- **The hero is the bet with the most `Added by the others`**, not the
  largest Total: the largest Total is usually a stock bought on purpose,
  while the most added is what the user did not see.

## Renamed from BuffettBot to Holdnote, 2026-10-18

Before the public launch, the product name stopped borrowing a living
person's name. Berkshire Hathaway has said publicly that Warren Buffett does
not endorse investment products and has warned about tools and videos that
use his name; a product called after him, with an ad built on his words,
would read as exactly that.

- **Only the product name changed.** The Buffett scorecard, Buffett notes
  and `references/buffett.md` keep his name, the way the Graham, Lynch and
  Munger lenses keep theirs: it credits where the tests come from, and
  `DISCLAIMER.md` says the scorecard, not the product, is named after him.
- **The repo is `Artvarna/holdnote`.** The workflow guards in
  `holdings.yml` and `demo-data.yml` check that name, so the repo rename and
  this commit go together. GitHub redirects the old URL.
- **Holdnote** was chosen after conflict checks on about twenty names: notes
  on what you hold, simple to spell, and no investing or developer product
  using it as of this date.

## Public launch: web and phone users, fund catalogue, 2026-10-19

A stranger on claude.ai has no desktop browser (so no closes) and no GitHub
copy (so no full holdings files). Before this, "what do I own?" printed no
weights for them, and the look-through went blank.

- **No public holdings pack.** Publishing the issuers' full holdings files
  from the public repo daily (or shipping them in the zip) would give every
  user full look-through with no setup, but it is the redistribution SSGA's
  files forbid (2026-10-15), and the other issuers' site terms are no
  looser. Each user's own copy still fetches their own funds' files for
  their own use, as before. Daily closes from exchanges or Yahoo are not
  republished either, for the same reason.
- **Weights from the export's own values.** Most positions exports state
  each holding's value. `import_holdings` keeps it with its currency (from
  the header, the cells, or a per-row currency column; an account-currency
  column wins over a local one), and `market_weights` without `--prices`
  weighs holdings by it when every holding has one in one currency. These are
  the export's weights on its date and say so; nothing is fetched. A value of
  unstated currency is asked for, never assumed.
- **A fund catalogue** (`templates/fund-catalog.md`): 23 popular physical
  ETFs with their holdings source and other share classes. A `funds.md` row
  for one needs only ticker and ISIN, so GitHub setup needs no browser. Its
  `Tickers` column fills the ISIN of a ticker-only export row, listed for the
  user to confirm; tickers that are also US listings of something else are
  left out. Swap-based funds are not listed: their file is a substitute
  basket, not the exposure.
- **Look-through leaves out what it cannot read, and says so.** A fund with
  no file no longer blanks the whole table: the title gives the share
  covered, and the bucket tables carry a `Not looked through` row so they
  still sum to the portfolio. The card calls it partial.
- **The stranger test.** Twelve exports in brokers' own formats are now
  fixtures. They found a dangerous bug: a multi-section IBKR statement's ISIN
  cells were read as quantities (5,949,181,045 shares). A cell with letters
  besides a currency is no longer a number.


## Price move: why did it move, with reported reasons, 2026-10-21

**DECIDED 2026-10-21.** "Why did X drop?" is the question a holder asks
first, and until now rule 7 forbade any reason at all: the honest answer was
the move and nothing else, and the user went to a news site that gives a
reason with no date, no source rank and no check. A new mode,
`Mode: Price move` (`references/price-move.md`), answers it for one stock or
ETF.

- **Reasons are reported, never Holdnote's own.** Rule 7 gains a second
  paragraph modelled on rule 8: a named source's reason may be printed as
  that source's claim, with its publication date, in a table whose heading
  says it is not Holdnote's view. Three options were weighed: facts only
  (the move and a dated timeline, rule 7 unchanged), attributed reasons,
  and dropping rule 7. Facts only does not answer the question users ask;
  dropping the rule turns the skill into the authoritative-sounding story
  rule 7 was written against. Attribution keeps every printed sentence
  checkable: anyone can open the article and see that the outlet said it.
- **Events and reasons are separate tables, built separately.** Holdnote
  never writes "the drop came after the results release". An event is in
  Dated events because it is in the window, not because a reason names it,
  and a reason is printed in the source's terms whether or not an event
  backs it. Joining the two is the causal story, done by the tool.
- **Premise checks the fact, not the cause.** A reason usually rests on a
  fact ("revenue outlook below estimates"). Where that fact is the kind a
  filing or release states, the run checks it there and says whether it
  matches. That is the part of a news story a primary document can settle;
  whether the fact moved the price is not, and the column says nothing
  about it.
- **The benchmark is fixed by rule**: S&P 500 for a US-listed stock, STOXX
  Europe 600 for a European one, an ETF's own factsheet benchmark. Chosen
  per run, the comparison index would become an argument. A sector index
  was considered and not chosen: the stock's sector would have to come from
  the index provider's own classification, which no checked route serves
  yet.
- **For an ETF, Contribution** reuses market-context's arithmetic on the
  fund's top 10, with the residual printed as Rest of fund so the table adds
  up to the fund's move. Currency and fees sit in the residual and are not
  broken down.
- **Indexes and whole portfolios do not get reasons.** "Why did the S&P 500
  fall" stays Market-wide, and "why is my portfolio down" stays Mode C. An
  index move is the macro story where reported reasons are most often a
  guess wearing a byline; a portfolio question would need a reason per
  holding. Mode C's `Next:` line offers a Price move on its largest mover.
- **It never opens the user's files.** No position size, no amount lost:
  the question is about the instrument, and the answer in the user's money
  is a prompt to act (rule 11).
- **Sources for reasons** follow rule 4: the issuer, then wire services,
  then named financial media. Social media, forums, newsletters and
  aggregator pages are not sources. A search snippet is a lead; the row
  comes from the article itself, paraphrased, no quotation, at most five
  per instrument.

The contract (`tests/contract.py` → `price_move_problems`,
`tests/test_price_move.py`) holds the table order, the event types, the
windows, the reason cells' attribution and length, the Premise values, the
Contribution arithmetic, and that no causal wording appears in `RESULT`
outside Reported reasons. It also refuses a Reported reasons table in any
other mode.

### Amended 2026-10-21, after the first live run

- **US stock closes without the browser.** The run took NVDA's closes
  from history pages the spec did not allow, and they were right. A
  US-listed stock has one primary listing in USD, so the listing mix-ups
  that ruled those pages out for funds do not arise: two pages that state
  the same session's close and agree within 0.10% now fill the row, named
  on `Fallbacks:`. One page alone, an ETF, a non-US stock or the
  Contribution table stay `Not available` without the browser.
- **Bylined financial news counts as a source**, ranked after the wires
  and major media. With Reuters, AP and MarketWatch refused by the search
  tool's domain filter and CNBC pages failing to open, the stricter set
  left the table empty nearly every run. Unsigned aggregators, prediction
  pages and pieces framed as advice still do not count.
- **A reason for a premarket, after-hours or futures move is refused**,
  in the spec and the contract: Move measures closes, and the run printed
  a premarket-dip reason beside a week the stock closed up.

## The report's look, 2026-10-21

**DECIDED 2026-10-21**, at the user's ask after the first Price move runs:
the chat view read as noisy. `scripts/render.py` changes shape only; every
figure, table and warning of the draft still reaches the reader, and the
tests that hold that (`test_no_number_is_invented_and_none_is_lost`,
`test_the_render_keeps_every_figure_of_result`) are unchanged in substance.

- **Plain headings.** No emoji before table names; icons stay only where
  they carry a result (Met, Not met, a Premise value).
- **A quiet meta line** under the title — what ran, data date, units —
  with no `Complete` badge. Only a stop is announced, and first.
- **A Price move opens with its answer**, restated from Move and Latest
  period: `**NVDA -6.61%** · S&P 500 -1.95% · the two closes`.
- **Sentence tables read as lists.** Dated events and Reported reasons
  have cells that are titles and sentences, which a five-column table
  squeezes to a word per line on a phone. Each row becomes one bullet:
  **lead** — text · *the rest*. An About column that is the same on every
  row is the only cell left out.
- **Warnings under one heading**, one per line, labels bold, instead of
  a run-on italic line.
- **The disclaimer drops "Not affiliated with Warren Buffett or Berkshire
  Hathaway."** The user chose this. The statement stays in
  `DISCLAIMER.md`, the README and SKILL.md, which a reader of the
  Buffett scorecard can still find; it no longer closes every report.

## Margins and the metrics around them, 2026-10-21

**DECIDED 2026-10-21**, at the user's ask: "every margin a good research
tool should have". The stock brief had gross and operating margin only.

- **Four new detail tables**, built every run and printed on request:
  Margins (gross, operating, EBITDA, pretax, net, FCF), Expense ratios
  (R&D, SG&A, stock-based compensation, capex, effective tax rate),
  Returns (ROE, ROIC, ROA, asset turnover, cash conversion) and Growth
  (YoY and CAGR for revenue, operating income, EPS, FCF, shares). Four
  questions, four tables (Part IV: one table per question). Balance sheet
  gains current ratio and interest coverage; Valuation gains EV/Sales,
  P/S and dividend yield; Capital return gains payout ratio and FCF
  returned.
- **Key numbers grows to the figures a reader checks first**: gross, net
  and FCF margin, ROIC and revenue CAGR join revenue, operating margin,
  FCF, net debt, EPS and the multiple. It stays one compact table.
- **EBITDA is Holdnote's sum**, operating income plus D&A from the cash
  flow statement, so it means the same for every company; a company's
  "adjusted EBITDA" is shown beside it only where the filing presents it,
  marked.
- **Stock-based compensation is a ratio of its own.** It is a real cost
  that FCF leaves out, and for the companies users ask about most it is
  large enough to change how a margin reads.
- **ROE and ROIC use the scorecard's definitions**, so a year never prints
  two different ROICs in one brief.
- **No PEG, no forward multiples.** Both need a forecast growth or earnings
  figure (rule 8); the Lynch lens keeps its historical PEG.
- **Banks and insurers** get `Not available` for gross margin and EBITDA,
  with the reason, rather than a reconstructed figure. Sector metrics for
  them (net interest margin, combined ratio) were considered and left for
  later: they need their own tags and definitions.
- The contract checks each cell is a figure or a reasoned `Not
  available`, that gross margin never exceeds 100%, and that no tax rate
  or cost ratio is negative (`tests/test_metrics.py`).

## Earnings recap and Head-to-head, 2026-10-25

**DECIDED 2026-10-25**, at the user's ask for "one last main feature"
before the 1 November launch; he picked both of the two offered.

### Earnings recap (`references/earnings-recap.md`, `Mode: Earnings recap`)

- **The release is the document.** Every Results figure comes from the
  company's own results release (8-K Exhibit 99.1 for a US filer), the
  10-Q only for a line the release lacks. A recap reads one release and
  the one before it, which keeps it far lighter on the user's plan than a
  brief.
- **Six fixed tables, all printed:** Results, Segments, Against estimates,
  Company outlook, Management said, Share price around the release. An
  empty one prints its `None` row (rule 10).
- **No "beat" or "miss".** The two words are how earnings are reported
  everywhere, and both are verdicts. The gap to an estimate is a signed
  percentage beside both figures; the contract bans the words, with
  `topped`, `fell short`, `surprise`, and the adjectives (`strong`,
  `weak`, `disappointing`) outside what management said.
- **Estimates are someone's, or nothing.** A consensus needs a named
  provider and a named outlet, published before the release, and is
  compared on the basis it states (adjusted EPS beside adjusted EPS).
  "Analysts expected" with no provider is a lead. The live NFLX run found
  this is usually the hard part: one of five articles qualified.
- **Guidance is the company's.** Rule 8 (v15) gains a paragraph: the
  issuer's own outlook may be reported as the issuer's — its units, its
  range, its period, beside its previous outlook — never mid-pointed,
  annualised or extended. Raised and Lowered compare midpoints, which is
  arithmetic, and `METHOD` says so.
- **Management said** is at most five paraphrased statements in source
  order, starting `Says` or `States`, under 30 words, no quotation marks,
  and nothing about the share price — the company's claims about its own
  business, attributed, the same footing as a reported reason.
- **The price table carries no reason.** Rule 7's first paragraph binds
  this mode; the reasons are a Price move, which the `Next:` line offers.
  Keeping the two apart means a recap never quietly becomes a story about
  why the stock moved.
- **Live run 2026-10-25 (NFLX Q3 2026)** passed the checker first time and
  changed the spec in two places: a company with one reportable segment
  prints the release's regional table in Segments, labelled; and a
  release that prints the prior quarter's column is used as printed.
  Netflix prints no gross profit line, so Gross margin is `Not
  available`, never revenue less cost of revenues.

### Head-to-head (`references/head-to-head.md`, `Mode: Head-to-head`)

- **Exactly two, of one kind.** Two funds or two stocks; three or more
  funds are Mode C, which already has a Comparison table; a stock against
  a fund is not compared, because their scorecards measure different
  things.
- **No winner (rule 6, v15).** The instruments print in the order named;
  every Difference is second minus first and signed; there is no total,
  no bold, no trophy, and the contract bans the words a winner usually
  takes (`better`, `best`, `cheaper`, `wins`, `edge`, `advantage`,
  `outperform`…). "Which is better?" gets the comparison. The scorecard's
  own icons stay: they mark a result against a threshold, the same for
  both sides.
- **One footing.** Same session for price rows, same definitions, same
  period, same top-10 basis, same risk regime — or the row says it is not
  comparable. The live VWCE vs IWDA run found three ways two factsheets
  disagree on footing (12-month periods vs calendar years, share classes
  combined vs by line, SRRI vs SRI), each now a spec rule and a `METHOD`
  line.
- **Overlap reuses Mode C's definition**: one shared-weight figure per
  pair, the sum of the smaller weights, with its depth in the heading.
  The live run printed it at top-10 depth (22.95%), the floor any user
  without the GitHub option gets.
- **Observed, not changed:** iShares' `.ajax` holdings address now serves
  the product page's HTML; `fund_holdings.py` already falls back to
  `latest-holdings.csv` when the first does not parse (checked).

## Full research without the browser: the phone route, 2026-10-29

**DECIDED 2026-10-29.** On a phone (or claude.ai on the web, or with the
computer off) a stock brief printed no EDGAR figure and a fund brief no
factsheet figure: every cell `Not available (browser route down)`. The
rule behind that was "WebFetch never supplies a figure", written after two
WebFetch failures (2026-10-01, 2026-10-03). The rule is replaced by a gate
in `references/no-browser.md`, and the research runs in full.

- **Why the old failures happened.** Both were a large document read with
  a loose question and nothing to check the answer against: the whole
  `submissions` JSON (cut off before its `form` column), and a factsheet
  asked for a top 10 without its printed total. Neither is a property of
  WebFetch as such.
- **Small documents instead of large ones.** SEC serves the same facts in
  pieces WebFetch reads whole: one XBRL concept per figure
  (`companyconcept`), each filing's statement pages (`R<n>.htm`, found
  through `FilingSummary.xml`), the cover-page shares concept as the list
  of 10-Ks and 10-Qs, EDGAR company search for the CIK and full-text search
  for 8-Ks. All checked live on Apple, and the CIK lookup on NVIDIA.
- **Every figure is confirmed before it prints**: by a second document
  (concept JSON = statement page; factsheet TER = KID; ECB daily = 90-day
  file), by the document's own totals (a top 10 adding to the printed
  total, a statement's subtotals adding), or, with neither, by a second
  read in different words, which is named `single source`. A failure is
  `Not available — WebFetch reads disagree`, never a pick between readings.
  The check is the one `SKILL.md` → Validation before output already made for weights
  ("add them, do not trust the header figure"); it is now applied to
  everything WebFetch returns.
- **Ask for values, not quotes.** WebFetch refuses quotes over about 125
  characters, so risk-factor headings are asked for as their first 12
  words, exactly. On Apple's FY2025 10-K that gave all 28 headings in
  order, enough for the Red flags diff's word match.
- **The browser stays first when it is up.** These routes are not a second
  source for a browser run, and a browser run's rules are unchanged.
- **Still browser-only: exchange closes for funds and non-US stocks.**
  Rechecked: the LSE page has no price in its served HTML and its API
  refuses another origin, Deutsche Börse renders its close by script, and
  Yahoo's chart data refuses WebFetch. Those rows stay `Not available
  (browser route down)`; the weights still print from the export's values.
  A later option, not built: the user's own GitHub Action fetching their
  holdings' closes daily to `holdings-data`, as it already does for
  holdings files.

## Decision Mirror and Thesis Watchdog: "Holdnote remembers", 2026-11-19

Every other investing skill on the Agensi marketplace takes a ticker,
returns one report and forgets the user. These two modules are built on
what Holdnote alone keeps: the user's dated trades and the user's own
reasons. The Mirror compares the trades with doing nothing clever; the
Watchdog checks the reasons every week.

### Decision Mirror

- **Benchmark: SPYL (SPDR S&P 500 UCITS ETF (Acc), IE000XZSV718).** Chosen
  by the owner over an all-world fund. Accumulating, so its dividends are in
  its NAV; bought in EUR on Xetra, so the twin pays no currency fee; TER
  0.03%. Its history starts in 2023: an older first trade is refused with
  the date, never swapped for another fund.
- **NAV from the issuer, not a price site.** SSGA's own NAV history file
  (tier 2, rule 4), fetched by the user's GitHub Action and turned into a
  dated CSV by `mirror.py nav-import`. Checked 2026-11-19: SSGA serves the
  SPYL file (binary xlsx returned). iShares' fund-data download for CSPX
  returned the product web page, not the file, so CSPX was not used. The
  ECB's full reference-rate history (`eurofxref-hist.zip`) answered 200 from
  a runner. **Not yet checked: the column layout of SSGA's EMEA NAV file.**
  The importer finds the Date/NAV header wherever it sits, settles d/m vs
  m/d from the column itself, refuses a currency that contradicts the file
  and refuses a day-on-day move over 25% as a misread. The first Action run
  either produces `bench-SPYL-<date>.csv` or logs why in `mirror.log`.
- **Two twins, one headline.** The first draft printed the picks-twin gap
  (+11.99%) and the deposit-twin gap (-12.00%) in two tables of equal weight
  for the same account: two opposite percentages, no way to know which is
  "the" answer. Now the lazy (deposit) twin is the headline and the share
  line, and the picks twin is one of its two parts.
- **Exact decomposition.** `lazy gap = picks + cash waiting`. Every figure a
  table prints is rounded to the cent first and every total is the sum of
  the printed figures, so the breakdown adds up to its own total; a 25-history
  randomised test checks the engine against a day-by-day simulation that
  shares no code with it.
- **Selling sells a fraction, not an amount.** An earlier design sold the
  sale's EUR from the twin; a holding that doubled and was sold whole would
  then sell more twin than existed. Selling N% of a holding sells N% of that
  holding's own twin.
- **A weekend deposit is invested at Monday's NAV, never Friday's.** The
  first version took the newest NAV on or before the day: a price from
  before the money existed. Money is now filled at the first NAV on or after
  the day it moved; valuation today still uses the newest on or before.
- **Shared accounts get the picks twin only.** In a Trading 212 account with
  an ownership cutoff, cash from the holder's sales can fund the user's
  purchases; a deposit twin would count money that is not theirs. The FIFO
  split is walked row by row (the same rule as `fifo_attribution`), each
  dividend split by the user's share of the holding the row names, and a
  holding whose split the export cannot settle is left out and named.
- **No annualising, no adjectives, a luck line and a sample-size line.** A
  ten-month percentage is not a yearly rate. The largest single holding gap
  always prints beside the total, and under 36 months or 20 trades the run
  says the history says little about skill.
- **The benchmark is locked before the first result**, because a benchmark
  picked after seeing the gap is the one the user beat. `--benchmark`
  refuses a NAV file for any other fund.
- **The card shows percentages of money put in, never an amount.**

### Thesis Watchdog

- **A script compares, not the model.** Each tripwire stores the user's
  words verbatim and the check they confirmed: metric, exact definition,
  test, and the baseline value with its source and date. `watchdog.py`
  compares two numbers under the same definition; a model asked "did the
  thesis break?" will produce an answer either way.
- **Failure modes designed out:** a different definition or unit (`not
  compared`, never compared anyway); a fraction read as a percentage (a 50x
  jump is refused); the same filing checked twice (`Last evidence`); the
  same alert every Saturday (alerts once, then `still met`, re-arms when the
  value crosses back); a figure read from a filing (its passage must be
  quoted); a thesis rewritten after the alert (noted with its date).
- **Funds, not only stocks.** The owner's portfolio is mostly ETFs: TER,
  tracking difference, top-10 and largest-holding weight, holdings count,
  size, and text changes (index, distribution policy, domicile, closure or
  merger notice).
- **No price tripwires.** "Tell me when it drops below 100" is an order
  waiting to happen (rule 11); a valuation multiple is offered instead.
- **Not watchable is a state, not a failure.** Words no document can show
  are kept and listed; knowing which reasons cannot be checked is useful.
- **Theses nobody writes.** The likeliest way the Watchdog fails is an empty
  watch file. Quick tripwires take one answer; the Mirror's Thesis column
  shows which holdings have none, and its `Next:` line offers one for the
  largest. The thesis journal gains a pre-mortem question, which people
  answer more easily than "what would prove you wrong".
- **The weekly email never goes silent on a failure.** A run that cannot
  reach the user's files sends "Watchdog skipped" with the reason; silence
  would read as "nothing met".
- **The user's quoted words are exempt from the banned-word check, and only
  they.** "I'd sell if margins fall" is the user's sentence; rewording it to
  pass the checker is the hindsight edit the verbatim rule forbids. The
  exemption covers a quotation after `You wrote:` and quoted cells of a
  `Your words` column, nothing else.

### Not built yet

- Importers for other brokers' transaction exports (IBKR, Revolut, Degiro):
  for now a template, and a mapping the user confirms row by row.
- A benchmark other than SPYL fetched by the Action; any other works from
  an attached NAV file.

## Audit, 2026-12-03

- **Older Pythons.** `render.py` held an f-string only Python 3.12+ reads
  (a backslash inside `{}`), from 2026-10-21. On 3.9–3.11 — macOS's own
  `python3` is 3.9 — every run lost its report design and printed the raw
  draft, and the tests that import it could not run. Fixed, and the tests
  now run on 3.9, 3.12 and 3.14, with `tests/test_python_compat.py`
  reading every script's f-strings for the 3.12-only forms, because 3.12
  itself parses them without complaint.
- **The description names v2.0.** SKILL.md's description decides whether
  Claude opens Holdnote at all; it never named the Decision Mirror, the
  Thesis Watchdog or problem reports, so "did my trades beat the S&P 500?"
  or "watch AAPL" could miss the skill. Rewritten within the 1024-character
  limit, and `tests/test_skill_frontmatter.py` holds it to every main route.
- **The card's middle panel said what it counts.** "10 companies reached
  twice or more" counted only Hidden bets' rows (1.00% or more); two funds
  alone share hundreds of companies. It now reads "10 companies of 1%+ in
  2+ holdings", with the minimum taken from the draft's `METHOD` line.
- **One minus sign on the Mirror card.** The headline used a true minus and
  the panels and bars a hyphen; all use the true minus now.
- **Actions.** `actions/checkout` and `actions/setup-python` v7 (Node 24;
  neither change touches these workflows: no `pip-install` input, no
  `pull_request_target`).

## Portfolio answers open as a story, 2026-12-03

The tables read like a spreadsheet on a phone; the owner chose "story
first" over a scoreboard or an image report. A complete Mode C answer now
opens with a few sentences — how much and across how many companies, the
biggest company and every route to it, the next four, the top countries and
sectors, the fund overlap, each holding against its target — then every
warning, then the name of every table. "Show the tables" prints them from
the same draft (`render.py --tables`).

- **Cells, not new numbers.** Every figure is a draft cell as printed: no
  rounding (10.13%, not 10.1%), no "Other" the renderer would compute, no
  sum of its own. `tests/test_story.py` checks every number against the
  draft.
- **Restatement only.** No adjective, no "too much"; the shared weight is
  said in its spec's meaning ("56.60% of each fund is the same companies").
- **Only where it fits.** A halt, a brief, a combined brief + portfolio
  answer, or a draft without a Look-through keeps the table view.
- RULES.md Part IV says so (v17); the draft, the checker and "show proof"
  are unchanged.
- **Final touches, same day.** A one-source warning reads as its one-source
  clause only ("One source only: SPYI, SPY5 closes rest on one source,
  Yahoo Finance."); the bracketed detail stays in the tables and the proof.
  The By holding line names six holdings and says how many more are in
  Allocation. Stocks are counted from Look-through's Direct cells, so a fund
  whose file could not be read is still counted as a fund.
- **Titles for every user.** An any-broker answer was titled with its raw
  Mode line, "Any broker + Portfolio (Mode C)", in both views; it is "Your
  portfolio", with "Portfolio, from your export" under it.

## EU ETF mode: Fund finder and dividend withholding, 2026-12-09

**DECIDED 2026-12-09**, at the owner's ask to make Holdnote the research
tool European ETF investors reach for first. Of the four pieces scoped (a
fund finder, a bigger catalogue, an all-in cost row, a listings table), the
owner chose the finder, and chose to report dividend withholding as a fund
cost.

### Fund finder (`references/fund-finder.md`, `Mode: Fund finder`)

"Which ETFs track MSCI World?" is the first question a European beginner
asks, and the answer today is an ETF database's table: figures copied from
somewhere, ordered by a sort the reader did not choose. The finder lists
every UCITS share class whose own KID or factsheet names exactly the index,
each cell from that fund's documents.

- **A list is not a ranking.** Rows are sorted by issuer, fund and ISIN,
  never by a figure: the top row of a list ordered by a cost is read as the
  answer to "which one?". `RULES.md` rule 6 gains the paragraph (v18).
  Mode C's Comparison table sorted by TER ascending, which "compare VWCE,
  IWDA and EIMI" turns into the same top-row answer; it now keeps the order
  the funds were named or held.
- **Routing.** The market-wide router (`references/market-context.md` →
  Trigger) decided "which ETFs track the S&P 500" by elimination as a
  market-wide question; test 0b now sends it to the finder before the
  possessive and instrument tests.
- **Discovery is not a source.** An ETF database may suggest ISINs the
  issuers' own lists missed; its figures are never read. A candidate whose
  own documents cannot be fetched is `Not included — Not confirmed`.
- **Variants stay out.** ESG, equal-weight, IMI and factor versions of an
  index are other indexes (etf-brief → Mode B), listed under `Not
  included` with the index their KID names, so the reader sees what was
  left out and why.
- **One tracking year for the column**, as in a head-to-head: a fund
  without it prints `Not available`, never another period.
- **Not built:** the bigger catalogue, the all-in cost row and the listings
  table. Discovery works without the catalogue; a bigger catalogue would
  make it faster and add full-holdings look-through for more funds.

### Dividend withholding is a fund cost

Until v2.3 every tax figure was out of scope (etf-brief → Out of scope).
The owner chose to report one: the withholding tax a fund itself pays on
the dividends it receives. It is the most-discussed difference between EU
ETFs (an Irish and a Luxembourg S&P 500 fund receive the same US dividends
under different treaties), it is the same for every holder, and it never
shows in the TER.

- **Measured from the fund's annual report**, not looked up: withholding
  tax ÷ gross dividend income for the rate, ÷ average net assets for the
  drag. Treaty rates are not printed from memory or a table; the
  measurement already reflects them, and a document that states a rate may
  be quoted, attributed.
- **Swap-based funds are `Not comparable`**: their report's withholding is
  on a substitute basket, not the index.
- **The investor's own tax stays out of scope**, unchanged: tax on
  distributions or sales, reclaims, and how any country treats Acc or Dist.
- No Buffett scorecard row reads it; the thresholds are unchanged.

## The shared ledger, after the first live run, 2026-12-09

**DECIDED 2026-12-09.** The first live fund-finder run ("which ETFs track
MSCI World?") printed `Not available` for every withholding cell: a web
search found no annual report, and an umbrella report runs to four million
characters. The owner asked for every problem it exposed to be fixed.

- **Routes, not searches.** iShares and State Street publish annual reports
  at addresses a run can name in advance (`references/fund-finder.md` →
  Where each issuer's figures are), and a fetch can jump to a printed page
  by character offset. Read that way the same night: iShares Core MSCI World
  12.1% (FY to June 2026), iShares MSCI World 12.2% (FY to February 2026),
  State Street SPDR MSCI World 12.6% (FY to March 2026).
- **A shared ledger (`ledger/`, `scripts/ledger.py`).** A closed year's
  withholding and calendar-year tracking never change, so one reading
  serves every user for a year. Every value is as printed, with its
  document, printed pages and dates; the script does all arithmetic and
  checks every row. This is also the cost fix: the finder fetches only
  what the ledger lacks, and at most 8 share classes a run ("continue" for
  the rest), so a 20-fund list no longer spends a plan's limits.
- **Precision.** iShares' product page prints one decimal (+0.1pp); its
  factsheet PDF prints two (+0.07pp). The two-decimal document is read.
- **Copies on other sites.** An issuer's own document hosted elsewhere may
  be read, named on `Fallbacks:`; a third party's data page never.
- **Cards.** A gap reads `n/a` on a phone card, with the missing fields
  named; the reason stays in the table view and in CONTEXT.
- **Readers can add to it.** A `Ledger reading` issue form takes an ISIN,
  the issuer's document and the lines as printed; a maintainer checks the
  pages and adds the row. Without a shell the CSVs are read directly and
  the same arithmetic done by hand, with its addends in `PROOF`.
- **Not mapped yet:** Xtrackers' annual report refused a fetch (browser
  route), UBS, Amundi, HSBC, Invesco and Vanguard reports. Each mapped
  issuer is a row in the routes table and a row per sub-fund in the ledger.

## EU issuers mapped, 2026-12-10

**DECIDED 2026-12-10**, at the owner's ask to upgrade the European mode by
mapping the big issuers. Routes added for Vanguard, HSBC and Amundi, and
the ledger gained Vanguard FTSE All-World (11.4%), Vanguard S&P 500 (14.0%)
and HSBC MSCI World (12.0%), plus calendar-2025 tracking for Vanguard
FTSE All-World and Amundi Core MSCI World.

- **A `lines` column.** Issuers name the withholding line differently
  (`Taxation`, `Withholding tax`, `Non-reclaimable overseas income
  withholding tax`), so every ledger row now says which statement and line
  each figure came from; `ledger.py check` refuses a row without it.
- **Vanguard's `Taxation` line is read as withholding.** An Irish UCITS
  pays no Irish tax on its income, so the line is tax suffered abroad;
  Note 5 itself is out of a fetch's reach (the fetched copy ends near
  printed page 877; the notes start at 974), so the row says
  `Statement of Operations: … Taxation`, not more. The browser can reach
  it; until then the reading stays as labelled.
- **Lists of ledger figures are by fund name.** The README and the
  routes table first listed them lowest rate first, which is the ordering
  rule 6 (v18) forbids; they are alphabetical now, and a test fails if
  either drifts from the ledger.
- **The S&P 500 check.** A fund of US shares alone came out at 14.0%, just
  under the 15% US treaty rate; world funds land at 11–13% because they
  also hold markets that withhold less. The method agrees with what the
  treaties predict without having been told them.
- **Amundi's printed difference is not used.** Its factsheet's spread row
  works from unrounded returns (0.08 where the printed 21.18 − 21.09 make
  0.09); a ledger figure must be re-derivable from what is printed.
- **Still not reachable by fetch:** Xtrackers' and UBS's annual reports
  (the issuer PDF and every copy refused), so both stay on the browser
  route. UBS's report carries a ready tracking-difference table per share
  class; reading it in the browser is the next step there.

### Live test, FTSE All-World, 2026-12-10

The first run after the mapping ("which ETFs track the FTSE All-World?")
passed the checker with six share classes from four issuers and exposed
two route errors, both fixed: Vanguard's Swiss `CH_RET` factsheets print
calendar years too (only `NETH` does not), and Invesco's calendar-year
table is readable from its factsheet's copies although its own site needs
a script. It also met a fee cut mid-flight: BlackRock's pages gave the
iShares FTSE All-World TER as 0.12% in October and 0.07% in late November;
the newest prints and the `Conflict:` line names both.

## The answer look: Ledger + icons, 2026-12-10

**DECIDED 2026-12-10.** The owner found the answers plain and tiring to
read, and chose a mix of two proposed looks: the brand's ledger frame and
icon labels. Every report now opens with a `HOLDNOTE` masthead carrying
the mode's icon; section heads are ruled (`▌`); the TL;DR box gives each
label an icon (🔎 Found, 💸 TER range, 🎩 Scorecard, 🔗 Overlap …); a
comparison route (fund finder, head-to-head) closes with "🤝 No pick — the
choice is yours"; Next gets ➡️.

- **The fund finder groups share classes by fund**, one block each:
  💸 fee with a bar, 🎯 tracking, 🧾 withholding, 🏦 facts, 🔖 ISINs. A gap
  reads `n/a (reason)` instead of a bare `n/a`.
- **Bars show length, never rank.** A fee bar is scaled to the table's
  highest TER, the funds keep the table's order, and nothing is bolded or
  coloured per fund (rule 6). A test holds the bars to that.
- **Text and symbols only**, so the look is the same on a phone, the web
  and Claude Code; the draft, the checker and "show the tables" are
  unchanged.

## Typography: terminal numbers, 2026-12-10

**DECIDED 2026-12-10.** The owner asked for new typography and chose
"terminal numbers": every figure in the report prints in monospace
(`` `0.14%` ``, `` `−0.06` ``, `` `USD 4,781m` `` reads USD `4,781m`), so
numbers stand out from words and line up in tables. The chat picks the
font, so weight, spacing and monospace are the only levers.

- **What counts as a figure:** a percentage, a pp gap, a decimal, a
  thousands figure, an amount in m/bn/x, and a range of them (`15.2–24.0%`).
- **What stays plain:** years, dates, small counts, index names
  (S&P 500), ISINs, headings, the Next line and the footer.
- **No value changes.** `render.unmono()` takes the backticks off again;
  the tests compare the report with the draft through it, and a test holds
  that a second pass adds nothing.

## Less text in every answer, 2026-12-10

**DECIDED 2026-12-10.** The owner asked to delete unnecessary text. What
the report no longer repeats:

- **Footer:** "say "show proof" for method, working and sources" became
  `"show proof" for the working`, and "1 sources" now reads "one source".
  The disclaimer keeps both of its points (not financial advice, built
  from public documents) in fewer words.
- **Fund finder cards:** no table caption, no units clause and no "Not
  available" line, because each card already carries its units and the
  reason for each gap. The tables view keeps all three. The card wording is
  shorter too ("a year", "vs index, 2025", "to foreign tax · FY to …").
- **Portfolio story:** ends with a count of its tables instead of their
  names; the overlap sentence is one clause.
- **Shorter labels:** "Check first", "No pick — your call", and a shorter
  demo Next line.

No figure, warning or table was removed; only words that repeated them.

## A cleaner layout, 2026-12-10

**DECIDED 2026-12-10.** The owner still found the answers too
complicated and chose a compact table, asking for extra elements that make
it easier to understand. Replaces the masthead, ruled heads and per-fund
blocks of "Ledger + icons" above; the TL;DR box, icons, monospace figures
and rule 6 stay.

- **One header line:** `🔎 **HOLDNOTE** · Fund finder · 2026-12-10`, with
  the units for routes that have them. A note on the date (the demo's
  frozen snapshot) goes under the title; a stop goes under the header.
- **Section heads carry an icon** (🎩 Buffett scorecard, 🔢 Key numbers,
  🆚 Side by side, 📋 Funds …) instead of the ▌ rule.
- **Fund finder:** a four-column table (fund, 💸 fee with a five-cell bar,
  🎯 tracking, 🧾 withholding), a one-line legend, each `—` explained,
  ISINs as a list by share class, and `Not included` as one line of counts.
  Everything else is in "show the tables".
- **"new"** marks a figure a fund is too new to have; it replaces the
  launch date in the compact view, which "show the tables" still prints.

- **Final touches (2026-12-10):** whole numbers in a table cell (`300`,
  `-40`) and "900–950 million" print in monospace like every other figure,
  so a column reads evenly; an 8-K "Item 2.02" and a lone year stay plain.
  Every section the renderer prints now has an icon, and a test holds it.

## Numbers: bold with arrows, 2026-12-10

**DECIDED 2026-12-10.** The owner wanted the numbers more appealing and
chose "bold + arrows" over monospace chips. Supersedes "terminal numbers".

- **Every figure is bold** (`**0.15%**`, `**1,200**`, `**€24,729.83**`); a
  figure already inside bold text is not bolded twice.
- **A change shows ▲ or ▼ in place of its sign:** a signed percentage, pp
  or pts gap, or any signed number in a Change, Difference, QoQ, YoY or
  Period % column. A signed level that is not a change (net income `−40`)
  keeps a true minus sign and no arrow; a zero gets none.
- **Direction only.** ▲ means the number went up or is above, ▼ down or
  below; neither means better or worse, and there is no colour (rule 6).
- **No value changes.** `render.plain()` turns ▲/▼ back into + and −, and
  the tests compare the report with the draft through it. Every minus
  prints as a true minus sign (−).

## Every answer is a summary, 2026-12-10

**DECIDED 2026-12-10.** The owner found the answers too long. Like the
portfolio story since 2026-12-03, every route's report is now a summary:
the header, the answer box, every gap and warning, and only the tables
that answer the question (`SUMMARY_TABLES` in `scripts/render.py`):

| Route | Shown |
| --- | --- |
| Stock brief | Buffett scorecard |
| Buffett checklist | Four filters, Your position |
| Head-to-head | Side by side |
| Earnings recap | Results |
| Why it moved | Reported reasons (the move is the line above it) |
| Fund finder | Funds, Not included |
| Quick brief | every table (it is already short) |
| Any other | its first table |

The rest are counted ("Six more tables · say "show the tables""), and
"show the tables" prints every table in full from the same draft, never a
new run. The answer box already carries what the hidden tables add up to
(scorecard count, what changed, red flags, overlap), and no warning or gap
is ever hidden.

## Week ahead, 2026-12-21

**DECIDED 2026-12-21.** The owner asked "what can I expect for next week from
S&P 500" and the answer opened with a line of `Not available`, printed
`S&P 500 (variant not stated, USD)`, filed New Year's Day and the January
Fed meeting under "Week of 2026-12-21", offered "show proof for the addends",
and was preceded by "Routing the market-wide forecast request." He asked for
those fixed and for a more structured, easier answer.

- **A route for questions asked forward** (`references/market-context.md` →
  Week ahead, `Mode: Market-wide (week ahead)`). Rule 8 is unchanged:
  no forecast, no seasonal pattern, no quoted outlook. The answer opens
  with an `Answer:` line that says so, then restates at most two cells.
  Tables: Where it stands (last week, month to date, year to date, each
  from a fetched base close), Backdrop (policy rate, optional), This week,
  After this week. The month-to-date row is what tells a reader where
  December stands without anyone predicting where it ends.
- **The window is checked.** `This week` holds only dates inside the
  five-weekday window on `METHOD` → `Window:`; later dates go under
  `After this week`. The checker enforces both.
- **Headline indexes print `price`.** Supersedes the "settles confirmation
  only" limit of the headline convention (§8 above): for the S&P 500, Dow,
  Nasdaq Composite and STOXX Europe 600 an unlabelled source is the price
  index, and the label says so. `variant not stated` told the reader
  nothing they could act on. MSCI and every sector index keep the strict
  rule.
- **`Next:` is plain words.** No `addends`, no section names; checked on
  every route.
- **Nothing around the report.** At most one plain sentence before the
  run, never a route or mode name (SKILL.md → Output).
- **Renderer.** The week-ahead title names the index ("S&P 500 · the week
  ahead"); calendar rows read as a list led by the weekday ("Wed 23 Dec");
  Where it stands shows short dates ("11 Dec", "31 Dec 2025"). The draft
  keeps ISO dates.

## Week ahead polish and audit, 2026-12-21 (v3.1.1)

**DECIDED 2026-12-21.** The first live run of v3.1.0 worked but showed four
rough edges, and the owner asked for an audit so the skill works perfectly.

- **Dates are dates.** A calendar `Date` cell is `YYYY-MM-DD` or a range;
  the time goes in `Event`. The checker enforces it, and the renderer reads
  a date with a time after it anyway ("Wed 23 Dec · 08:30 ET"), so a
  slip never prints two date styles in one list.
- **Headline releases only.** The calendar carries market hours, the home
  central bank and, for a US index, GDP, PCE, CPI and jobs (Eurostat's GDP
  and HICP flashes for a European one). A BEA, BLS or Eurostat row that is
  none of those is a checker failure: the live run listed a metro-area
  jobs release and missed the jobs report and CPI before the Fed.
  `After this week` is capped at six rows.
- **Units in the Answer.** A change restated in a sentence carries `%` or
  `pp`; the live run printed "Last week ▲ 3.33".
- **One sentence before the report**, exactly — not two status lines.
- **Audit.** The full edition's description never named market questions,
  so "how's the market doing?" with no index could miss the skill; it now
  names them and the frontmatter test guards it. A stock or fund asked
  forward is plain prose, not a forecast. Two indexes from two markets get
  both central banks and calendars. The directory edition, which has no
  renderer, now says how to print a week ahead. Unused imports removed.
  Every referenced file and section exists; the suite passes at dates up to
  2028; the demo draft passes the checker.

## Hand it over: a holdings file every time holdings are read, 2026-12-21

**DECIDED 2026-12-21.** The one thing that kept the owner on Trading 212's AI
was digging out a broker export for every chat. He chose: when Holdnote reads
someone's holdings, it gives back a file to re-attach next time, every time
holdings are read (not on every answer, not only on request).

- **The file** is `holdnote-holdings-<as_of>.csv`, Holdnote's own
  `holdings.csv` unchanged: quantities, kinds, groups, targets, `as_of` and
  `source`. No account number, name or cash balance — the importer never
  reads them. Dated so the newest is obvious; letters, digits and dashes so
  any app saves it intact.
- **When.** After any import of an export, a screenshot or a typed list, or
  a fix or new targets; not when the user re-attached the file unchanged.
  Sent with no question: it is theirs. `METHOD` carries `Holdings file:`,
  and the report prints it above `Next:` in both the table and story views, as a
  two-line card: "🗂️ Your holdings, saved · `holdnote-holdings-<date>.csv`", then
  what to do with it.
- **Coming back.** A re-attached file is recognised by its header, needs no
  confirmation question (it was confirmed when it was made), and keeps its
  original `source` line: a first build wrote the file's own name there,
  losing where the rows came from.
- **Trading 212.** `t212_holdings.py --holdings-csv` writes the same file
  from a sync, with only the user's shares (from `OWN_FROM`, FIFO where a
  position spans it), each pie as its group and each target as pie share ×
  target in pie. It answers the portfolio view; the Decision Mirror still
  needs the export's dated trades, and the `METHOD` line says so. A halted
  sync writes none.
- **Not a replacement for `me/`.** Users with a saved folder or repo still
  get it updated; the handed-over file is what works with neither.

## Finishing touches for v3.2.0, 2026-12-21

- **Release notes in the project's voice.** The Release workflow uses
  `docs/releases/<version>.md` when it exists, instead of GitHub's list of
  merged pull requests, which reads like an internal changelog. v3.2.0's
  notes open with the new Agensi hook line.
- **The demo tells a first-time user about the holdings file** on its
  `Next:` line, at the moment they're deciding whether to attach an export.
- **README and the directory edition's README** list Week ahead, and the
  README's "What do I own?" row names the file they get back.

## Clean answers, 2026-12-21

**DECIDED 2026-12-21.** The owner asked for cleaner, better-structured
answers. Rendering only; every draft, "show proof" and "show the tables"
keep ISO dates.

- **One date style.** Every date a reader sees is `Fri 25 Sep` (the year
  added when it isn't the run's year); the header line shows the year:
  `Wed 21 Oct 2026, 13:14 EEST`. Before this, one answer could mix
  `2026-10-20 (Nasdaq close)`, `Wed 23 Dec` and `11 Dec`.
- **Market answers get a headline.** A line restating each index's move
  in the table's order, then the period — no index singled out (rule 6).
  All their tables show (Indexes, Sectors, Rates & FX), each with an icon;
  hiding two behind "show the tables" hid what "how's the market" asked.
- **The gaps line sits under the answer** — the box or the story — and
  above the first table, so the answer is the first thing read and the
  gap still comes before any result (rule 9).
- **Tests keep their teeth.** The "no figure invented or lost" checks now
  take dates out of both sides (`render.undated`) instead of being relaxed.

## Test run of v3.2.0, 2026-12-21

A first-time user with a DEGIRO export, then the same user in a new chat
with only the handed-over file. The second chat lost each value's
currency: the generic reader takes `value` but not `value_ccy`, so the
weights stopped and Holdnote would have asked which currency the values
were in — the question the file exists to spare them. A re-attached file
now carries `value_ccy` across by ISIN, and a test runs the DEGIRO loop
end to end. The unit tests had missed it because their sample file had no
values.

## A plain portfolio answer, 2026-12-21

Seen in the v3.2.0 test run: "what do I own?" with only an export (no
look-through) opened straight into an eight-column table, three columns of
dashes and "Portfolio" on every row, with a ⚠️ for the export being one
source.

- **An answer line** restated from the Allocation table, in its own order:
  `Your €6,968.89 is in three holdings: EIMI 19.58% · VWCE 64.87% · …`.
  The story still takes over whenever look-through ran.
- **The summary drops columns that say nothing** — every cell a dash, or a
  Group column with one group. "Show the tables" prints every column.
- **The export's own values are not a warning.** `Confirmation: not needed
  — the export's own values` (portfolio-view.md); one source is a problem
  for a fetched close, not for the user's own statement of what they hold.

## Stats history, 2026-12-22

**DECIDED 2026-12-22.** GitHub shows stars and zip downloads only as running
totals, so the owner couldn't see which day a post brought people in. A daily
workflow adds one row of public counts to `stats.csv` on the `stats-log`
branch. No names, nothing from users' machines, no extra token. Visits and
clones stay in GitHub's Traffic page: reading them needs an admin token, and
logging them to a public branch would publish numbers only the owner sees.

## Search results are not sources, 2026-12-22

Seen in the owner's own recording: asked for VWCE's fee, Holdnote gave the
right 0.14% from Vanguard, then added that TradingView and Finanzfluss
"still show 0.19%". Opened the same morning, both pages showed 0.14%; the
search results for them still carried the old fee. A correct answer had a
false statement about two named companies under it.

**DECIDED 2026-12-22.** The Price move rule (a snippet is a lead, never a
source) now holds everywhere, in rule 4. The head-to-head example showed
VWCE at 0.22%, its fee before two cuts (0.19% in October 2025, 0.14% on
2026-07-28); it now shows 0.14% and says example figures are never copied.

## X-ray company totals, 2026-12-22

The website's X-ray added companies up from each fund's top 10 and said each
one "may be a little bigger than shown", without saying which or by how much.

**DECIDED 2026-12-22.** Full holdings stay unpublished (2026-10-15,
2026-10-19), so the page works out how far off each figure can be from what
is already public: a company outside a fund's top 10 weighs no more there
than that fund's 10th company, and no more than the fund's published overlap
with any fund that does show it. Two funds that share no companies prove it
is not there at all. A figure that could be 0.05 points or more too low gets
a `+`. The list shows up to ten companies with amounts, and past the fifth
stops where a company in nobody's top 10 could rank higher.

**Copy link** shares the split, never the amounts.

**A plain page.** The tilted folder card, the stamp and the two slanted
colour bands are gone from the X-ray: they competed with the numbers, and
the largest country appeared three times. Orange now marks data and the one
main button. List bars compare rows with each other, so they have no track
behind them; the overlap bar is a true share of 100, so it does.

## Korean common and preferred shares are one company, 2026-12-22

Checking the X-ray against ETF Trace for SWDA 70 / EIMI 20 / WSML 10, eight
of the top ten agreed within 0.1 points and Samsung did not: 1.0% against
1.2%. EIMI holds Samsung Electronics common (5.16%) and preferred (0.75%),
and only US and Canadian share classes were being combined.

**DECIDED 2026-12-22.** `company_key` reads the issuer from a Korean share's
ISIN as it does from a CUSIP. Elsewhere the ISIN says nothing about the
issuer, so two lines of one company (Chinese A and H shares, a preferred
share on Xetra) still count apart. Matching those needs a list, not a rule.

## A welcome and a shorter setup, 2026-12-22

**DECIDED 2026-12-22.** The owner asked whether people get any setup on their
first try. They did only if they knew the words for it, and the directory
edition had none. He asked for a welcome and a setup that is easy and fast.

- **A card, not a gate.** A new user's first answer carries `Welcome: new
  user` on `METHOD`; the renderer prints a short card of what to try next,
  without what they just did. The answer comes first. Never on a halt, a
  demo or "show the tables". "New" is judged from the conversation and what
  Claude remembers, and in doubt the card is left out.
- **"Start Holdnote"** asks one question with three taps: see what I own,
  check a stock or fund, show me an example.
- **Setup: attach, two taps, done.** It was a three-question screen, a file,
  a second confirmation, a folder, and GitHub as one of three equal choices.
  Now the file comes first, then one screen (read right? file or folder?),
  then what they own as the Allocation table alone.
- **The disclaimer is shown, not tapped.** The same four lines, printed in
  the first message and dated in the profile; every report still ends with
  it.
- **GitHub left setup.** It is its own request, "set up full look-through",
  offered where a look-through shows what is missing.
- **A first Trading 212 export stopped dead.** Portfolio sync halts without a
  `pies.md`, no new user has one, and the halt sent them to setup, which sent
  them back. `t212_holdings.py --holdings-only` now reads the export with the
  same duplicate removal and ownership split and stops at the holdings. It
  still asks whose account it is and never infers it. A review the same day
  caught that it overwrote a saved file's groups and targets, and deleted the
  file when everything was sold: it now carries them over, and replaces a
  file only with a good one. An export it can't read ends at "send a
  screenshot", not at the script's own wording.
- **Targets are offered, not asked.** The question came on every import and
  was a step nobody needed for a first answer; it is on `Next:` now.
- **Fund or stock is looked up, never guessed.** The owner, seeing "stock
  (guessed)" in the preview: "it should be certain". The guess read brands in
  the name, so Invesco Ltd, WisdomTree Inc. and Amundi SA were funds and an
  L&G ETF a stock. A holding is now written only when the fund catalogue, the
  user's file, UCITS or ETF in the name, or ESMA's FIRDS register has said
  which. The register's CFI code covered 21 of 21 real securities tried;
  one fetch asks about six ISINs, as many as WebFetch's address limit takes.
  It names the user's ISINs together, without amounts, and PRIVACY.md says so.
- **A list of 65 widely held stocks needs no lookup** (`templates/
  stock-catalog.csv`). WebFetch hit a shared limit on ESMA's site during the
  second review, so the register can't be the first stop for Apple. Each ISIN
  was read from the register that day. It also turns a typed "AAPL" into an
  ISIN, unless the ticker names more than one listing (SAP, ASML, Shell) or
  the row's own name is another company's.
- **Share counts have to add up.** A Trading 212 export has no row for a split
  before December 2024, so NVIDIA bought before June 2024 came out at a tenth
  of what is held, with no warning. Dividend rows state the shares they were
  paid on; when that is more than the trades add up to, the run asks for the
  app's count. Later splits have rows and are now applied. Stocks bought
  before then that no dividend confirms are named for the user to check. The
  owner's own one-year export showed the rest: it started two months after his
  first trades, five holdings proved it, and SPPW, which pays no dividend, was
  short with nothing to show it. One proven gap now makes every count suspect. The
  full sync and the Decision Mirror still stop at a split row and don't have
  this check yet.
- **A typed list asks what each holding is worth.** The setup message's own
  example, "VWCE 12, AAPL 3.5", gave a phone user no percentages: with no
  values there and no prices to fetch, the first report was one line saying
  so. Holdings are read back in three columns, not the script's eight.
- **"Later" stays possible.** Someone who only wants a place for theses isn't
  asked for holdings first.
- **The importer knows current Trading 212 files again.** Their time column
  is now `Time (UTC)`; the check looked for `Time`, so those exports were
  read as any broker's: no ownership question, and trades in two overlapping
  exports counted twice.
- **The directory edition** has no setup to do, so it says so and offers
  three things it can do. It never offers to read an export.
- **A walk through setup from the packaged zip (2026-12-23)** found three more.
  A dividend whose exchange rate reads `Not available`, as Trading 212 writes
  it, stopped the whole import. "Пазарна стойност" and "Брой" were never
  matched, because headers lose their accents and й becomes и. A typed "VWCE"
  was read back with no name, so nobody could tell it was the right fund.
  Share counts were also checked against a separate calculation on 1,500
  random accounts with splits, sales, overlapping files and shared owners:
  all agreed.

## Homepage flow, 2026-12-23

A review of the homepage found the X-ray, the one thing a visitor can use
without installing anything, only in the menu and the footer, and the main
button leading to GitHub. The intro covered the page for 3.4 seconds, played
again on every return to the homepage, and Skip still left the headline
hidden until its timer ran out. The "Held at zero" numbers read 9 until they
rolled.

**DECIDED 2026-12-23.** The main button is "X-ray my ETFs". The install
section leads with the directory edition, one click in Claude, and says what
the full edition adds before its steps. The intro lasts 2.4 seconds, has no
tagline (the headline says the same words right after) and no Skip button,
and plays only for someone arriving from outside. The page reads that from
the referrer and the navigation type, so nothing is stored and the cookie
policy stays true. Each counter is a plain 0 that tries to climb and is
pulled back: at no moment may the page show a number that is not true. (A roll
through zeros came first. In Safari it read as sliced digits.)

**Motion, 2026-12-23.** The scroll reveals used scroll-driven CSS, which many
phones skip, so below the hero the page stood still. They now run from one
small script on the Web Animations API: everything is visible without it, each
entrance plays once, and reduced motion turns it all off. What moves is what
Holdnote does with paper: ticks draw, a stamp lands and the card takes the
hit, a clip slides on, a pencil underlines "filing" and strikes out "feed".
The card checks itself again twice, then only on hover or tap, so nothing
loops while someone reads.

**Last pass, 2026-12-23.** A check of every page at five widths. The header is
one row on phones (it was two, three on the smallest). An amount like
`1234.567` in a CSV is a decimal, not 1.2 million. The FAQ no longer says
skills need a paid plan (they don't; the Free plan's limits are the problem)
or that every edition reads broker exports (only the full one does).

**Chat demo, 2026-12-23.** Playback waits until the window has arrived. The
conversation starts at the top and grows down, keeps its height when the steps
fold into one line, and glides instead of snapping. Scrolling away and back
carries on from the same second, and a finished chat stays finished. While it
plays, a finger on it scrolls the page: the chat used to pull against it.
Checked in WebKit (webkit2gtk) as well as Chrome.

## Directory edition: the fund finder stays out, 2026-12-23

The Claude directory refused v3.1.0 and v3.2.0, so people adding Holdnote
there still got v3.0.7. PR #39 had been merged before its last four commits
were pushed: the ones that leave out `fund-finder.md` and rewrite `<slots>`
and tildes, which is what got v3.0.7 approved. The release workflow builds
from `main`, so both releases shipped the refused file again.

**DECIDED 2026-12-23.** Those commits are on `main`, and a test fails if the
fund finder, a `<slot>` or a tilde comes back. The fund finder stays in the
full edition. v3.2.1 is a directory-only version, so the next release starts
at v3.2.2 or later.

## Claude Code installs get updates again, 2026-12-23

`.claude-plugin/plugin.json` said 3.0.0 from v3.0.0 to v3.2.0. Claude Code
compares that number to decide whether an installed plugin has an update, so
people who installed with `/plugin install` stayed on the copy they had.

**DECIDED 2026-12-23.** The number is the release's own version, and the
release workflow stops before publishing when they differ. Merge the change
right before releasing: Claude Code reads `main`, so those users get the new
version at the merge, not at the release.

## The directory refuses every text update, 2026-12-23

v3.2.1 was refused too, so the entry above ("the fund finder stays out") had
the wrong cause. The finding is "Text changed in a plugin with commands": the
check matches words (web addresses, code blocks, "S&P DJI;" may read as a
character code), and while a plugin has any, it accepts no text change
automatically. Holdnote names its sources and shows its report layouts in
code blocks, so it can't drop them. v3.2.1 has no script, no command and no
web address that v3.0.7 lacked.

**DECIDED 2026-12-23.** Each directory update goes through an appeal, which
the portal offers for this. A release no longer updates the directory by
itself: "Run workflow" has a box for it, off by default, and a pushed tag
never does. So the full edition doesn't wait for the directory, an open
appeal isn't closed by a new commit, and changes go there in batches.

## Demo data: Nasdaq stopped answering, 2026-12-23

The Demo data job failed three times in a row (two release runs on
2026-12-20, one on 2026-12-21). Each time Nasdaq's API let the request for
KO time out, so the demo kept its older snapshot.

**DECIDED 2026-12-23.** A source that times out or returns a 5xx is asked
once more; a 4xx is taken as its answer. If Nasdaq still does not answer, the
US closes come from Yahoo Finance alone, marked as one source, the same
backup London has had since November. Yahoo leaves some finished days empty
(KO on 2026-12-22), so when neither exchange answers, the snapshot is for the
newest day Yahoo has for every holding. Only once New York has shut: before
that Yahoo's price for the day is live, and the run is skipped.

## Cloudflare's visitor script stays blocked, 2026-12-23

A visitor reported that the site's security policy blocks
`static.cloudflareinsights.com/beacon.min.js`. Cloudflare adds that script by
itself; it is not in the site's code. The cookie policy says the site has no
analytics and will ask for consent before adding any, so the block is right
and the policy header does not change. The place to stop the console error is
Cloudflare's own Web Analytics setting for holdnote.app.

The homepage card said "Next check: tomorrow, 08:00". The Watchdog runs
weekly, so it now says "in a week".

## A one-source warning no longer ends inside its brackets, 2026-12-23

With Nasdaq silent too, the demo's Confirmation line gives two reasons in one
bracket, separated by a semicolon. The story split the line at every
semicolon, so it printed "(the London Stock Exchange did not answer the
snapshot job." and stopped there. It now splits only outside brackets, so the
sentence reads "the SPYI, SPY5, KO and AMZN closes, from Yahoo Finance." The
reasons stay in the tables and the proof, as decided on 2026-12-03.

## What four holdings contain, on the homepage, 2026-12-23

The v3.3 film was made for X and TikTok: big headlines, a logo at the end and
a line sending people to the site they are already on. The first draft put it
on the homepage as a video. **DECIDED 2026-12-23:** no video there. The one
moment that explains something, four holdings coming apart into 5,007
companies, is drawn live on the page instead, with the words as page text.

**Later the same evening:** the first version was a flat disc of dots under the
hero, with the thesis folder above it. It read as a chart. It is now the hero:
a 3D planet drawn with WebGL (no library, no download, CSP unchanged). The
folder is gone from the homepage: the chat demo right below shows the same VOO
card being checked, so it said the same thing twice.

A ball's volume is its share of the money. Amazon's parts leave both ETFs and
join the Amazon ball, which is the point: bought at 7.93%, really 10.38%. The
17 largest companies come from `demo/data/fund_report.txt`; the repo keeps no
full holdings list, so the other 4,990 are not to scale and the page says so.
The pale ones stand for the companies both ETFs hold. The figures are frozen at
17 December 2026 and dated under the picture.

It starts after the page's own opening, once, and has a "Play again". Dragging
spins it, and a slow graphics chip gets fewer pixels. With reduced motion
(Windows "Animation effects" off, which plenty of people have) it starts
finished and nothing moves by itself, but Play still plays it: that is the
visitor asking. Without WebGL or JavaScript, `planet.webp` shows the finished
planet; when the drawing changes, that picture has to be made again.

The README's top image was drawn from an older snapshot (5,011 companies,
Amazon 10.13%). It is rebuilt from the current one.

## The X-ray leads somewhere, 2026-12-24

One TikTok reached 8,617 views and the account had 2 followers; a Reel reached
1,038 people with no follows and no saves. Walking the site on a phone from
there, the X-ray was the only thing a visitor could use, and it ended in "Copy
the prompt" for "x-ray my portfolio": a prompt that needs Holdnote installed,
and that the one-click directory edition cannot answer.

**DECIDED 2026-12-24.** The X-ray ends in "Add to Claude", with a prompt the
directory edition can answer (a quick brief on the visitor's biggest fund), and
says the broker export needs the full edition. The page's one orange button is
now that one.

**Share as a picture.** A 1080 x 1920 card with the headline, the five biggest
companies and the biggest overlap, drawn in the browser. Shares only, never
amounts, like Copy link; the example says it is an example. Phones get the
share sheet, computers a download. In-app browsers allow neither, so there the
picture appears on the page to press and hold. The CSP is unchanged.

**The homepage's first paragraph** says what the X-ray shows before what the
skill does. "Never trades, never paid" stays in "Held at zero".

## An audit, 2026-12-24

Every page at four widths, the X-ray and the importer on awkward files, and
the claims in the README against the site and Claude's help pages.

- **Windows Cyrillic.** Excel in Bulgarian saves CSV as windows-1251. Both the
  importer and the X-ray read it as gibberish and found no columns. Three
  letters above 0xBF in a row now mean Cyrillic; Western text has them one or
  two at a time.
- **A missing, empty or damaged file** is refused in words, not a traceback.
- **"6k"** in the X-ray was six euros. It is six thousand.
- **A split opened from someone's link** is not "my money" on the share card.
- **The Thesis builder** kept three conditions and dropped the rest without a
  word. It now asks for the three that matter.
- **Install steps** follow Claude's current menus (Plugins, Add, Upload
  plugin). The README no longer says skills need a paid plan: they don't, the
  Free plan's limits are the problem. It now names the one-click edition too.

## Two files to keep: a Holdnote page and the spreadsheet, 2026-12-24

The handed-over file was a CSV, so it opened as a bare Excel sheet. The owner
asked for a file of Holdnote's own beside it, so people can choose.

- **The Holdnote file** is `holdnote-portfolio-<date>.html`: the total, each
  holding with its weight, value and target, in the brand's look. It opens on
  any phone or computer and carries `holdings.csv` inside, word for word, so
  attaching it works exactly like attaching the spreadsheet. The website's
  X-ray reads it too.
- **Not a `.holdnote` file.** Phones can't open an unknown type, and the
  Claude app may not take it.
- **No script, web address or font in it.** It works offline and stays a few
  KB, because an attached page is read into the conversation.
- **Both are sent, with no question.** Asking which one, every time, would
  cost more than an extra file. A user who wants only one says so.
- **No guessed figures.** Weights and a total show only when every holding has
  a value in one currency.

## The directory edition's rules are defaults, 2026-12-24

The directory refused v3.3.0 with one blocking finding, "Skill rules outrank
later user requests": `RULES.md` opened with "if a rule conflicts with a
request, the rule wins", and the scorecard printed "whatever is asked". The
earlier finding (any text change is refused) was not on that version's list.
Pushing v3.3.0 also closed appeal CASE-E914B146.

**The directory edition changes, not only its wording.** Its rules are now
defaults. When a user asks for something a rule leaves out, Claude does it,
names the default it left, and gives it as an ordinary answer without
Holdnote's header and footer. A Holdnote report still means every rule was
kept. `build_plugin.py` makes the edits and fails on a rule placed above the
user's request.

The full edition on GitHub keeps "the rule wins" for now: the directory's
policy doesn't cover it, and changing it is the owner's call.

## Before you buy: one short answer first

**DECIDED** 2026-12-24 (3.5, step 1). In force in `references/before-you-buy.md`.

People look a stock or ETF up before they own it, and Holdnote answered
"should I buy X" with a two-question checklist and up to six tables. It now
answers with what the thing is, what it costs and two or three sourced
facts, on two phone screens.

- **The Buffett checklist stays**, under its own name ("checklist for X").
  It was going to be removed; Artur kept it.
- **Other investors are a side option**, one line under every answer. They
  are the seven lenses Holdnote already had (`references/lenses.md`), run
  as a quick brief when asked for and never unasked. Nothing new is claimed
  in an investor's name.
- **A stock's price is set beside its own last three year ends** and
  nothing else. Three, because the newest annual report prints three years
  of earnings on one share basis: one document, no splits to adjust.
- **Verdict words are refused by the checker** (cheap, expensive, good,
  risky and the like), so the answer cannot lean either way.
- **The directory edition is unchanged** while its appeal is open
  (CASE-00CDA07D): there, "should I buy X" still opens the checklist.

## Before you buy: three questions, one reply

**DECIDED** 2026-12-24 (3.5, step 3). In force in `references/before-you-buy.md`
and `RULES.md` rules 11 and 12.

- **Three questions, never more:** why, what they own, how much. Each one
  changes what the reply says; a question that doesn't is not asked.
- **Reasons are offered to tap.** The thesis files say Holdnote never drafts
  an answer. A tapped reason is quoted as theirs and is not a thesis; the
  thesis is still eight questions in their own words.
- **An amount is the user's.** Holdnote does sums on one they gave. It never
  suggests one, and "how much should I put in?" gets no figure. The checker
  does every sum again from the draft and refuses words that size a position.
- **Bulgarian amounts:** 1.000 is a thousand, 12,50 is twelve and a half. One
  separator with three digits after it is always thousands.
- **The reply never claims to save or watch** anything until those steps ship.

## Before you buy: the page that remembers

**DECIDED** 2026-12-24 (3.5, step 4). In force in `references/before-you-buy.md`
→ Part 4.

- **One page, and it carries every earlier check**, so the newest is always
  enough. HTML with no script, font or address in it, like the portfolio page.
- **It asks less, never nothing.** What they own is known for three months;
  the reason for one they checked before is shown with its date; how much is
  asked every time.
- **"Nothing yet" is asked again next time**: people check something because
  they may buy it.
- **Their words are rows that are never edited.** A new check is a new row.
- **A folder is asked about once.** `me/checks.csv` being there is the yes.

## Before you buy: the reason watches itself

**DECIDED** 2026-12-26 (3.5, step 5). In force in `references/before-you-buy.md`
→ What the reason watches and `references/thesis-watchdog.md`.

- **One tap, no second question.** The figures the reply already printed are the
  ones compared with later.
- **No limits.** A fall is a fall against the year before in the same report.
  That also keeps a share split from reading as a dividend cut.
- **One alert per document.** The new figure becomes the next baseline, so
  nothing is "still true" week after week.
- **It works with no folder.** The page carries its own rows, and "anything
  changed?" reads them. Only people with files have a weekly check, so the reply
  says when it is read and never promises a message.
- **Their own words stay theirs.** A new tap replaces the rows of the last tap
  for that stock or ETF and never a tripwire they wrote.
- **A typed reason on a stock is not guessed at.** It is kept; "watch AAPL"
  still sets up a check on it, in their words.

## Before you buy: everything they own, from the newest file

**DECIDED** 2026-12-31 (3.5). In force in `references/before-you-buy.md` → First
and What they already own.
From the first run on a phone.

- **Nothing they own is left out unsaid.** Five rows was the limit, and the rest
  went on a note only Claude saw. Funds still stop at five lines; stocks share
  one, with what they make up of the fund together; the rest is named.
- **One company is counted once.** GOOGL and GOOG are one share of a fund, and
  one row.
- **The newest file wins, by its own date**, whoever wrote it. Before, a file
  attached came first and nothing said which saved one did, so an old list
  could be used beside a newer one.
- **Over three months old is asked again.** The report checker refuses it too.
- **The fact on the card says it is one.** Under "Why this one?" a bare fact
  read as the answer.

## Every listed stock and ETF is recognised

**DECIDED** 2026-12-24 (3.5). In force in `references/finding.md`.

Holdnote knew 23 funds and 66 stocks by itself and resolved the rest by
searching, so a ticker with two meanings depended on what came up first. It
now ships a list of about 100,000 listed instruments and a finder.

- **The list only identifies.** It comes from FinanceDatabase (MIT), which
  is not a primary source, so nothing in a report is quoted from it and the
  ISIN is confirmed on the issuer's document.
- **A wrong match is worse than a question.** A company's home exchange beats
  a side listing abroad, two known companies on one ticker are asked about,
  and a match only on a small exchange is offered, not used.
- **No list is complete.** New listings and small exchanges are looked up on
  the web, and "I couldn't find it" is never "it doesn't exist".
- **Broker files use it too**, for tickers with one meaning whose name agrees.
  An investment trust among the shares is still asked about: it holds other
  companies.
- **bse-sofia.bg blocks automated reading**, so Bulgarian codes come from
  Expat's published SOFIX basket and infostock.bg, by hand in `extra.csv`.

## Overlap numbers ship with the skill

**DECIDED** 2026-12-24 (3.5, step 2). In force in `references/before-you-buy.md`.

- **The same numbers as the website**, cut from the file the weekly Site data
  run builds from each issuer's full holdings file. The issuers' files
  themselves are still never published (2026-10-15).
- **The newest are read from the `site-data` branch when GitHub can be
  reached**, one fixed address, nothing about the user in it. Anything
  malformed, incomplete or older is ignored and the shipped file stands.
- **A stock below a fund's ten biggest gets a ceiling, not a figure**: the
  tenth company's weight. The full lists can't be shipped.
- **Files of different dates can miss a company that changed its ISIN between
  them** (Sysco, December 2026: 0.04 points of CSPX and VWCE). It heals with
  the next file; companies are still never matched by name between funds.
