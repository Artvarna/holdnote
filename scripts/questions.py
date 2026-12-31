#!/usr/bin/env python3
"""The three questions after a Before you buy answer, and the reply to them.

Follow RULES.md. The wording and the order are fixed, the same for everyone:
references/before-you-buy.md -> Part 2 and Part 3.

    python3 scripts/questions.py card CSPX --from draft.md      the card, as JSON, with the answer's main facts on it
    python3 scripts/questions.py card CSPX --known own,amount   leave out what they already said
    python3 scripts/questions.py card CSPX --text               plain text, where there is no card

    python3 scripts/questions.py reply CSPX --why "The fee is low" --own VWCE \
        --own "apple, nvidia" --amount "1.000"
    python3 scripts/questions.py reply AAPL --amount "€500" --price 342.43 USD 2026-12-23 \
        --rate 1.1745 2026-12-23 --dividend 1.06

`reply` prints the RESULT tables for what was answered. A skipped question is
left out of the call and prints nothing. Pass what they tapped and what they
wrote exactly as it is: this script splits holdings, reads amounts written
the Bulgarian way (1.000, 1 000, 12,50) and does every sum.

--fee and --fee-day: a fund's yearly fee and its document's date, where the
shipped ledger lacks it. --why-from: the day they said it, when it comes from a saved check
(scripts/checks.py next). --price: a stock's close, its currency and day, in
pounds and never pence. --rate: how much of the price's currency one unit of
the amount's currency buys, and its day, when the two differ. Leva are turned
into euro here, so the rate is per euro. --now, --source
and --day: what the documents show about their reason (FILL marks where).
"""

from __future__ import annotations

import argparse
import datetime as dt
import json
import re
import sys
import unicodedata
from decimal import ROUND_HALF_UP, Decimal, InvalidOperation
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent))

import before  # noqa: E402
import find as finder  # noqa: E402

# Reason -> what in a document shows it. Order fixed; never sorted by anything.
WHY = {
    "stock": {"It's growing": "Its yearly sales", "It looks cheap": "Its yearly profit",
              "It pays dividends": "Its dividend per share", "I heard about it": "Its own document"},
    "ETF": {"It's spread out": "How many companies it holds", "I want this area": "Its biggest areas",
            "The fee is low": "Its yearly fee", "I heard about it": "Its own document"},
}
NOTHING, THIS_ONE, SP500 = "Nothing yet", "I already own this one", "An S&P 500 ETF"
_OWNS_IT = re.compile(r"(?:i\s+)?(?:already\s+)?(?:own|have)\s+(?:this(?:\s+one)?|it)(?:\s+already)?|(?:вече\s+)?(?:(?:го|я)\s+имам|имам\s+(?:го|я))(?:\s+вече)?", re.IGNORECASE)
LOOKING = "Just looking"
LEVA = Decimal("1.95583")  # to one euro, fixed for good: Council Regulation (EU) 2025/1409. Bulgaria has paid in euro since 2026
SIGNS = {"EUR": "€", "USD": "$", "GBP": "£"}
ASK_WHY, ASK_OWN, ASK_AMOUNT = "Why this one?", "What do you already own? Tap all that fit", "How much are you thinking of?"
KNOWN = ("why", "own", "amount")
MAX_NAMED = 10  # holdings named on the Not shown line before "and 3 more"


def money(value: Decimal, currency: str) -> str:
    """€0.35, €39, €1,000, 500 BGN. Cents below ten, or where they were given."""
    if 0 < value < Decimal("0.01"):
        return f"less than {money(Decimal('0.01'), currency)}"
    cents = value.quantize(Decimal("0.01"), ROUND_HALF_UP)
    text = f"{cents:,}" if cents < 10 and cents != cents.to_integral() else f"{value.quantize(Decimal(1), ROUND_HALF_UP):,}"
    return f"{SIGNS[currency]}{text}" if currency in SIGNS else f"{text} {currency}"


def exact(value: Decimal, currency: str) -> str:
    """An amount or a price as given, never rounded away: €12.50, $342.43."""
    text = f"{value:,.2f}" if value != value.to_integral() else f"{value.quantize(Decimal(1)):,}"
    if value != value.quantize(Decimal("0.01")):
        text = f"{value.normalize():,f}"
    return f"{SIGNS[currency]}{text}" if currency in SIGNS else f"{text} {currency}"


