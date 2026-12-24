#!/usr/bin/env python3
"""Before you buy: the sums and look-ups behind references/before-you-buy.md.

Follow RULES.md.

    python3 scripts/before.py peers CSPX
    python3 scripts/before.py peers IE00B5BMR087
    python3 scripts/before.py past --price 342.43 --year 2024-09-27 227.79 6.08 0.98 \
        --year 2025-09-26 255.46 7.46 1.02 --year 2026-09-25 341.07 8.98 1.06

`peers` prints the Cost rows for a fund: itself first, then the other funds
on the same index by ticker, A to Z. Fees come from ledger/ter.csv, copied
from each issuer's own page, with the document's date or the day it was
read. Prints `none` when the ledger holds no other fund on the index, and
exits 1 when it does not hold the fund at all: read its fee from its own
documents then, and take the other rows from

    python3 scripts/before.py peers VUAA --index "S&P 500"

`Dividends` is `Kept in the fund` or `Paid out`, as the fund's own name says.
A fee read over six months ago is named on an `Old:` line: read it again.

`past` prints the Price rows for a stock. Each --year is one fiscal year end
from the newest annual report: the last close on or before it, that year's
diluted earnings per share, and that year's dividends declared per share (0
for none). Prices and per-share figures are in one unit: a London price is
quoted in pence, so divide it by 100 first. --eps is the last four quarters' diluted earnings per share; left
out, the newest year's is used.
"""

from __future__ import annotations

import argparse
import csv
import datetime as dt
import re
import sys
from decimal import ROUND_HALF_UP, Decimal, InvalidOperation
from pathlib import Path

SKILL = Path(__file__).resolve().parent.parent
TER = SKILL / "ledger" / "ter.csv"
CATALOG = SKILL / "templates" / "fund-catalog.md"

# Funds whose own documents name the same index. Variants (a sector, a
# screened or equal-weight version) are different indexes and never listed.
SAME_INDEX = {
    "S&P 500": ["IE00B5BMR087", "IE0031442068", "IE00B6YX5C33", "IE00B3XXRP09"],
    "MSCI World": ["IE00B4L5Y983", "IE00BFY0GT14", "IE000BI8OT95"],
}
MAX_OTHERS = 4
OLD_DAYS = 183
PENCE = 300  # every ratio above this: the price is almost surely in pence, the earnings in pounds


def fees(path: Path = TER) -> dict[str, dict[str, str]]:
    lines = [ln for ln in path.read_text(encoding="utf-8").splitlines() if ln and not ln.startswith("#")]
    return {r["isin"]: r for r in csv.DictReader(lines)}


def tickers(path: Path = CATALOG) -> dict[str, tuple[str, set[str]]]:
    """ISIN -> (the catalogue's ticker, every ticker it lists for that ISIN)."""
    out: dict[str, tuple[str, set[str]]] = {}
    for line in path.read_text(encoding="utf-8").splitlines():
        cells = [c.strip() for c in line.strip().strip("|").split("|")]
        if len(cells) < 6 or not re.fullmatch(r"[A-Z]{2}[A-Z0-9]{9}\d", cells[1]):
            continue
        also = set(re.findall(r"\b[A-Z0-9]{3,5}\b", cells[5].split("=")[0])) if cells[1] in cells[5] else set()
        out[cells[1]] = (cells[0], also | {cells[0]})
    return out


def find(name: str) -> str | None:
    name = name.strip().upper()
    for isin, (_, names) in tickers().items():
        if name == isin or name in names:
            return isin
    return None


def dividends(isin: str) -> str:
    """What the share class does with dividends, from its catalogue or document name."""
    line = next((ln for ln in CATALOG.read_text(encoding="utf-8").splitlines() if f"| {isin} |" in ln), "")
    said = f"{line} {fees().get(isin, {}).get('source_title', '')}"
    if re.search(r"\bDist(?:ributing)?\b", said):
        return "Paid out"
    return "Kept in the fund" if re.search(r"\bAcc(?:umulating)?\b", said) else "Not available"


def on_index(index: str) -> list[list[str]] | None:
    """The ledger's rows for one index, A to Z, for a fund it does not hold."""
    group = next((g for i, g in SAME_INDEX.items() if i.lower() == index.strip().lower()), None)
    if group is None:
        return None
    return sorted(peers(i)[1][0] for i in group)[:MAX_OTHERS]


def class_index(name: str) -> str | None:
    """The index of a fund the ledger lacks but the catalogue names as another
    share class of one it holds: VUAA is VUSA's accumulating class."""
    for line in CATALOG.read_text(encoding="utf-8").splitlines():
        cells = [c.strip() for c in line.strip().strip("|").split("|")]
        if len(cells) > 5 and re.search(rf"\b{re.escape(name.strip().upper())}\b", cells[4] + " " + cells[5]):
            return next((i for i, g in SAME_INDEX.items() if cells[1] in g), None)
    return None


def peers(name: str) -> tuple[str, list[list[str]]] | None:
    """(index or "", rows of Fund, ISIN, Yearly fee, Dividends, Read), the fund itself first."""
    isin, fee, names = find(name), fees(), tickers()
    if isin is None or isin not in fee:
        return None
    index, group = next(((i, g) for i, g in SAME_INDEX.items() if isin in g), ("", []))
    others = sorted((i for i in group if i != isin and i in fee), key=lambda i: names[i][0])[:MAX_OTHERS]

    asked = name.strip().upper()

    def row(i: str) -> list[str]:
        published = fee[i]["published"]
        read = published if re.fullmatch(r"\d{4}-\d{2}-\d{2}", published) else fee[i]["retrieved"]
        ticker = asked if i == isin and asked in names[i][1] else names[i][0]
        return [ticker, i, f"{fee[i]['ter']}%", dividends(i), read]

    return index, [row(isin), *map(row, others)]


