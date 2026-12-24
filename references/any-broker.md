# Any broker

Reference for Holdnote (`holdnote`). Follow `RULES.md`.

Turns what the user owns, from **any** investment app or website, into
`holdings.csv`: the one broker-neutral file the Allocation, Look-through and
Stocks tables read. A Trading 212 history export has its own reader: with a
`me/pies.md`, Portfolio sync (`references/portfolio-sync.md`); without one,
Trading 212, first time, below.

`<skill>` below is the folder this skill's `SKILL.md` is in. Every command
runs in **Claude's workspace**, on files there; nothing needs the user's
computer except reading or saving their files (`SKILL.md` → Your files).

## What the user can give

Whichever is easiest for them — never insist on one:

1. **An export file** — a positions / portfolio / holdings export is best; a
   transaction history of buys and sells also works. CSV, TSV, TXT or Excel
   (`.xlsx`). Where to find it: the app's portfolio, holdings or statements
   page, under Export, Download or CSV. Do not recite a broker's menu path
   from memory — menus change; if the user can't find it, look it up in that
   broker's own help pages.
2. **A screenshot** of the holdings screen.
3. **A typed list** — `VWCE 12, AAPL 3.5`.
4. **Either file Holdnote gave them last time** —
   `holdnote-portfolio-<date>.html` or `holdnote-holdings-<date>.csv` (Hand
   it over, below). Import it like an export; both hold the same rows. The fastest of all:
   no columns to find, nothing to confirm.

Several files at once are fine (two brokers, two accounts): the importer sums
them by ISIN.

## Steps

1. **Into a file.** An attached export is used as it is. A screenshot or a
   typed list is written by the run into `holdings-input.csv` with the header
   `ticker,name,isin,quantity,value`, one row per line the user showed,
   copying exactly what is there — a value with its currency sign or code as
   shown (`€1,234.56`) — and leaving a cell empty when it is not shown. The
   values let the portfolio view weigh holdings with no prices to fetch. A
   screenshot that shows values but no quantities: ask for the quantities.
   **A quantity is never derived from value ÷ price.**
2. **Import.**
   ```
   python3 <skill>/scripts/import_holdings.py <file> [<file> ...] -o <holdings.csv> --handover <out dir>
   ```
   `--handover` also writes `holdnote-portfolio-<as_of>.html` and
   `holdnote-holdings-<as_of>.csv` into that folder: the two files Step 7
   hands over.
   `-o` is the user's saved `me/holdings.csv` when one exists (copy it into
   the workspace first), so a re-import keeps their kinds, groups and
   targets; otherwise `me/holdings.csv` in the workspace.
3. **Exit 2 — needs input.** Do exactly what the message names, then run
   again with the same files:
   - `no ISIN for …`: find each in a primary source — the issuer's fund page
     for an ETF, the exchange's listing page or the broker's own instrument
     page for a stock. One ticker can be several listings; when the source
     shows more than one, ask the user which exchange or currency theirs
     trades in. Pass `--isin TICKER=ISIN`. The script rejects an ISIN whose
     check digit is wrong.
     A crypto coin has no ISIN and is not covered: `--skip BTC`, and name it
     in `CONTEXT` → `Not available`.
   - `not a valid ISIN (check digit)`: the export itself has a typo. Show
     the user the code it printed and ask for the right one (or find it as
     above); never correct a digit by guessing.
   - `fund or stock not known for …`: never guess it and never ask the user.
     Fetch the register addresses the message prints, one after the other,
     asking for "every isin with its gnr_cfi_code, exactly", and pass each
     code with `--cfi ISIN=CODE`; the script reads the class. A fetch refused
     for a limit: once more after another step, then the built-in browser,
     where the page opens as plain text. Not in the register, or not
     reachable: the issuer's or the exchange's own page, or for a US company
     its EDGAR filings, and `--kind ISIN=fund|stock`. Ask the user only when
     no source says.
   - `no quantity column`: the message lists the headers. Pick the one that
     counts shares or units, or ask the user when two could; pass
     `--map quantity="<header>"`.
4. **Exit 1 — refused.** Print the reason in one line. A Trading 212 history
   goes to its own reader (Trading 212, first time); a history with splits or
   transfers needs a positions export or a screenshot instead.