# --- the card -----------------------------------------------------------------

def lookup(name: str) -> tuple[str, object | None]:
    how, got = finder.find(name)
    return how, got[0] if how == "found" else None


def _isin(ticker: str) -> str:
    one = lookup(ticker)[1]
    return one.isin if one else ""


def card(asked: str, kind: str, known: tuple[str, ...] = (), currency: str = "EUR") -> list[dict]:
    one = lookup(asked)[1]
    mine = one.isin if one else ""
    own = [NOTHING, *(THIS_ONE if mine and mine == _isin(t) else t for t in ("VWCE", "IWDA")), SP500]
    if THIS_ONE in own:  # always right after "Nothing yet"
        own.remove(THIS_ONE)
        own.insert(1, THIS_ONE)
    sizes = [LOOKING, *(money(Decimal(n), currency) for n in (100, 500, 1000))]
    every = {"why": (ASK_WHY, "Reason", False, list(WHY[kind])), "own": (ASK_OWN, "You own", True, own),
             "amount": (ASK_AMOUNT, "Amount", False, sizes)}
    return [{"question": q, "header": h, "multiSelect": many, "options": [{"label": o} for o in options]}
            for key, (q, h, many, options) in every.items() if key not in known]


def gist(draft: str) -> tuple[str, str]:
    """(title, fact) of a checked Before you buy draft: its price or fee in a
    line, and its first Worth knowing fact. A card can cover the answer it
    follows, so it carries what the answer said. Cells as printed, nothing new."""
    from render import contract
    sections = contract.split_sections(draft)
    tables = contract.result_tables(sections.get("RESULT", ""))
    if not contract.is_before(sections) or contract.before_problems(sections) or "Worth knowing" not in tables:
        raise ValueError("--from takes a checked Before you buy draft (scripts/check_output.py)")
    name = re.match(r"=== ([^—]+?)\s+—", draft.strip())
    if "Cost" in tables:
        _, _, fee, pays, _ = tables["Cost"][0]
        said = [f"{fee} a year" if fee.endswith("%") else "", {"Kept in the fund": "dividends stay in the fund", "Paid out": "dividends are paid out"}.get(pays, "")]
    else:
        now = {r[0]: r[1] for r in tables["Price"]}
        earns, pays = now["Price to earnings"], now.get("Dividend yield", "")
        said = [f"{earns[:-1]} times yearly profit" if earns.endswith("x") else "no profit in the last 12 months" if "no profit" in earns else "",
                "no dividend for the last year" if pays == "0%" else f"dividend {pays} a year" if pays.endswith("%") else ""]
    line = ", ".join(filter(None, said))
    return (f"{name[1]}: {line}" if name and line else line), tables["Worth knowing"][0][0]


def card_text(questions: list[dict]) -> str:
    count = {1: "One quick question", 2: "Two quick questions", 3: "Three quick questions"}[len(questions)]
    lines = [f"{count}. Skip any, or answer in your own words:", ""]
    return "\n".join(lines + [f"{n}. **{q['question'].rstrip('?')}{'?' if q['question'].endswith('?') else '.'}** "
                              + " · ".join(o["label"] for o in q["options"]) for n, q in enumerate(questions, 1)])


# --- what they own --------------------------------------------------------------

NONE = {"yes", "idk", "not sure", "i don't know", "dunno", "skip", "не знам", "да", "nothing", "nothing yet", "none", "no", "nope", "not yet", "n/a", "-", "нищо", "нищо още", "още нищо", "няма", "нямам", "не"}
_NOTHING = re.compile(r"\b(?:don.?t|do not|haven.?t)\s+(?:own|have|hold|got|bought)\b(?!.*\bbut\b)|\bnothing\b|\b(?:нищо|нямам)\b", re.IGNORECASE)
# A kind of thing or an index, not one holding: asked about, never matched to a company
GENERIC = re.compile(r"(?:(?:some|a few|several|my|other|random|tech|малко|няколко)\s+)*(?:stocks?|shares|etfs?|funds?|акции|фондове|"
                      r"(?:the\s+)?(?:(?:ftse|msci|vanguard)\s+)?(?:all[- ]?world|world|acwi|emerging markets?|nasdaq(?:[- ]?100)?|europe|stoxx(?: ?(?:50|600))?)"
                      r"(?:\s+(?:index|etf|fund|tracker))*)", re.IGNORECASE)
