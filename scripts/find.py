#!/usr/bin/env python3
"""Which stock or ETF does this ticker, ISIN or name mean?

Follow RULES.md.

    python3 scripts/find.py VUAA
    python3 scripts/find.py RR JEDI US0378331005 "vanguard all world" Софарма

One block per name asked, opening with one word:

    FOUND   one instrument: go on with it. `Also:` names others that share the
            ticker; say which one was used.
    ASK     several well-known ones share it: ask the user which, once.
    TYPO    an ISIN whose check digit is wrong: ask for it again.
    LOOK UP not in the list: search the web for it (references/finding.md).
            Never tell the user it does not exist.

The list says what a ticker means and nothing else. The ISIN is confirmed on
the issuer's own document before a figure prints.
"""

from __future__ import annotations

import csv
import gzip
import re
import sys
import unicodedata
from bisect import bisect_left
from dataclasses import dataclass, field
from functools import lru_cache
from pathlib import Path

HOME = Path(__file__).resolve().parent.parent / "instruments"
# Retired ISIN -> the one it was exchanged for, one to one, by the company's own notice
REPLACED = {"CH0012032048": "CH1499059983"}  # Roche, 17 March 2026 (roche.com)

LIST, EXTRA, NICKNAMES = HOME / "instruments.tsv.gz", HOME / "extra.csv", HOME / "nicknames.csv"

EXCHANGES = {
    "": "US", "L": "London", "DE": "Xetra", "PA": "Paris", "AS": "Amsterdam", "MI": "Milan",
    "SW": "Zurich", "MC": "Madrid", "BR": "Brussels", "LS": "Lisbon", "HE": "Helsinki",
    "ST": "Stockholm", "CO": "Copenhagen", "OL": "Oslo", "VI": "Vienna", "IR": "Dublin",
    "WA": "Warsaw", "BG": "Sofia", "TO": "Toronto", "F": "Frankfurt", "HK": "Hong Kong",
    "T": "Tokyo", "AX": "Sydney", "KS": "Seoul", "NS": "Mumbai (NSE)", "BO": "Mumbai (BSE)",
}
MAJOR = {"", "L", "DE", "PA", "AS", "MI", "SW", "MC", "BR", "LS", "HE", "ST", "CO", "OL", "VI", "IR", "WA", "BG"}
HOME_OF = {"L": ("GB", "JE", "GG", "IM", "IE"), "DE": ("DE", "LU", "AT"), "PA": ("FR", "NL", "LU", "BE"),
           "AS": ("NL", "LU", "GB", "BE"), "MI": ("IT", "NL", "LU"), "SW": ("CH", "LI"), "MC": ("ES", "LU"), "BR": ("BE",),
           "LS": ("PT", "NL"), "HE": ("FI",), "ST": ("SE",), "CO": ("DK",), "OL": ("NO", "BM"), "VI": ("AT",),
           "IR": ("IE",), "WA": ("PL",), "BG": ("BG",)}
BLOOMBERG = {"US": "", "UN": "", "UW": "", "UQ": "", "LN": "L", "GY": "DE", "GR": "DE", "FP": "PA", "NA": "AS",
             "IM": "MI", "SW": "SW", "SM": "MC", "BB": "BR", "PL": "LS", "SS": "ST", "DC": "CO", "NO": "OL",
             "AV": "VI", "PW": "WA", "BU": "BG", "CN": "TO", "HK": "HK", "JP": "T", "AU": "AX"}
PREFIX = {"NASDAQ": "", "NYSE": "", "AMEX": "", "NYSEARCA": "", "LSE": "L", "LON": "L", "XETRA": "DE", "XETR": "DE",
          "ETR": "DE", "FRA": "F", "EPA": "PA", "AMS": "AS", "BIT": "MI", "SWX": "SW", "BME": "MC", "BSE": "BG"}
T212 = {"l": "L", "d": "DE", "a": "AS", "p": "PA", "m": "MI", "s": "SW", "e": "MC"}
ETF_WEIGHT = 5
# Words for a kind of thing, not one thing: "gold" has fifty products
GENERIC = {"gold", "silver", "oil", "gas", "bitcoin", "ethereum", "crypto", "nasdaq", "dow", "s&p", "500", "100", "world",
           "global", "europe", "emerging", "markets", "dividend", "bonds", "bond", "treasury", "technology", "tech", "ai",
           "semiconductor", "semiconductors", "defence", "defense", "energy", "health", "healthcare", "small", "cap", "value",
           "growth", "msci", "ftse", "stoxx", "dax", "commodities", "uranium", "water", "robotics", "space", "bank", "banks", "allworld"}
