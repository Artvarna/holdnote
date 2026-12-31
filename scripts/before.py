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

`own` prints the You own rows: what the stock or fund asked about shares with
each thing the user holds.

    python3 scripts/before.py biggest CSPX            its ten biggest companies, as a fact row
    python3 scripts/before.py own CSPX VWCE AAPL      asked first, then held
    python3 scripts/before.py overlap CSPX VWCE IWDA  every pair of up to four funds

Overlap is the sum, over the companies both funds hold, of the smaller of the
two weights (references/portfolio-view.md), computed from the issuers' full
files for 23 funds and their other share classes. The numbers ship with the
skill and are rebuilt weekly; when GitHub can be reached the newest are used.
The one file fetched is the same for everyone, and nothing is sent.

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
import json
import re
import sys
import urllib.request
from decimal import ROUND_HALF_UP, Decimal, InvalidOperation
from functools import lru_cache
from itertools import combinations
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


def fee_on(isin: str) -> tuple[str, str, str] | None:
    """(yearly fee without its sign, the day it is from, its page's title). The
    document's own date, or the day the page was read where it prints none."""
    row = fees().get(isin)
    if not row:
        return None
    dated = re.fullmatch(r"\d{4}-\d{2}-\d{2}", row["published"])
    return row["ter"], row["published"] if dated else row["retrieved"], re.sub(r"\s*\([^()]*\)$", "", row["source_title"])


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


# Names that don't say it: "Use of Income" on the issuer's page, read 2026-12-24
USE_OF_INCOME = {"IE00B53SZB19": "Kept in the fund",  # CNDX, ishares.com 253741
                 "IE00B1XNHC34": "Paid out"}  # INRG, ishares.com 251911


def dividends(isin: str) -> str:
    """What the share class does with dividends. Its own document's title says
    first, then the list's name for that ISIN, then the catalogue's. The
    catalogue and one title also name the sister class ("Acc; VWRL is the Dist
    class"), so only what comes before a semicolon counts."""
    import find as finder
    if isin in USE_OF_INCOME:
        return USE_OF_INCOME[isin]
    line = next((ln for ln in CATALOG.read_text(encoding="utf-8").splitlines() if f"| {isin} |" in ln), "")
    ours = line.strip().strip("|").rsplit("|", 1)[-1].split(";")[0]
    one = finder.find(isin)[1]
    for said in (fees().get(isin, {}).get("source_title", "").split(";")[0], one[0].name if one else "", ours):
        if re.search(r"\bDis(?:t|tr|tributing|tribution)?\b", said):
            return "Paid out"
        if re.search(r"\bAcc(?:umulating|umulation)?\b", said):
            return "Kept in the fund"
    return "Not available"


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
        ter, read, _ = fee_on(i)
        ticker = asked if i == isin and asked in names[i][1] else names[i][0]
        return [ticker, i, f"{ter}%", dividends(i), read]

    return index, [row(isin), *map(row, others)]


ISSUERS = {"ishares": "iShares", "vanguard": "Vanguard", "ssga": "SSGA", "amundi": "Amundi"}


def ten_biggest(facts: dict) -> str:
    """One decimal: ten weights rounded to two can add up to 0.01 off."""
    return f"{sum(Decimal(str(w)) for _, w, _ in facts['top10']).quantize(Decimal('0.1'), ROUND_HALF_UP)}%"


def biggest(name: str) -> list[str] | None:
    """The Worth knowing row on how concentrated a fund is, from the numbers the
    overlap and the reply use: one answer never gives one company two weights."""
    _, facts, one, _ = identify(name)
    if not facts:
        return None
    line = next((ln for ln in CATALOG.read_text(encoding="utf-8").splitlines() if any(f"| {i} |" in ln for i in facts["isins"])), "")
    issuer = next((v for k, v in ISSUERS.items() if f"| {k} |" in line), "Issuer's")
    first, weight, _ = facts["top10"][0]
    return [f"The ten biggest companies make up {ten_biggest(facts)} of it; {short(first)} alone is {weight:.2f}%", f"{issuer} holdings file", facts["as_of"]]