SP500_WORDS = re.compile(r"(?:an?\s+|the\s+)?s\s?(?:&|n|and)?\s?p\s?(?:500)?(?:\s+(?:etf|fund|index|tracker))*", re.IGNORECASE)
_LEAD = re.compile(r"^(?:just|only|mostly|mainly|all|everything|само|всичко|основно|предимно|(?:i|we)\s+(?:already\s+)?(?:own|have|hold)|i've got|имам|държа|притежавам|some|a (?:bit|little) of|a few|малко|"
                   r"(?:€|\$|£)?\s?\d+(?:[.,]\d+)?(?:€|\$|£)?\s*(?:x|бр\.?|euros?|eur|usd|dollars?|евро|лв\.?|лева)?|"
                   r"(?:shares?|stocks?|units?|акци[ия]|дял(?:а|ове)?)(?:\s+(?:of|in|на|в))?|of|in|на|в|and|и)\s+", re.IGNORECASE)


def _bare(text: str) -> str:
    """'I have 10 shares of Apple' -> 'Apple'. A name that opens with a number stays (3M, 1 Garden)."""
    text = text.strip(" .!\t")
    if GENERIC.fullmatch(text) or SP500_WORDS.fullmatch(text):
        return text
    text = re.sub(r"(?i)(?<=\S)\s+(?:shares?|stocks?|акци[ия])$", "", text)
    if lookup(text)[0] != "found" and not re.search(r"(?i)\b(?:ftse|stoxx|russell|nikkei|dax|cac|ibex|top|topix|s&p)\s*\d", text):  # VWCE 50%, Apple (3), vwce - 200; never S&P 500
        cut = re.sub(r"\s*[-:(=x]*\s*[€$£]?\d[\d.,\s]*(?:%|€|\$|£|k|x|бр\.?|eur|usd|euros?|shares?|units?|лв\.?)?\s*\)?$", "", text, flags=re.IGNORECASE)
        if cut and cut != text and lookup(cut)[0] != "look up":
            text = cut
    while lookup(text)[0] == "look up" or re.match(r"(?i)(?:some|just|only|all|and|и|i|имам|of|in|shares?|stocks?|units?|акци[ия])\s", text):
        shorter = _LEAD.sub("", text, count=1).strip()
        if shorter == text or not shorter:
            break
        text = shorter
    return text


def _known(text: str) -> bool:
    return text.lower() in NONE | before.NO_COMPANIES or lookup(text)[0] != "look up"


def _pieces(part: str) -> list[str]:
    """Two names joined by a word or a sign, unless the whole is one name."""
    how, got = finder.find(part)
    if how == "found" or how == "ask" and any(finder.same_company(part, o.name) for o in got) or part.lower() in NONE | before.NO_COMPANIES:
        return [part]
    for joint in (r"\s+(?:and|и|plus|with)\s+", r"\s*[/+]\s*", r"\s+&\s+"):
        halves = [h for h in map(_bare, re.split(joint, part)) if h]
        if len(halves) > 1 and any(map(_known, halves)):
            return [p for h in halves for p in _pieces(h)]
    words = [w for w in part.split() if not re.fullmatch(r"[\d.,]+[%x]?", w)]
    if len(words) > 1 and all(w.isupper() and lookup(w)[0] != "look up" for w in words):
        return words  # "VWCE AAPL", "VWCE 5 AAPL"
    return [part]


def split_held(text: str) -> list[str]:
    """Written holdings, one by one. 'Procter & Gamble' and 'S&P 500' stay whole."""
    out = []
    for part in re.split(r"[;\n]|(?<!\d),|,(?!\d)", text):
        if _NOTHING.search(part) and lookup(part)[0] == "look up":
            continue
        part = _bare(part)
        if not re.search(r"\w", part):
            continue
        out += _pieces(part)
    return out


def told(answers: list[str]) -> list[str]:
    """Every holding in what they tapped and wrote. A question tool can hand
    several taps over as one line, "I already own this one, IWDA"."""
    out: list[str] = []
    for answer in answers:
        for part in [answer] if answer in (NOTHING, SP500) else re.split(r"[;\n]|(?<!\d),|,(?!\d)", answer):
            out += [THIS_ONE] if _OWNS_IT.fullmatch(part.strip(" .!")) else [part] if part in (NOTHING, SP500) else split_held(part)
    return out


