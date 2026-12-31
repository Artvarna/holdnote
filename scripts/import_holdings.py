#!/usr/bin/env python3
"""Any broker's export -> me/holdings.csv (references/any-broker.md).

Follow RULES.md.

Reads what an investment app or website lets its users download -- a
positions / portfolio export, or a transaction history of buys and sells --
as CSV, TSV, TXT or Excel (.xlsx), and writes the one broker-neutral file the
portfolio view reads:

    # Holdnote holdings. quantity is what you hold; target_pct is your
    # chosen % of the whole portfolio (optional).
    # as_of: 2026-10-13
    # source: Portfolio.csv (positions)
    isin,ticker,name,kind,quantity,group,target_pct
    IE00BFY0GT14,SPPW,SPDR MSCI World UCITS ETF,fund,12.5,Portfolio,60

A screenshot or a typed list is first written by the run as a two-column CSV
(``isin,quantity`` or ``ticker,quantity``) and imported the same way, so
every route ends in the same checks.

Columns are found by their header (English, German, French, Spanish,
Italian, Dutch, Polish, Bulgarian, Russian spellings), and ISINs also by
their check digit in any cell, so a "Symbol/ISIN" or "Product" column still
yields them. ``--map quantity="No. of units"`` overrides a header.

Nothing is guessed silently. A row with no ISIN stops the write until the run
supplies one (``--isin AAPL=US0378331005``, from a primary source); a history
with splits or transfers stops it too, because net buys and sells are then
not the holding. ``kind`` (fund or stock) stops it until something states it:
the fund catalogue, the user's own file, UCITS or ETF in the name, or the
class ESMA's register gives the ISIN (``--cfi``).

Re-importing keeps what the user decided -- kind, group, target_pct -- from
the existing file, by ISIN.

Exit codes: 0 written (or printed, with --dry-run); 1 refused, reason on
stdout; 2 needs input (an ISIN, fund or stock, or which column holds the quantity),
named on stdout.
"""

from __future__ import annotations

import argparse
import csv
import io
import re
import sys
import unicodedata
from dataclasses import dataclass
from datetime import date
from decimal import Decimal, InvalidOperation
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent))

import portfolio_page  # noqa: E402

FIELDS = ["isin", "ticker", "name", "kind", "quantity", "group", "target_pct", "value", "value_ccy"]
# The currencies a value column or cell may be in, by code or sign.
CCY_CODES = {"EUR", "USD", "GBP", "CHF", "PLN", "SEK", "NOK", "DKK", "BGN", "CZK", "HUF",
             "RON", "JPY", "CAD", "AUD", "NZD", "HKD", "SGD", "ZAR", "TRY", "ILS", "CNY"}
CCY_SIGNS = {"€": "EUR", "$": "USD", "£": "GBP", "лв": "BGN", "zł": "PLN", "kč": "CZK"}
KINDS = {"fund", "stock"}
DEFAULT_GROUP = "Portfolio"
DEFAULT_OUT = Path("me/holdings.csv")
HEADER_SCAN = 40  # rows searched for the header line

ISIN_RE = re.compile(r"\b([A-Z]{2}[A-Z0-9]{9}[0-9])\b")

# Normalised header -> field. Earlier entries win when two columns match the
# same field. "amount" is last for quantity: some apps mean shares by it,
# others money, so a quantity read from it is flagged.
SYNONYMS: dict[str, list[str]] = {
    "isin": ["isin", "isin code", "code isin", "symbol isin", "symbool isin", "isin symbol",
             "product isin", "security isin", "instrument isin", "isin wkn", "wkn isin",
             "isin number", "codice isin", "codigo isin", "kod isin"],
    "ticker": ["ticker", "symbol", "ticker symbol", "instrument symbol", "trading symbol",
               "code", "instrument code", "epic", "kurzel", "kuerzel", "simbolo",
               "symbole", "тикер", "символ"],
    "name": ["name", "instrument name", "security name", "security", "product", "produkt",
             "instrument", "security description", "description", "asset", "asset name",
             "company", "company name", "fund", "fund name", "holding", "bezeichnung",
             "wertpapier", "titel", "nom", "nombre", "nome", "titolo", "naam", "nazwa",
             "наименование", "название", "име", "инструмент", "stock", "stock name",
             "libelle", "libelle valeur", "designation", "titre", "nom du titre",
             "denominazione", "descrizione", "nombre del valor", "valor", "investment",
             "investment name", "holding name", "security name description"],
    "quantity": ["quantity", "qty", "shares", "no of shares", "number of shares",
                 "share quantity", "units", "no of units", "number of units", "position",
                 "open quantity", "volume", "anzahl", "stuck", "stueck", "stuckzahl",
                 "menge", "bestand", "nominal", "quantite", "nombre de parts", "cantidad",
                 "titulos", "quantita", "aantal", "ilosc", "liczba", "количество",
                 "брой", "количество акции", "units held", "shares held", "quantity held",
                 "holding units", "stuck nominale", "stueck nominale", "stuck nominal",
                 "nominale", "aantal stuks", "nombre de titres", "numero de titulos",
                 "n titulos", "participaciones", "quote", "amount"],
    "currency": ["currency", "ccy", "currency code", "wahrung", "waehrung", "devise",
                 "moneda", "divisa", "valuta", "waluta", "валюта", "валута"],
    "type": ["type", "action", "side", "transaction type", "trade type", "buy sell",
             "operation", "direction", "transaction", "order type", "art", "typ",
             "transaktionstyp", "transaktionsart", "tipo", "sens", "тип", "операция"],
    "date": ["date", "time", "datetime", "trade date", "execution date", "execution time",
             "trade time", "settlement date", "datum", "fecha", "data", "дата"],
}

# Matched against norm_header(), which drops accents: й is written и here.
# A position's current value: "Value", "Market value (EUR)", "Waarde in EUR",
# "Marktwert", ... A column that names the account's currency wins over one
# in each instrument's own ("Local value"), which needs exchange rates.
VALUE_WORDS = (r"(market |current |position |total |portfolio )?(value|valuation|marktwert|"
               r"kurswert|wert|aktueller wert|waarde|valeur|valeur de marche|valorisation|"
               r"valor|valor de mercado|valor actual|valore|controvalore|valore di mercato|"
               r"wartosc|wartosc rynkowa|стоимость|рыночная стоимость|стоиност|пазарна стоиност)")
VALUE_HEADER = re.compile(r"^" + VALUE_WORDS + r"( in| en| w| в)?( (?P<ccy>[a-z]{3}))?$")
# Headers that only contain a value phrase: "Mkt Val (Market Value)".
VALUE_INSIDE = re.compile(r"\b(market value|mkt val|current value|position value|value in|"
                          r"marktwert|kurswert|valeur de marche|valor de mercado|"
                          r"valore di mercato|wartosc rynkowa|пазарна стоиност)\b")
NOT_A_VALUE = re.compile(r"\b(change|chng|gain|loss|cost|price|kurs|cours|precio|prezzo|"
                         r"day|today|daily|unrealized|unrealised|p l|pnl|percent|pct|yield|"
                         r"dividend|interest|fee|tax|basis|average|avg|buy|purchase|book)\b")
LOCAL_VALUE = re.compile(r"\blocal\b|\blokal|\blocale?\b|\bnative\b")