OVERLAP = SKILL / "instruments" / "overlap.json"
NEWEST = "https://raw.githubusercontent.com/Artvarna/holdnote/site-data/funds.json"
MAX_PAIR_FUNDS = 4


def _fetch() -> bytes:
    with urllib.request.urlopen(NEWEST, timeout=6) as r:
        return r.read(2_000_000)


@lru_cache(maxsize=1)
def overlaps() -> dict:
    """The shipped numbers, or this week's where they can be read and are sound."""
    shipped = json.loads(OVERLAP.read_text(encoding="utf-8"))
    try:
        new = json.loads(_fetch())
        codes = {f["ticker"] for f in new["funds"]}
        whole = {f["ticker"] for f in shipped["funds"]} <= codes and all(
            f"{a}|{b}" in new["overlap"] for a, b in combinations(sorted(codes), 2))
        if whole and new["generated"] > shipped["generated"] and all(len(f["top10"]) == 10 and f["as_of"] for f in new["funds"]):
            return new
    except Exception:  # offline, blocked or malformed: the shipped numbers stand
        pass
    return shipped


def _fund(isin: str) -> dict | None:
    return next((f for f in overlaps()["funds"] if isin and isin in f["isins"]), None)


def identify(name: str) -> tuple[str, dict | None, object | None, bool]:
    """(what to call it, its fund facts, the instrument, whether it could be several).

    A ticker two funds share (SPYD is one ETF in Europe and another in the US)
    is never settled here: the caller asks, or passes the ISIN."""
    import find as finder
    how, got = finder.find(name)
    one = got[0] if how == "found" else None
    if one is None:
        return name.strip().upper(), None, None, how == "ask"
    code = finder.split_query(finder.tidy(name))[0]
    fund = _fund(one.isin)
    listed = len(code) < 12 and any(finder.base(s)[0] == code for s in one.symbols)
    if listed or not fund:
        return code if listed else one.name, fund, one, False
    mine = [finder.base(s)[0] for s in one.symbols]  # VWRL's ISIN is VWRL, though its numbers are VWCE's
    names = [fund["ticker"], *(c for c, i in finder.checked().items() if i == one.isin), *fund["tickers"]]
    return next((t for t in names if t in mine), fund["ticker"]), fund, one, False


def _one_company(a_name: str, a_isin: str, b_name: str, b_isin: str) -> bool:
    """The same company under two ISINs: one name, and either one country or a
    US receipt. Siemens Limited in Mumbai is not Siemens AG."""
    import find as finder
    lands = {a_isin[:2], b_isin[:2]}
    return finder.same_company(a_name, b_name) and (len(lands) == 1 or "US" in lands or "" in lands)


def _in_ten(stock: object, fund: dict) -> tuple[float, str] | None:
    """(its share, the company's key) when it is one of a fund's ten biggest."""
    from fund_holdings import company_key
    key = company_key(stock.isin) if stock.isin else ""
    for name, weight, k in fund["top10"]:
        if k == key or _one_company(name, "US" if k.startswith("cusip:") else k.removeprefix("isin:"), stock.name, stock.isin):  # by name: TSM's receipt, Taipei's share
            return weight, k
    return None


def _in_fund(stock: object, fund: dict, called: str) -> str:
    """A company's share of a fund: exact among its ten biggest, else a ceiling."""
    ten = _in_ten(stock, fund)
    return f"{ten[0]:.2f}% of {called}" if ten else f"Under {fund['top10'][-1][1]:.2f}% of {called}"


def company_in(asked: str, held: str) -> str:
    """Which of the ten biggest companies of the fund asked about a stock they
    hold is, or "". GOOGL and GOOG are one company and one share of the fund."""
    fund, stock = identify(asked)[1], identify(held)[2]
    if fund is None and tracks_sp500(asked):
        fund = identify("CSPX")[1]
    ten = _in_ten(stock, fund) if fund and stock and stock.kind == "stock" else None
    return ten[1] if ten else ""


NO_NUMBERS = "Not available \u2014 no shipped numbers"