def no_companies(name: str) -> bool:
    """Cash, gold, a house, "bitcoin etf": words, not one instrument."""
    return re.sub(r"\s+(?:etfs?|etcs?|funds?)$", "", name.strip().lower()) in before.NO_COMPANIES


def owned(asked: str, answers: list[str]) -> tuple[list[list[str]], list[str]]:
    """(You own rows, the names of what is left out). 'Nothing yet' beside a
    written holding: the written one counts. A phone shows a few lines, so rows
    that take a line of their own stop at five; the rest share one."""
    from render import contract
    rows, seen, today = [], set(), before.overlaps()["generated"][:10]
    inside: dict[str, list[str]] = {}
    for name in told(answers):
        if name.strip().lower() in NONE:
            continue
        if no_companies(name):
            row = [name.strip(), "Nothing to compare", "-", today]
        elif GENERIC.fullmatch(name.strip()):
            row = [name.strip(), f"Not available \u2014 several match {name.strip()}, ask which", "-", today]
        elif name == THIS_ONE:
            row = [before.identify(asked)[0], "Same one", "-", today]
        elif name == SP500 or SP500_WORDS.fullmatch(name.strip()):
            if before.tracks_sp500(asked):
                row = [SP500, "Same index", "-", today]
            else:
                cell = before.compare(asked, "CSPX")
                row = [f"{SP500} (CSPX's numbers)" if not cell[0].startswith("Not available") else SP500, *cell]
        else:
            row = before.row(asked, name)
            row[0] = (row[0] if before.identify(name)[2] else name.strip()).replace("|", "/")
        if row[0].lower() in seen:
            continue
        seen.add(row[0].lower())
        company = before.company_in(asked, name) if " of " in row[1] and not row[1].startswith(("Under", "Not")) else ""
        if company in inside:  # GOOGL and GOOG: one company, counted once
            inside[company][0] += f" + {row[0]}"
            continue
        if company:
            inside[company] = row
        rows.append(row)
    kept, left, alone = [], [], 0
    for row in rows:
        own_line = contract.takes_a_line(row)
        if len(kept) == contract.MAX_OWN_ROWS or own_line and alone == contract.MAX_OWN_LINES:
            left.append(row[0])
            continue
        alone += own_line
        kept.append(row)
    return kept, left


def under_table(rows: list[list[str]], left: list[str]) -> list[str]:
    """The lines under You own: what their stocks make up of the fund together,
    and what the table has no room for. Nothing they hold is left out unsaid."""
    from render import contract
    out = []
    parts = contract.in_the_fund(rows)
    if len(parts) > 1:
        fund = parts[0][1].split(" of ", 1)[1]
        out.append(f"Together: {sum(Decimal(r[1].split('%')[0]) for r in parts)}% of {fund}")
    left = [name.replace(" (CSPX's numbers)", "") for name in left]
    if left:
        out.append("Not shown: " + ", ".join(left[:MAX_NAMED]) + (f" and {len(left) - MAX_NAMED} more" if len(left) > MAX_NAMED else ""))
    return ["", *out] if out else []


# --- how much ---------------------------------------------------------------------

_WORDS = [("EUR", r"€|\beuros?\b|\beur\b|евро\w*|\bевр\b"), ("USD", r"\$|\bdollars?\b|\busd\b|долар\w*"),
          ("GBP", r"£|\bpounds?\b|\bgbp\b|паунд\w*"), ("BGN", r"\bлв\b|\bлев(?:а|ове)?\b|\bbgn\b|\blev(?:a|s)?\b"),
          ("CHF", r"\bchf\b|\bfrancs?\b|франк\w*"), ("RON", r"\bron\b|\blei\b"), ("PLN", r"\bpln\b|\bzł|\bzloty\b"),
          ("SEK", r"\bsek\b"), ("CZK", r"\bczk\b"), ("HUF", r"\bhuf\b"), ("DKK", r"\bdkk\b"), ("NOK", r"\bnok\b"),
          *((c, rf"\b{c.lower()}\b") for c in ("MKD", "RSD", "TRY", "UAH", "MDL", "BAM", "ISK", "JPY", "CNY", "INR", "AUD", "CAD",
                                              "NZD", "SGD", "HKD", "BRL", "MXN", "ZAR", "ILS", "AED", "KRW"))]