BUY = re.compile(r"\b(buy|bought|purchase|kauf|achat|compra|acquisto|koop|kupno|"
                 r"покупка|купить|subscription|sparplan|savings plan|reinvest\w*)\b", re.I)
SELL = re.compile(r"\b(sell|sold|sale|verkauf|vente|venta|vendita|verkoop|sprzedaz|"
                  r"продажба|продажа|redemption)\b", re.I)
# Rows that move a holding without being a buy or a sell: the history alone
# then cannot rebuild the quantity.
MOVES = re.compile(r"(split|transfer|einbuchung|ausbuchung|spin.?off|merger|"
                   r"corporate action|conversion|stock dividend|bonus|delivery)", re.I)
NOT_A_HOLDING = re.compile(r"^(cash|total|totals|sum|summe|gesamt|subtotal|free funds|"
                           r"available|balance|guthaben|saldo|liquidity|eur|usd|gbp|bgn|chf)\b",
                           re.I)
# Fund or stock is never read off a brand: Invesco Ltd, WisdomTree Inc. and
# Amundi SA are companies (2026-12-22). A name settles it only when it says what
# the product legally is; everything else comes from the register below.
FUND_IN_NAME = re.compile(r"\b(ucits|etfs?)\b", re.I)
COMPANY_NAME = re.compile(r"\b(inc|corp|corporation|partners|managers|management|holdings?)\b", re.I)
ETP_IN_NAME = re.compile(r"\b(etc|etn|etp)\b", re.I)
# ESMA's FIRDS register gives every security traded in the EU an official
# class, the CFI code (ISO 10962). WebFetch refuses long addresses, so an
# address asks about six ISINs at most.
REGISTER = ("https://registers.esma.europa.eu/solr/esma_registers_firds/select?q=isin:({})"
            "&group=true&group.field=isin&fl=isin,gnr_cfi_code&rows=9")
REGISTER_BATCH = 6


class Refused(Exception):
    """A check that stops the import: nothing is written but the reason."""


class NeedsInput(Exception):
    """The run must supply something (an ISIN, a column) before a write."""


@dataclass
class Holding:
    isin: str
    ticker: str
    name: str
    kind: str
    quantity: Decimal
    group: str = DEFAULT_GROUP
    target: Decimal | None = None  # % of the whole portfolio
    value: Decimal | None = None  # the position's value as the export states it, at as_of
    value_ccy: str = ""  # the currency of value


@dataclass
class HoldingsFile:
    holdings: list[Holding]
    as_of: date | None
    source: str


# --- small parsers ----------------------------------------------------------

def norm_header(text: str) -> str:
    text = unicodedata.normalize("NFKD", str(text or ""))
    text = "".join(c for c in text if not unicodedata.combining(c)).lower()
    return " ".join(re.sub(r"[^\w]+", " ", text).split())


# The names above are spelled as an app writes them; headers are compared
# without accents, so "брой" has to lose its й too (2026-12-23).
SYNONYMS = {field: [norm_header(n) for n in names] for field, names in SYNONYMS.items()}


def isin_valid(code: str) -> bool:
    """The ISO 6166 check digit: letters to numbers, then Luhn."""
    if not re.fullmatch(r"[A-Z]{2}[A-Z0-9]{9}[0-9]", code or ""):
        return False
    digits = "".join(str(int(c, 36)) for c in code)
    total = 0
    for i, ch in enumerate(reversed(digits)):
        d = int(ch)
        if i % 2 == 1:
            d *= 2
            if d > 9:
                d -= 9
        total += d
    return total % 10 == 0


def find_isin(text: str) -> str:
    for m in ISIN_RE.finditer(str(text or "").upper()):
        if isin_valid(m.group(1)):
            return m.group(1)
    return ""


def _clean_number(raw: str) -> str:
    s = str(raw or "").strip().replace("−", "-").replace(" ", "").replace(" ", "")
    s = s.replace(" ", "").replace("'", "")
    negative = s.startswith("(") and s.endswith(")")
    s = re.sub(r"[^\d,.\-+]", "", s.strip("()"))
    if negative and not s.startswith("-"):
        s = "-" + s
    return s


# One separator followed by exactly three digits, as in 1,250 or 12.500: a
# thousands separator or a decimal one, and nothing in the value says which.
AMBIGUOUS_NUMBER = re.compile(r"[-+]?[1-9]\d{0,2}[,.]\d{3}")


def decimal_mode(values: list[str], delimiter: str) -> tuple[bool, list[str]]:
    """Whether a column writes 12,5 for twelve and a half, and the values whose
    reading rests only on the file's delimiter (the caller asks about those).

    Evidence, in order: a value with both separators; a value starting 0, or
    0. (never a thousands separator); a separator followed by one, two, or four
    or more digits; one separator repeated (1.250.000). Only when none is
    present does the delimiter decide (semicolon files write decimal commas),
    and then every value like 1,250 is returned as a guess.
    """
    cleaned = [_clean_number(v) for v in values if _clean_number(v)]
    for s in cleaned:
        if "," in s and "." in s:
            return s.rfind(",") > s.rfind("."), []
    for s in cleaned:
        m = re.fullmatch(r"[-+]?0([,.])\d+", s)
        if m:
            return m.group(1) == ",", []
    if any(re.fullmatch(r"[-+]?\d+,(\d{1,2}|\d{4,})", s) for s in cleaned):
        return True, []
    if any(re.fullmatch(r"[-+]?\d+\.(\d{1,2}|\d{4,})", s) for s in cleaned):
        return False, []
    if any(re.fullmatch(r"[-+]?\d{1,3}(\.\d{3}){2,}", s) for s in cleaned):
        return True, []
    if any(re.fullmatch(r"[-+]?\d{1,3}(,\d{3}){2,}", s) for s in cleaned):
        return False, []
    return delimiter == ";", [s for s in cleaned if AMBIGUOUS_NUMBER.fullmatch(s)]


def decimal_comma(values: list[str], delimiter: str) -> bool:
    """Whether a column writes 12,5 for twelve and a half (decimal_mode's guess)."""
    return decimal_mode(values, delimiter)[0]


_CCY_TEXT = re.compile(r"\b(" + "|".join(sorted({
    "EUR", "USD", "GBP", "GBX", "CHF", "PLN", "SEK", "NOK", "DKK", "BGN", "CZK", "HUF", "RON",
    "JPY", "CAD", "AUD", "NZD", "HKD", "SGD", "ZAR", "TRY", "ILS", "CNY", "GBp", "PENCE",
    "LV", "ZL", "KC"})) + r")\b", re.I)


def parse_number(raw: str, comma: bool) -> Decimal | None:
    """A number as an export writes it, or None. A cell with letters besides a
    currency (an ISIN, a name) is not a number, however many digits it has."""
    text = _CCY_TEXT.sub("", str(raw or ""))
    text = re.sub(r"[€$£¥₽₴]|лв\.?|zł|kč", "", text, flags=re.I)
    if re.search(r"[^\W\d_]", text):
        return None
    s = _clean_number(raw)
    if not s or s in "-+":
        return None
    s = s.replace(".", "").replace(",", ".") if comma else s.replace(",", "")
    try:
        value = Decimal(s)
    except InvalidOperation:
        return None
    return value if value.is_finite() else None


# --- reading any export -----------------------------------------------------