def _ratio(price: Decimal, eps: Decimal) -> str | None:
    return f"{(price / eps).quantize(Decimal('0.1'), ROUND_HALF_UP)}x" if eps > 0 else None


def _yield(paid: Decimal, price: Decimal) -> str:
    return f"{(paid / price * 100).quantize(Decimal('0.01'), ROUND_HALF_UP)}%"


def past(price: Decimal, years: list[tuple[dt.date, Decimal, Decimal, Decimal]],
         eps: Decimal | None = None, rate: Decimal = Decimal(1), listed: str = "") -> list[list[str]]:
    """Rows of Measure, Now, Its own past; oldest year end first.

    `rate`: how much of the report's currency one unit of the price's currency
    is, for a price in euro and a report in leva. Each year's own close and
    figures are in one currency already."""
    years = sorted(years)[-3:]
    if rate <= 0:
        raise ValueError("a rate has to be above zero")
    if not years:
        if eps is None:
            raise ValueError("without a year end, give the last twelve months' earnings with --eps")
        if price <= 0:
            raise ValueError("a price has to be above zero")
        return [["Price to earnings", _ratio(price, eps / rate) or "Not available \u2014 no profit in the last 12 months",
                 "Not available" + (f" \u2014 listed since {listed}" if listed else "")]]
    if price <= 0 or any(y[1] <= 0 for y in years):
        raise ValueError("a price has to be above zero")
    latest = (years[-1][2] if eps is None else eps) / rate
    now = _ratio(price, latest)
    then = [f"{_ratio(close, e) or 'no profit'} ({day:%b %Y})" for day, close, e, _ in years]
    ratios = [p / e for p, e in [(price, latest), *((y[1], y[2]) for y in years)] if e > 0]
    if ratios and min(ratios) > PENCE:
        raise ValueError(f"every price is over {PENCE} times earnings; is the price in pence and the earnings in pounds?")
    if any(y[3] < 0 for y in years):
        raise ValueError("a dividend can't be below zero")
    rows = [["Price to earnings", now or "Not available \u2014 no profit in the last 12 months", ", ".join(then)]]
    if any(y[3] > 0 for y in years):  # a dividend that stopped is news, never left out
        rows.append(["Dividend yield", _yield(years[-1][3] / rate, price) if years[-1][3] > 0 else "0%",
                     ", ".join(f"{_yield(d, close) if d > 0 else '0%'} ({day:%b %Y})" for day, close, _, d in years)])
    return rows


def main(argv: list[str] | None = None) -> int:
    ap = argparse.ArgumentParser(description=__doc__.splitlines()[0])
    sub = ap.add_subparsers(dest="cmd", required=True)
    p = sub.add_parser("peers", help="yearly fees of a fund and the others on its index")
    p.add_argument("fund", help="ticker or ISIN")
    p.add_argument("--index", help="the index, for a fund the ledger does not hold")
    q = sub.add_parser("past", help="a stock's price against its earnings, now and at its last year ends")
    q.add_argument("--price", required=True)
    q.add_argument("--eps")
    q.add_argument("--rate", default="1", help="report currency per one unit of the price's currency, e.g. 1.95583 leva per euro")
    q.add_argument("--listed", default="", help="for a new company with no year end on the market: when it listed, e.g. 'Nov 2026'")
    q.add_argument("--year", nargs=4, action="append", default=[], metavar=("DAY", "CLOSE", "EPS", "DIVIDEND"))
    args = ap.parse_args(argv)
    if args.cmd == "past":
        try:
            years = [(dt.date.fromisoformat(d), Decimal(c), Decimal(e), Decimal(p)) for d, c, e, p in args.year]
            rows = past(Decimal(args.price), years, Decimal(args.eps) if args.eps else None, Decimal(args.rate), args.listed)
        except (ValueError, InvalidOperation) as exc:
            print(f"Can't read those figures ({exc}): dates as 2026-09-25, numbers without commas or currency signs")
            return 2
        print("Price\n| Measure | Now | Its own past |\n|---|---|---|")
        for r in rows:
            print("| " + " | ".join(r) + " |")
        return 0
    found = peers(args.fund)
    if found is None:
        args.index = args.index or class_index(args.fund)
        rows = on_index(args.index) if args.index else None
        print(f"Not in the ledger: {args.fund} - read its own fee and dividends from its KID or factsheet, first row")
        if rows is None:
            print(f"Indexes the ledger can compare: {', '.join(SAME_INDEX)} (--index)")
            return 1
        index = args.index
    else:
        index, rows = found
    print("Cost\n| Fund | ISIN | Yearly fee | Dividends | Read |\n|---|---|---|---|---|")
    for r in rows:
        print("| " + " | ".join(r) + " |")
    print(f"\nSame index: {index}" if len(rows) > 1 else "\nSame index: none in the ledger")
    fee = fees()
    old = [r[0] for r in rows if (dt.date.today() - dt.date.fromisoformat(fee[r[1]]["retrieved"])).days > OLD_DAYS]
    if old:
        print(f"Old: {', '.join(old)} - read over six months ago, read them again from the pages below")
    for r in rows:
        print(f"Source {r[0]}: {fee[r[1]]['source_title']} - {fee[r[1]]['source_url']}")
    return 0


if __name__ == "__main__":
    sys.exit(main())
