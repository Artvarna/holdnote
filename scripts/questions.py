#!/usr/bin/env python3
"""The three questions after a Before you buy answer, and the reply to them.

Follow RULES.md. The wording and the order are fixed, the same for everyone:
references/before-you-buy.md -> The three questions.

    python3 scripts/questions.py card CSPX                      the card, as JSON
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
shipped ledger lacks it. --price: a stock's close, its currency and day, in
pounds and never pence. --rate: how much of the price's currency one unit of
the amount's currency buys, and its day, when the two differ. --now, --source
and --day: what the documents show about their reason (FILL marks where).
"""

from __future__ import annotations

import argparse
import datetime as dt
import json
import re
import sys
from decimal import ROUND_HALF_UP, Decimal, InvalidOperation
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent))

import before  # noqa: E402
import find as finder  # noqa: E402

# Reason -> what in a document shows it. Order fixed; never sorted by anything.
WHY = {
    "stock": {"It's growing": "Its yearly sales", "It looks cheap": "Its yearly profit",
              "It pays dividends": "Its dividend per share", "I heard about it": "Its own document"},
    "ETF": {"It's spread out": "Its ten biggest companies", "I want this area": "Where its companies are",
            "The fee is low": "Its yearly fee", "I heard about it": "Its own document"},
}
NOTHING, THIS_ONE, SP500 = "Nothing yet", "I already own this one", "An S&P 500 ETF"
LOOKING = "Just looking"
SIGNS = {"EUR": "€", "USD": "$", "GBP": "£"}
ASK_WHY, ASK_OWN, ASK_AMOUNT = "Why this one?", "What do you already own? Tap all that fit", "How much are you thinking of?"
KNOWN = ("why", "own", "amount")
MAX_HELD = 5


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


def card_text(questions: list[dict]) -> str:
    count = {1: "One quick question", 2: "Two quick questions", 3: "Three quick questions"}[len(questions)]
    lines = [f"{count}. Skip any, or answer in your own words:", ""]
    return "\n".join(lines + [f"{n}. **{q['question'].rstrip('?')}{'?' if q['question'].endswith('?') else '.'}** "
                              + " · ".join(o["label"] for o in q["options"]) for n, q in enumerate(questions, 1)])


# --- what they own --------------------------------------------------------------

_NONE = {"nothing", "nothing yet", "none", "no", "nope", "not yet", "n/a", "-", "нищо", "нищо още", "още нищо", "няма", "нямам", "не"}
# Holds no companies, so there is nothing to compare. CASH and BTC are tickers too.
_NO_COMPANIES = {"cash", "money", "savings", "deposit", "bitcoin", "btc", "ethereum", "eth", "crypto", "gold", "silver", "house",
                 "flat", "apartment", "property", "real estate", "land", "пари", "кеш", "спестявания", "депозит", "биткойн",
                 "биткоин", "крипто", "злато", "сребро", "къща", "апартамент", "имот", "имоти", "земя"}
_LEAD = re.compile(r"^(?:(?:i|we)\s+(?:already\s+)?(?:own|have|hold)|i've got|имам|държа|притежавам|some|a (?:bit|little) of|a few|малко|"
                   r"(?:€|\$|£)?\s?\d+(?:[.,]\d+)?(?:€|\$|£)?\s*(?:x|бр\.?|euros?|eur|usd|dollars?|евро|лв\.?|лева)?|"
                   r"(?:shares?|stocks?|units?|акци[ия]|дял(?:а|ове)?)(?:\s+(?:of|in|на|в))?|of|in|на|в|and|и)\s+", re.IGNORECASE)


def _bare(text: str) -> str:
    """'I have 10 shares of Apple' -> 'Apple'. A name that opens with a number stays (3M, 1 Garden)."""
    text = text.strip(" .!\t")
    text = re.sub(r"(?i)(?<=\S)\s+(?:shares?|stocks?|акци[ия])$", "", text)
    while lookup(text)[0] == "look up" or re.match(r"(?i)(?:some|and|и|i|имам|of|in|shares?|stocks?|units?|акци[ия])\s", text):
        shorter = _LEAD.sub("", text, count=1).strip()
        if shorter == text or not shorter:
            break
        text = shorter
    return text


def _known(text: str) -> bool:
    return text.lower() in _NONE | _NO_COMPANIES or lookup(text)[0] != "look up"


