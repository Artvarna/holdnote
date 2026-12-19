#!/usr/bin/env python3
"""Catalogue funds' holdings files -> the website's fund facts (site/funds.json).

Follow RULES.md.

The Holdnote website's Portfolio X-ray and overlap checker run in the
visitor's browser and need a few facts per fund. This reads the full issuer
files `fund_holdings.py fetch` saved for the catalogue funds and keeps only
what a factsheet prints anyway, plus one number per pair of funds:

- the fund's top 10 companies (share classes summed, so Alphabet A and C are
  one row), its number of companies, and its holdings date;
- its country split (countries under 0.5% fold into "Other countries") and
  its sector split (sectors a Vanguard file leaves out are taken from the
  same company's row in an SSGA, iShares or Amundi file, as the report does);
- for every pair of catalogue funds: how much they overlap (the sum, over
  shared companies, of the smaller of the two weights) and how many
  companies they share.

The issuers' files are never written out or published (DECISIONS.md,
2026-10-15: SSGA's files forbid redistribution). The workflow deletes them
after this runs.

Usage:
    python3 scripts/site_data.py --holdings-dir DIR [--catalogue FILE]
        [--ter ledger/ter.csv] [-o site/funds.json]

Exit codes: 0 written; 1 no fund could be read.
"""

from __future__ import annotations

import argparse
import csv
import json
import re
import sys
from datetime import datetime, timezone
from decimal import Decimal
from itertools import combinations
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent))
import fund_holdings as fh  # noqa: E402

TOP_N = 10
MIN_COUNTRY = Decimal("0.5")
OTHER_COUNTRIES = "Other countries"
HUNDREDTH = Decimal("0.01")

ISSUER_NAMES = {"ssga": "State Street SPDR", "ishares": "iShares", "vanguard": "Vanguard",
                "amundi": "Amundi"}


def _r(value: Decimal) -> float:
    return float(value.quantize(HUNDREDTH))


def catalogue_rows(path: Path) -> list[dict[str, str]]:
    """The catalogue's Funds table with every column, by header."""
    rows: list[dict[str, str]] = []
    header: list[str] = []
    in_table = False
    for raw in path.read_text(encoding="utf-8").splitlines():
        line = raw.strip()
        if line.startswith("#"):
            in_table = line.lstrip("#").strip().lower() == "funds"
            header = []
            continue
        if not in_table or not line.startswith("|"):
            continue
        cells = [c.strip() for c in line.strip("|").split("|")]
        if not header:
            header = [c.lower() for c in cells]
            continue
        if set("".join(cells)) <= set("-: "):
            continue
        rows.append(dict(zip(header, cells + [""] * (len(header) - len(cells)))))
    return rows


def ticker_map(cell: str) -> dict[str, list[str]]:
    """'VWCE, VWRA = IE00BK5BQT80; VWRL = IE00B3RBWM25' -> ISIN -> tickers."""
    out: dict[str, list[str]] = {}
    for part in cell.split(";"):
        if "=" not in part:
            continue
        left, isin = part.rsplit("=", 1)
        isin = isin.strip().upper()
        out.setdefault(isin, []).extend(t.strip().upper() for t in left.split(",") if t.strip())
    return out


def load_ter(path: Path | None) -> dict[str, dict[str, str]]:
    """ISIN -> {ter, source_url, source_title, published, retrieved}."""
    if path is None or not path.is_file():
        return {}
    with path.open(encoding="utf-8", newline="") as f:
        lines = [ln for ln in f if not ln.startswith("#")]
    return {row["isin"].strip().upper(): row for row in csv.DictReader(lines)}


def source_page(source: fh.Source) -> str:
    """A page a visitor can open for the fund, on the issuer's own site."""
    if source.issuer == "ishares":
        m = re.search(r"portfolioId=(\d+)", source.url) or re.search(r"/products/(\d+)/", source.url)
        if m:
            return fh.ISHARES_PRODUCT.format(id=m.group(1))
    if source.issuer == "vanguard" and source.body:
        port = source.body["variables"]["portIds"][0]
        return f"https://www.vanguard.co.uk/professional/product/etf/equity/{port}/{source.isin}"
    if source.issuer == "amundi":
        return f"https://www.amundietf.com/en/individual/products/equity/{source.isin}"
    return source.url