def compare(asked: str, held: str) -> list[str]:
    """[Overlap, Same companies, Date] of two instruments."""
    (ca, fa, a, many_a), (ch, fh, h, many_h) = identify(asked), identify(held)
    today = overlaps()["generated"][:10]
    if many_a or many_h:  # asking is only worth it when an answer would bring a number
        import find as finder
        named = [o for n, m in ((asked, many_a), (held, many_h)) if m for o in finder.find(n)[1]]
        if named and not any(o.kind == "stock" or _fund(o.isin) for o in named):
            return [NO_NUMBERS, "-", today]
        return [f"Not available \u2014 several match {ca if many_a else ch}, ask which", "-", today]
    if a is None or h is None:
        return [NO_NUMBERS, "-", today]
    if a.isin and a.isin == h.isin:
        return ["Same one", "-", fa["as_of"] if fa else today]
    if fa and fh:
        if fa is fh:
            return ["Same fund", "-", fa["as_of"]]
        pct, shared = overlaps()["overlap"]["|".join(sorted((fa["ticker"], fh["ticker"])))]
        return ["0%" if shared == 0 else f"{pct:.2f}%", f"{shared:,}", min(fa["as_of"], fh["as_of"])]
    fund, stock, called = (fa, h, ca) if fa else (fh, a, ch)
    if fund and stock.kind == "stock":
        return [_in_fund(stock, fund, called), "-", fund["as_of"]]
    if a.kind == h.kind == "stock":
        return ["Same company" if _one_company(a.name, a.isin, h.name, h.isin) else "Different companies", "-", today]
    return [NO_NUMBERS, "-", today]


_ISSUERS = {"ishares", "vanguard", "spdr", "amundi", "xtrackers", "invesco", "hsbc", "ubs", "bnp", "paribas", "easy", "lyxor", "state", "street",
            "core", "ii", "iii", "vii", "plc", "etf", "etfs", "ucits", "trust", "fund", "swap", "acc", "dist", "dis", "inc", "accumulating",
            "accumulation", "distributing", "distribution", "usd", "eur", "gbp", "chf", "c", "d", "a", "1c", "1d", "2c", "dr", "the", "class",
            "deka", "solutions", "index", "public", "limited", "company", "physical", "synthetic", "portfolio", "spdr®", "tr"}


def tracks_sp500(name: str) -> bool:
    """The plain S&P 500, never a dividend, equal-weight, screened or hedged version of it."""
    import find as finder
    how, got = finder.find(name)
    one = got[0] if how == "found" else None
    if one is None or one.kind != "ETF":
        return False
    if one.isin in SAME_INDEX["S&P 500"]:
        return True
    if not re.search(r"S&P 500\b", one.name, re.IGNORECASE):
        return False
    rest = re.sub(r"S&P 500(?:\s*\(R\)|®)?", " ", one.name, flags=re.IGNORECASE)
    return not [w for w in re.findall(r"[a-z0-9®]+", rest.lower()) if w not in _ISSUERS]


# Holds no companies, so there is nothing to compare. CASH and BTC are tickers too.
NO_COMPANIES = {"cash", "money", "savings", "deposit", "bitcoin", "btc", "ethereum", "eth", "crypto", "gold", "silver", "house",
                 "flat", "apartment", "bonds", "bond", "government bonds", "облигации", "property", "real estate", "land", "пари", "кеш", "спестявания", "депозит", "биткойн",
                 "биткоин", "крипто", "злато", "сребро", "къща", "апартамент", "имот", "имоти", "земя"}
# Funds that hold no companies: bonds, metals, coins. A gold miners' fund holds plenty.
_BARE = re.compile(r"\b(?:bonds?|treasur(?:y|ies)|gilts?|govt|government|aggregate|bitcoin|ether(?:eum)?|crypto\w*|gold|silver|platinum)\b", re.IGNORECASE)
_FIRMS = re.compile(r"\b(?:miners?|mining|producers?|compan(?:y|ies)|equit(?:y|ies)|blockchain|shares)\b", re.IGNORECASE)