def _pieces(part: str) -> list[str]:
    """Two names joined by a word or a sign, unless the whole is one name."""
    how, got = finder.find(part)
    if how == "found" or how == "ask" and any(finder.same_company(part, o.name) for o in got) or part.lower() in _NONE | _NO_COMPANIES:
        return [part]
    for joint in (r"\s+(?:and|и|plus|with)\s+", r"\s*[/+]\s*", r"\s+&\s+"):
        halves = [h for h in map(_bare, re.split(joint, part)) if h]
        if len(halves) > 1 and any(map(_known, halves)):
            return [p for h in halves for p in _pieces(h)]
    if " " in part and all(w.isupper() and lookup(w)[0] == "found" for w in part.split()):
        return part.split()  # "VWCE AAPL"
    return [part]


def split_held(text: str) -> list[str]:
    """Written holdings, one by one. 'Procter & Gamble' and 'S&P 500' stay whole."""
    out = []
    for part in re.split(r"[;\n]|(?<!\d),|,(?!\d)", text):
        part = _bare(part)
        if not part:
            continue
        out += _pieces(part)
    return out


_ISSUERS = {"ishares", "vanguard", "spdr", "amundi", "xtrackers", "invesco", "hsbc", "ubs", "bnp", "paribas", "easy", "lyxor", "state", "street",
            "core", "ii", "iii", "vii", "plc", "etf", "etfs", "ucits", "trust", "fund", "swap", "acc", "dist", "dis", "inc", "accumulating",
            "accumulation", "distributing", "distribution", "usd", "eur", "gbp", "chf", "c", "d", "a", "1c", "1d", "2c", "dr", "the", "class",
            "deka", "solutions", "index", "public", "limited", "company", "physical", "synthetic", "portfolio", "spdr®", "tr"}


def tracks_sp500(name: str) -> bool:
    """The plain S&P 500, never a dividend, equal-weight, screened or hedged version of it."""
    one = lookup(name)[1]
    if one is None or one.kind != "ETF":
        return False
    if one.isin in before.SAME_INDEX["S&P 500"]:
        return True
    if not re.search(r"S&P 500\b", one.name, re.IGNORECASE):
        return False
    rest = re.sub(r"S&P 500(?:\s*\(R\)|®)?", " ", one.name, flags=re.IGNORECASE)
    return not [w for w in re.findall(r"[a-z0-9®]+", rest.lower()) if w not in _ISSUERS]


def owned(asked: str, answers: list[str]) -> tuple[list[list[str]], list[str]]:
    """(You own rows, what is left out past five). 'Nothing yet' beside a
    written holding: the written one counts."""
    rows, seen, today = [], set(), before.overlaps()["generated"][:10]
    held: list[str] = []
    for answer in answers:
        held += [answer] if answer in (NOTHING, THIS_ONE, SP500) else split_held(answer)
    for name in held:
        if name.strip().lower() in _NONE:
            continue
        if name.strip().lower() in _NO_COMPANIES:
            row = [name.strip(), "Nothing to compare", "-", today]
        elif name == THIS_ONE:
            row = [before.identify(asked)[0], "Same one", "-", today]
        elif name == SP500 or re.fullmatch(r"(?i)(?:an? |the )?s&p ?500(?: etf| fund| index)*", name.strip()):
            if tracks_sp500(asked):
                row = [SP500, "Same index", "-", today]
            else:
                cell = before.compare(asked, "CSPX")
                row = [f"{SP500} (CSPX's numbers)" if not cell[0].startswith("Not available") else SP500, *cell]
        else:
            called, _, one, _ = before.identify(name)
            if one and called == one.name:
                called = short(called).removeprefix("The ")
            row = [(called if one else name.strip()).replace("|", "/"), *before.compare(asked, name)]
        if row[0].lower() not in seen:
            seen.add(row[0].lower())
            rows.append(row)
    return rows[:MAX_HELD], [r[0] for r in rows[MAX_HELD:]]


# --- how much ---------------------------------------------------------------------

_WORDS = [("EUR", r"€|\beuros?\b|\beur\b|евро\w*|\bевр\b"), ("USD", r"\$|\bdollars?\b|\busd\b|долар\w*"),
          ("GBP", r"£|\bpounds?\b|\bgbp\b|паунд\w*"), ("BGN", r"\bлв\b|\bлев(?:а|ове)?\b|\bbgn\b|\blev(?:a|s)?\b"),
          ("CHF", r"\bchf\b|\bfrancs?\b|франк\w*"), ("RON", r"\bron\b|\blei\b"), ("PLN", r"\bpln\b|\bzł|\bzloty\b"),
          ("SEK", r"\bsek\b"), ("CZK", r"\bczk\b"), ("HUF", r"\bhuf\b"), ("DKK", r"\bdkk\b"), ("NOK", r"\bnok\b"),
          *((c, rf"\b{c.lower()}\b") for c in ("MKD", "RSD", "TRY", "UAH", "MDL", "BAM", "ISK", "JPY", "CNY", "INR", "AUD", "CAD",
                                              "NZD", "SGD", "HKD", "BRL", "MXN", "ZAR", "ILS", "AED", "KRW"))]