# Three letters above 0xBF in a row: a word in Windows' Cyrillic page, where
# every letter sits up there. Western text has them one or two at a time (Stück).
CYRILLIC_RUN = re.compile(rb"[\xc0-\xff]{3}")


def _decode(data: bytes) -> str:
    # Excel in Bulgarian saves "CSV" in cp1251, which cp1252 reads as "Íàèì".
    legacy = "cp1251" if CYRILLIC_RUN.search(data) else "cp1252"
    for enc in ("utf-8-sig", "utf-16", legacy):
        try:
            text = data.decode(enc)
            if enc == "utf-16" and data[:2] not in (b"\xff\xfe", b"\xfe\xff"):
                continue
            return text
        except UnicodeDecodeError:
            continue
    return data.decode("latin-1")


def own_text(path: Path) -> str:
    """The text of a file in Holdnote's own format: the spreadsheet as it is,
    or the one inside the Holdnote file (portfolio_page.py)."""
    text = path.read_text(encoding="utf-8-sig")
    inside = portfolio_page.embedded(text) if "<" in text[:200] else None
    return text if inside is None else inside


def _delimiter(text: str) -> str:
    sample = "\n".join(text.splitlines()[:HEADER_SCAN])
    try:
        return csv.Sniffer().sniff(sample, delimiters=",;\t|").delimiter
    except csv.Error:
        counts = {d: sample.count(d) for d in (";", ",", "\t", "|")}
        return max(counts, key=counts.get)


def _cell(value: object) -> str:
    if value is None:
        return ""
    if isinstance(value, float):
        return format(Decimal(repr(value)).normalize(), "f")
    if isinstance(value, (date,)):
        return value.isoformat()[:10]
    return str(value)


def read_tables(path: Path) -> list[tuple[str, list[list[str]], str]]:
    """(label, rows, delimiter) for each sheet or the one text table."""
    if path.suffix.lower() in (".xlsx", ".xlsm"):
        try:
            import openpyxl
        except ImportError:
            raise Refused(f"{path.name}: reading Excel needs openpyxl; save the sheet as CSV")
        wb = openpyxl.load_workbook(path, read_only=True, data_only=True)
        out = []
        for ws in wb.worksheets:
            rows = [[_cell(v) for v in r] for r in ws.iter_rows(values_only=True)]
            out.append((f"{path.name} [{ws.title}]", rows, ","))
        return out
    if path.suffix.lower() == ".xls":
        raise Refused(f"{path.name}: old .xls files can't be read here; save it as .xlsx or CSV")
    text = _decode(path.read_bytes())
    if not text.strip():
        raise Refused(f"{path.name}: the file is empty")
    if text.lstrip()[:1] == "<":
        inside = portfolio_page.embedded(text)
        if inside is None and 'id="holdnote-checks"' in text:
            raise Refused(f"{path.name}: the page of something they looked at before buying, not their holdings; "
                          "scripts/checks.py reads it")
        if inside is None:
            raise Refused(f"{path.name}: a web page, not an export or a Holdnote file; "
                          "export it as CSV or Excel, or attach a screenshot")
        text = inside
    delim = _delimiter(text)
    try:
        rows = list(csv.reader(io.StringIO(text, newline=""), delimiter=delim))
    except csv.Error:
        raise Refused(f"{path.name}: not a readable CSV; export it again, or attach a screenshot")
    return [(path.name, rows, delim)]


def map_columns(header: list[str], overrides: dict[str, str]) -> tuple[dict[str, int], dict[str, str]]:
    """Field -> column index, and field -> the header text it came from."""
    normed = [norm_header(h) for h in header]
    cols: dict[str, int] = {}
    for field, wanted in overrides.items():
        target = norm_header(wanted)
        if target not in normed:
            raise NeedsInput(f'--map {field}="{wanted}": no such column. Columns: '
                             + ", ".join(f'"{h}"' for h in header if h))
        cols[field] = normed.index(target)
    for field, names in SYNONYMS.items():
        if field in cols:
            continue
        for name in names:
            if name in normed and normed.index(name) not in cols.values():
                cols[field] = normed.index(name)
                break
    if "quantity" not in cols:
        # "Qty (Quantity)", "Number of units held": a header that names a count
        # and nothing about money.
        for i, n in enumerate(normed):
            words = set(n.split())
            if (i not in cols.values() and words & QTY_WORDS and not NOT_A_VALUE.search(n)
                    and not VALUE_INSIDE.search(n) and "value" not in words):
                cols["quantity"] = i
                break
    return cols, {f: header[i] for f, i in cols.items()}


QTY_WORDS = {"qty", "quantity", "shares", "units", "stuck", "stueck", "aantal", "quantite",
             "cantidad", "quantita", "liczba", "ilosc", "количество", norm_header("брой")}


def _header_score(row: list[str]) -> int:
    known = {n for names in SYNONYMS.values() for n in names}
    score = 0
    for c in row:
        n = norm_header(c)
        if n in known:
            score += 1
        elif n and (VALUE_HEADER.match(n) or VALUE_INSIDE.search(n)
                    or set(n.split()) & QTY_WORDS) and not NOT_A_VALUE.search(n):
            score += 1
    return score


def pick_table(tables, overrides):
    """The sheet and header row that look most like a holdings table."""
    best = None
    for label, rows, delim in tables:
        for i, row in enumerate(rows[:HEADER_SCAN]):
            score = _header_score(row)
            if overrides:
                normed = {norm_header(c) for c in row}
                score += 10 * sum(norm_header(v) in normed for v in overrides.values())
            if score >= 2 and (best is None or score > best[0]):
                best = (score, label, rows, delim, i)
    if best is None:
        first = next((r for _, rows, _ in tables for r in rows if any(c.strip() for c in r)), [])
        raise NeedsInput("no header row with a quantity or ISIN column found. First row: "
                         + ", ".join(f'"{c}"' for c in first if c)
                         + '. Say which column holds what, e.g. --map quantity="Units"')
    _, label, rows, delim, i = best
    return label, rows[i], rows[i + 1:], delim, i + 1


def _is_trading212(normed: set[str]) -> bool:
    # The time column is "Time" in older exports and "Time (UTC)" in current ones.
    return {"action", "isin", "no of shares"} <= normed and bool({"time", "time utc"} & normed)


@dataclass
class Parsed:
    key: str  # ISIN, else ticker, else name
    isin: str
    ticker: str
    name: str
    quantity: Decimal
    bad_isin: str = ""  # an ISIN-shaped cell that failed the check digit
    value: Decimal | None = None  # positions exports: the value column, as stated
    value_ccy: str = ""
    isin_from: str = ""  # "" when the row stated it; else where it was filled in from


CATALOG = Path(__file__).resolve().parent.parent / "templates" / "fund-catalog.md"
TICKER_CELL = re.compile(r"^[A-Z][A-Z0-9.]{0,9}$")


def catalog_tickers(path: Path = CATALOG) -> dict[str, str]:
    """Exchange ticker -> ISIN from the fund catalogue's Tickers column
    (`VWCE, VWRA = IE00BK5BQT80; VWRL = IE00B3RBWM25`)."""
    out: dict[str, str] = {}
    if not path.is_file():
        return out
    col = None
    for line in path.read_text(encoding="utf-8").splitlines():
        if not line.startswith("|"):
            continue
        cells = [c.strip() for c in line.strip().strip("|").split("|")]
        if "Tickers" in cells:
            col = cells.index("Tickers")
            continue
        if col is None or col >= len(cells) or set(cells[col]) <= set("-: "):
            continue
        for group in cells[col].split(";"):
            if "=" not in group:
                continue
            tickers, isin = group.rsplit("=", 1)
            isin = isin.strip().upper()
            if not isin_valid(isin):
                continue
            for t in tickers.split(","):
                if t.strip():
                    out[t.strip().upper()] = isin
    return out