def fund_facts(fund: fh.Fund, exps: dict[str, fh.Exposure], sectors: dict[str, Decimal]) -> dict:
    """Top 10 rows are [name, weight, company id]: the id is the same for one
    company in every fund (the CUSIP issuer for US/CA, else the ISIN), so the
    website can add one company up across funds; the name is the one every
    fund shows it under (Vanguard's issuer names first, as the report does)."""
    exp = exps[fund.ticker]
    ranked = sorted(exp.weights.items(), key=lambda kv: (-kv[1], kv[0]))
    order = fh.name_order()
    top = [[fh.name_for(k, exps, order), _r(w), k] for k, w in ranked[:TOP_N]]

    countries = fh.fund_countries(fund)
    kept: list[list] = []
    other = Decimal(0)
    for name, w in sorted(countries.items(), key=lambda kv: -kv[1]):
        if name in (fh.CASH, fh.NOT_STATED) or w < MIN_COUNTRY:
            other += w
        else:
            kept.append([name, _r(w)])
    if other >= HUNDREDTH:
        kept.append([OTHER_COUNTRIES, _r(other)])

    sec = [[name, _r(w)] for name, w in sorted(sectors.items(), key=lambda kv: -kv[1])
           if w >= HUNDREDTH]
    return {
        "as_of": fund.as_of.isoformat(),
        "companies": len(exp.weights),
        "top10": top,
        "top10_total": _r(sum((w for _, w in ranked[:TOP_N]), Decimal(0))),
        "countries": kept,
        "sectors": sec,
    }


def overlap(a: fh.Exposure, b: fh.Exposure) -> tuple[Decimal, int]:
    shared = a.weights.keys() & b.weights.keys()
    return sum((min(a.weights[k], b.weights[k]) for k in shared), Decimal(0)), len(shared)


def build(holdings_dir: Path, catalogue: Path, ter_path: Path | None) -> tuple[dict, list[str]]:
    fh.use_funds(catalogue)
    meta = {r.get("isin", "").upper(): r for r in catalogue_rows(catalogue)}
    ters = load_ter(ter_path)

    funds: dict[str, fh.Fund] = {}
    problems: list[str] = []
    for source in fh.SOURCES.values():
        path = fh.latest_file(holdings_dir, source.ticker)
        if path is None:
            problems.append(f"{source.ticker}: no file")
            continue
        try:
            funds[source.ticker] = fh.load_fund(source, path)
        except fh.Refused as exc:
            problems.append(f"{source.ticker}: {exc}")

    pool = list(funds.values())
    exps = fh.exposures(pool)
    by_bbg = fh.bbg_keys(pool)
    sector_peers = fh.peer_values(funds, "sector")

    out_funds = []
    for ticker, fund in funds.items():
        src = fund.source
        row = meta.get(src.isin, {})
        sectors, _basis = fh.fund_split(fund, "sector", sector_peers, by_bbg, "Sector not stated")
        sectors.pop(fh.CASH, None)
        also = [a.strip().upper() for a in row.get("also", "").replace(" ", "").split(",") if a.strip()]
        tickers = ticker_map(row.get("tickers", ""))
        aliases = sorted({ticker, *tickers.get(src.isin, []), *(t for a in also for t in tickers.get(a, []))})
        ter = ters.get(src.isin)
        entry = {
            "ticker": ticker,
            "isin": src.isin,
            "isins": [src.isin, *also],
            "tickers": aliases,
            "name": row.get("fund", "") or ticker,
            "issuer": ISSUER_NAMES.get(src.issuer, src.issuer),
            "page": source_page(src),
            "ter": None if ter is None else {
                "value": float(ter["ter"]), "source": ter["source_url"],
                "title": ter.get("source_title", ""), "published": ter.get("published", ""),
            },
            **fund_facts(fund, exps, sectors),
        }
        out_funds.append(entry)

    pairs = {}
    for a, b in combinations(sorted(funds), 2):
        pct, shared = overlap(exps[a], exps[b])
        pairs[f"{a}|{b}"] = [_r(pct), shared]

    data = {
        "generated": datetime.now(timezone.utc).strftime("%Y-%m-%dT%H:%M:%SZ"),
        "method": ("Computed from each issuer's own full holdings file. Top 10 sums share "
                   "classes per company. Overlap is the sum, over shared companies, of the "
                   "smaller of the two weights. Countries are as each issuer states them; "
                   "sectors missing from a file are taken from the same company in another "
                   "issuer's file."),
        "funds": out_funds,
        "overlap": pairs,
    }
    return data, problems


def main(argv: list[str] | None = None) -> int:
    parser = argparse.ArgumentParser(description=__doc__.splitlines()[0])
    parser.add_argument("--holdings-dir", type=Path, required=True)
    parser.add_argument("--catalogue", type=Path, default=fh.CATALOG_FILE)
    parser.add_argument("--ter", type=Path, default=Path("ledger/ter.csv"))
    parser.add_argument("-o", "--out", type=Path, default=Path("site/funds.json"))
    args = parser.parse_args(argv)
    data, problems = build(args.holdings_dir, args.catalogue, args.ter)
    for p in problems:
        print(f"Not available - {p}")
    if not data["funds"]:
        print("No fund could be read.")
        return 1
    args.out.parent.mkdir(parents=True, exist_ok=True)
    args.out.write_text(json.dumps(data, ensure_ascii=False, separators=(",", ":")), encoding="utf-8")
    print(f"{args.out.as_posix()}: {len(data['funds'])} funds, {len(data['overlap'])} pairs, "
          f"{args.out.stat().st_size // 1024} KB")
    return 0


if __name__ == "__main__":
    sys.exit(main())