NOISE = {"the", "and", "inc", "corp", "corporation", "company", "co", "plc", "ltd", "limited", "group", "holding",
         "holdings", "sa", "se", "ag", "nv", "class", "etf", "ucits", "stock", "share", "shares", "ad", "ад",
         "акции", "акция", "fund", "of", "a"}
LEGAL = {"n", "v", "s", "p", "l", "c", "aktiengesellschaft", "aktiebolag", "publ"}  # how a name ends, never what it is
ENDINGS = {"", "s", "co", "com", "corp", "group", "inc", "ag"}  # pepsi is PepsiCo
SPELL = {"accumulating": "acc", "accumulation": "acc", "accumul": "acc", "distributing": "dist", "distribution": "dist",
         "distr": "dist", "sp": "s&p", "s&p500": "s&p 500", "allworld": "all-world"}


@lru_cache(maxsize=1)
def checked() -> dict[str, str]:
    """Ticker -> ISIN from Holdnote's own two catalogues, each read on an
    issuer's page or in ESMA's register. Where the big list differs, these win:
    it had VEVE, which pays dividends out, down as the accumulating class."""
    out: dict[str, str] = {}
    folder = HOME.parent / "templates"
    funds, stocks = folder / "fund-catalog.md", folder / "stock-catalog.csv"
    if funds.is_file():
        for names, isin in re.findall(r"((?:[A-Z0-9]{2,6}, )*[A-Z0-9]{2,6}) = ([A-Z]{2}[A-Z0-9]{9}\d)", funds.read_text(encoding="utf-8")):
            out.update(dict.fromkeys(names.split(", "), isin))
        for code, isin in re.findall(r"^\| ([A-Z0-9]{2,6}) \| ([A-Z]{2}[A-Z0-9]{9}\d) \|", funds.read_text(encoding="utf-8"), re.M):
            out.setdefault(code, isin)
    if stocks.is_file():
        rows = csv.DictReader(ln for ln in stocks.read_text(encoding="utf-8").splitlines() if not ln.startswith("#"))
        out.update({r["ticker"].replace(".", "-"): r["isin"] for r in rows if r["ticker"]})
    return out


@dataclass
class One:
    isin: str
    kind: str  # ETF or stock
    size: int
    live: bool
    name: str
    symbols: list[str] = field(default_factory=list)
    alias: str = ""

    def line(self, near: str = "") -> str:
        near = near.upper()
        order = list(EXCHANGES)
        real = [s for s in self.symbols if len(base(s)[0]) < 12]  # some listings carry the ISIN as their code
        known = [s for s in real if base(s)[1] in EXCHANGES] or real or self.symbols
        shown = sorted(known, key=lambda s: (base(s)[0] != near, order.index(base(s)[1]) if base(s)[1] in order else 99, s))[:4]
        where = ", ".join(f"{base(s)[0]} ({EXCHANGES.get(base(s)[1], base(s)[1])})" for s in shown)
        more = f" +{len(real) - len(shown)}" if len(real) > len(shown) else ""
        return f"{self.name} · {self.kind} · {self.isin or 'ISIN not in the list'} · {where}{more}"


def base(symbol: str) -> tuple[str, str]:
    head, _, tail = symbol.partition(".")
    return head, tail