# How often -> how many times a year. Any other rhythm is asked about.
_EVERY = {"week": (52, r"\b(?:a|per|each|every)\s+week\b|\bweekly\b|/\s?(?:week|wk|седм\w*)\b|на седмица|седмично|всяка седмица"),
          "month": (12, r"\b(?:a|per|each|every)\s+month\b|\bmonthly\b|/\s?(?:month|mo|м\w*)\b|на месец|месечно|всеки месец"),
          "year": (1, r"\b(?:a|per|each|every)\s+year\b|\b(?:yearly|annually)\b|/\s?(?:year|yr|г\w*)\b|на година|годишно|всяка година")}
_ODD = re.compile(r"\b(?:a|per|each|every)\s+(?:day|quarter|other|\w+\s+(?:days|weeks|months))\b|\b(?:daily|quarterly|biweekly|fortnight\w*)\b"
                  r"|на ден|дневно|всеки ден|тримесеч", re.IGNORECASE)
_TIMES = [(1000, r"k|к|thousand|хил(?:яди|яда)?|хиляди"), (1_000_000, r"m|mil|mln|million|млн|милион\w*")]


def _number(text: str) -> Decimal | None:
    """1.000 and 1 000 and 1,000 are a thousand; 12,50 and 12.50 are twelve and a half."""
    text = re.sub(r"[\s\u00a0\u202f'’](?=\d{3}(?!\d))", "", text.strip())
    if re.search(r"[^\d.,]", text):
        return None
    marks = [c for c in text if c in ".,"]
    if not marks:
        return Decimal(text)
    last = marks[-1]
    whole, tail = text.rsplit(last, 1)
    if len(set(marks)) == 2:  # 1.000,50 or 1,000.50
        other = "," if last == "." else "."
        if marks.count(last) != 1 or not re.fullmatch(rf"\d{{1,3}}(?:{re.escape(other)}\d{{3}})+", whole) or len(tail) not in (1, 2):
            return None
        return Decimal(whole.replace(other, "") + "." + tail)
    if re.fullmatch(rf"[1-9]\d{{0,2}}(?:{re.escape(last)}\d{{3}})+", text):
        return Decimal(text.replace(last, ""))
    if len(marks) == 1 and whole and 1 <= len(tail) <= 2:
        return Decimal(f"{whole}.{tail}")
    return None


def amount(text: str, currency: str = "EUR") -> tuple[str, Decimal | None, str, str]:
    """(how, value, currency, "" or week, month, year). how: "money", "none", "asked" (they
    want Holdnote to choose, which it never does) or "unclear"."""
    said = text.strip()
    low = said.lower()
    if low in {"", LOOKING.lower(), "nothing", "just looking around", "само гледам", "не знам", "i don't know", "not sure"}:
        return "none", None, currency, ""
    if not re.search(r"\d", said):
        asks = re.search(r"\?|\bhow much\b|\byou (?:decide|choose|tell)\b|\brecommend|\bshould i\b|колко|ти (?:кажи|реши)|препоръч", low)
        return "asked" if asks else "unclear", None, currency, ""
    found = [code for code, words in _WORDS if re.search(words, low)]
    if len(found) > 1:
        return "unclear", None, currency, ""
    currency = found[0] if found else currency
    numbers = re.findall(r"\d(?:[\d.,'’]|[\s\u00a0\u202f](?=\d))*", said)
    if len(numbers) != 1 or re.search(r"%|\bpercent|процент|\bshares?\b|\bstocks?\b|акци[яи]|(?:^|\s)-\s?\d", low):
        return "unclear", None, currency, ""
    if _ODD.search(low) or any(unicodedata.category(c) == "Sc" and c not in "€$£" for c in said):
        return "unclear", None, currency, ""
    value = _number(numbers[0].rstrip(".,"))
    if value is None or value <= 0:
        return "unclear", None, currency, ""
    tail = low.split(numbers[0].lower(), 1)[1]
    glued = re.match(r"[^\W\d_]+", tail)  # 5OO is not five euro
    if glued and glued[0] not in {"e", "€"} and not any(re.fullmatch(w, glued[0]) for _, w in (*_TIMES, *_WORDS)) \
            and not any(re.fullmatch(w, glued[0]) for _, w in _TIMES):
        return "unclear", None, currency, ""
    after = tail.lstrip()
    for times, words in _TIMES:
        if re.match(rf"(?:{words})(?![a-zа-я])", after):
            value *= times
    often = [k for k, (_, words) in _EVERY.items() if re.search(words, low)]
    return ("money", value, currency, "".join(often)) if len(often) < 2 else ("unclear", None, currency, "")