def catalog_isins(path: Path = CATALOG) -> dict[str, str]:
    """ISIN -> ticker for every fund in the catalogue: each row's own Ticker and
    ISIN, then the first ticker of each group in its Tickers column."""
    out: dict[str, str] = {}
    if not path.is_file():
        return out
    cols: dict[str, int] = {}
    for line in path.read_text(encoding="utf-8").splitlines():
        if not line.startswith("|"):
            continue
        cells = [c.strip() for c in line.strip().strip("|").split("|")]
        if "ISIN" in cells and "Ticker" in cells:
            cols = {c: i for i, c in enumerate(cells)}
            continue
        if not cols or set("".join(cells)) <= set("-: "):
            continue
        ticker, isin = cells[cols["Ticker"]], cells[cols["ISIN"]].upper()
        if isin_valid(isin) and TICKER_CELL.match(ticker):
            out.setdefault(isin, ticker)
        tick_col = cols.get("Tickers")
        if tick_col is not None and tick_col < len(cells):
            for group in cells[tick_col].split(";"):
                if "=" in group:
                    names, code = group.rsplit("=", 1)
                    first = names.split(",")[0].strip().upper()
                    if isin_valid(code.strip().upper()) and first:
                        out.setdefault(code.strip().upper(), first)
    return out


def catalog_names(path: Path = CATALOG) -> dict[str, str]:
    """ISIN -> the fund's name for every share class in the catalogue, without
    its notes: `Vanguard S&P 500 (Dist; VUAA is the Acc class)` is
    `Vanguard S&P 500`. A typed "VWCE" is read back by name with it."""
    out: dict[str, str] = {}
    if not path.is_file():
        return out
    cols: dict[str, int] = {}
    for line in path.read_text(encoding="utf-8").splitlines():
        if not line.startswith("|"):
            continue
        cells = [c.strip() for c in line.strip().strip("|").split("|")]
        if "ISIN" in cells and "Fund" in cells:
            cols = {c: i for i, c in enumerate(cells)}
            continue
        if not cols or set("".join(cells)) <= set("-: ") or len(cells) <= cols["Fund"]:
            continue
        name = re.sub(r"\s*\([^)]*\)\s*$", "", cells[cols["Fund"]])
        for isin in ISIN_RE.findall(line):
            if name and isin_valid(isin):
                out.setdefault(isin, name)
    return out


STOCKS = CATALOG.with_name("stock-catalog.csv")


def stock_catalog(path: Path = STOCKS) -> dict[str, tuple[str, str]]:
    """ISIN -> (ticker, name) of widely held stocks the register has classified.
    The ticker is blank where one ticker names more than one listing."""
    if not path.is_file():
        return {}
    lines = [ln for ln in path.read_text(encoding="utf-8").splitlines() if not ln.startswith("#")]
    return {r["isin"]: (r["ticker"], r["name"]) for r in csv.DictReader(lines)}


def stock_isin(ticker: str, name: str) -> str:
    """The listed stock a bare ticker means. A name that shares no word with it
    says the ticker is another company's, and settles nothing."""
    def words(text: str) -> set[str]:
        return {w for w in re.findall(r"[a-z]{3,}", text.lower()) if w not in ("inc", "the", "corp", "class")}
    for isin, (known, full) in stock_catalog().items():
        if known and known == ticker.upper() and (not name or words(name) & words(full)):
            return isin
    return ""


# A cash line, a coin or a sum in a broker's file is never an instrument, even
# where a ticker of that name exists: USD is also a semiconductor ETF.
NOT_TICKERS = frozenset("""USD EUR GBP GBX BGN CHF JPY CAD AUD SEK NOK DKK PLN CZK HUF RON TRY HKD SGD NZD ZAR ILS CNY
    INR BRL MXN BTC ETH SOL XRP ADA DOGE DOT BNB LTC USDT USDC AVAX LINK MATIC SHIB TRX XLM CASH TOTAL TOTALS SUM
    SUBTOTAL BALANCE DEPOSIT MARGIN""".split())
FUND_LIKE = re.compile(r"\b(?:trust|fund|funds|fcp|sicav|reit|adsits)\b", re.IGNORECASE)


def listed(isin: str = "", ticker: str = "", name: str = "") -> tuple[str, str, str]:
    """(isin, fund or stock, name) from the shipped list of instruments
    (scripts/find.py), or blanks. A ticker counts only when it means one
    instrument, and only when the export's own name agrees."""
    import find
    if isin:
        got = find.by_isin().get(isin)
    else:
        # By ticker only: a code nothing trades under is asked about, never read as a name
        known = ticker and ticker.strip().upper() not in NOT_TICKERS
        how, found = (find.ticker(ticker) if known else None) or ("", [])
        code = find.split_query(ticker)[0] if ticker else ""
        shared = any(find.at_home(o, code) for o in found[1:] if o.isin)
        name = "" if name.strip().upper() == code else name  # the ticker again says nothing new
        alone = how == "found" and found and found[0].isin and (name or not shared)
        got = found[0] if alone else None
        if got and name:
            mine = {w for w in find.words(name) if w not in find.NOISE and len(w) > 2}
            if not mine & {w for w in find.words(f"{got.name} {got.alias}") if w not in find.NOISE} \
                    and not find.same_company(name, got.name) and find.nicknames().get(name.strip().lower()) != got.isin:  # HP Inc, 3M, P&G
                got = None
    if got is None:
        return "", "", ""
    # A trust listed among the shares may hold other companies: that is asked, not assumed
    kind = "fund" if got.kind == "ETF" else "" if FUND_LIKE.search(got.name) else "stock"
    return got.isin, kind, got.name


def file_isins(rows: list[list[str]]) -> dict[str, str]:
    """Symbol -> ISIN from rows elsewhere in the same export that carry both,
    such as Interactive Brokers' "Financial Instrument Information" section.
    A symbol seen with two ISINs maps to neither."""
    seen: dict[str, set[str]] = {}
    for row in rows:
        codes = {find_isin(c) for c in row} - {""}
        if len(codes) != 1:
            continue
        isin = codes.pop()
        for c in row:
            c = c.strip().upper()
            if c and c != isin and TICKER_CELL.match(c) and not c.isdigit():
                seen.setdefault(c, set()).add(isin)
    return {t: next(iter(v)) for t, v in seen.items() if len(v) == 1}