def no_companies(name: str) -> bool:
    """A bond, metal or coin fund, whichever of its listings is meant."""
    import find as finder
    if re.sub(r"\s+(?:etfs?|etcs?|funds?)$", "", name.strip().lower()) in NO_COMPANIES:
        return True
    how, got = finder.find(name)
    return how != "look up" and bool(got) and all(
        o.kind != "stock" and _BARE.search(o.name) and not _FIRMS.search(o.name.replace("iShares", "")) for o in got[:1 if how == "found" else None])


_FORMS = re.compile(r"(?:/The|,|\.|\s+\(ADR\)|\s*-?\s*\b(?:Class|CL)[ .][A-D]|\s+(?:Inc|Corp|Corporation|Co|Company|Ltd|Limited|PLC|plc|PBC|SA|SE|AG|Aktiengesellschaft|AD|NV|N\.V|S\.A|A/S|ASA|AB|SpA|Holdings?|Group|& Co))+$")


def short(name: str) -> str:
    """Apple Inc -> Apple, ANTHROPIC PBC-CL A -> Anthropic. For a sentence;
    the table's source names it in full."""
    shouted, name = name.isupper(), _FORMS.sub("", name.strip()) or name
    return " ".join(w.capitalize() if len(w) > 5 else w for w in name.split()) if shouted else name


def row(asked: str, held: str) -> list[str]:
    """One You own row. Two plain S&P 500 funds follow one index whether or not
    their files are read; one outside the 23 is counted with CSPX, and says so."""
    called, _, one, many = identify(held)
    if one and called == one.name:
        called = short(called).removeprefix("The ")
    today = overlaps()["generated"][:10]
    if no_companies(held):
        return [called if one else held.strip(), "Nothing to compare", "-", today]
    cell = compare(asked, held)
    if one is None or many or not cell[0].startswith("Not available"):
        return [called, *cell]
    mine, theirs = tracks_sp500(asked), tracks_sp500(held)
    if mine and theirs:
        return [called, "Same index", "-", today]
    if mine or theirs:
        near = compare("CSPX" if mine else asked, "CSPX" if theirs else held)
        if not near[0].startswith("Not available"):
            return [called if one.kind == "stock" else f"{called} (CSPX's numbers)", *near]  # a stock's cell names CSPX itself
    return [called, *cell]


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
    o = sub.add_parser("own", help="what it shares with each thing already held")
    o.add_argument("asked")
    o.add_argument("held", nargs="+")
    b = sub.add_parser("biggest", help="how much its ten biggest companies make up, as a Worth knowing row")
    b.add_argument("fund")
    v = sub.add_parser("overlap", help="how much funds have in common, pair by pair")
    v.add_argument("funds", nargs="+")
    args = ap.parse_args(argv)
    if args.cmd == "biggest":
        found_row = biggest(args.fund)
        print("| " + " | ".join(found_row) + " |" if found_row else f"No holdings numbers for {args.fund}: read its factsheet")
        return 0 if found_row else 1
    if args.cmd in ("own", "overlap"):
        if args.cmd == "own":
            import questions  # one way to read holdings, typed or from a saved check
            pairs, left = questions.owned(args.asked, args.held)
            head, under = "You own", questions.under_table(pairs, left)
        else:
            if not 2 <= len(args.funds) <= MAX_PAIR_FUNDS:
                print(f"Give 2 to {MAX_PAIR_FUNDS} funds; more is a portfolio (references/portfolio-view.md)")
                return 2
            pairs = [[f"{identify(a)[0]} and {identify(b)[0]}", *compare(a, b)] for a, b in combinations(args.funds, 2)]
            head, under = "Pair", []
        title = "You own" if args.cmd == "own" else "Pairs"
        print(f"{title}\n| {head} | Overlap | Same companies | Date |\n|---|---|---|---|")
        for cells in pairs:
            print("| " + " | ".join(cells) + " |")
        print("\n".join(under), end="\n" if under else "")
        print(f"\nNumbers built {overlaps()['generated'][:10]} from each issuer's own holdings file")
        return 0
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
        args.index = args.index or class_index(args.fund) or ("S&P 500" if tracks_sp500(args.fund) else None)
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