5. **Exit 0 — confirm.** Show every row the script printed, in three columns
   that fit a phone: Holding (its name, else its ticker), Shares, and Value
   when there is one. No ISINs, groups or targets, and no figure changed. An
   `ISIN filled in` holding is shown by its full name, which is how the user
   can tell it is the right one. Then one `AskUserQuestion`: `Looks right` · `Fix something`. Skip this step when
   the script prints `Holdnote holdings file: already checked`: the user
   re-attached the file Holdnote gave them, which was confirmed when it was
   made. Any `Check:` line is named in the question. A `Check:` line about a
   quantity like `1.250` means the export does not say whether that is one
   and a quarter or twelve hundred and fifty: ask which, in those words. A
   fix goes back through the script (`--kind TICKER=fund|stock`, `--isin`,
   `--map`, `--decimal comma|dot`), never by hand.
6. **Targets, only if they want them.** Never a question of its own: offer
   "set targets" on the `Next:` line. If they take it, they give a % per holding (or
   per group); write them into `target_pct` (and `group`). Targets are
   theirs: never propose one, a split or a fund. No targets is a complete
   answer; the Allocation table then prints `-` in Target and Diff.
7. **Hand it over — every time holdings are read.** Whenever this module
   read an export, a screenshot or a typed list, or the user fixed a row or
   set targets, send both files `--handover` wrote, the page first, in one
   `SendUserFile` call (or through the outputs folder where that is how
   files reach the user):
   - **the Holdnote file**, `holdnote-portfolio-<as_of>.html`: a page of
     their portfolio that opens on any phone or computer;
   - **the spreadsheet**, `holdnote-holdings-<as_of>.csv`: opens in Excel,
     and is the one to edit.

   Either one brings everything back next time. Where no file can be sent,
   give the spreadsheet's text in one code block. No question first: they
   are theirs. A user who said they want only one gets only that one, with
   the one-file `Holdings file:` line. Send none when nothing changed — the
   user re-attached a file unchanged. Never write or edit the page by hand:
   the script makes it.
   `METHOD` carries one line, which the report prints above `Next:`:
   ```
   Holdings file: holdnote-portfolio-2026-12-21.html and holdnote-holdings-2026-12-21.csv — attach either one next time instead of your broker export
   ```
   (One file: its name alone, then `attach it next time …`.) Both are the
   confirmed import, unchanged: the same rows, `as_of` and `source` as
   `holdings.csv`. They hold quantities and the user's own
   choices only — no account number, name or cash balance, which the
   importer never reads.
8. **Save** where the user keeps their files, when they asked for it or at
   setup (`SKILL.md` → Writing), as well — the handed-over file is not a
   substitute for their `me/` folder, it is what works when there is none.

## Trading 212, first time

For a Trading 212 history export when no `me/pies.md` is known, from this
conversation or what Claude remembers (`SKILL.md` → Finding it): nobody has
one on their first day, and Portfolio sync stops without it. Never ask for
pies here.

Not exported yet, and the account is only theirs? A **screenshot** of the
holdings screen is better: it shows what is held now, with values. A history
export only adds up to that, needs one file per period, and is what the lazy
twin wants.

1. **Ask one thing**, unless they already said: `Is this Trading 212 account
   only yours?` — `Only mine` · `Shared`. Shared: ask the date of their first
   deposit. Never read the answer off the export.
2. **Read it**, with every export they attached in one folder (trades that
   appear in two of them count once):
   ```
   python3 <skill>/scripts/t212_holdings.py --data-dir <folder> --holdings-only \
       --own-account --holdings-csv <holdings.csv>
   ```
   Shared: `--cutoff YYYY-MM-DD` in place of `--own-account`. When they have
   a saved `holdings.csv`, that is the file to name: its kinds, groups and
   targets carry over.
   - **Exit 2, share counts don't add up:** when it says the export starts
     after the first trades, ask for the earlier exports (History → Export,
     from the day the account was opened) and run again with all of them;
     typing counts is the way out only when they can't get those. Otherwise
     ask only about the stocks it names, how many shares the app shows, and
     pass `--shares TICKER=N`. In a shared account that is their own share of
     it, which only they know. Something sold long ago is `=0`: ask "do you
     still see SPXL or BABA in the app?", not for a number.
   - **Exit 2, fund or stock not known:** as step 3 above, with `--cfi`.
   - **Exit 1:** say why in one plain line, never in the script's own terms,
     and ask for a screenshot instead. **Shared account:** never a
     screenshot, which shows everybody's shares; ask them to type what is
     theirs.
3. **Confirm** as step 5 does. Its `Check:` line is the question: the counts
   against the app. Name every `Check first:` stock in it. A wrong count goes
   back through `--shares`; a group or a target goes through
   `import_holdings.py` on the file it wrote.