def value_column(header: list[str], taken: set[int]) -> tuple[int, str] | None:
    """The column holding each position's current value, and its currency
    when the header names one. Account-currency columns before local ones."""
    found = []
    for i, h in enumerate(header):
        n = norm_header(h)
        if i in taken or not n or NOT_A_VALUE.search(n):
            continue
        m = VALUE_HEADER.match(n)
        if not m and not VALUE_INSIDE.search(n):
            continue
        ccy = ((m.group("ccy") if m else "") or "").upper()
        if not ccy:
            ccy = next((c for c in re.findall(r"\b([a-z]{3})\b", n) if c.upper() in CCY_CODES),
                       "").upper()
        if not ccy:  # "Value (£)": the sign is stripped from the normalised header
            ccy = next((c for sign, c in CCY_SIGNS.items() if sign in str(h).lower()), "")
        if ccy and ccy not in CCY_CODES:
            continue
        local = bool(LOCAL_VALUE.search(n))
        found.append((local, 0 if ccy else 1, i, ccy))
    if not found:
        return None
    _, _, i, ccy = min(found)
    return i, ccy


def cell_currency(raw: str) -> str:
    """A currency written in a value cell: `EUR 1.234,56`, `1 234,56 €`, `$1,234.56`."""
    text = str(raw or "")
    for code in re.findall(r"\b([A-Z]{3})\b", text.upper()):
        if code in CCY_CODES:
            return code
    low = text.lower()
    return next((c for sign, c in CCY_SIGNS.items() if sign in low), "")


def parse_export(path: Path, overrides: dict[str, str],
                 decimal: str | None = None) -> tuple[list[Parsed], dict]:
    tables = read_tables(path)
    label, header, body, delim, header_line = pick_table(tables, overrides)
    normed = {norm_header(h) for h in header}
    if _is_trading212(normed):
        raise Refused(f"{path.name} is a Trading 212 history export: read it with "
                      "t212_holdings.py instead. With no me/pies.md, that is "
                      "references/any-broker.md -> Trading 212, first time; with one, "
                      "references/portfolio-sync.md.")
    if len(header) > 2 and norm_header(header[1]) == "header":
        # A multi-section statement (Interactive Brokers): every line starts
        # with its section's name. Only this section's Data lines are rows;
        # the others still name ISINs (file_isins below reads all of them).
        whole = body
        body = [r for r in body if len(r) > 1 and r[0] == header[0]
                and norm_header(r[1]) == "data"]
    else:
        whole = body
    cols, came_from = map_columns(header, overrides)
    if "quantity" not in cols:
        raise NeedsInput(f"{label}: no quantity column. Columns: "
                         + ", ".join(f'"{h}"' for h in header if h)
                         + '. Say which holds the number of shares, e.g. --map quantity="Units"')

    def get(row: list[str], field: str) -> str:
        i = cols.get(field)
        return row[i].strip() if i is not None and i < len(row) else ""

    quantities = [get(r, "quantity") for r in body]
    vcol = None if "value" in overrides else value_column(header, set(cols.values()))
    if decimal:
        comma, unsure = decimal == "comma", []
    else:
        comma, unsure = decimal_mode(quantities, delim)
        if unsure and vcol is not None:
            # A value like 15.955,20 settles which separator the file uses.
            values = [r[vcol[0]] for r in body if vcol[0] < len(r)]
            v_mode, v_unsure = decimal_mode(values, delim)
            if not v_unsure and any(_clean_number(v).count(".") + _clean_number(v).count(",") > 1
                                    or ("," in _clean_number(v) and "." in _clean_number(v))
                                    for v in values):
                comma, unsure = v_mode, []
    by_symbol = file_isins(whole)
    if "value" in cols:
        vcol = (cols["value"], "")
    v_ccy_header = ""
    if vcol is not None:
        cols["value"], v_ccy_header = vcol
        came_from["value"] = header[vcol[0]]
        v_comma = decimal == "comma" if decimal else decimal_mode(
            [get(r, "value") for r in body], delim)[0]
    history = False
    if "type" in cols:
        kinds = [get(r, "type") for r in body]
        history = any(BUY.search(k) or SELL.search(k) for k in kinds)
    info = {"label": label, "header_line": header_line, "came_from": came_from,
            "mode": "history" if history else "positions", "skipped": 0, "ignored_types": {},
            "dates": [], "warnings": []}
    if unsure:
        raw = unsure[0]
        now, alt = parse_number(raw, comma), parse_number(raw, not comma)
        info["warnings"].append(
            f"{len(unsure)} quantit{'y' if len(unsure) == 1 else 'ies'} like {raw} read as "
            f"{_fmt(now)}, not {_fmt(alt)}: the file does not say which separator is the "
            f"decimal one. Confirm, or pass --decimal {'dot' if comma else 'comma'} to read "
            f"{raw} as {_fmt(alt)}")
    bad_isins: list[str] = []
    if came_from.get("quantity") and norm_header(came_from["quantity"]) == "amount":
        info["warnings"].append(f'quantity read from the "{came_from["quantity"]}" column: '
                                "confirm these are share counts, not money")

    moves: list[str] = []
    out: dict[str, Parsed] = {}
    for row in body:
        if not any(c.strip() for c in row):
            continue
        isin = get(row, "isin").upper()
        isin = isin if isin_valid(isin) else find_isin(get(row, "isin"))
        if not isin:
            isin = next((find_isin(c) for c in row if find_isin(c)), "")
        bad = ""
        if not isin:
            bad = next((m.group(1) for c in (get(row, "isin"), get(row, "ticker"))
                        for m in ISIN_RE.finditer(c.upper())), "")
        ticker = get(row, "ticker")
        if find_isin(ticker) == ticker.upper() and ticker:
            ticker = ""  # a "Symbol/ISIN" cell holding the ISIN is not a ticker
        isin_from = ""
        if not isin and ticker.upper() in by_symbol:
            isin, isin_from = by_symbol[ticker.upper()], "this export's instrument list"
        name = get(row, "name")
        qty = parse_number(get(row, "quantity"), comma)
        label_text = name or ticker
        if not (isin or ticker or name) or (not isin and NOT_A_HOLDING.match(label_text)):
            if bad:
                bad_isins.append(bad)
            info["skipped"] += 1
            continue
        if history:
            kind = get(row, "type")
            if MOVES.search(kind):
                moves.append(f"{kind} {label_text or isin}")
                continue
            if BUY.search(kind):
                sign = Decimal(1)
            elif SELL.search(kind):
                sign = Decimal(-1)
            else:
                info["ignored_types"][kind or "(blank)"] = info["ignored_types"].get(kind or "(blank)", 0) + 1
                continue
            if qty is None:
                raise Refused(f"{label}: a {kind} of {label_text or isin} has no quantity")
            qty = sign * abs(qty)
            if get(row, "date"):
                info["dates"].append(get(row, "date"))
        elif qty is None:
            info["skipped"] += 1
            continue
        value, v_ccy = None, ""
        if not history and "value" in cols and get(row, "value"):
            value = parse_number(get(row, "value"), v_comma)
            v_ccy = v_ccy_header or cell_currency(get(row, "value")) or (
                get(row, "currency").upper() if get(row, "currency").upper() in CCY_CODES else "")
        key = isin or (ticker.upper() if ticker else name.lower())
        p = out.get(key)
        if p is None:
            out[key] = Parsed(key, isin, ticker, name, qty, bad, value, v_ccy, isin_from)
        else:
            p.quantity += qty
            p.ticker = p.ticker or ticker
            p.name = p.name or name
            if p.value is not None and value is not None and p.value_ccy == v_ccy:
                p.value += value
            else:
                p.value, p.value_ccy = None, ""
    if bad_isins:
        raise NeedsInput(f"{label}: not a valid ISIN (check digit): " + ", ".join(bad_isins)
                         + ". Check the export for a typo, or pass the right one with "
                           "--isin NAME_OR_TICKER=ISIN")
    if moves:
        raise Refused(f"{label}: {len(moves)} rows move holdings without a buy or sell ("
                      + "; ".join(moves[:5]) + (" ..." if len(moves) > 5 else "")
                      + "). Buys minus sells are then not what you hold: export your current "
                      "positions (portfolio / holdings page) instead.")
    rows = [p for p in out.values() if p.quantity != 0]
    short = [p for p in rows if p.quantity < 0]
    if short:
        what = "sells exceed buys" if history else "negative quantity"
        raise Refused(f"{label}: {what} for " + ", ".join(p.ticker or p.name or p.isin for p in short)
                      + (" - the history may not start at the account's first trade; "
                         "export your current positions instead" if history else
                         " - short positions are not supported"))
    if not rows:
        raise Refused(f"{label}: no holdings found ({info['skipped']} rows skipped)")
    return rows, info


