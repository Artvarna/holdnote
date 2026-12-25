#!/usr/bin/env python3
"""Thesis Watchdog: check the conditions the user wrote, every week.

Follow RULES.md. The module is references/thesis-watchdog.md.

Every tripwire is one row of ``me/watch.md``: the user's own words, verbatim,
and the measurable check they confirmed for them -- a metric, its exact
definition, a test, and the value it had on the day it was written. The run
fetches each metric's newest value into a JSON file; this script, not the
model, compares. A model asked "did this thesis break?" will find a way to
say yes or no; a comparison of two numbers with the same definition cannot.

    python3 scripts/watchdog.py add --watch me/watch.md --holding AAPL ...
    python3 scripts/watchdog.py check --watch me/watch.md --values values.json --write
    python3 scripts/watchdog.py list --watch me/watch.md
    python3 scripts/watchdog.py todo --watch <me/watch.md or a page> --out values.json
    python3 scripts/watchdog.py stop --watch me/watch.md --holding AAPL

A reason tapped in Before you buy (scripts/checks.py save) sets up its own
rows: yearly sales, profit or dividend that falls, a fund's fee that rises,
its index or the fund itself that changes. No limit in them is Holdnote's:
each compares a new document with the one before it, alerts once per
document, and takes the new figure as the next one to compare with. They live
in me/watch.md, and in the holdnote-before page itself for people with no
folder: --watch takes either.

The values file the run writes:

    {"as_of": "2026-11-21",
     "values": {"AAPL-1": {"value": "68.4", "unit": "%",
                           "definition": "gross margin, quarter, GrossProfit / Revenues",
                           "date": "2026-10-31", "source": "Apple 10-Q, filed 2026-10-31",
                           "evidence": "0000320193-26-000101",
                           "quote": "optional: the passage a filing-read value came from"}}}

States: ``armed`` (watching), ``met YYYY-MM-DD`` (crossed on that day),
``not watchable`` (the user's words name nothing a document can show; kept,
because that is worth knowing too). A met tripwire alerts once, says "still
met" quietly after that, and re-arms when the value crosses back.

What it prints is the user's words, the figure, its source and its date. It
never says what to do about it (rules 6, 11): "a condition you wrote has been
met", then stop.

Exit codes: 0 printed, 1 refused (the reason on stdout), 2 usage.
"""

from __future__ import annotations

import argparse
import html
import json
import re
import sys
from dataclasses import dataclass, replace
from datetime import date
from decimal import Decimal, InvalidOperation
from pathlib import Path


class Refused(Exception):
    """The file or the values cannot be read correctly; the message says why."""


# --------------------------------------------------------------------------
# What can be watched
# --------------------------------------------------------------------------


@dataclass(frozen=True)
class Metric:
    unit: str  # "%", "x", "EUR m", "USD m", "pp" or "text"
    applies: str  # "stock" or "fund"
    where: str  # where the run reads it, in references/thesis-watchdog.md terms


METRICS: dict[str, Metric] = {
    # Stocks: SEC companyfacts, the tags references/stock-brief.md uses
    "revenue_growth": Metric("%", "stock", "sec"),
    "gross_margin": Metric("%", "stock", "sec"),
    "operating_margin": Metric("%", "stock", "sec"),
    "net_margin": Metric("%", "stock", "sec"),
    "fcf_margin": Metric("%", "stock", "sec"),
    "free_cash_flow": Metric("USD m", "stock", "sec"),
    "net_debt_to_ebitda": Metric("x", "stock", "sec"),
    "share_count_change": Metric("%", "stock", "sec"),
    "return_on_equity": Metric("%", "stock", "sec"),
    "pe_ratio": Metric("x", "stock", "sec"),
    # Stocks, any country: one line of the annual report, in its own currency,
    # beside the year before as the same report prints it
    "yearly_sales": Metric("as stated", "stock", "annual report"),
    "yearly_profit": Metric("as stated", "stock", "annual report"),
    "dividend_per_share": Metric("as stated", "stock", "annual report"),
    # Stocks: a figure the filing states but companyfacts does not carry
    # (a segment's revenue or margin, a customer count): read from the filing,
    # with the passage quoted
    "filing_figure": Metric("as stated", "stock", "filing"),
    # Funds: factsheet, KID, prospectus notices, the full holdings file
    "ter": Metric("%", "fund", "factsheet"),
    "top10_weight": Metric("%", "fund", "holdings"),
    "largest_holding_weight": Metric("%", "fund", "holdings"),
    "holdings_count": Metric("x", "fund", "holdings"),
    "tracking_difference": Metric("pp", "fund", "factsheet"),
    "fund_size": Metric("EUR m", "fund", "factsheet"),
    "index": Metric("text", "fund", "factsheet"),
    "distribution_policy": Metric("text", "fund", "factsheet"),
    "domicile": Metric("text", "fund", "factsheet"),
    "fund_status": Metric("text", "fund", "notice"),
}

# Price on its own is not here on purpose: "tell me when it drops below 100"
# is an order, not a thesis (rule 11). A valuation multiple is a fact about
# the business against its price; the price alone is a trigger.

TEST = re.compile(r"^\s*(<=|>=|<|>)\s*(-?\d+(?:\.\d+)?)\s*$|^\s*(changes|falls|rises)\s*$", re.I)
YEARLY = ("yearly_sales", "yearly_profit", "dividend_per_share")
TAPPED = "before-you-buy"  # the origin of a row a tapped reason set up