_MONTH = re.compile(r"\b(?:a|per|each|every)\s+month\b|\bmonthly\b|/\s?(?:month|mo|м\w*)\b|на месец|месечно|всеки месец", re.IGNORECASE)
_TIMES = [(1000, r"k|к|thousand|хил(?:яди|яда)?|хиляди"), (1_000_000, r"m|mln|million|млн|милион\w*")]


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


def amount(text: str, currency: str = "EUR") -> tuple[str, Decimal | None, str, bool]:
    """(how, value, currency, monthly). how: "money", "none", "asked" (they
    want Holdnote to choose, which it never does) or "unclear"."""
    said = text.strip()
    low = said.lower()
    if low in {"", LOOKING.lower(), "nothing", "just looking around", "само гледам", "не знам", "i don't know", "not sure"}:
        return "none", None, currency, False
    if not re.search(r"\d", said):
        asks = re.search(r"\?|\bhow much\b|\byou (?:decide|choose|tell)\b|\brecommend|\bshould i\b|колко|ти (?:кажи|реши)|препоръч", low)
        return "asked" if asks else "unclear", None, currency, False
    found = [code for code, words in _WORDS if re.search(words, low)]
    if len(found) > 1:
        return "unclear", None, currency, False
    currency = found[0] if found else currency
    numbers = re.findall(r"\d(?:[\d.,'’]|[\s\u00a0\u202f](?=\d))*", said)
    if len(numbers) != 1 or re.search(r"%|\bpercent|процент|\bshares?\b|\bstocks?\b|акци[яи]|(?:^|\s)-\s?\d", low):
        return "unclear", None, currency, False
    value = _number(numbers[0].rstrip(".,"))
    if value is None or value <= 0:
        return "unclear", None, currency, False
    after = low.split(numbers[0].lower(), 1)[1].lstrip()
    for times, words in _TIMES:
        if re.match(rf"(?:{words})(?![a-zа-я])", after):
            value *= times
    return "money", value, currency, bool(_MONTH.search(low))


_FORMS = re.compile(r"(?:/The|,|\.|\s+(?:Inc|Corp|Corporation|Co|Company|Ltd|Limited|PLC|plc|SA|SE|AG|NV|N\.V|S\.A|ASA|AB|SpA|Holdings?|Group|& Co))+$")


def short(name: str) -> str:
    """Apple Inc -> Apple. For a sentence; the table's source names it in full."""
    return _FORMS.sub("", name.strip()) or name


def sums_fund(asked: str, value: Decimal, currency: str, monthly: bool, fee: str = "", fee_day: str = "") -> list[list[str]]:
    _, facts, one, _ = before.identify(asked)
    row = before.fees().get(one.isin) if one else None
    if not fee and row:
        fee = row["ter"]
        fee_day = row["published"] if re.fullmatch(r"\d{4}-\d{2}-\d{2}", row["published"]) else row["retrieved"]
    if not fee or not fee_day:
        raise ValueError(f"no fee on file for {asked}: read it from its document and give --fee 0.07 --fee-day 2026-12-19")
    each = exact(value, currency)
    pct = Decimal(fee.rstrip("%"))
    rows = [["Fee a year", money(value * pct / 100, currency), f"{pct}% of {each}", fee_day]]
    for name, weight, _ in (facts["top10"][:3] if facts else []):
        share = Decimal(str(weight)).quantize(Decimal("0.01"))
        rows.append([f"Into {short(name)}", money(value * share / 100, currency), f"{share}% of {each}", facts["as_of"]])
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
    when = min(day, rate[1]) if at else day
    shares = count_text(value * swap / close)
    if Decimal(shares.replace(",", "")) == 0:
        raise ValueError("that amount buys no countable part of a share; check the price and the currency")
    rows = [["Shares", shares, f"{exact(value, currency)} at {exact(close, theirs)}{at}", when]]
    if dividend and Decimal(dividend) > 0:
        paid = Decimal(dividend) * Decimal(shares.replace(",", "")) / swap
        rows.append(["Last year's dividends", money(paid, currency), f"{exact(Decimal(dividend), theirs)} a share on {shares} shares{at}", when])
    return rows


