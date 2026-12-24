# Before you buy

Reference for Holdnote (`holdnote`). Follow `RULES.md`.

For someone looking at one stock or ETF they don't own yet: "I'm thinking
of buying CSPX", "should I buy AAPL", "is VWCE worth it", "before I buy X".
One short answer that fits on two phone screens. It gives the facts worth
having first and never answers the question itself: no verdict, no score, no
word for good, bad, cheap or expensive (rules 6 and 11).

`Mode: Before you buy`

- **One instrument.** Two named is a Head-to-head. None named ("what should
  I buy?") is plain prose: Holdnote does not pick.
- **"Checklist for X"** is `references/checklist.md`, the longer way in.
- **"Full brief on X"** is the stock or fund brief.

## What they already own

When they said it ("I own VWCE"), attached a broker file or a Holdnote page,
or have saved holdings: run it, and print its rows as `You own`, the second
table. Never ask for it here, and never print the table without it.

```
python3 <skill>/scripts/before.py own <asked> <held> [<held> …]

You own
| You own | Overlap | Same companies | Date |
```

Give the ISIN where a file states it or `find.py` asked: SPYD is one ETF in
Europe and another in the US. A cell ending `ask which` is asked about, not
printed. At most five rows, their largest holdings first. Overlap is the one figure of
`references/portfolio-view.md` → Overlap analysis, from the issuers' full
files, for 23 funds and their other share classes. A stock against a fund is
exact among the fund's ten biggest companies and a ceiling below them. Rows
are never added up: two funds can overlap through the same companies.

`Not available — no shipped numbers`: when the holdings file of both funds can
be read (`scripts/fund_holdings.py`), use that; otherwise the row stays.

**"How much do CSPX and VWCE overlap?"** — two to four funds, nothing else
asked — is `Mode: Fund overlap`, one table, printed by
`before.py overlap <fund> <fund> [<fund> <fund>]`:

```
Mode: Fund overlap

Pairs
| Pair | Overlap | Same companies | Date |
```

No word on whether an overlap is much, little or a problem. `METHOD` →
`Next:` offers `say "CSPX vs VWCE"` for everything else side by side.

## What to fetch

Only what the answer prints. Nothing is opened to fill a table nobody sees.

- **ETF:** the KID or factsheet, for what it holds, its index and its fee;
  the issuer's holdings page or factsheet, for its size and concentration.
  Then the other funds on the same index:
  ```
  python3 <skill>/scripts/before.py peers <ISIN or ticker>
  ```
  It prints `Cost` rows from the shipped ledger, each with the day it was
  read. `none` means the ledger has no other fund on that index: print the
  one row, and offer `which ETFs track <index>?` on `Next:`. A fund the
  ledger does not hold (VUAA, SPYL) gets its own row from its own document,
  and the rest from the same command, with `--index "S&P 500"` when it asks
  for one. An `Old:` line names
  fees to read again. Never run the fund finder for this.
- **Stock:** the newest annual report, which prints three years of earnings
  and dividends per share on one share basis; the last four quarters'
  earnings when a quarterly report is newer; the newest close, and the last
  close on or before each of those three year ends
  (`references/no-browser.md` → Closes). Then the sums:
  ```
  python3 <skill>/scripts/before.py past --price <close> --year <day> <close> <eps> <dividend> …
  ```

## RESULT

```
Mode: Before you buy
What it is: CSPX is an ETF that holds the 500 companies of the S&P 500.

Cost
| Fund | ISIN | Yearly fee | Dividends | Read |

Worth knowing
| Fact | Source | Date |
```

A stock prints `Price` in place of `Cost`:

```
Price
| Measure | Now | Its own past | Source |
```

**What it is.** One sentence, 25 words at most, that someone who has never
invested can follow. A company: what it sells and to whom. A fund: what it
holds.

**Cost.** The fund asked about first, then up to four others on the same
index, by ticker A to Z, never by fee. `Yearly fee` is a percentage or `Not
available`. `Dividends` is `Kept in the fund`, `Paid out` or `Not
available`; the report says it, so `Worth knowing` does not repeat it. `Read` is the date of the document or the day the page was read.

**Price.** `Price to earnings` always, on trailing earnings; `Dividend
yield` when it pays one. `Its own past` is the same measure at the
company's last three year ends, `37.5x (Sep 2024), 34.2x (Sep 2025), 38.0x
(Sep 2026)`, as `before.py past` prints it, or `Not available`. No other
company, no market average, and no word on what the comparison means. A
company with no profit: `Not available — no profit in the last 12 months`.

Price and per-share figures are in one unit and on one share basis: a London
price is in pence, a depositary receipt can stand for several shares, and a
split after the annual report changes the price but not the report. Convert
first, and say so in `METHOD`; where that can't be settled, the cell is `Not
available`. A dividend that stopped prints as `0%`, never left out.

**Which figure, when several are printed** (all met on 2026-12-24):

- **Fee:** the issuer's newest dated document. Search results still carry
  old ones: Xtrackers MSCI World at 0.19%, cut to 0.12% since. Screeners and
  brokers disagree with each other and settle nothing.
- **Earnings:** the reported (statutory) diluted figure, basic where the
  report prints no diluted one. Never "underlying" or "adjusted":
  Rolls-Royce's 2025 was 69.41p reported and 29.55p underlying. When the two
  differ by more than a quarter, that is a `Worth knowing` row, both named.
  Never a screener's figure, never a forecast.
- **Two currencies:** a report in leva and a price in euro (Bulgarian
  companies' 2025 reports), dollars and pence, a receipt in dollars. Give
  `before.py past` the rate: `--rate 1.95583`. Each past year end keeps its
  own close and figures in one currency.
- **A new company** has no year end on the market: leave `--year` out and give
  `--eps` and `--listed "Nov 2026"`.

**The price's date.** `METHOD` states it, `Price: close of 2026-12-23,
342.43`, and the report prints it. Outside the US a close comes from the
exchange's own quote page or two finance pages that agree on the same day
(London Stock Exchange, Yahoo Finance, Investing.com and Morningstar all
answered a search on 2026-12-24). One page alone is printed as `single
source` in `METHOD`. Small exchanges can be weeks behind: the newest close
found is used and its date shown, never called today's.

**Worth knowing.** Two or three facts, 20 words at most each, from the
instrument's own documents: what would surprise a person who only knows its
name. In this order of preference:

1. accounts withdrawn, restated or filed late, always, when there are any
   (Richtech Robotics, June 2026);
2. a risk or a change the newest document states (a red flag:
   `references/brief-layout.md` → Red flags);
3. concentration: how much the ten biggest companies, one country, one
   product or one customer make up;
4. how sales or profit moved in the last full year.

Each row names its document and that document's date. Never a prediction,
never the agent's own worry.

**Rounding.** Never `100%` or `0%` unless it is exactly that: write `almost
all` or `less than 1%`.

## Send the answer before asking anything

A question card can cover the text written before it. Send the checked
report as its own message first (`SendUserMessage` where the run has it),
then ask. Where there is no such tool, the report is the end of the reply
and any question is plain text under it.

## The investor check

Every answer ends with a side option the report prints by itself, from the
instrument's kind:

- stock: Buffett, Graham, Lynch, Greenblatt, Piotroski, Terry Smith, Munger
- ETF: Buffett, Bogle

"Check it like Graham", "Buffett check", "what would the Lynch test show?"
run a quick brief on the same instrument (`references/brief-layout.md` →
Quick brief) with that lens (`references/lenses.md`). It shows which tests
the numbers meet. It never says what the investor would think of it, and
Holdnote never runs it unasked.

## A stopped run

What could be read prints; the rest is named on `Not available:`. With
neither a fee nor a price, `STATUS` is `Halted` and no table is owed.

## METHOD

`Next:` offers the full brief, or the fund finder when `Cost` has one row:

```
Next:              say "full brief on CSPX" for everything else
```