@lru_cache(maxsize=1)
def everything() -> tuple[One, ...]:
    out: list[One] = []
    if LIST.is_file():
        for ln in gzip.decompress(LIST.read_bytes()).decode("utf-8").splitlines():
            isin, kind, size, live, name, symbols = ln.split("\t")
            out.append(One(REPLACED.get(isin, isin), "ETF" if kind == "E" else "stock", int(size), live == "1", name, symbols.split()))
        for isin in set(REPLACED.values()):  # its listings under both numbers are one instrument
            first, *rest = [o for o in out if o.isin == isin and o.live] or [None]
            for o in rest:
                first.symbols += [s for s in o.symbols if s not in first.symbols]
                out.remove(o)
    if EXTRA.is_file():
        at = {o.isin: o for o in out if o.isin and o.live}
        text = [ln for ln in EXTRA.read_text(encoding="utf-8").splitlines() if ln and not ln.startswith("#")]
        for r in csv.DictReader(text):
            symbols = r["symbols"].split()
            r["alias"] = "/".join(filter(None, (r["alias"], latin(r["alias"]))))
            if r["isin"] in at:
                o = at[r["isin"]]
                o.symbols += [s for s in symbols if s not in o.symbols]
                o.alias, o.name = r["alias"], r["name"]
            else:
                out.append(One(r["isin"], r["kind"], 3, True, r["name"], symbols, r["alias"]))
    at = {o.isin: o for o in out if o.isin and o.live}
    for code, isin in checked().items():  # Holdnote's own checked tickers join the instrument they name
        if isin in at and not any(base(s)[0] == code for s in at[isin].symbols):
            at[isin].symbols.append(f"{code}.L")
    stocks = HOME.parent / "templates" / "stock-catalog.csv"
    if stocks.is_file():  # each ISIN checked in ESMA's register: it settles its own ticker
        at = {o.isin: o for o in out if o.isin and o.live}
        for r in csv.DictReader(ln for ln in stocks.read_text(encoding="utf-8").splitlines() if not ln.startswith("#")):
            o, symbol = at.get(r["isin"]), r["ticker"].replace(".", "-")
            if o:
                o.size = max(o.size, 5)
            if o is None:
                out.append(One(r["isin"], "stock", 5, True, r["name"], [symbol] if symbol else []))
            elif symbol and symbol not in o.symbols:
                o.symbols.append(symbol)
    return tuple(out)


@lru_cache(maxsize=1)
def by_isin() -> dict[str, One]:
    out: dict[str, One] = {}
    for o in everything():
        if o.isin and (o.isin not in out or o.live):
            out[o.isin] = o
    return out


@lru_cache(maxsize=1)
def by_ticker() -> dict[str, list[One]]:
    out: dict[str, list[One]] = {}
    for o in everything():
        for b in {base(s)[0] for s in o.symbols}:
            out.setdefault(b, []).append(o)
    return out


LATIN = dict(zip("абвгдезийклмнопрстуфхъьё", "abvgdeziyklmnoprstufhay" + "e")) | {
    "ж": "zh", "ц": "ts", "ч": "ch", "ш": "sh", "щ": "sht", "ю": "yu", "я": "ya", "э": "e", "ы": "y"}


def latin(text: str) -> str:
    return "".join(LATIN.get(c, c) for c in text.lower())


@lru_cache(maxsize=None)
def words(text: str) -> list[str]:
    text = re.sub(r"['’`´]", "", text)  # McDonald's, L'Oreal
    text = unicodedata.normalize("NFKD", text.lower())
    text = "".join(c for c in text if not unicodedata.combining(c)).replace("s & p", "s&p").replace("s&p500", "s&p 500")
    text = re.sub(r"\ball[ -]world\b", "allworld", text)
    return [SPELL.get(w, w) if w != "allworld" else w for w in re.findall(r"[\w&]+", text)]


def company(name: str) -> str:
    return " ".join([w for w in words(name) if w not in NOISE and len(w) > 1][:2])


@lru_cache(maxsize=1)
def our_funds() -> frozenset[str]:
    """The funds Holdnote's own catalogue holds: first when a name fits several."""
    path = HOME.parent / "templates" / "fund-catalog.md"
    text = path.read_text(encoding="utf-8") if path.is_file() else ""
    return frozenset(re.findall(r"\b[A-Z]{2}[A-Z0-9]{9}\d\b", text))


LOOKALIKE = str.maketrans("АВЕКМНОРСТУХ", "ABEKMHOPCTYX")
ASIDE = {"stock", "stocks", "share", "shares", "etf", "etfs", "ticker", "isin", "акция", "акции", "акциите", "на", "фонд"}
BEFORE = {"buy", "buying", "купя", "купувам", "about", "the"}  # only in front: Best Buy is a shop


