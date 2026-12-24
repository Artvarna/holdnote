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
documents then.

`past` prints the Price rows for a stock. Each --year is one fiscal year end
from the newest annual report: the last close on or before it, that year's
diluted earnings per share, and that year's dividends declared per share (0
for none). --eps is the last four quarters' diluted earnings per share; left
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


def peers(name: str) -> tuple[str, list[list[str]]] | None:
    """(index or "", rows of Fund, ISIN, Yearly fee, Read), the fund itself first."""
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
        return [ticker, i, f"{fee[i]['ter']}%", read]

    return index, [row(isin), *map(row, others)]


def _ratio(price: Decimal, eps: Decimal) -> str | None:
    return f"{(price / eps).quantize(Decimal('0.1'), ROUND_HALF_UP)}x" if eps > 0 else None


def _yield(paid: Decimal, price: Decimal) -> str:
    return f"{(paid / price * 100).quantize(Decimal('0.01'), ROUND_HALF_UP)}%"


def past(price: Decimal, years: list[tuple[dt.date, Decimal, Decimal, Decimal]],
         eps: Decimal | None = None) -> list[list[str]]:
    """Rows of Measure, Now, Its own past; oldest year end first."""
    years = sorted(years)
    if price <= 0 or any(y[1] <= 0 for y in years):
        raise ValueError("a price has to be above zero")
    now = _ratio(price, years[-1][2] if eps is None else eps)
    then = [f"{_ratio(close, e) or 'no profit'} ({day:%b %Y})" for day, close, e, _ in years]
    rows = [["Price to earnings", now or "Not available \u2014 no profit in the last 12 months", ", ".join(then)]]
    if years[-1][3] > 0:
        rows.append(["Dividend yield", _yield(years[-1][3], price),
                     ", ".join(f"{_yield(d, close)} ({day:%b %Y})" for day, close, _, d in years)])
    return rows


def main(argv: list[str] | None = None) -> int:
    ap = argparse.ArgumentParser(description=__doc__.splitlines()[0])
    sub = ap.add_subparsers(dest="cmd", required=True)
    p = sub.add_parser("peers", help="yearly fees of a fund and the others on its index")
    p.add_argument("fund", help="ticker or ISIN")
    q = sub.add_parser("past", help="a stock's price against its earnings, now and at its last year ends")
    q.add_argument("--price", required=True)
    q.add_argument("--eps")
    q.add_argument("--year", nargs=4, action="append", required=True, metavar=("DAY", "CLOSE", "EPS", "DIVIDEND"))
    args = ap.parse_args(argv)
    if args.cmd == "past":
        try:
            years = [(dt.date.fromisoformat(d), Decimal(c), Decimal(e), Decimal(p)) for d, c, e, p in args.year]
            rows = past(Decimal(args.price), years, Decimal(args.eps) if args.eps else None)
        except (ValueError, InvalidOperation) as exc:
            print(f"Can't read those figures ({exc}): dates as 2026-09-25, numbers without commas or currency signs")
            return 2
        print("Price\n| Measure | Now | Its own past |\n|---|---|---|")
        for r in rows:
            print("| " + " | ".join(r) + " |")
        return 0
    found = peers(args.fund)
    if found is None:
        print(f"Not in the ledger: {args.fund} - read its fee from its own KID or factsheet")
        return 1
    index, rows = found
    print("Cost\n| Fund | ISIN | Yearly fee | Read |\n|---|---|---|---|")
    for r in rows:
        print("| " + " | ".join(r) + " |")
    print(f"\nSame index: {index}" if len(rows) > 1 else "\nSame index: none in the ledger")
    fee = fees()
    for r in rows:
        print(f"Source {r[0]}: {fee[r[1]]['source_title']} - {fee[r[1]]['source_url']}")
    return 0


if __name__ == "__main__":
    sys.exit(main())