def sums_fund(asked: str, value: Decimal, currency: str, fee: str = "", fee_day: str = "") -> list[list[str]]:
    _, facts, one, _ = before.identify(asked)
    known = before.fee_on(one.isin) if one else None
    if not fee and known:
        fee, fee_day, _ = known
    if not fee or not fee_day:
        raise ValueError(f"no fee on file for {asked}: read it from its document and give --fee 0.07 --fee-day 2026-12-19")
    each = exact(value, currency)
    pct = Decimal(fee.rstrip("%"))
    rows = [["Fee a year", money(value * pct / 100, currency), f"{pct}% of {each}", fee_day]]
    for name, weight, _ in (facts["top10"][:3] if facts else []):
        share = Decimal(str(weight)).quantize(Decimal("0.01"))
        rows.append([f"Into {before.short(name)}", money(value * share / 100, currency), f"{share}% of {each}", facts["as_of"]])
    return rows


def count_text(shares: Decimal) -> str:
    return f"{shares.quantize(Decimal('0.01') if shares >= Decimal('0.1') else Decimal('0.0001'), ROUND_HALF_UP):,}"


def sums_stock(value: Decimal, currency: str, price: tuple[str, str, str] | None, rate: tuple[str, str] | None,
               dividend: str = "") -> list[list[str]]:
    if not price:
        raise ValueError("give the close, its currency and its day: --price 342.43 USD 2026-12-23")
    close, theirs, day = Decimal(price[0]), price[1].upper(), price[2]
    if theirs in ("GBX", "GBP.X") or price[1] == "GBp":
        raise ValueError("a London price is in pence: divide by 100 and give GBP")
    if close <= 0:
        raise ValueError("a price has to be above zero")
    if theirs != currency and not rate:
        raise ValueError(f"the price is in {theirs} and the amount in {currency}: give --rate <{theirs} per 1 {currency}> <day>")
    swap = Decimal(rate[0]) if rate and theirs != currency else Decimal(1)
    if swap <= 0:
        raise ValueError("a rate has to be above zero")
    at = f", 1 {currency} = {swap} {theirs}" if theirs != currency else ""
    if at and rate and rate[1] != day:  # the price keeps its own day, and the rate shows its own
        at += f" on {rate[1]}"
    shares = count_text(value * swap / close)
    if Decimal(shares.replace(",", "")) == 0:
        raise ValueError("that amount buys no countable part of a share; check the price and the currency")
    rows = [["Shares", shares, f"{exact(value, currency)} at {exact(close, theirs)}{at}", day]]
    if dividend and Decimal(dividend) > 0:
        paid = Decimal(dividend) * Decimal(shares.replace(",", "")) / swap
        rows.append(["Last year's dividends", money(paid, currency), f"{exact(Decimal(dividend), theirs)} a share on {shares} shares{at}", day])
    return rows


# --- why ----------------------------------------------------------------------------

# A tapped reason -> the line of the annual report that is watched for it (scripts/checks.py)
WATCHED = {"It's growing": "yearly_sales", "It looks cheap": "yearly_profit", "It pays dividends": "dividend_per_share"}
_SUM = r"-?(?:[€$£]\d[\d,]*(?:\.\d+)?[KMBT]?|\d[\d,]*(?:\.\d+)?[KMBT]? [A-Z]{3})"
_TWO_YEARS = re.compile(rf"(?P<now>{_SUM}) (?:in|for) (?P<period>[^,]+), (?P<before>{_SUM}) the year before\.?")
_ONE_SUM = re.compile(r"(?P<minus>-?)(?:(?P<sign>[€$£])(?P<a>[\d,.]+?)(?P<sa>[KMBT]?)|(?P<b>[\d,.]+?)(?P<sb>[KMBT]?) (?P<code>[A-Z]{3}))")


def tapped(kind: str, why: str) -> str | None:
    """The choice on the card that these words are, however they were typed."""
    plain = why.strip().replace("’", "'").rstrip(" .!").lower()
    return next((c for c in WHY[kind] if c.lower() == plain), None)