# A new value this many times the baseline, or this fraction of it, is a unit
# error (0.684 against 68.4: a fraction read as a percentage) until shown
# otherwise. Margins and weights do not move 50x between two filings.
UNIT_JUMP = Decimal(50)


def parse_test(text: str) -> tuple[str, Decimal | None]:
    m = TEST.match(text)
    if not m:
        raise Refused(f"test {text!r} is not one of '< n', '<= n', '> n', '>= n', 'falls', 'rises', 'changes'")
    if m.group(3):
        return m.group(3).lower(), None
    return m.group(1), Decimal(m.group(2))


def holds(op: str, value, threshold, baseline) -> bool:
    if op == "changes":
        return _same_text(value) != _same_text(baseline)
    if op in ("falls", "rises"):
        return value < baseline if op == "falls" else value > baseline
    return {"<": value < threshold, "<=": value <= threshold,
            ">": value > threshold, ">=": value >= threshold}[op]


def _same_text(text: object) -> str:
    """'MSCI World Index®' and 'MSCI World Net Total Return USD' are one index."""
    bare = re.sub(r"[®™()]|\b(?:index|the|net|gross|total|return|n?tr|usd|eur|gbp)\b", " ", str(text).casefold())
    return re.sub(r"\s+", " ", bare).strip(" .") or str(text).casefold().strip()


def number(raw: object, where: str) -> Decimal:
    try:
        value = Decimal(str(raw).strip().replace(",", "").rstrip("%"))
    except (InvalidOperation, ValueError):
        raise Refused(f"{where}: {raw!r} is not a number")
    if not value.is_finite():
        raise Refused(f"{where}: {raw!r} is not a number")
    return value


# --------------------------------------------------------------------------
# me/watch.md
# --------------------------------------------------------------------------

COLUMNS = ["ID", "Holding", "ISIN", "From", "Your words", "Metric", "Definition", "Test",
           "Baseline", "Baseline date", "Baseline source", "State", "Last evidence"]

HEADER = """# Watch

Tripwires Holdnote checks every week (references/thesis-watchdog.md). Your
words stay exactly as you wrote them. Add or change a row by asking Holdnote,
so the check stays one a document can answer.

"""


@dataclass
class Wire:
    id: str
    holding: str
    isin: str
    origin: str  # a thesis file name, or "quick"
    words: str
    metric: str
    definition: str
    test: str
    baseline: str
    baseline_date: str
    baseline_source: str
    state: str = "armed"
    last: str = ""

    def cells(self) -> list[str]:
        return [self.id, self.holding, self.isin, self.origin, self.words, self.metric,
                self.definition, self.test, self.baseline, self.baseline_date,
                self.baseline_source, self.state, self.last]

    @property
    def tapped(self) -> bool:
        return self.origin.split()[:1] == [TAPPED]

    @property
    def event(self) -> bool:
        """Compared with the document before, not with a line drawn once."""
        return self.tapped or parse_test(self.test)[0] in ("falls", "rises")

    @property
    def met_on(self) -> str:
        return self.state[4:] if self.state.startswith("met ") else ""


def _escape(cell: str) -> str:
    return cell.replace("\\", "\\\\").replace("|", "\\|").replace("\n", " ").strip()


def _split(line: str) -> list[str]:
    cells, cur, i = [], "", 0
    body = line.strip()
    if body.startswith("|"):
        body = body[1:]
    if body.endswith("|") and not body.endswith("\\|"):
        body = body[:-1]
    while i < len(body):
        ch = body[i]
        if ch == "\\" and i + 1 < len(body) and body[i + 1] in "|\\":
            cur += body[i + 1]
            i += 2
            continue
        if ch == "|":
            cells.append(cur.strip())
            cur = ""
        else:
            cur += ch
        i += 1
    cells.append(cur.strip())
    return cells


MARK = "holdnote-watch"
_BLOCK = re.compile(r'(<pre\b[^>]*\bid="?' + MARK + r'"?[^>]*>)(.*?)(</pre>)', re.S | re.I)
_SHOWN = re.compile(r'(<section id="?watching"?>)(.*?)(</section>)', re.S | re.I)


def load(path: Path) -> list[Wire]:
    if not path.is_file():
        return []
    text = path.read_text(encoding="utf-8")
    if path.suffix.lower() in (".html", ".htm"):  # a holdnote-before page carries its own rows
        block = _BLOCK.search(text)
        text = html.unescape(block[2]) if block else ""
    return read(text, path.name)


def read(text: str, name: str) -> list[Wire]:
    wires: list[Wire] = []
    header_seen = False
    for n, line in enumerate(text.splitlines(), 1):
        if not line.strip().startswith("|"):
            continue
        cells = _split(line)
        if cells[0] == "ID":
            if cells != COLUMNS:
                raise Refused(f"{name}:{n}: the header is not {' | '.join(COLUMNS)}")
            header_seen = True
            continue
        if set("".join(cells)) <= set("-: "):
            continue
        if not header_seen:
            raise Refused(f"{name}:{n}: a row before the header")
        if len(cells) != len(COLUMNS):
            raise Refused(f"{name}:{n}: {len(cells)} cells, not {len(COLUMNS)}")
        wire = Wire(*cells)
        validate(wire, f"{name}:{n}")
        wires.append(wire)
    ids = [w.id for w in wires]
    dupes = {i for i in ids if ids.count(i) > 1}
    if dupes:
        raise Refused(f"{name}: ID used twice: {', '.join(sorted(dupes))}")
    return wires