# --- the holdings file ------------------------------------------------------

def load_holdings(path: Path) -> HoldingsFile:
    """Read and check me/holdings.csv. Raises Refused with the reason."""
    try:
        lines = own_text(path).splitlines()
    except (OSError, UnicodeDecodeError) as exc:
        raise Refused(f"{path}: {exc}")
    as_of = None
    source = ""
    data = []
    for line in lines:
        if line.lstrip().startswith("#"):
            m = re.match(r"#\s*as_of:\s*(\d{4}-\d{2}-\d{2})", line.strip())
            if m:
                as_of = date.fromisoformat(m.group(1))
            m = re.match(r"#\s*source:\s*(.+)", line.strip())
            if m:
                source = m.group(1).strip()
            continue
        if line.strip():
            data.append(line)
    reader = csv.DictReader(data)
    missing = {"isin", "quantity", "kind"} - set(reader.fieldnames or [])
    if missing:
        raise Refused(f"{path}: missing column(s) " + ", ".join(sorted(missing)))
    holdings: list[Holding] = []
    seen = set()
    for n, r in enumerate(reader, start=2):
        where = f"{path.name} row {n}"
        isin = (r.get("isin") or "").strip().upper()
        if not isin_valid(isin):
            raise Refused(f"{where}: {isin!r} is not a valid ISIN")
        if isin in seen:
            raise Refused(f"{where}: {isin} appears twice")
        seen.add(isin)
        try:
            qty = Decimal((r.get("quantity") or "").strip())
        except InvalidOperation:
            raise Refused(f"{where}: quantity {r.get('quantity')!r} is not a number")
        if not qty.is_finite() or qty < 0:
            raise Refused(f"{where}: quantity {r.get('quantity')!r} is not zero or more")
        kind = (r.get("kind") or "").strip().lower()
        if kind not in KINDS:
            raise Refused(f"{where}: kind {kind!r} must be fund or stock")
        raw_t = (r.get("target_pct") or "").strip().rstrip("%")
        target = None
        if raw_t:
            try:
                target = Decimal(raw_t.replace(",", "."))
            except InvalidOperation:
                raise Refused(f"{where}: target_pct {raw_t!r} is not a number")
            if not (0 <= target <= 100):
                raise Refused(f"{where}: target_pct {raw_t} is outside 0-100")
        value = None
        raw_v = (r.get("value") or "").strip()
        if raw_v:
            try:
                value = Decimal(raw_v)
            except InvalidOperation:
                raise Refused(f"{where}: value {raw_v!r} is not a number")
            if not value.is_finite() or value < 0:
                raise Refused(f"{where}: value {raw_v!r} is not zero or more")
        v_ccy = (r.get("value_ccy") or "").strip().upper()
        if value is not None and v_ccy and v_ccy not in CCY_CODES:
            raise Refused(f"{where}: value_ccy {v_ccy!r} is not a currency code (EUR, USD, ...)")
        holdings.append(Holding(isin, (r.get("ticker") or "").strip(), (r.get("name") or "").strip(),
                                kind, qty, (r.get("group") or "").strip() or DEFAULT_GROUP, target,
                                value, v_ccy if value is not None else ""))
    if not holdings:
        raise Refused(f"{path}: no holdings")
    return HoldingsFile(holdings, as_of, source)


def _fmt(value: Decimal) -> str:
    text = format(value.normalize(), "f")
    return text


def handover_name(as_of: date) -> str:
    """The name of the file handed to the user to re-attach next time
    (references/any-broker.md -> Hand it over): letters, digits and dashes
    only, dated so the newest is easy to pick."""
    return f"holdnote-holdings-{as_of.isoformat()}.csv"


def write_holdings(path: Path, holdings: list[Holding], as_of: date, source: str) -> None:
    path.parent.mkdir(parents=True, exist_ok=True)
    buf = io.StringIO()
    buf.write("# Holdnote holdings. quantity is what you hold; target_pct is your\n"
              "# chosen % of the whole portfolio (optional). value is each position's\n"
              "# value on as_of as the export stated it (optional). Edit freely.\n")
    buf.write(f"# as_of: {as_of.isoformat()}\n# source: {source}\n")
    w = csv.writer(buf, lineterminator="\n")
    w.writerow(FIELDS)
    def flat(text: str) -> str:  # a line break inside a name would split its row on the way back
        return " ".join(text.split())

    for h in holdings:
        w.writerow([h.isin, flat(h.ticker), flat(h.name), h.kind, _fmt(h.quantity), flat(h.group),
                    "" if h.target is None else _fmt(h.target),
                    "" if h.value is None else _fmt(h.value), h.value_ccy if h.value is not None else ""])
    path.write_text(buf.getvalue(), encoding="utf-8")


def write_page(csv_path: Path) -> Path:
    """The Holdnote file beside a holdings.csv it was made from."""
    f = load_holdings(csv_path)
    as_of = f.as_of or date.today()
    out = csv_path.with_name(portfolio_page.page_name(as_of))
    out.write_text(portfolio_page.page(f.holdings, as_of, csv_path.read_text(encoding="utf-8")), encoding="utf-8")
    return out


def kind_from_cfi(code: str, name: str = "") -> str:
    """fund, stock, or "" where the class is neither (a bond, a warrant).

    C is a collective investment, except CB, a real estate investment trust,
    which is a listed company. E is an equity, except EY, a structured product
    such as a physical gold ETC, held here with the funds. Some ETCs and ETNs
    are registered as debt (D), and only their name tells them from a bond.
    """
    code = code.strip().upper()
    if not re.fullmatch(r"[A-Z]{6}", code):
        raise Refused(f"--cfi {code}: a CFI code is six letters, e.g. ESVUFR")
    if code.startswith("EM"):
        return ""  # "other" equity: the class itself does not say
    if code.startswith("CB") or (code[0] == "E" and code[1] != "Y"):
        return "stock"
    if code[0] == "C" or code.startswith("EY") or (code[0] == "D" and ETP_IN_NAME.search(name)):
        return "fund"
    return ""


def known_kind(name: str, isin: str = "", cfi: str = "") -> str:
    """fund or stock where something states it, else "" -- never a guess:
    Holdnote's fund catalogue, the register's class, or UCITS / ETF in the name."""
    if isin and (isin in catalog_isins() or isin in set(catalog_tickers().values())):
        return "fund"
    if isin in stock_catalog():
        return "stock"
    if cfi:
        return kind_from_cfi(cfi, name)
    if FUND_IN_NAME.search(name) and not COMPANY_NAME.search(name):
        return "fund"
    return listed(isin)[1] if isin else ""