def two_years(now: str) -> tuple[str, str, str, str] | None:
    """'$416.2B in fiscal 2025, $391.0B the year before' -> (416.2, 391.0, "$B",
    "fiscal 2025"). None when it is not written that way, or in two units."""
    m = _TWO_YEARS.fullmatch(now.strip())
    if not m:
        return None
    parts = [_ONE_SUM.fullmatch(m[k]) for k in ("now", "before")]
    units = [f"{p['sign'] or p['code']}{p['sa'] or p['sb'] or ''}" for p in parts if p]
    if len(units) != 2 or units[0] != units[1]:
        return None
    a, b = (p["minus"] + (p["a"] or p["b"]).replace(",", "") for p in parts if p)
    return a, b, units[0], m["period"].strip()

def reason(asked: str, kind: str, why: str, now: str = "", source: str = "", day: str = "", fee: str = "", fee_day: str = "") -> list[str]:
    """One Your reason row. Their own words are kept exactly."""
    why = why.strip()
    choice = tapped(kind, why)
    shows = WHY[kind][choice] if choice else "-"
    if not choice and not now:
        return [why.replace("|", "/").replace("\n", " "), "-", "-", "-", "-"]
    if not now and shows == "How many companies it holds":
        name, facts, _, _ = before.identify(asked)
        if facts:
            now, source, day = f"{facts['companies']:,}; the ten biggest make up {before.ten_biggest(facts)}", f"{name} holdings file", facts["as_of"]
    if not now and shows == "Its yearly fee":
        one = before.identify(asked)[2]
        known = before.fee_on(one.isin) if one else None
        if fee and fee_day:
            now, source, day = f"{fee.rstrip('%')}%", source or "FILL", fee_day
        elif known:
            now, source, day = f"{known[0]}%", known[2], known[1]
    return [(choice or why).replace("|", "/").replace("\n", " "), shows if choice else "What a document shows",
            *(c.replace("|", "/") or "FILL" for c in (now, source, day))]


def table(name: str, columns: list[str], rows: list[list[str]]) -> list[str]:
    return ["", name, "| " + " | ".join(columns) + " |", "|" + "---|" * len(columns), *("| " + " | ".join(r) + " |" for r in rows)]


def reply(args: argparse.Namespace, kind: str) -> tuple[list[str], list[str]]:
    """(RESULT lines, notes for whoever writes the draft)."""
    out, notes = ["Mode: Your answers"], []
    if args.own:
        rows, left = owned(args.asked, args.own)
        if rows:
            out += table("You own", ["You own", "Overlap", "Same companies", "Date"], rows) + under_table(rows, left)
        notes += [f"{r[0]!r} is not a name the list holds. A holding: look it up (references/finding.md) and run this again with its ISIN. "
                  "Not a holding: run this again without it" for r in rows
                  if r[1] == before.NO_NUMBERS and lookup(r[0])[0] == "look up" and not r[0].startswith(SP500)]
    if args.amount:
        how, value, currency, every = amount(args.amount, args.currency)
        wrote = args.amount.strip().replace("\n", " ").replace('"', "'")
        if how == "money":
            leva = ""
            if currency == "BGN" and not (args.price and args.price[1].upper() == "BGN"):
                leva = f"from {exact(value, currency)} at 1 EUR = {LEVA} BGN"
                value, currency = max((value / LEVA).quantize(Decimal("0.01"), ROUND_HALF_UP), Decimal("0.01")), "EUR"
            each = exact(value, currency)
            said = each + (f" a {every}" if every else "")
            plain = wrote.replace(" ", "") in (each.replace(" ", ""), each.replace(",", ""))
            rows = sums_fund(args.asked, value, currency, args.fee, args.fee_day) if kind == "ETF" \
                else sums_stock(value, currency, args.price, args.rate, args.dividend)
            if every:
                times = _EVERY[every][0]
                rows.insert(0, ["Put in over a year", exact(value * times, currency), f"{times} x {each}", rows[0][3]])
            out += ["", f"Amount: {said}" + (f' ({leva}; you wrote "{wrote}")' if leva else "" if plain else f' (you wrote "{wrote}")')]
            out += table("Your amount", ["What", "Comes to", "From", "Date"], rows)
        elif how == "asked":
            out += ["", f'Amount: not suggested (you asked "{wrote}")']
        elif how == "unclear":
            out += ["", f'Amount: not read (you wrote "{wrote}")']
    if args.why:
        row = reason(args.asked, kind, args.why, args.now, args.source, args.day, args.fee, args.fee_day)
        out += ["", f"Said on: {args.why_from}"] if args.why_from else []
        out += table("Your reason", ["Your reason", "What shows it", "Now", "Source", "Date"], [row])
        if "FILL" in row:
            notes.append(f"Fill: {row[1]}, from the document already read, with its name and date (--now, --source, --day)"
                         + (', --now written as "$416.2B in fiscal 2025, $391.0B the year before"' if kind == "stock" and tapped(kind, args.why) in WATCHED else ""))
        elif kind == "stock" and tapped(kind, args.why) in WATCHED and not two_years(row[2]):
            notes.append('Write --now as "$416.2B in fiscal 2025, $391.0B the year before", both years in one unit: '
                         "that is what the reason is watched by")
    return out, notes