SHARE_WORDS = {"adr", "ads", "gdr", "sponsored", "unsponsored", "pfd", "pref", "preferred", "preference", "cdr", "cad", "hedged",
               "regs", "ord", "ordinary", "registered", "reg", "plc", "spa", "ab", "asa", "oyj", "aktiengesellschaft",
               "incorporated", "cl"}


def core(name: str) -> tuple[str, ...]:
    """A company's name without its legal form, share class or receipt."""
    every = [w for w in words(name) if len(w) > 1 and w not in SHARE_WORDS]
    kept = [w for w in every if w not in NOISE]
    if len(kept) == 1 and len(kept[0]) < 4:  # NN Group insures, NN Inc makes bearings
        kept += [w for w in every if w == "group"]
    return tuple(kept)


def same_company(a: str, b: str) -> bool:
    """One company under two spellings, share classes and receipts set aside.
    The whole name has to agree: Coca-Cola HBC is not Coca-Cola, and Banco
    Santander Chile is not Banco Santander."""
    return bool(core(a)) and core(a) == core(b)


@lru_cache(maxsize=1)
def nicknames() -> dict[str, str]:
    """What people say -> the ISIN meant, or "" for a name the list lacks."""
    if not NICKNAMES.is_file():
        return {}
    text = [ln for ln in NICKNAMES.read_text(encoding="utf-8").splitlines() if ln and not ln.startswith("#")]
    return {r["name"]: r["isin"] for r in csv.DictReader(text)}


@lru_cache(maxsize=1)
def big_names() -> dict[tuple[str, ...], list[One]]:
    """Name -> the big companies called exactly that."""
    out: dict[tuple[str, ...], list[One]] = {}
    for o in everything():
        if o.kind == "stock" and o.live and o.isin and o.size >= 5 and core(o.name) and not re.search(r"\b(?:CDR|ADR|ADS|GDR)\b", o.name, re.I):
            out.setdefault(tuple(w for w in core(o.name) if w != "group"), []).append(o)
    return out


def namesakes(q: str, top: One) -> list[One]:
    """Big companies whose whole name is this ticker: BYD is Boyd Gaming's, and
    the car maker's name. Never for a ticker Holdnote checked itself."""
    code, where = split_query(q)
    if where is not None or checked().get(code) == top.isin or not q.replace(" ", "").isalnum():
        return []
    return [o for o in merge(big_names().get(core(q), [])) if o.isin != top.isin and not same_company(o.name, top.name)]


def tidy(q: str) -> str:
    """What was meant: no quotes, brackets or side words ("VWCE ETF", "the CSPX
    ETF?"), and a ticker typed on a Bulgarian keyboard (АAPL) in Latin letters."""
    q = re.sub(r"[\"“”„«»()\[\]{}<>*?!;,\u200b\u00a0]", " ", q[:120])
    parts = q.split()
    while len(parts) > 1 and parts[0].lower() in BEFORE:
        parts = parts[1:]
    kept = [p for p in parts if p.lower() not in ASIDE]
    q = " ".join(kept or parts)
    latin_q = q.translate(LOOKALIKE)
    if latin_q != q and re.fullmatch(r"[A-Z0-9.\-]{1,8}", latin_q):
        q = latin_q
    return q


def isin_ok(code: str) -> bool:
    """The check digit, so a mistyped ISIN is called a typo."""
    if not re.fullmatch(r"[A-Z]{2}[A-Z0-9]{9}\d", code):
        return False
    digits = "".join(str(int(c, 36)) for c in code[:-1])
    total = sum(sum(divmod(int(d) * (2 if i % 2 == 0 else 1), 10)) for i, d in enumerate(reversed(digits)))
    return (10 - total % 10) % 10 == int(code[-1])


def split_query(q: str) -> tuple[str, str | None]:
    """(ticker, exchange suffix or None) from any broker's way of writing one."""
    q = q.strip().lstrip("$").strip()
    m = re.fullmatch(r"([A-Za-z0-9.]+?)([a-z])?(_US)?_EQ", q)  # Trading 212: VUAAl_EQ, AAPL_US_EQ
    if m:
        return m[1].upper(), "" if m[3] else T212.get(m[2] or "")
    q = q.upper()
    m = re.fullmatch(r"([A-Z]+):\s*([A-Z0-9.\-]+)", q)
    if m and m[1] in PREFIX:
        return m[2], PREFIX[m[1]]
    m = re.fullmatch(r"([A-Z0-9\-/]+)\s+([A-Z]{2})", q)
    if m and m[2] in BLOOMBERG:
        return m[1], BLOOMBERG[m[2]]
    q = q.replace("/", "-")
    head, dot, tail = q.partition(".")
    if dot and tail in ("A", "B", "C") and head:  # BRK.B is a share class, not an exchange
        return f"{head}-{tail}", None
    if dot and (tail in EXCHANGES or len(tail) == 2) and tail:
        return head, "" if tail == "US" else tail
    return head if dot and not tail else q, None