def validate(wire: Wire, where: str) -> None:
    if not wire.words:
        raise Refused(f"{where}: no words - a tripwire is always the user's own")
    if wire.state == "not watchable":
        return
    if wire.metric not in METRICS:
        raise Refused(f"{where}: metric {wire.metric!r} is not one Holdnote can watch")
    if not wire.definition:
        raise Refused(f"{where}: no definition - without one a later value may not be "
                      "the same figure")
    op, _ = parse_test(wire.test)
    metric = METRICS[wire.metric]
    if (op == "changes") != (metric.unit == "text"):
        raise Refused(f"{where}: {wire.metric} takes "
                      + ("'changes'" if metric.unit == "text" else "a number test"))
    if not (wire.state == "armed" or re.fullmatch(r"met \d{4}-\d{2}-\d{2}", wire.state)):
        raise Refused(f"{where}: state {wire.state!r} is not armed, met YYYY-MM-DD or "
                      "not watchable")
    if not wire.baseline or not wire.baseline_date or not wire.baseline_source:
        raise Refused(f"{where}: a baseline needs its value, date and source")
    if metric.unit != "text":
        number(wire.baseline, f"{where} baseline")


def as_table(wires: list[Wire]) -> str:
    lines = ["| " + " | ".join(COLUMNS) + " |", "|" + "|".join("---" for _ in COLUMNS) + "|"]
    lines += ["| " + " | ".join(_escape(c) for c in w.cells()) + " |" for w in wires]
    return "\n".join(lines) + "\n"


def save(path: Path, wires: list[Wire]) -> None:
    if path.suffix.lower() in (".html", ".htm"):
        text = path.read_text(encoding="utf-8")
        text = _BLOCK.sub(lambda m: m[1] + html.escape(as_table(wires), quote=False) + m[3], text)
        text = _SHOWN.sub(lambda m: m[1] + shown(wires) + m[3], text)
        path.write_text(text, encoding="utf-8")
        return
    path.write_text(HEADER.rstrip("\n") + "\n\n" + as_table(wires), encoding="utf-8")


def next_id(wires: list[Wire], holding: str) -> str:
    taken = {w.id for w in wires}
    n = 1
    while f"{holding}-{n}" in taken:
        n += 1
    return f"{holding}-{n}"


def same_thing(a: Wire, b: Wire) -> bool:
    return a.isin == b.isin if a.isin and b.isin else a.holding == b.holding


def merge(wires: list[Wire], new: list[Wire]) -> list[Wire]:
    """Tapped rows join a file: the newest reason for an instrument replaces
    the tapped rows it had. A row in the user's own words is never touched."""
    out = [w for w in wires if not (w.tapped and any(same_thing(w, n) for n in new))]
    for w in new:
        out.append(replace(w, id=next_id(out, w.holding)))
    return out


# --------------------------------------------------------------------------
# A row a tapped reason set up, said plainly
# --------------------------------------------------------------------------

NAMES = {"yearly_sales": "yearly sales", "yearly_profit": "yearly profit", "dividend_per_share": "dividend per share",
         "ter": "yearly fee", "index": "index", "fund_status": "status"}
MONEY = re.compile(r"\bin (?P<sign>[€$£]|[A-Z]{3})(?P<size>[KMBT]?)(?=,|$)")


def amount(value: object, w: Wire) -> str:
    """416.2 under 'Yearly sales in $B, annual report' -> $416.2B."""
    text = str(value).strip()
    if METRICS.get(w.metric, Metric("", "", "")).unit == "%":
        return text.rstrip("%") + "%"
    m = MONEY.search(w.definition)
    if not m or not re.fullmatch(r"-?[\d.,]+", text):
        return text
    minus, digits = ("-", text[1:]) if text.startswith("-") else ("", text)
    return f"{minus}{m['sign']}{digits}{m['size']}" if len(m["sign"]) == 1 else f"{minus}{digits}{m['size']} {m['sign']}"


def moved(r: "Result") -> str:
    """'Its yearly sales fell to $400.1B, from $416.2B the year before.'"""
    w, now = r.wire, amount(r.value, r.wire)
    if w.metric in YEARLY:
        verb = "went up to" if parse_test(w.test)[0] == "rises" else "fell to"
        return f"Its {NAMES[w.metric]} {verb} {now}, from {amount(r.before, w)} the year before."
    if w.metric == "ter":
        return f"Its yearly fee went up to {now}, from {amount(w.baseline, w)}."
    if w.metric == "index":
        return f"It follows another index now: {now}. Before: {w.baseline}."
    return f"The fund's status changed: {now}. Before: {w.baseline}."


def reminds(w: Wire) -> bool:
    """Whether their reason is about this row: 'It's spread out' says nothing of a fee."""
    return w.metric in YEARLY or (w.metric == "ter" and "fee" in w.words.lower())


def promise(wires: list[Wire]) -> str:
    """What the rows of one instrument look out for: 'its yearly sales fall'."""
    said = {"yearly_sales": "its yearly sales fall", "yearly_profit": "its yearly profit falls", "dividend_per_share": "its dividend per share is cut",
            "ter": "its fee goes up", "index": "its index changes", "fund_status": "it closes or merges"}
    parts = [said[w.metric] for w in wires if w.metric in said]
    return parts[0] if len(parts) == 1 else ", ".join(parts[:-1]) + (" or " if parts else "") + "".join(parts[-1:])