# --- why ----------------------------------------------------------------------------

def reason(asked: str, kind: str, why: str, now: str = "", source: str = "", day: str = "", fee: str = "", fee_day: str = "") -> list[str]:
    """One Your reason row. Their own words are kept exactly."""
    why = why.strip()
    choice = next((c for c in WHY[kind] if c.lower() == why.lower()), None)
    shows = WHY[kind][choice] if choice else "-"
    if not choice and not now:
        return [why.replace("|", "/").replace("\n", " "), "-", "-", "-", "-"]
    if not now and shows == "Its ten biggest companies":
        name, facts, _, _ = before.identify(asked)
        if facts:
            top = sum(Decimal(str(w)) for _, w, _ in facts["top10"])
            now, source, day = f"{top:.2f}% of it, among {facts['companies']:,} companies", f"{name} holdings file", facts["as_of"]
    if not now and shows == "Its yearly fee":
        one = before.identify(asked)[2]
        row = before.fees().get(one.isin) if one else None
        if fee and fee_day:
            now, source, day = f"{fee.rstrip('%')}%", source or "FILL", fee_day
        elif row:
            dated = re.fullmatch(r"\d{4}-\d{2}-\d{2}", row["published"])
            now, source, day = f"{row['ter']}%", re.sub(r"\s*\(.*?\)$", "", row["source_title"]), row["published"] if dated else row["retrieved"]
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
            out += table("You own", ["You own", "Overlap", "Same companies", "Date"], rows)
        if left:
            notes.append(f"Not available: overlap with {', '.join(left)} (only the first {MAX_HELD} are shown)")
        notes += [f"Look up {r[0]} (references/finding.md), then run this again with its ISIN" for r in rows
                  if r[1] == before.NO_NUMBERS and lookup(r[0])[0] == "look up" and not r[0].startswith(SP500)]
    if args.amount:
        how, value, currency, monthly = amount(args.amount, args.currency)
        wrote = args.amount.strip().replace("\n", " ").replace('"', "'")
        if how == "money":
            each = exact(value, currency)
            said = each + (" a month" if monthly else "")
            plain = wrote.replace(" ", "") in (each.replace(" ", ""), each.replace(",", ""))
            rows = sums_fund(args.asked, value, currency, monthly, args.fee, args.fee_day) if kind == "ETF" \
                else sums_stock(value, currency, args.price, args.rate, args.dividend)
            if monthly:
                rows.insert(0, ["Put in over a year", exact(value * 12, currency), f"12 x {each}", rows[0][3]])
            out += ["", f"Amount: {said}" + ("" if plain else f' (you wrote "{wrote}")')]
            out += table("Your amount", ["What", "Comes to", "From", "Date"], rows)
        elif how == "asked":
            out += ["", f'Amount: not suggested (you asked "{wrote}")']
        elif how == "unclear":
            out += ["", f'Amount: not read (you wrote "{wrote}")']
    if args.why:
        row = reason(args.asked, kind, args.why, args.now, args.source, args.day, args.fee, args.fee_day)
        out += table("Your reason", ["Your reason", "What shows it", "Now", "Source", "Date"], [row])
        if "FILL" in row:
            notes.append(f"Fill: {row[1]}, from the document already read, with its name and date (--now, --source, --day)")
    return out, notes


def main(argv: list[str] | None = None) -> int:
    ap = argparse.ArgumentParser(description=__doc__.splitlines()[0])
    sub = ap.add_subparsers(dest="cmd", required=True)
    c = sub.add_parser("card", help="the questions still worth asking")
    c.add_argument("asked")
    c.add_argument("--known", default="", help="what they already said: why, own, amount")
    c.add_argument("--text", action="store_true")
    r = sub.add_parser("reply", help="the reply's tables")
    r.add_argument("asked")
    r.add_argument("--why", default="")
    r.add_argument("--own", action="append", default=[])
    r.add_argument("--amount", default="")
    for name in ("--now", "--source", "--day", "--fee", "--fee-day", "--dividend"):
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
            print(card_text(asks) if args.text else json.dumps({"questions": asks}, ensure_ascii=False, indent=1))
        return 0
    try:
        for day in (args.day, args.fee_day, *(args.price or [])[2:], *(args.rate or [])[1:]):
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