def joined(a: One, b: One) -> One:
    return One(a.isin or b.isin, a.kind, max(a.size, b.size), a.live, a.name,
               a.symbols + [s for s in b.symbols if s not in a.symbols], f"{a.alias} {b.alias}".strip())


def abroad(o: One) -> bool:
    return any(base(s)[1] for s in o.symbols)


def merge(found: list[One]) -> list[One]:
    """One row per instrument: a listing the source has no ISIN for joins the
    one it belongs to, and a company's other share classes stay beside it."""
    named: list[One] = []
    for o in (o for o in found if o.isin):  # a listed and a delisted line of one instrument are one
        twin = next((i for i, n in enumerate(named) if n.isin == o.isin), None)
        if twin is None:
            named.append(o)
        else:
            a, b = (o, named[twin]) if o.live else (named[twin], o)
            named[twin] = joined(a, b)
    for o in (o for o in found if not o.isin):
        same = [n for n in named if n.kind == o.kind and (
            same_company(n.name, o.name) if o.kind == "stock" else company(n.name) == company(o.name))]
        if o.kind == "ETF" and all(base(s)[1] for s in o.symbols):
            same = [n for n in same or named if n.kind == "ETF" and abroad(n)]
        if len(same) == 1:
            named[named.index(same[0])] = joined(same[0], o)
        else:
            named.append(o)
    return named


def weight(o: One) -> int:
    return ETF_WEIGHT if o.kind == "ETF" else o.size


def at_home(o: One, code: str) -> bool:
    """This ticker is the instrument's own, not a side listing abroad: JPMorgan
    also trades as CMC in Vienna, and CMC means Commercial Metals."""
    for head, where in map(base, o.symbols):
        if head == code and (where == "" or o.kind == "ETF" and where in MAJOR
                             or o.isin[:2] in HOME_OF.get(where, ()) or where in MAJOR and not o.isin):
            return True
    return False


def in_us(o: One, code: str) -> bool:
    return code in o.symbols


def ticker(q: str) -> tuple[str, list[One]] | None:
    """("found" | "ask", instruments, best first), or None when nothing carries it."""
    code, where = split_query(q)
    hits = by_ticker().get(code, [])
    whole = [o for o in hits + by_ticker().get(base(q.strip().upper())[0], []) if o.live and q.strip().upper() in o.symbols]
    if "." in q and whole:
        return "found", merge(whole)[:1]
    here = [o for o in hits if o.live] or hits
    if where is not None:
        exact = [o for o in here if any(base(s) == (code, where) for s in o.symbols)]
        if exact:
            return "found", merge(exact)[:1]
        if code.isdigit() and where == "HK" and len(code) < 4:
            return ticker(f"{code.zfill(4)}.HK")
    # A US line marked as delisted is still offered: the mark is sometimes wrong
    here = here + [o for o in hits if not o.live and in_us(o, code) and not any(in_us(h, code) for h in here)]
    found = [o for o in merge(here) if not re.search(r"\bCDR\b", o.name)]
    if not found:
        return ("ask", merge(here)) if here else None

    def carries(o: One) -> int:
        return sum(base(s)[0] == code for s in o.symbols)

    def rank(o: One) -> tuple:
        return (o.isin != checked().get(code), not at_home(o, code), not o.live, -weight(o), o.kind != "stock", -carries(o), -len(o.symbols))

    found.sort(key=rank)
    top, rest = found[0], found[1:]
    if len(found) == 1 and top.kind == "ETF" and top.live and where is None:
        return "found", found
    if where is not None or not at_home(top, code) or not top.live:
        return "ask", found
    head = company(top.name).split(" ")[0]

    def rival(o: One) -> bool:
        if o.kind == top.kind == "ETF" and checked().get(code) == top.isin and words(o.name)[:1] == words(top.name)[:1] \
                and (not o.isin or o.isin[:2] in ("IE", "LU")) and top.isin[:2] in ("IE", "LU"):
            return False  # the same issuer's other class, and Holdnote checked which one this is
        if o.kind == top.kind == "stock" and same_company(o.name, top.name):
            return False  # one company's other line, named under Also: BP's ADR, BMW's preferred, a Toronto receipt
        if not at_home(o, code):  # Apple is APC on Xetra; the small US company APC is not what most mean
            return top.size <= 3 and top.kind == "stock" and o.size >= 5 and f"{code}.DE" in o.symbols
        if not o.live:
            return top.size < 5
        if top.kind == "stock" and o.kind == "ETF":  # a product tracking Tesla is not Tesla
            return not (top.size == 6 or head and head in words(o.name))
        if o.kind == "ETF":
            return True
        return o.size >= 4 or in_us(o, code) and o.size >= 3 or weight(top) - o.size < 2

    return ("ask" if any(map(rival, rest)) else "found"), found


