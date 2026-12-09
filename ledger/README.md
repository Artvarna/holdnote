# Holdnote's shared ledger

Measured figures that do not change once a fiscal or calendar year is
closed, so one careful reading serves every user until the next report.
The fund finder (`references/fund-finder.md`) and fund briefs read these
first and fetch only what is missing.

**Nothing here is estimated.** Every value is copied as the source prints
it (no rounding, no conversion), with the document, its printed pages and
the dates. `scripts/ledger.py` does all arithmetic; `python3
scripts/ledger.py check` must print `ok` before a change is merged, and
the tests run it.

## withholding.csv — dividend withholding a fund paid

One row per sub-fund and fiscal year, from its audited annual report.

| Column | What it holds |
|---|---|
| `sub_fund`, `umbrella` | names as the report prints them |
| `isins` | every unhedged share-class ISIN of the sub-fund confirmed on an issuer document, space-separated |
| `fy_end` | the fiscal year's last day |
| `currency`, `units` | as the statements print them (`1000` for USD'000) |
| `dividend_income` | gross dividend income: the Operating income note's dividend line (iShares) or the statement's Dividend income line (SSGA) |
| `withholding_tax` | the Taxation note's "Non-reclaimable overseas income withholding tax" (iShares) or "Withholding tax on investment income" (SSGA), without the minus sign |
| `net_assets_open`, `net_assets_close` | net assets attributable to holders at the start and end of the year |
| `source_url`, `pages` | the report and the printed pages each figure was read from |
| `published`, `retrieved` | the report's date (`YYYY-MM-DD`, `YYYY-MM` where only the month is printed, or `not stated`) and the reading's |

Rate = withholding ÷ dividends; drag = withholding ÷ the average of the two
net assets. Never a treaty rate, never the investor's own tax.

## tracking.csv — calendar-year tracking difference

One row per share class and calendar year: the fund's and the index's
total return as one issuer document prints them, at that document's
precision. A two-decimal factsheet is preferred over a one-decimal web page.
Difference = fund − index, at the coarser of the two precisions.

## Adding a row

Read the figure from the issuer's own document, add the row, run `python3
scripts/ledger.py check`, and open a pull request naming the document.