4. **Hand it over** (step 7): run `import_holdings.py <holdings.csv> -o
   <holdings.csv> --handover <out dir> --as-of <today>` once they confirm.
   The counts then match the app today; without `--as-of` the file would carry
   the date of their last trade and look months old. Then go on as for
   any broker, `Mode: Any broker + Portfolio (Mode C)`.

The export states no current values, so the weights need prices. Where no
price can be fetched, ask for a screenshot of the holdings screen, which has
them (not for a shared account: give the quantities and say so). Once they
set up pies (`references/portfolio-sync.md`), the full sync takes over.

## The file

```
# as_of: 2026-10-13
# source: Portfolio.csv (positions)
isin,ticker,name,kind,quantity,group,target_pct
IE00BK5BQT80,VWCE,Vanguard FTSE All-World UCITS ETF,fund,12,Portfolio,
```

- `quantity` is what the user holds, as their export or their own words
  state it: a sourced figure, named in `METHOD` with the file and its
  `as_of`. A holding fully sold leaves the file on the next import.
- `kind` is always stated by something, never guessed: Holdnote's fund
  catalogue or stock list (`templates/stock-catalog.csv`), the user's file, UCITS or ETF in the name, ESMA's register,
  or a primary source. When the register was read, `METHOD` says so
  (`Fund or stock: ESMA register, n of m holdings`) and it is a `SOURCES`
  row. `kind` decides which table a holding feeds: `fund` rows are looked
  through; `stock` rows are the Stocks table and the direct column of
  Look-through.
- `group` is optional (`Portfolio` by default); with more than one, the
  Allocation table prints a total row per group.
- An `as_of` over three months old is said once, as a clause on `CONTEXT` →
  `Latest period`, exactly as `portfolio.md`'s `Last updated` is.

## How the portfolio view uses it

- **Allocation**, in the workspace, with the `prices.json` portfolio-view →
  Allocation table describes — one price per ISIN in `holdings.csv`, and an
  ECB rate for every currency those prices are in:
  ```
  python3 <skill>/scripts/market_weights.py --prices prices.json --holdings <holdings.csv>
  ```
  **No browser** (Claude on the web or a phone): leave out `--prices`. The
  holdings are then weighed by the values the export stated, when it stated
  one for every holding in one currency — the export's weights on its date,
  with nothing fetched. The same holds for `fund_holdings.py report` below:
  without `--prices` it takes these weights for the look-through.
- **Look-through** with a GitHub copy: clone its `holdings-data` branch in the
  workspace (`references/portfolio-view.md` → Holdings and Look-through tables, step 1) and run
  `report` there on the same files, with no copying to the computer:
  ```
  python3 <skill>/scripts/fund_holdings.py report --funds <me/funds.md> \
      --holdings-dir "$SCRATCH/holdings" --prices prices.json --holdings <holdings.csv>
  ```
  A fund with no file there (not in `me/funds.md`, or its fetch failed) is
  left out of the look-through, which says what share of the portfolio it
  covers; the tables print a `Not looked through` row for it — unless its
  factsheet top 10 is given, as below.
- **Look-through without GitHub** (Claude on the web or a phone, or a fund
  with no file): read each fund's top 10 from **its issuer's own factsheet**
  (the PDF on the issuer's site for that share class — search for it, fetch
  it, check its ISIN is the user's). Copy the rows exactly as printed into
  `factsheets.csv` in the workspace, one row per holding:
  ```
  fund,isin,as_of,source,company,weight
  VWCE,IE00BK5BQT80,2026-09-30,<factsheet URL>,Apple Inc.,4.5
  ```
  `as_of` is the date the factsheet gives its holdings; `weight` is the % of
  the fund it prints. Never fill a row from memory or from a non-issuer site;
  a fund whose factsheet cannot be fetched is left out, and the report says
  `Not looked through` for it. Then add `--factsheets factsheets.csv` to the
  `report` command above (no `--holdings-dir` needed). The Look-through and
  Hidden bets are then at **top-10 depth, partial**: their heading says so,
  every weight through a fund is a floor, and Countries, Sectors and
  Currencies print `Not available`, because a top 10 gives no country or
  sector per company. A card made from it says `PARTIAL · TOP-10 DEPTH`.
  The `METHOD`'s `Next:` line offers the full view in one line: `Full
  look-through of every company, with countries and sectors: say "set up full
  look-through" (free, needs GitHub).` Each factsheet is a `SOURCES` row.
- **Stocks**: the `stock` rows, in the file's order.