def shown(wires: list[Wire]) -> str:
    """The Watching section of a holdnote-before page."""
    by: dict[str, list[Wire]] = {}
    for w in wires:
        by.setdefault(w.holding, []).append(w)
    rows = [f"<li><b>{html.escape(t)}</b> if {promise(ws)}<small>from the documents of "
            f"{_plain(max(w.baseline_date for w in ws))}</small></li>" for t, ws in by.items()]
    if not rows:
        return "<h2>Watching</h2><p>Nothing. You asked Holdnote to stop.</p>"
    return ("<h2>Watching</h2><ul>" + "".join(rows) + "</ul><p>Attach this page in Claude and ask “anything changed?”. "
            "Holdnote reads the newest documents and tells you what did.</p>")


def _plain(iso: str) -> str:
    try:
        d = date.fromisoformat(iso)
    except ValueError:
        return iso
    return f"{d.day} {'Jan Feb Mar Apr May Jun Jul Aug Sep Oct Nov Dec'.split()[d.month - 1]} {d.year}"


def holding_status(path: Path) -> dict[str, str]:
    """Ticker and ISIN -> "tripwire met <date>" or "watched", for the Mirror."""
    out: dict[str, str] = {}
    for w in load(path):
        state = (f"tripwire met {w.met_on}" if w.met_on else
                 "watched" if w.state == "armed" else "noted, not watchable")
        for key in (w.holding.upper(), w.isin.upper()):
            rank = {"tripwire": 3, "watched": 2, "noted, not watchable": 1}
            now = out.get(key, "")
            if key and rank.get(state.split(" met")[0], 0) > rank.get(now.split(" met")[0], 0):
                out[key] = state
    return out


# --------------------------------------------------------------------------
# Checking
# --------------------------------------------------------------------------


@dataclass
class Result:
    wire: Wire
    outcome: str  # met | still met | no longer met | not met | no new information | not available | not compared
    value: str = ""
    date: str = ""
    source: str = ""
    quote: str = ""
    why: str = ""
    before: str = ""


def check(wires: list[Wire], values: dict, as_of: date, theses: Path | None = None
          ) -> tuple[list[Result], list[Wire]]:
    results: list[Result] = []
    updated: list[Wire] = []
    newer = newer_theses(theses)
    for w in wires:
        if w.state == "not watchable":
            updated.append(w)
            continue
        got = values.get(w.id)
        if not got or not any(str(got.get(k) or "").strip() for k in ("value", "evidence")):  # a blank row of todo's file
            results.append(Result(w, "not available", why="no value fetched this run"))
            updated.append(w)
            continue
        evidence = str(got.get("evidence") or "").strip()
        if not evidence:
            raise Refused(f"{w.id}: the value has no evidence id (a filing accession, a "
                          "document's date): without one, last week's figure is checked again")
        if evidence == w.last:
            results.append(Result(w, "no new information", got.get("value", ""),
                                  got.get("date", ""), got.get("source", "")))
            updated.append(w)
            continue
        if w.metric in YEARLY and str(got.get("date") or "9") <= w.baseline_date:  # the report it was set up from
            results.append(Result(w, "no new information", w.baseline, w.baseline_date, w.baseline_source))
            updated.append(replace(w, last=evidence))
            continue
        metric = METRICS[w.metric]
        unit = str(got.get("unit") or "").strip()
        if metric.unit != "as stated" and unit != metric.unit:
            results.append(Result(w, "not compared", why=f"unit {unit or 'none'!r}, the "
                                  f"tripwire's is {metric.unit!r}"))
            updated.append(w)
            continue
        definition = str(got.get("definition") or "").strip()
        if definition.casefold() != w.definition.casefold():
            results.append(Result(w, "not compared",
                                  why=f"defined as {definition!r}, the tripwire as "
                                      f"{w.definition!r} - not the same figure"))
            updated.append(w)
            continue
        for key in ("date", "source"):
            if not str(got.get(key) or "").strip():
                raise Refused(f"{w.id}: the value has no {key}")
        try:
            date.fromisoformat(str(got["date"]).strip())
        except ValueError:
            raise Refused(f"{w.id}: date {got['date']!r} is not YYYY-MM-DD - the document's own "
                          "date, not its period")
        if metric.where == "filing" and not str(got.get("quote") or "").strip():
            raise Refused(f"{w.id}: a figure read from a filing needs its passage quoted")
        op, threshold = parse_test(w.test)
        raw = got.get("value")
        if not str(raw if raw is not None else "").strip():
            raise Refused(f"{w.id}: the value is empty")
        earlier = str(got.get("before") or "").strip()
        if w.metric in YEARLY and op in ("falls", "rises") and not earlier:
            results.append(Result(w, "not compared", str(raw), why="give 'before' too: the year before, as the same report prints it"))
            updated.append(w)
            continue
        if op == "changes":
            value, base = str(raw).strip(), w.baseline
        else:
            value = number(raw, f"{w.id} value")
            base = number(w.baseline, f"{w.id} baseline")
            if earlier and w.metric in YEARLY:  # one report, one share basis: a split is not a cut
                old, base = base, number(earlier, f"{w.id} before")
                if old and value and (abs(value / old) > UNIT_JUMP or abs(old / value) > UNIT_JUMP):
                    base = old
            if base and value and (abs(value / base) > UNIT_JUMP or abs(base / value) > UNIT_JUMP):
                results.append(Result(w, "not compared", str(raw), why=(
                    f"{raw} against a baseline of {w.baseline} is a {UNIT_JUMP}x jump - "
                    "a fraction read as a percentage, or the wrong figure")))
                updated.append(w)
                continue
        now = holds(op, value, threshold, base)
        when = str(got["date"])
        if w.event:
            outcome, state = "met" if now else "not met", "armed"
        elif now and not w.met_on:
            outcome, state = "met", f"met {when}"
        elif now:
            outcome, state = "still met", w.state
        elif w.met_on:
            outcome, state = "no longer met", "armed"
        else:
            outcome, state = "not met", "armed"
        res = Result(w, outcome, str(raw), when, str(got["source"]),
                     str(got.get("quote") or "").strip(), before=earlier)
        if outcome in ("met", "still met"):
            later = [d for d in newer.get(w.holding.upper(), []) if d > (w.met_on or when)]
            if later:
                res.why = f"a newer thesis was written on {later[-1]}, after this was met"
        results.append(res)
        rolled = {"baseline": str(raw).strip(), "baseline_date": when, "baseline_source": str(got["source"])} if w.event else {}
        updated.append(replace(w, state=state, last=evidence, **rolled))
    return results, updated