def register_urls(isins: list[str]) -> list[str]:
    return [REGISTER.format("%20".join(isins[i:i + REGISTER_BATCH]))
            for i in range(0, len(isins), REGISTER_BATCH)]


def ask_kind(unknown: list[tuple[str, str]], cfi: dict[str, str]) -> str:
    """What to do about holdings nothing has classified yet: (isin, label) pairs."""
    fresh = [(i, n) for i, n in unknown if i not in cfi]
    stuck = [(i, n) for i, n in unknown if i in cfi]
    out = []
    if fresh:
        out.append("fund or stock not known for " + ", ".join(n for _, n in fresh)
                   + ". Look them up in ESMA's register (one address after the other) and pass each "
                     "gnr_cfi_code with --cfi ISIN=CODE:\n"
                   + "\n".join(register_urls([i for i, _ in fresh]))
                   + "\nNot in the register: find it on the issuer's or the exchange's own page and "
                     "pass --kind ISIN=fund|stock")
    if stuck:
        out.append("the register's class is neither a fund nor a share for "
                   + ", ".join(f"{n} ({cfi[i]})" for i, n in stuck)
                   + ": check the issuer's page and pass --kind ISIN=fund|stock")
    return "\n".join(out)


def _pairs(values: list[str], flag: str) -> dict[str, str]:
    out = {}
    for v in values:
        if "=" not in v:
            raise SystemExit(f"{flag} {v!r}: expected KEY=VALUE")
        k, val = v.split("=", 1)
        out[k.strip()] = val.strip()
    return out


def build(parsed: list[Parsed], existing: HoldingsFile | None, isins: dict[str, str],
          kinds: dict[str, str], cfi: dict[str, str] | None = None,
          skip: list[str] | None = None) -> tuple[list[Holding], list[str], list[str]]:
    """Holdings to write, the names no longer held, and the ISINs filled in."""
    cfi = {k.strip().upper(): v for k, v in (cfi or {}).items()}
    lookup = {k.upper(): v.strip().upper() for k, v in isins.items()}
    known = catalog_tickers()
    need = []
    left_out = {x.strip().upper() for x in skip or []}
    parsed = [p for p in parsed if not {p.isin, p.ticker.upper(), p.name.upper()} & left_out]
    if not parsed:
        raise Refused("no holdings are left once those are skipped")
    for p in parsed:
        if p.isin:
            continue
        code = lookup.get(p.ticker.upper()) or lookup.get(p.name.upper())
        if code:
            if not isin_valid(code):
                raise Refused(f"--isin {p.ticker or p.name}={code}: not a valid ISIN (check digit)")
            p.isin = code
        elif p.ticker.upper() in known:
            p.isin, p.isin_from = known[p.ticker.upper()], "Holdnote's fund catalogue"
        elif stock_isin(p.ticker, p.name):
            p.isin, p.isin_from = stock_isin(p.ticker, p.name), "Holdnote's stock list"
        elif listed(ticker=p.ticker, name=p.name)[0]:
            p.isin, p.isin_from = listed(ticker=p.ticker, name=p.name)[0], "Holdnote's list of instruments"
        else:
            need.append(p.ticker or p.name)
    if need:
        typos = [f"{p.ticker or p.name} ({p.bad_isin})" for p in parsed if not p.isin and p.bad_isin]
        raise NeedsInput("no ISIN for " + ", ".join(need) + ". "
                         + ("Not a valid ISIN (check digit), likely a typo in the export: "
                            + ", ".join(typos) + ". " if typos else "")
                         + "Find each one in a primary source (issuer page, exchange listing, "
                           "the broker's instrument page) and pass it: "
                         + " ".join(f'--isin "{n}=..."' for n in need[:3])
                         + ". A crypto coin has none: --skip it")
    merged: dict[str, Parsed] = {}
    for p in parsed:
        if p.isin in merged:
            m = merged[p.isin]
            m.quantity += p.quantity
            if m.value is not None and p.value is not None and m.value_ccy == p.value_ccy:
                m.value += p.value
            else:
                m.value, m.value_ccy = None, ""
        else:
            merged[p.isin] = p
    old = {h.isin: h for h in existing.holdings} if existing else {}
    kind_over = {k.upper(): v.strip().lower() for k, v in kinds.items()}
    out: list[Holding] = []
    unknown: list[tuple[str, str]] = []
    in_catalog, stocks, fund_names = catalog_isins(), stock_catalog(), catalog_names()
    for p in merged.values():
        prev = old.get(p.isin)
        kind = kind_over.get(p.isin) or kind_over.get(p.ticker.upper())
        if kind and kind not in KINDS:
            raise Refused(f"--kind {p.ticker or p.isin}={kind}: must be fund or stock")
        if not kind:
            kind = prev.kind if prev else known_kind(p.name, p.isin, cfi.get(p.isin, ""))
        if not kind:
            unknown.append((p.isin, p.ticker or p.name or p.isin))
        # An export with no ticker column (DEGIRO) still gets a catalogue fund's
        # usual ticker, so the tables read VWCE rather than its long name.
        out.append(Holding(p.isin, p.ticker or (prev.ticker if prev else "")
                           or in_catalog.get(p.isin, ""),
                           p.name or (prev.name if prev else "")
                           or stocks.get(p.isin, ("", ""))[1]
                           or fund_names.get(p.isin, ""), kind, p.quantity,
                           prev.group if prev else DEFAULT_GROUP, prev.target if prev else None,
                           p.value, p.value_ccy if p.value is not None else ""))
    if unknown:
        raise NeedsInput(ask_kind(unknown, cfi))
    dropped = [h.ticker or h.name or h.isin for i, h in old.items() if i not in merged]
    out.sort(key=lambda h: (h.group, 0 if h.kind == "fund" else 1, h.ticker or h.name))
    filled = [f"{p.ticker} {p.isin} ({p.isin_from})" for p in merged.values() if p.isin_from]
    return out, dropped, filled


def _last_date(values: list[str]) -> date | None:
    found = []
    for v in values:
        m = re.search(r"(\d{4})-(\d{2})-(\d{2})", v)
        if m:
            try:
                found.append(date(int(m.group(1)), int(m.group(2)), int(m.group(3))))
            except ValueError:
                pass
            continue
        m = re.search(r"\b(\d{1,2})[./](\d{1,2})[./](\d{4})\b", v)
        if m:  # day first: the European order these exports use
            try:
                found.append(date(int(m.group(3)), int(m.group(2)), int(m.group(1))))
            except ValueError:
                pass
    return max(found) if found else None


def is_holdnote_file(path: Path) -> bool:
    """A file already in Holdnote's own format (me/holdings.csv, or a copy of it)."""
    try:
        text = own_text(path)
    except (OSError, UnicodeDecodeError):
        return False
    for line in text.splitlines():
        if line.strip() and not line.lstrip().startswith("#"):
            head = [c.strip().lower() for c in line.split(",")]
            return head[:7] == FIELDS[:7]
    return False