def local_only(found: list[One], code: str) -> bool:
    """Carried only by listings few people mean: a Canadian receipt, a side listing."""
    return not any(at_home(o, code) for o in found if not re.search(r"\bCDR\b", o.name))


@lru_cache(maxsize=1)
def _index() -> tuple[list[One], dict[str, set[int]], list[str]]:
    """(live instruments, word -> which of them carry it, the words sorted)."""
    live = [o for o in everything() if o.live]
    at: dict[str, set[int]] = {}
    for n, o in enumerate(live):
        for w in words(f"{o.name} {o.alias}"):
            at.setdefault(w, set()).add(n)
    return live, at, sorted(at)


def carrying(want: list[str]) -> list[One]:
    """Every live instrument whose name holds all these words; one of over
    three letters may be the start of a longer one."""
    live, at, known = _index()
    hits = None
    for w in want:
        found = set(at.get(w, ()))
        if len(w) > 3:
            for k in known[bisect_left(known, w):]:
                if not k.startswith(w):
                    break
                found |= at[k]
        hits = found if hits is None else hits & found
    return [live[n] for n in sorted(hits or ())]


def named(q: str) -> tuple[str, list[One]] | None:
    want = [w for w in words(q) if w not in NOISE] or words(q)
    if not want or max(map(len, want)) < 3 and not any(w.isalnum() and not w.isalpha() and not w.isdigit() for w in want):
        return None
    hits = []
    for o in carrying(want):
        core = [h for h in words(o.name) if h not in NOISE]
        while len(core) > len(want) and core[-1] in LEGAL:  # Ferrari N.V., Siemens Aktiengesellschaft
            core.pop()
        called = [words(a) for a in o.alias.split("/") if a]
        receipt = bool(re.search(r"\bCDR\b", o.name))
        whole = core == want and o.size >= 3 and not receipt or want in called or any(a[:len(want)] == want and len(want) > 1 for a in called)
        close = len(want) == 1 and len(want[0]) >= 4 and bool(core) and (  # pepsi, disney
            core[0].startswith(want[0]) or o.size == 6 and want[0] in core[:2])
        exact = (whole or core[:len(want)] == want or close) and not receipt
        major = any(base(s)[1] in MAJOR for s in o.symbols)
        stock = o.kind == "stock"
        hits.append((not (exact and stock), stock and not o.isin, not whole if stock else o.isin not in our_funds(),
                     not major, -weight(o), len(core) if stock else 0, -len(o.symbols), o))
    if not hits:
        return None
    hits.sort(key=lambda h: h[:7])
    order = {(h[7].name, h[7].isin): i for i, h in reversed(list(enumerate(hits)))}
    found = merge([h[7] for h in hits[:12]])
    found.sort(key=lambda o: order[(o.name, o.isin)])
    top = found[0]
    whole = [h for h in hits if not h[0] and not h[2]]

    def lines(o: One) -> int:
        return sum(len(k.symbols) for k in found if k.kind == "stock" and company(k.name) == company(o.name))

    def lesser(o: One) -> bool:  # Toyota Industries, when "toyota" was typed
        return top.size >= o.size and lines(top) >= 1.5 * lines(o)
    sure = len(found) == 1 or top.kind == "stock" and not hits[0][0] and (
        len(merge([h[7] for h in whole])) == 1 and not (words(top.name)[-1] in LEGAL | {"a"} and any(  # Edison S.p.A., beside Edison International
            o.kind == "stock" and o.size > top.size and words(o.name)[:len(want)] == want for o in found))
        or all(top.size - o.size >= 2 or company(o.name) == company(top.name) or lesser(o)
               for o in found[1:] if o.kind == "stock" and not re.search(r"\bCDR\b", o.name)))
    first = [h for h in words(top.name) if h not in NOISE][:1]
    if all(w in GENERIC for w in want) or len(want) == 1 and top.kind == "stock" and first and not {want[0], "x"} & {*words(f"{top.name} {top.alias}")} \
            and first[0].startswith(want[0]) and first[0][len(want[0]):] not in ENDINGS:
        sure = False  # "revolut" only opens Revolution Medicines
    return ("found" if sure else "ask"), found