def newer_theses(theses: Path | None) -> dict[str, list[str]]:
    out: dict[str, list[str]] = {}
    if theses and theses.is_dir():
        for p in sorted(theses.glob("*.md")):
            m = re.fullmatch(r"(.+)-(\d{4}-\d{2}-\d{2})\.md", p.name)
            if m:
                out.setdefault(m.group(1).upper(), []).append(m.group(2))
    return out


# --------------------------------------------------------------------------
# Output
# --------------------------------------------------------------------------


def _table(headers: list[str], rows: list[list[str]]) -> list[str]:
    lines = ["| " + " | ".join(headers) + " |", "|" + "|".join(":---" for _ in headers) + "|"]
    lines += ["| " + " | ".join(_escape(c) for c in r) + " |" for r in rows]
    return lines


def tapped_only(results: list[Result]) -> bool:
    return bool(results) and all(r.wire.tapped for r in results)


def quiet_line(r: Result) -> str:
    """One tapped row where nothing happened, in a few words."""
    w, name = r.wire, NAMES[r.wire.metric]
    if r.outcome == "not available":
        return f"{w.holding}, {name}: not checked, no document could be read."
    if r.outcome == "not compared":
        return f"{w.holding}, {name}: not compared. {r.why[:1].upper()}{r.why[1:]}."
    if r.outcome == "no new information":
        return f"{w.holding}, {name}: no new document since {_plain(w.baseline_date)}."
    if w.metric in YEARLY:
        way = "the same as" if number(r.value, w.id) == number(r.before, w.id) else "up from"
        return f"{w.holding}, {name}: {amount(r.value, w)}, {way} {amount(r.before, w)} the year before ({_plain(r.date)}, {r.source})."
    if w.metric == "ter" and number(r.value, w.id) < number(w.baseline, w.id):
        return f"{w.holding}, {name}: down to {amount(r.value, w)}, from {amount(w.baseline, w)} ({_plain(r.date)}, {r.source})."
    if w.metric == "fund_status":
        return f"{w.holding}: still {str(r.value).strip().lower()} ({_plain(r.date)}, {r.source})."
    return f"{w.holding}, {name}: still {amount(r.value, w)} ({_plain(r.date)}, {r.source})."


def plain(results: list[Result], as_of: date) -> list[str]:
    """The answer to "anything changed?" when every row came from a tap."""
    met = [r for r in results if r.outcome == "met"]
    gaps = [r for r in results if r.outcome in UNCHECKED]
    out = []
    if met:
        n = len(met)
        out += [f"{n} thing{'s' if n > 1 else ''} you're watching {'have' if n > 1 else 'has'} changed.", ""]
        for r in met:
            out.append(f"- {r.wire.holding}: {moved(r)} ({_plain(r.date)}, {r.source})" + (f" You said: \"{r.wire.words}\"" if reminds(r.wire) else ""))
            if r.why:
                out.append(f"  {r.why[:1].upper()}{r.why[1:]}.")
    elif len(gaps) == len(results):
        out.append("Nothing could be checked, so this is not an all-clear.")
    elif gaps:
        out.append(f"Nothing changed in what could be checked. {len(gaps)} of {len(results)} could not be.")
    else:
        out.append("Nothing you're watching has changed.")
    rest = [r for r in results if r.outcome != "met"]
    if rest:
        out += ["", *(f"- {quiet_line(r)}" for r in rest)]
    return out