def main(argv: list[str] | None = None) -> int:
    ap = argparse.ArgumentParser(description=__doc__.splitlines()[0])
    ap.add_argument("files", nargs="+", type=Path, help="one or more exports (CSV/TSV/TXT/XLSX)")
    ap.add_argument("-o", "--out", type=Path, default=DEFAULT_OUT)
    ap.add_argument("--map", action="append", default=[], metavar="FIELD=HEADER",
                    help="which column holds a field: quantity, isin, ticker, name, type, date")
    ap.add_argument("--isin", action="append", default=[], metavar="TICKER=ISIN")
    ap.add_argument("--kind", action="append", default=[], metavar="ISIN_OR_TICKER=fund|stock")
    ap.add_argument("--skip", action="append", default=[], metavar="ISIN_TICKER_OR_NAME",
                    help="leave a row out: a crypto coin, or anything else with no ISIN")
    ap.add_argument("--cfi", action="append", default=[], metavar="ISIN=CODE",
                    help="the class ESMA's register gives an ISIN, e.g. US0378331005=ESVUFR")
    ap.add_argument("--as-of", type=date.fromisoformat, default=None,
                    help="date the positions are from (default: last trade, else today)")
    ap.add_argument("--decimal", choices=("comma", "dot"), default=None,
                    help="which separator is the decimal one in quantities, when the "
                         "export leaves it open (1,250 or 1.250)")
    ap.add_argument("--value-currency", default=None, metavar="CCY",
                    help="the currency of a value column that does not state one, as the "
                         "user confirms it (EUR, USD, ...)")
    ap.add_argument("--dry-run", action="store_true", help="print, do not write")
    ap.add_argument("--handover", type=Path, default=None, metavar="DIR",
                    help="also write the two files the user can re-attach next time into DIR: "
                         "holdnote-portfolio-<as_of>.html, a page to open, and "
                         "holdnote-holdings-<as_of>.csv, the spreadsheet")
    args = ap.parse_args(argv)

    overrides = _pairs(args.map, "--map")
    bad = set(overrides) - set(SYNONYMS)
    if bad:
        print("--map: unknown field(s) " + ", ".join(sorted(bad)))
        return 2
    try:
        parsed: list[Parsed] = []
        infos = []
        own: HoldingsFile | None = None  # an input already in Holdnote's format
        for f in args.files:
            if not f.is_file():
                raise Refused(f"{f}: no such file")
            if own is None and is_holdnote_file(f):
                own = load_holdings(f)
            rows, info = parse_export(f, overrides, args.decimal)
            parsed.extend(rows)
            infos.append(info)
        # what the user already decided (kind, group, target_pct): the file being
        # updated, else a Holdnote-format input, which carries those decisions itself
        existing = load_holdings(args.out) if args.out.exists() else own
        holdings, dropped, filled = build(parsed, existing, _pairs(args.isin, "--isin"),
                                          _pairs(args.kind, "--kind"), _pairs(args.cfi, "--cfi"),
                                          args.skip)
        if own is not None:
            # A re-attached Holdnote file states each value's currency in its
            # own value_ccy column; the generic reader takes value only, so
            # carry the currency across by ISIN (test run of 2026-12-21).
            ccy_of = {h.isin: h.value_ccy for h in own.holdings if h.value_ccy}
            for h in holdings:
                if h.value is not None and not h.value_ccy and h.isin in ccy_of:
                    h.value_ccy = ccy_of[h.isin]
        if args.value_currency:
            ccy = args.value_currency.strip().upper()
            if ccy not in CCY_CODES:
                raise Refused(f"--value-currency {args.value_currency}: not a currency code")
            for h in holdings:
                if h.value is not None and not h.value_ccy:
                    h.value_ccy = ccy
    except NeedsInput as exc:
        print(f"Needs input: {exc}")
        return 2
    except Refused as exc:
        print(f"Import: Not available - {exc}")
        return 1

    if own is not None and len(args.files) == 1:
        print("Holdnote holdings file: already checked when it was made; use it as it is "
              "(no confirmation question)")
    dates = [d for i in infos for d in i["dates"]]
    as_of = (args.as_of or (_last_date(dates) if dates else None)
             or (own.as_of if own else None) or date.today())
    source = "; ".join(f"{i['label']} ({i['mode']})" for i in infos)
    if own is not None and len(args.files) == 1 and own.source:
        source = own.source  # a re-attached Holdnote file keeps where its rows came from
    for i in infos:
        cols = ", ".join(f'{f} from "{h}"' for f, h in i["came_from"].items()
                         if f in ("isin", "ticker", "name", "quantity", "value", "type"))
        print(f"Read: {i['label']} - {i['mode']}, header on line {i['header_line']}; {cols}")
        if i["skipped"]:
            print(f"Skipped: {i['skipped']} rows that are not a holding (cash, totals, blanks)")
        if i["ignored_types"]:
            print("Not buys or sells, left out: " + ", ".join(
                f"{k} x{n}" for k, n in sorted(i["ignored_types"].items())))
        for w in i["warnings"]:
            print(f"Check: {w}")
    print()
    print("| ISIN | Ticker | Name | Kind | Quantity | Value | Group | Target % |")
    print("|---|---|---|---|---|---|---|---|")
    for h in holdings:
        val = "-" if h.value is None else f"{_fmt(h.value)} {h.value_ccy or '(currency?)'}"
        print(f"| {h.isin} | {h.ticker or '-'} | {h.name or '-'} | {h.kind} | {_fmt(h.quantity)} "
              f"| {val} | {h.group} | {'-' if h.target is None else _fmt(h.target)} |")
    print()
    valued = [h for h in holdings if h.value is not None]
    ccys = {h.value_ccy for h in valued}
    if valued and len(valued) == len(holdings) and len(ccys) == 1 and "" not in ccys:
        print(f"Values: every holding's value is in the export, in {ccys.pop()}: the portfolio "
              "view can weigh holdings from them, with no prices to fetch")
    elif valued and len(valued) == len(holdings) and ccys == {""}:
        print("Values: every holding has a value, but the export does not say in which "
              "currency. Ask the user, then import again with --value-currency CCY "
              "and the portfolio view weighs holdings from them")
    elif valued:
        missing = [h.ticker or h.isin for h in holdings if h.value is None]
        print("Values: " + (f"no value for {', '.join(missing)}" if missing else
                            "values in more than one currency (" + ", ".join(
                                sorted(c or "not stated" for c in ccys)) + ")")
              + " - weights need closes and exchange rates instead")
    if filled:
        print("ISIN filled in, not stated in the export - confirm with the user: "
              + "; ".join(filled))
    if args.skip:
        print("Left out, say so in the answer: " + ", ".join(args.skip))
    if dropped:
        print("No longer in the export, removed: " + ", ".join(dropped))
    if args.dry_run:
        print(f"Dry run: {args.out} not written")
    else:
        write_holdings(args.out, holdings, as_of, source)
        print(f"Wrote {args.out.as_posix()} ({len(holdings)} holdings, as of {as_of})")
        if args.handover:
            args.handover.mkdir(parents=True, exist_ok=True)
            given = args.handover / handover_name(as_of)
            given.write_text(args.out.read_text(encoding="utf-8"), encoding="utf-8")
            page = write_page(given)
            print(f"Hand over: {page.as_posix()} (the Holdnote file) and {given.as_posix()} "
                  "(the spreadsheet): send both, the user attaches either one next time")
    return 0


if __name__ == "__main__":
    sys.exit(main())