def main(argv: list[str] | None = None) -> int:
    ap = argparse.ArgumentParser(description=__doc__.splitlines()[0])
    sub = ap.add_subparsers(dest="cmd", required=True)
    c = sub.add_parser("card", help="the questions still worth asking")
    c.add_argument("asked")
    c.add_argument("--known", default="", help="what they already said: why, own, amount")
    c.add_argument("--text", action="store_true")
    c.add_argument("--from", dest="draft", type=Path, help="the checked draft of the answer the card follows")
    r = sub.add_parser("reply", help="the reply's tables")
    r.add_argument("asked")
    r.add_argument("--why", default="")
    r.add_argument("--own", action="append", default=[])
    r.add_argument("--amount", default="")
    for name in ("--now", "--source", "--day", "--fee", "--fee-day", "--dividend", "--why-from"):
        r.add_argument(name, default="")
    r.add_argument("--price", nargs=3, metavar=("CLOSE", "CURRENCY", "DAY"))
    r.add_argument("--rate", nargs=2, metavar=("RATE", "DAY"))
    for p in (c, r):
        p.add_argument("--kind", choices=["stock", "ETF"], help="for one the finder does not hold")
        p.add_argument("--currency", default="EUR", help="the currency they think in; EUR unless they showed another")
    args = ap.parse_args(argv)
    args.currency = args.currency.upper()
    how, one = lookup(args.asked)
    if how == "ask" or not (args.kind or one):
        print(f"{args.asked} is {'more than one thing: give its ISIN' if how == 'ask' else 'not in the list: give --kind stock or --kind ETF'}")
        return 2
    kind = args.kind or one.kind
    if kind not in WHY:
        print(f"{args.asked} is a {kind}, not a stock or an ETF")
        return 2
    if args.cmd == "card":
        known = tuple(k.strip() for k in args.known.split(",") if k.strip())
        if set(known) - set(KNOWN):
            print(f"--known takes {', '.join(KNOWN)}")
            return 2
        asks = card(args.asked, kind, known, args.currency)
        if not asks:
            print("Nothing left to ask: go straight to reply")
        else:
            out: dict = {"questions": asks}
            if args.draft and not args.text:
                try:
                    title, fact = gist(args.draft.read_text(encoding="utf-8"))
                except (OSError, ValueError) as exc:
                    print(f"No card: {exc}")
                    return 2
                asks[0]["description"] = f"Worth knowing: {fact}"  # never read as an answer to the question over it
                out = {"title": title, **out}
            print(card_text(asks) if args.text else json.dumps(out, ensure_ascii=False, indent=1))
        return 0
    try:
        for day in (args.day, args.fee_day, args.why_from, *(args.price or [])[2:], *(args.rate or [])[1:]):
            if day:
                dt.date.fromisoformat(day)
        out, notes = reply(args, kind)
    except (ValueError, InvalidOperation) as exc:
        print(f"Can't do that sum: {exc if str(exc) and not isinstance(exc, InvalidOperation) else 'numbers without commas or signs, days as 2026-12-23'}")
        return 2
    if len(out) == 1:
        print("Nothing to work out: they skipped it, or own nothing yet and are just looking. "
              f'Say one plain sentence and stop, e.g. "No problem. Say \\"full brief on {args.asked}\\" any time."')
        return 0
    print("\n".join(out))
    if notes:
        print("\n" + "\n".join(f"NOTE {n}" for n in notes))
    return 0


if __name__ == "__main__":
    sys.exit(main())