def find(q: str) -> tuple[str, list[One]]:
    """("found" | "ask" | "look up", instruments)."""
    how, got = _find(q)
    if how == "found" and (others := namesakes(tidy(q), got[0])):
        return "ask", [got[0], *others, *(o for o in got[1:] if all(o.isin != n.isin for n in others))]
    return how, list(got)


@lru_cache(maxsize=None)
def _find(q: str) -> tuple[str, list[One]]:
    q = tidy(q)
    code = re.sub(r"[ \-]", "", q.upper())
    if re.fullmatch(r"[A-Z]{2}[A-Z0-9]{9}\d", code):
        o = by_isin().get(REPLACED.get(code, code))
        return ("found", [o]) if o else ("look up", [])
    said = " ".join(q.lower().split())
    if said in nicknames() and (not q.isupper() or not q.isascii()):
        one = by_isin().get(nicknames()[said])
        return ("found", [one]) if one else ("look up", [])
    looks_like_ticker = bool(re.fullmatch(r"\$?[A-Za-z0-9.\-/:_]{1,14}(?: [A-Za-z]{2})?", q))
    got = ticker(q) if looks_like_ticker else None
    if q.replace(" ", "").isalpha() and not q.isupper() and all(w in GENERIC for w in words(q)):
        return "ask", []
    if got and local_only(got[1], split_query(q)[0]) and q.isalpha():
        other = named(q)
        if other and other[1][0].size >= 5:
            return other
    if got and (q.isupper() or not q.isalpha() or len(q) <= 5):
        other = named(q) if got[1][0].size < 5 and got[1][0].kind == "stock" and not q.isupper() else None
        return other if other and other[1][0].size >= 5 else got
    typed = latin(q)
    return named(q) or got or (named(typed) if typed != q.lower() else None) or ("look up", [])


def main(argv: list[str]) -> int:
    asked = argv[1:]
    if not asked or asked[0] in ("-h", "--help"):
        print(__doc__)
        return 0 if asked else 2
    for q in asked:
        how, got = find(q)
        near = split_query(q)[0]
        if how == "look up":
            code = re.sub(r"[ \-]", "", tidy(q).upper())
            if re.fullmatch(r"[A-Z]{2}[A-Z0-9]{9}\d", code) and not isin_ok(code):
                print(f"TYPO {q}: not a valid ISIN, its last digit doesn't fit the rest. Ask them to check it.")
                continue
            print(f"LOOK UP {q}: not in the list. Search the web for it: references/finding.md")
        elif how == "found":
            print(f"FOUND {q}: {got[0].line(near)}")
            if not got[0].live:
                print("  Marked as no longer listed; the mark is sometimes wrong. Check on the exchange or the company's page.")
            for o in got[1:4]:
                print(f"  Also: {o.line(near)}")
        elif not got:
            print(f"ASK {q}: a kind of investment, not one. Ask which ETF or stock they mean, or offer the fund finder for an index.")
        else:
            print(f"ASK {q}: " + ("which one?" if len(got) > 1 else "is it this one?"))
            for n, o in enumerate(got[:4], 1):
                print(f"  {n}. {o.line(near)}")
    return 0


if __name__ == "__main__":
    sys.exit(main(sys.argv))