def render(results: list[Result], wires: list[Wire], as_of: date) -> list[str]:
    if tapped_only(results) and not any(w.state == "not watchable" for w in wires):
        return [f"Thesis Watchdog ({as_of})", "", *plain(results, as_of), "", f"Subject: {subject(results)}"]
    mixed = any(r.wire.tapped for r in results)
    met = [r for r in results if r.outcome == "met"]
    out = [f"Thesis Watchdog ({as_of})", ""]
    if met:
        n = len(met)
        s = "s" if n > 1 else ""
        out.append(f"{n} thing{s} you're watching {'have' if n > 1 else 'has'} changed." if any(r.wire.tapped for r in met)
                   else f"{n} condition{s} you wrote {'have' if n > 1 else 'has'} been met.")
        out.append("")
        for r in met:
            w = r.wire
            if w.tapped:
                out += [f"{w.holding} ({w.id})." + (f" You said: \"{w.words}\"" if reminds(w) else ""), f"  {moved(r)} ({r.date}, {r.source})", ""]
                continue
            out.append(f"{w.holding} ({w.id}). You wrote: \"{w.words}\"")
            out.append(f"  Check: {w.definition} {w.test}. Baseline {w.baseline} "
                       f"({w.baseline_date}, {w.baseline_source}).")
            out.append(f"  Now: {r.value} ({r.date}, {r.source}).")
            if r.quote:
                out.append(f"  Passage: \"{r.quote}\"")
            if r.why:
                out.append(f"  Note: {r.why}.")
            out.append("")
    elif results and all(r.outcome in UNCHECKED for r in results):
        out.append(f"None of your {len(results)} tripwires could be checked this week - "
                   "this is not an all-clear. The table says why for each.")
        out.append("")
    elif still_met(results):
        out.append("No new condition was met this week. Still met: " + "; ".join(
            f"{r.wire.holding} (since {r.wire.met_on})" for r in still_met(results)) + ".")
        out.append("")
    else:
        out.append("Nothing you're watching has changed this week." if mixed else "No condition you wrote was met this week.")
        out.append("")
    rows = []
    for r in results:
        w = r.wire
        rows.append([w.id, w.holding, f"\"{w.words}\"", f"{w.metric} {w.test}",
                     w.baseline, r.value or "Not available", r.date, r.outcome
                     + (f" ({r.why})" if r.why and r.outcome != "met" else "")])
    if rows:
        out += _table(["ID", "Holding", "Your words", "Check", "Baseline", "Now", "As of",
                       "Result"], rows)
        out.append("")
    idle = [w for w in wires if w.state == "not watchable"]
    if idle:
        out.append("Not watchable (no document can show these):")
        out += [f"- {w.holding} ({w.id}). You wrote: \"{w.words}\"" for w in idle]
    out.append(f"Subject: {subject(results)}")
    return out


UNCHECKED = ("not available", "not compared")


def subject(results: list[Result]) -> str:
    """The email subject. It never reads as an all-clear when nothing was checked."""
    n = sum(r.outcome == "met" for r in results)
    still = sum(r.outcome == "still met" or (r.outcome in ("no new information", *UNCHECKED)
                                             and bool(r.wire.met_on)) for r in results)
    gaps = sum(r.outcome in UNCHECKED for r in results)
    notes = ([f"{still} still met"] if still else []) + (
        [f"{gaps} of {len(results)} not checked"] if gaps else [])
    tail = f" ({', '.join(notes)})" if notes else ""
    if n:
        if any(r.wire.tapped for r in results if r.outcome == "met"):
            return f"Holdnote weekly: {n} thing{'s' if n > 1 else ''} you're watching changed{tail}"
        return f"Holdnote weekly: {n} condition{'s' if n > 1 else ''} you wrote met{tail}"
    if results and gaps == len(results):
        return f"Holdnote weekly: Watchdog could not check any of your {len(results)} tripwires"
    if still:
        return f"Holdnote weekly: nothing new {'changed' if any(r.wire.tapped for r in results) else 'met'}{tail}"
    if any(r.wire.tapped for r in results):
        return f"Holdnote weekly: nothing you're watching changed{tail}"
    return f"Holdnote weekly: no condition you wrote was met{tail}"


def still_met(results: list[Result]) -> list[Result]:
    """Tripwires met on an earlier run that have not crossed back."""
    return [r for r in results if r.outcome != "met" and r.outcome != "no longer met"
            and r.wire.met_on]


def email(results: list[Result], wires: list[Wire], as_of: date) -> dict:
    """The weekly email, exactly: plain text, alerts first, nothing to do.

    The scheduled run sends this file as it is (references/thesis-watchdog.md
    -> The weekly run), so what reaches the inbox is what the tests check.
    """
    met = [r for r in results if r.outcome == "met"]
    lines: list[str] = []
    if tapped_only(results) and not any(w.state == "not watchable" for w in wires):
        lines = [*plain(results, as_of), "", f"Checked {as_of} by Holdnote's Thesis Watchdog. What it means is yours to decide."]
        return {"subject": subject(results), "body": "\n".join(lines) + "\n"}
    if met:
        for r in met:
            w = r.wire
            if w.tapped:
                lines += [f"{w.holding}: {moved(r)} ({r.date}, {r.source})", *([f"You said: \"{w.words}\""] if reminds(w) else []), ""]
                continue
            lines += [f"{w.holding}: a condition you wrote has been met.",
                      f"You wrote: \"{w.words}\"",
                      f"Check: {w.definition} {w.test}. Baseline {w.baseline} ({w.baseline_date}, "
                      f"{w.baseline_source}).",
                      f"Now: {r.value} ({r.date}, {r.source})."]
            if r.quote:
                lines.append(f"Passage: \"{r.quote}\"")
            if r.why:
                lines.append(f"Note: {r.why}.")
            lines.append("")
    elif results and all(r.outcome in UNCHECKED for r in results):
        lines += [f"None of your {len(results)} tripwires could be checked this week. This is not "
                  "an all-clear.", ""]
    elif still_met(results):
        lines += ["No new condition was met this week.", ""]
    else:
        lines += ["Nothing you're watching has changed this week." if any(r.wire.tapped for r in results)
                  else "No condition you wrote was met this week.", ""]
    held = still_met(results)
    if held:
        lines.append("Still met: " + "; ".join(
            f"{r.wire.holding} ({r.wire.id}, since {r.wire.met_on})" for r in held))
        lines.append("")
    if results:
        lines.append("Every tripwire this week:")
        for r in results:
            w = r.wire
            now = f"{r.value} ({r.date})" if r.value else "no value"
            why = f" - {r.why}" if r.why and r.outcome != "met" else ""
            lines.append(f"- {w.holding} ({w.id}) {w.metric} {w.test}: {r.outcome}, {now}{why}")
        lines.append("")
    idle = [w for w in wires if w.state == "not watchable"]
    if idle:
        lines.append("Kept, not watchable:")
        lines += [f"- {w.holding} ({w.id}). You wrote: \"{w.words}\"" for w in idle]
        lines.append("")
    lines.append(f"Checked {as_of} by Holdnote's Thesis Watchdog. Your words, the figure, its "
                 "source and date; what it means is yours to decide.")
    return {"subject": subject(results), "body": "\n".join(lines) + "\n"}


