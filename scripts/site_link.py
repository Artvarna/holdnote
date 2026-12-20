"""Links into holdnote.app that open with the user's funds already filled in.

    python3 <skill>/scripts/site_link.py xray VWCE=6000 CSPX=2500 [--ccy EUR] [--vs CSPX,VUSA]
    python3 <skill>/scripts/site_link.py xray IE00BK5BQT80=6000 SWDA
    python3 <skill>/scripts/site_link.py thesis AAPL

`xray` opens the Portfolio X-ray with those funds and amounts (an amount can
be left out). It covers the funds in templates/fund-catalog.md, by ticker,
ISIN or another share class's ticker; anything else is listed as not covered
and left out of the link. `thesis` opens the Thesis builder with the ticker
filled in.

Prints the link on the first line, then `covered:` and `not covered:` lines.
Exits 1 when no fund is covered. Everything goes after the `#`, which a
browser never sends to the site: the funds stay on the user's device.
"""
from __future__ import annotations

import argparse
import re
import sys
from pathlib import Path
from urllib.parse import quote

sys.path.insert(0, str(Path(__file__).resolve().parent))
from import_holdings import CATALOG, catalog_isins, catalog_tickers  # noqa: E402

SITE = "https://holdnote.app"
CURRENCIES = ("EUR", "GBP", "USD", "BGN")
TICKER = re.compile(r"^[A-Za-z0-9.\-]{1,12}$")


def resolver(path: Path = CATALOG):
    """Ticker or ISIN of any share class -> the catalogue fund's own ticker."""
    isin_to_fund = catalog_isins(path)
    ticker_to_isin = catalog_tickers(path)
    own: dict[str, str] = {}
    cols: dict[str, int] = {}
    for line in path.read_text(encoding="utf-8").splitlines():
        if not line.startswith("|"):
            continue
        cells = [c.strip() for c in line.strip().strip("|").split("|")]
        if "Ticker" in cells and "ISIN" in cells:
            cols = {c: i for i, c in enumerate(cells)}
            continue
        if not cols or set("".join(cells)) <= set("-: "):
            continue
        ticker, isin = cells[cols["Ticker"]].upper(), cells[cols["ISIN"]].upper()
        own[ticker] = ticker
        own[isin] = ticker
        for other in (cells[cols["Also"]] if "Also" in cols else "").split(","):
            if other.strip():
                own[other.strip().upper()] = ticker
    for t, isin in ticker_to_isin.items():
        if isin in own:
            own.setdefault(t, own[isin])
        elif isin in isin_to_fund:
            own.setdefault(t, own.get(isin_to_fund[isin], isin_to_fund[isin]))

    def find(code: str) -> str:
        return own.get(code.strip().upper(), "")
    return find


def amount(text: str) -> float | None:
    """`6000`, `6,000`, `6 000.50` or `6.000,50` -> a number; '' -> None."""
    t = re.sub(r"[^\d.,]", "", text)
    if not t:
        return None
    if "," in t and "." in t:
        t = t.replace(".", "").replace(",", ".") if t.rfind(",") > t.rfind(".") else t.replace(",", "")
    elif t.count(",") == 1 and len(t.split(",")[1]) != 3:
        t = t.replace(",", ".")
    else:
        t = t.replace(",", "")
    try:
        return float(t)
    except ValueError:
        return None


def xray_link(items: list[str], ccy: str = "", vs: str = "", path: Path = CATALOG):
    find = resolver(path)
    sums: dict[str, float] = {}
    order: list[str] = []
    missing: list[str] = []
    for item in items:
        code, _, value = item.partition("=")
        fund = find(code)
        if not fund:
            if code.strip() and code.strip().upper() not in missing:
                missing.append(code.strip().upper())
            continue
        if fund not in order:
            order.append(fund)
            sums[fund] = 0.0
        sums[fund] += max(amount(value) or 0.0, 0.0)
    parts = []
    for fund in order:
        v = sums[fund]
        parts.append(quote(fund) + ("=" + ("%d" % int(v + 0.5) if v >= 100 else ("%.2f" % v).rstrip("0").rstrip(".")) if v > 0 else ""))
    if ccy:
        if ccy.upper() not in CURRENCIES:
            raise SystemExit("site_link: --ccy is one of " + ", ".join(CURRENCIES))
        parts.append("ccy=" + ccy.upper())
    if vs:
        pair = [find(x) for x in vs.split(",")]
        if len(pair) != 2 or not all(pair):
            raise SystemExit("site_link: --vs needs two catalogue funds, like CSPX,VUSA")
        parts.append("vs=" + ",".join(pair))
    link = SITE + "/xray" + ("#" + "&".join(parts) if parts else "")
    return link, order, missing


def thesis_link(ticker: str) -> str:
    if not TICKER.match(ticker.strip()):
        raise SystemExit("site_link: a ticker or ISIN is 1-12 letters, digits, dots or dashes")
    return SITE + "/thesis#t=" + ticker.strip().upper()


def main(argv: list[str] | None = None) -> int:
    ap = argparse.ArgumentParser(description=__doc__.split("\n")[0])
    sub = ap.add_subparsers(dest="page", required=True)
    x = sub.add_parser("xray", help="Portfolio X-ray with funds filled in")
    x.add_argument("funds", nargs="+", help="TICKER=AMOUNT or ISIN=AMOUNT (amount optional)")
    x.add_argument("--ccy", default="", help="EUR, GBP, USD or BGN")
    x.add_argument("--vs", default="", help="two funds for the overlap check, like CSPX,VUSA")
    t = sub.add_parser("thesis", help="Thesis builder with the ticker filled in")
    t.add_argument("ticker")
    args = ap.parse_args(argv)
    if args.page == "thesis":
        print(thesis_link(args.ticker))
        return 0
    link, covered, missing = xray_link(args.funds, args.ccy, args.vs)
    if not covered:
        print("not covered: " + ", ".join(missing), file=sys.stderr)
        return 1
    print(link)
    print("covered: " + ", ".join(covered))
    print("not covered: " + (", ".join(missing) if missing else "none"))
    return 0


if __name__ == "__main__":
    sys.exit(main())