def skipped_email(reason: str, as_of: date) -> dict:
    """The email a run that could not reach the user's files still sends."""
    return {"subject": "Holdnote weekly: Watchdog skipped - couldn't reach your files",
            "body": (f"The weekly check on {as_of} could not reach your Holdnote files, so no "
                     f"tripwire was checked. This is not an all-clear.\n\nWhy: {reason}\n\n"
                     "Your tripwires are unchanged and will be checked on the next run that "
                     "reaches them.\n")}


# --------------------------------------------------------------------------
# CLI
# --------------------------------------------------------------------------


def cmd_add(args) -> int:
    if "\n" in args.words or "\r" in args.words:
        raise Refused("the words are more than one line; a tripwire is one sentence of yours, "
                      "kept exactly - split it into two tripwires")
    wires = load(args.watch)
    prefix = args.holding.upper()
    state = "not watchable" if args.not_watchable else "armed"
    wire = Wire(next_id(wires, prefix), prefix, (args.isin or "").upper(), args.origin, args.words,
                args.metric or "", args.definition or "", args.test or "",
                args.baseline or "", args.baseline_date or "", args.baseline_source or "",
                state, "")
    if not args.not_watchable:
        metric = METRICS.get(args.metric or "")
        if metric and args.kind and metric.applies != args.kind:
            raise Refused(f"{args.metric} is a {metric.applies} metric; {prefix} is a {args.kind}")
    validate(wire, "the new tripwire")
    wires.append(wire)
    save(args.watch, wires)
    print(f"Added {wire.id}: \"{wire.words}\" -> "
          + ("not watchable" if args.not_watchable else
             f"{wire.metric} {wire.test} (baseline {wire.baseline}, {wire.baseline_date})"))
    return 0


def cmd_check(args) -> int:
    wires = load(args.watch)
    if not wires:
        print("Thesis Watchdog: Not available - no tripwires in "
              f"{args.watch.name} yet (say \"watch\" plus a holding to add one)")
        return 1
    spec = json.loads(args.values.read_text(encoding="utf-8"))
    try:
        as_of = date.fromisoformat(spec["as_of"])
    except (KeyError, TypeError, ValueError):
        raise Refused(f"{args.values.name}: 'as_of' must be a YYYY-MM-DD date")
    values = spec.get("values", {})
    results, updated = check(wires, values, as_of, args.theses)
    lines = render(results, updated, as_of)
    if args.watch.suffix.lower() in (".html", ".htm"):
        lines = [ln for ln in lines if not ln.startswith("Subject: ")]  # asked in a chat, not an email
        while not lines[-1]:
            lines.pop()
    stray = sorted(set(values) - {w.id for w in wires})
    if stray:
        lines.insert(len(lines) - lines[-1].startswith("Subject: "), "Values for no tripwire on file (a mistyped ID?): " + ", ".join(stray) + ".")
    print("\n".join(lines))
    if args.email:
        mail = email(results, updated, as_of)
        if stray:
            mail["body"] += ("Values for no tripwire on file (a mistyped ID?): "
                             + ", ".join(stray) + ".\n")
        args.email.write_text(json.dumps(mail, indent=2) + "\n", encoding="utf-8")
    if args.write:
        if args.out:  # a page they attached stays as it is: the new one is a copy
            args.out.mkdir(parents=True, exist_ok=True)
            target = args.out / args.watch.name
            if target.resolve() != args.watch.resolve():
                target.write_bytes(args.watch.read_bytes())
            save(target, updated)
            print(f"Page: {target}")
        else:
            save(args.watch, updated)
    return 0


READ_FROM = {"yearly_sales": "newest annual report", "yearly_profit": "newest annual report", "dividend_per_share": "newest annual report",
             "ter": "newest factsheet or KID", "index": "newest factsheet or KID",
             "fund_status": "issuer's fund page and notices: Open, or what it says about closing or merging"}


def cmd_todo(args) -> int:
    """What to read for each row, and the values file with everything but the figures."""
    wires = [w for w in load(args.watch) if w.state != "not watchable"]
    if not wires:
        print(f"Nothing is being watched in {args.watch.name}.")
        return 1
    values: dict[str, dict[str, str]] = {}
    for w in wires:
        yearly = w.metric in YEARLY
        print(f"{w.id} {w.isin or w.holding}: {w.definition}. Read: {READ_FROM.get(w.metric, METRICS[w.metric].where)}."
              + (f" A report no newer than {w.baseline_date} needs only date and evidence." if yearly else "")
              + (f" Last seen: {w.baseline} ({w.baseline_date})." if w.event else ""))
        unit = METRICS[w.metric].unit
        values[w.id] = {"value": "", **({"before": ""} if yearly else {}), "unit": unit, "definition": w.definition,
                        "date": "", "source": "", "evidence": ""}
    args.out.write_text(json.dumps({"as_of": date.today().isoformat(), "values": values}, indent=1, ensure_ascii=False) + "\n", encoding="utf-8")
    print(f"Fill value{', before' if any('before' in v for v in values.values()) else ''}, date, source and evidence in {args.out}, "
          "leave out what can't be read, then run check.")
    return 0


def cmd_stop(args) -> int:
    """Forget the tapped rows of one instrument. Rows in the user's own words
    stay: that record is theirs, and only they take it out."""
    wires = load(args.watch)
    name = args.holding.upper()
    gone = [w for w in wires if w.tapped and name in (w.holding.upper(), w.isin.upper())]
    if not gone:
        print(f"Nothing to stop: no reason you tapped is watching {name}.")
        return 1
    target = args.watch
    if args.out:
        args.out.mkdir(parents=True, exist_ok=True)
        target = args.out / args.watch.name
        target.write_bytes(args.watch.read_bytes())
    save(target, [w for w in wires if w not in gone])
    print(f"Stopped: {name}, {len(gone)} check{'s' if len(gone) > 1 else ''}. {target}")
    return 0


def cmd_skipped(args) -> int:
    mail = skipped_email(args.reason, date.fromisoformat(args.as_of))
    args.email.write_text(json.dumps(mail, indent=2) + "\n", encoding="utf-8")
    print(f"Subject: {mail['subject']}")
    return 0


def cmd_list(args) -> int:
    wires = load(args.watch)
    if not wires:
        print(f"No tripwires in {args.watch.name}.")
        return 0
    print("\n".join(_table(["ID", "Holding", "Your words", "Check", "Baseline", "State"], [
        [w.id, w.holding, f"\"{w.words}\"", f"{w.metric} {w.test}".strip(),
         f"{w.baseline} ({w.baseline_date})" if w.baseline else "", w.state] for w in wires])))
    return 0


def main(argv: list[str] | None = None) -> int:
    parser = argparse.ArgumentParser(description=__doc__.splitlines()[0])
    sub = parser.add_subparsers(dest="cmd", required=True)

    a = sub.add_parser("add", help="add one tripwire")
    a.add_argument("--watch", type=Path, default=Path("me/watch.md"))
    a.add_argument("--holding", required=True)
    a.add_argument("--isin", default="")
    a.add_argument("--kind", choices=["stock", "fund"], default=None)
    a.add_argument("--origin", default="quick", help="the thesis file, or 'quick'")
    a.add_argument("--words", required=True, help="the user's own words, verbatim")
    a.add_argument("--metric")
    a.add_argument("--definition")
    a.add_argument("--test")
    a.add_argument("--baseline")
    a.add_argument("--baseline-date")
    a.add_argument("--baseline-source")
    a.add_argument("--not-watchable", action="store_true")

    c = sub.add_parser("check", help="compare this run's values with every tripwire")
    c.add_argument("--watch", type=Path, default=Path("me/watch.md"))
    c.add_argument("--values", type=Path, required=True)
    c.add_argument("--theses", type=Path, default=None)
    c.add_argument("--write", action="store_true", help="save the new states to the watch file")
    c.add_argument("--email", type=Path, default=None,
                   help="also write the weekly email (subject + plain-text body) as JSON")

    c.add_argument("--out", type=Path, default=None, help="with --write: a folder for the updated copy of an attached page")

    td = sub.add_parser("todo", help="what to read for every row, and a values file to fill")
    td.add_argument("--watch", type=Path, default=Path("me/watch.md"))
    td.add_argument("--out", type=Path, required=True)

    st = sub.add_parser("stop", help="stop watching what a tapped reason set up")
    st.add_argument("--watch", type=Path, default=Path("me/watch.md"))
    st.add_argument("--holding", required=True)
    st.add_argument("--out", type=Path, default=None, help="a folder for the updated copy of an attached page")

    sk = sub.add_parser("skipped", help="the email for a run that could not reach the files")
    sk.add_argument("--reason", required=True)
    sk.add_argument("--as-of", required=True)
    sk.add_argument("--email", type=Path, required=True)

    li = sub.add_parser("list", help="the tripwires on file")
    li.add_argument("--watch", type=Path, default=Path("me/watch.md"))

    args = parser.parse_args(argv)
    try:
        return {"add": cmd_add, "check": cmd_check, "list": cmd_list, "todo": cmd_todo, "stop": cmd_stop,
                "skipped": cmd_skipped}[args.cmd](args)
    except Refused as exc:
        print(f"Thesis Watchdog: Not available - {exc}")
        return 1


if __name__ == "__main__":
    sys.exit(main())
