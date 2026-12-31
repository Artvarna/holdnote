"""Render a checked Holdnote draft as the report the user reads.

    python3 scripts/render.py draft.md

The draft is the strict RULES.md Part IV output: six sections, checked by
scripts/check_output.py, kept in the run journal, quoted by "show proof".
This script turns it into the chat view, the same way every time, in the
"clean" look (chosen 2026-12-10): one header line with the
mode's icon, the route and the date, the TL;DR in a box with an icon per
label, an icon per section head, figures in bold with ▲/▼ on changes,
every RESULT table under its own heading with
icons for results, real warnings on one line, and a footer with the build,
the sources and the disclaimer. It adds no figure the draft lacks and drops
no table or warning the draft has. RULES.md v17.

A portfolio answer opens as a story instead (``report``): a few short
sentences built only from the draft's own cells, every one of them a
restatement, the tables named at the end and printed on "show the tables":

    python3 scripts/render.py draft.md            # story where it applies
    python3 scripts/render.py --tables draft.md   # every table
"""

from __future__ import annotations

import datetime as dt
import re
import sys
from decimal import Decimal, InvalidOperation
from pathlib import Path

HERE = Path(__file__).resolve().parent
for folder in (HERE, HERE.parent / "tests"):
    if (folder / "contract.py").exists():
        sys.path.insert(0, str(folder))
        break

import contract  # noqa: E402

DISCLAIMER = "Not financial advice · built from public documents; check the originals."

# What the line under the title calls each route (RULES.md Part IV, Mode line)
MODE_LABELS = {
    "Price move": "Why it moved", "Stock brief": "Stock brief", "Stock brief (quick)": "Quick brief",
    "Fund brief (Mode A)": "Fund brief", "Fund brief (Mode A, quick)": "Quick brief",
    "Buffett checklist": "Buffett checklist", "Before you buy": "Before you buy", "Fund overlap": "Fund overlap", "Your answers": "Before you buy", "Market-wide": "Market",
    "Market-wide (week ahead)": "Week ahead",
    "Index construction (Mode B)": "Index construction", "Portfolio (Mode C)": "Portfolio",
    "Demo + Portfolio (Mode C)": "Synthetic portfolio",
    "Any broker + Portfolio (Mode C)": "Portfolio, from your export",
    "Portfolio sync + Portfolio (Mode C)": "Portfolio, from your Trading 212 export",
    "Earnings recap": "Earnings recap", "Head-to-head": "Head-to-head",
    "Fund finder": "Fund finder",
}
# The look (2026-12-10, "clean"). One header line with the mode's icon, the
# answer box, then sections headed by an icon each. Decoration only: no icon
# or bar ever marks one row over another (RULES.md rule 6).
MODE_ICONS = {
    "Why it moved": "🧭", "Stock brief": "📈", "Quick brief": "⚡", "Fund brief": "📘",
    "Buffett checklist": "🎩", "Before you buy": "🛒", "Fund overlap": "🔗", "Market": "🌐", "Index construction": "🧱",
    "Portfolio": "💼", "Week ahead": "🗓️", "Synthetic portfolio": "🧪", "Earnings recap": "📊",
    "Head-to-head": "🆚", "Fund finder": "🔎", "Thesis journal": "📝",
    "Decision Mirror": "🪞", "Thesis Watchdog": "🐕",
}
TLDR_ICONS = {
    "Scorecard": "🎩", "Changed": "🔁", "Red flags": "🚩", "Filters": "🧰", "Position": "📍",
    "Thesis": "📝", "Results": "📊", "Estimates": "🗒️", "Outlook": "🔭", "Overlap": "🔗",
    "Found": "🔎", "TER range": "💸", "Answer": "💬",
}
SECTION_ICONS = {
    "Buffett scorecard": "🎩", "Graham lens": "🔍", "Key numbers": "🔢", "What changed": "🔁",
    "Red flags": "🚩", "Segments": "🧩", "Buffett notes": "📝", "Side by side": "🆚",
    "Overlap": "🔗", "Shared holdings": "🧷", "Countries and sectors": "🌍", "Funds": "📋",
    "Not included": "➖", "Move": "🧭", "Reported reasons": "🗞️", "Dated events": "📅",
    "Management said": "🎙️", "Results": "📊", "Estimates": "🗒️", "Allocation": "⚖️",
    "Holdings": "📦", "Look-through": "🔬", "Hidden bets": "🕵️", "Countries": "🌍",
    "Sectors": "🏭", "Currencies": "💱", "Stocks": "📈", "Thesis": "📝", "Tripwires": "🪤",
    "Trades": "🧾", "Twin": "🪞", "Against estimates": "📐", "Company outlook": "🔭",
    "Share price around the release": "💹", "Four filters": "🧰", "Your position": "📍",
    "Contribution": "🧮", "Cost": "💸", "Price": "🏷️", "You own": "🔗", "Pairs": "🔗", "Your amount": "💶", "Your reason": "📝", "Worth knowing": "👀", "Indexes": "📈", "Rates & FX": "🏦", "Where it stands": "📍", "Backdrop": "🏦", "This week": "📅",
    "After this week": "🗓️", "Bogle lens": "⚓", "Lynch lens": "🔦", "Pre-cutoff ISINs": "🔖",
}
# The summary (2026-12-10): the report shows the answer box and only the
# tables that answer the question; the rest wait behind "show the tables",
# which prints every table from the same draft. Routes not listed show
# their first table. None = every table (already short).
SUMMARY_TABLES = {
    "Stock brief": ["Buffett scorecard"],
    "Quick brief": None,
    "Buffett checklist": ["Four filters", "Your position"],
    "Head-to-head": ["Side by side"],
    "Earnings recap": ["Results"],
    "Why it moved": ["Reported reasons"],
    "Fund finder": ["Funds", "Not included"],
    "Week ahead": None,
    "Market": None,  # a market answer is its tables: Indexes, Sectors, Rates & FX
}
# Routes that answer "which one?": the report says out loud that Holdnote does not pick
NO_PICK_MODES = {"Fund finder", "Head-to-head", "Before you buy", "Your answers"}


def _icon(mode: str) -> str:
    label = MODE_LABELS.get(mode, mode.split(" + ")[0].split(" (")[0]) or "Holdnote"
    return next((v for k, v in MODE_ICONS.items() if label.startswith(k)), "📒")


def _section(name: str) -> str:
    icon = SECTION_ICONS.get(name, "")
    return f"### {icon} {name}" if icon else f"### {name}"


# Tables whose rows are sentences read as a list on a phone: (lead column,
# main column, columns after it). Every cell is kept; only the shape changes.
LIST_TABLES = {
    "Dated events": ("Date", "Event", ["Source"]),
    "Reported reasons": ("Source", "Reason as reported", ["Premise"]),
    "Management said": ("Topic", "Said", ["Speaker", "Source"]),
    "This week": ("Date", "Event", ["Source"]),
    "After this week": ("Date", "Event", ["Source"]),
}
# Calendar lists lead with the weekday, so "Wed 23 Dec" reads at a glance;
# the ISO date stays in the draft and in "show the tables".
WEEKDAY_LISTS = {"This week", "After this week", "Dated events"}
# Cells that are a result against a stated threshold or a status the spec fixes
RESULT_CELLS = {
    "Met": "✅", "Not met": "❌", "Not available": "⚪",
    "New": "🆕 New", "Removed": "➖ Removed", "Reworded": "✏️ Reworded", "None": "—",
    "Reached": "🔴 Reached", "Not reached": "🟢 Not reached", "Not checkable": "⚪ Not checkable",
    "None on file": "— none on file",
}
RESULT_COLUMNS = {"Result", "Status"}
# A Price move's Premise column: whether the fact a source cites is in a
# primary document (references/price-move.md). Never whether it caused the move.
PREMISE_CELLS = {
    "Matches primary source": "✅ Matches primary source",
    "Not in primary sources": "❔ Not in primary sources",
    "Not checkable": "⚪ Not checkable",
}
TYPE_CELLS = {"Filing risk": "📄 Filing", "Thesis": "📝 Thesis"}
# METHOD lines a reader must see even with METHOD hidden (RULES.md Part IV v9)
WARNING_LABELS = ("Conflict", "Source conflict", "Stale", "Stale source", "Fallback", "Fallbacks")
TLDR_LABELS = ("Scorecard:", "Changed:", "Red flags:", "Filters:", "Position:", "Thesis:",
               "Results:", "Estimates:", "Outlook:", "Overlap:",
               "Found:", "TER range:", "Answer:")
# A head-to-head scorecard cell: the result, then the value in brackets
# (references/head-to-head.md). Only the result gets its icon; no side is marked.
_SIDE_RESULT = re.compile(r"^(?P<result>Met|Not met|Not available)(?: \((?P<value>.+)\)|(?P<rest> — .+))?$")


def _field(block: str, name: str) -> str:
    """A CONTEXT field's value, continuation lines joined."""
    lines = block.splitlines()
    for i, line in enumerate(lines):
        if line.strip().startswith(f"{name}:"):
            value = [line.split(":", 1)[1].strip()]
            for nxt in lines[i + 1:]:
                if nxt.startswith((" ", "\t")) and ":" not in nxt.split()[0]:
                    value.append(nxt.strip())
                else:
                    break
            return " ".join(v for v in value if v)
    return ""


def _title(text: str, mode: str) -> str:
    first = next((ln.strip() for ln in text.splitlines() if ln.strip()), "")
    m = re.match(r"^=== (?P<ticker>[^—]+?)\s+—\s+(?P<name>[^·]+?)(?:\s+·.*)?\s*===$", first)
    if m:
        return f"## {m['ticker']} · {m['name']}"
    names = {"Portfolio (Mode C)": "Your portfolio", "Market-wide": "The market",
             "Demo": "Demo portfolio", "Any broker": "Your portfolio",
             "Portfolio sync": "Portfolio update", "Thesis journal": "Thesis journal",
             "Decision Mirror": "Me vs my lazy twin", "Thesis Watchdog": "Thesis Watchdog"}
    if mode == "Demo + Decision Mirror":
        return "## Me vs my lazy twin · demo"
    if mode.split(" + ")[0] == "Market-wide (week ahead)":
        heads = [ln.strip() for ln in text.splitlines() if ln.strip().startswith("Where it stands —")]
        names = [re.sub(r"\s*\([^()]*\)$", "", h.split("—", 1)[1].strip()) for h in heads]
        return f"## {' & '.join(names) or 'The market'} · the week ahead"
    return f"## {names.get(mode.split(' + ')[0], mode or 'Holdnote')}"


def _date_note(sections: dict[str, str]) -> list[str]:
    """A note the draft puts on its date (a demo's frozen snapshot), under the title."""
    note = _field(sections.get("CONTEXT", ""), "Data as of").partition(" · ")[2]
    return [f"*{note}*"] if note else []


def _header(sections: dict[str, str], mode: str, units: bool = True) -> str:
    """The first line: 🔎 **HOLDNOTE** · route · as of · units. A complete run
    needs no badge; only a stop is announced, on the line under it."""
    status = sections.get("STATUS", "").strip()
    context = sections.get("CONTEXT", "")
    asof = _field(context, "Data as of")
    # The units' first clause only. The full field stays in the draft, which
    # "show proof" prints.
    units = (_field(context, "Currency / units") or _field(context, "Currency/units")) if units else ""
    units = units.split(";")[0].split(" · ")[0].strip()
    label = MODE_LABELS.get(mode, mode.split(" + ")[0].split(" (")[0])
    date, _, note = asof.partition(" · ")  # a note on the date gets its own line
    m = re.match(r"^(\d{4}-\d{2}-\d{2})(.*)$", date.strip())
    if m:
        date = _day(m.group(1), year=True) + ("," + m.group(2) if m.group(2).strip() else "")
    bits = [b for b in (f"{_icon(mode)} **HOLDNOTE**", label, date, units) if b]
    line = " · ".join(bits)
    if not status.lower().startswith("complete"):
        stop = f"⛔ **Stopped** · {status.removeprefix('Halted - ').removeprefix('halted - ')}"
        return line + "  \n" + stop
    return line


def _heading(line: str) -> tuple[str, str]:
    """'Sectors (market weights, as of 2026-10-09)' -> ('Sectors', 'market weights, ...')."""
    m = re.match(r"^(?P<name>[^(—]+?)\s*(?:\((?P<sub>.+)\)|—\s*(?P<sub2>.+))?$", line.strip())
    if not m:
        return line.strip(), ""
    return m["name"].strip(), (m["sub"] or m["sub2"] or "").strip()


def _row(cells: list[str]) -> str:
    return "| " + " | ".join(cells) + " |"


SCORECARD_HEADER = ["Check", "Metric", "Value", "Threshold", "Result"]


def _table(lines: list[str]) -> list[str]:
    """A pipe table with result cells as icons; a scorecard folds Check and
    Metric into one column, the way the report design shows it."""
    rows = [[c.strip() for c in ln.strip().strip("|").split("|")] for ln in lines]
    header, body = rows[0], [r for r in rows[1:] if not set("".join(r)) <= set("-: ")]
    if header == SCORECARD_HEADER:
        header = ["Check", "Value", "Bar", "Result"]
        body = [[f"**{r[0]}** · {r[1]}", *r[2:]] if len(r) == 5 else r for r in body]
    head_to_head = len(header) == 4 and header[:2] == ["Check", "Threshold"]
    out_header = ["" if h in RESULT_COLUMNS and h == "Result" else h for h in header]
    out = [_row(out_header), _row(["---"] * len(header))]
    for r in body:
        cells = []
        for i, c in enumerate(r):
            col = header[i] if i < len(header) else ""
            if head_to_head and i >= 2 and _SIDE_RESULT.match(c):
                m = _SIDE_RESULT.match(c)
                # "Not available — reason" keeps its words; an icon alone
                # would leave the reason reading as a sentence fragment.
                rest = f"{m['result']}{m['rest']}" if m["rest"] else ""
                c = " ".join(b for b in (RESULT_CELLS[m["result"]], m["value"] or rest) if b)
            elif col in RESULT_COLUMNS and c in RESULT_CELLS:
                c = RESULT_CELLS[c]
            elif col == "Type" and c in TYPE_CELLS:
                c = TYPE_CELLS[c]
            elif col == "Premise" and c in PREMISE_CELLS:
                c = PREMISE_CELLS[c]
            cells.append(c)
        out.append(_row(cells))
    return out


def _cells(line: str) -> list[str]:
    return [c.strip() for c in line.strip().strip("|").split("|")]


_REF_YEAR = [0]  # the run's year (Data as of); a date in another year prints it
_ISO_DAY = re.compile(r"\b(\d{4})-(\d{2})-(\d{2})\b")


def _day(iso: str, weekday: bool = True, year: bool | None = None) -> str:
    """`2026-09-25` -> `Fri 25 Sep` (the year added when it is not the run's,
    or always with year=True). One date style for every reader view
    (2026-12-21); the draft, "show proof" and "show the tables" keep ISO."""
    import datetime as dt
    try:
        d = dt.date.fromisoformat(iso)
    except ValueError:
        return iso
    show_year = year if year is not None else d.year != _REF_YEAR[0]
    text = f"{d.day} {d:%b}" + (f" {d.year}" if show_year else "")
    return f"{d:%a} {text}" if weekday else text


_HUMAN_DAY = re.compile(r"\b(?:(?:Mon|Tue|Wed|Thu|Fri|Sat|Sun) )?\d{1,2} "
                        r"(?:Jan|Feb|Mar|Apr|May|Jun|Jul|Aug|Sep|Oct|Nov|Dec)\b(?: \d{4})?")


def undated(text: str) -> str:
    """The text with every date taken out, ISO or as the reader views print
    it, so tests can compare figures without counting a day as one."""
    return _HUMAN_DAY.sub(" ", _ISO_DAY.sub(" ", text))


def _days_in(text: str) -> str:
    """Every ISO date in a line of prose as `Fri 25 Sep`."""
    return _ISO_DAY.sub(lambda m: _day(m.group(0)), text)


def _weekday(cell: str) -> str:
    """`2026-12-23` -> `Wed 23 Dec`; a range keeps both ends; anything else as is."""
    import datetime as dt

    def one(iso: str) -> str:
        try:
            d = dt.date.fromisoformat(iso)
        except ValueError:
            return iso
        return f"{d:%a} {d.day} {d:%b}" + ("" if d.year == _REF_YEAR[0] else f" {d.year}")

    # A date with something after it (a time) keeps the rest: `2026-12-23
    # 08:30 ET` -> `Wed 23 Dec · 08:30 ET`, so every row reads the same way.
    m = re.match(r"^(\d{4}-\d{2}-\d{2}(?:\s+to\s+\d{4}-\d{2}-\d{2})?)\s+(?!to\s)(\S.*)$", cell.strip())
    if m:
        return f"{_weekday(m.group(1))} · {m.group(2)}"
    parts = re.split(r"\s+to\s+", cell.strip())
    if not all(re.fullmatch(r"\d{4}-\d{2}-\d{2}", p) for p in parts):
        return cell
    if len(parts) == 2 and parts[0][:7] == parts[1][:7]:  # same month: Tue 26 – Wed 27 Jan
        a, b = dt.date.fromisoformat(parts[0]), one(parts[1])
        return f"{a:%a} {a.day} – {b}"
    return " – ".join(one(p) for p in parts)


def _compact(lines: list[str]) -> list[str]:
    """A table without the columns that say nothing: every cell empty or a
    dash, or a Group column with one group. Summary view only; "show the
    tables" prints every column (2026-12-21)."""
    rows = [_cells(ln) for ln in lines]
    header, body = rows[0], [r for r in rows[1:] if not set("".join(r)) <= set("-: ")]
    keep = []
    for i, h in enumerate(header):
        cells = [r[i] if i < len(r) else "" for r in body]
        named = [c for r, c in zip(body, cells) if not any(x.lower() == "total" for x in r)]
        if all(c in ("", "-", "—") for c in cells):
            continue
        if h == "Group" and len({c for c in named if c}) <= 1:
            continue
        keep.append(i)
    if len(keep) == len(header):
        return lines
    pick = lambda r: [r[i] if i < len(r) else "" for i in keep]  # noqa: E731
    return [_row(pick(header)), _row(["---"] * len(keep))] + [_row(pick(r)) for r in body]


AS_OF_TABLES = {"Indexes", "Sectors", "Rates & FX", "Performance", "Move", "Backdrop"}
_AS_OF_CELL = re.compile(r"\|\s*(\d{4}-\d{2}-\d{2})\s*(?:\(([^()|]+)\))?\s*(?=\|)")


def _as_of_cells(line: str) -> str:
    """`| 2026-09-25 (NYSE close) |` -> `| Fri 25 Sep · NYSE close |`;
    a bare date -> `| Fri 25 Sep |`."""
    def one(m: re.Match) -> str:
        where = f" · {m.group(2).strip()}" if m.group(2) else ""
        return f"| {_day(m.group(1))}{where} "
    return _AS_OF_CELL.sub(one, line)


def _short_dates(line: str) -> str:
    """`7,066.17 (2026-12-11)` -> `7,066.17 (11 Dec)`; the year only when it is not the run's."""
    import datetime as dt

    def one(m: re.Match) -> str:
        d = dt.date.fromisoformat(m.group(1))
        return f"({d.day} {d:%b}" + ("" if d.year == _REF_YEAR[0] else f" {d.year}") + ")"
    return re.sub(r"\((\d{4}-\d{2}-\d{2})\)", one, line)


def _as_list(name: str, lines: list[str]) -> list[str]:
    """A sentence table as a list: **lead** · main — *the rest*. Every cell
    is kept except an About column that says the same thing on every row."""
    lead, main, rest = LIST_TABLES[name]
    header, body = _cells(lines[0]), [_cells(ln) for ln in lines[1:]]
    body = [r for r in body if not set("".join(r)) <= set("-: ")]
    col = {h: i for i, h in enumerate(header)}
    abouts = {r[col["About"]] for r in body} if "About" in col else set()
    out = []
    for r in body:
        get = lambda h: r[col[h]] if h in col and col[h] < len(r) else ""  # noqa: E731
        first = get(lead)
        if name in WEEKDAY_LISTS:
            first = _weekday(first)
        bits = [f"**{first}**"] if first not in ("", "—") else []
        if len(abouts) > 1:
            bits.append(get("About"))
        if name == "Reported reasons" and get("Published") not in ("", "—"):
            bits.append(_days_in(get("Published")))
        head = " · ".join(bits)
        tail = [PREMISE_CELLS.get(get(h), get(h)) for h in rest if get(h) not in ("", "—")]
        text = get(main)
        line = f"- {head} — {text}" if head else f"- {text}"
        if tail:
            line += " · *" + " · ".join(tail) + "*"
        out.append(line)
    return out


# The fund finder's Funds table has eleven columns: on a phone each row is a
# card instead (references/fund-finder.md -> How it reads). Every cell is
# kept, in the table's order; "show the tables" prints the table itself.
FINDER_COLUMNS = ["Issuer", "Fund", "ISIN"]


_SHORT = {"Not comparable — swap-based": "not comparable (swap)",
          "Not applicable — no dividend income": "n/a (no dividends)"}


def _short(cell: str) -> str:
    """A card's cell: the value, or `n/a` — the reason is in the table view."""
    if cell in _SHORT:
        return _SHORT[cell]
    return "n/a" if cell.startswith("Not available") or cell in ("", "—") else cell


BAR = 15  # cells in a fee bar: the highest TER in the table fills it


def _bar(value: str, top: Decimal, size: int = BAR) -> str:
    """▰▰▰▱▱ for a TER, scaled to the table's highest. Length only: no colour,
    no mark, and the rows keep the table's order (RULES.md rule 6)."""
    try:
        v = Decimal(value.rstrip("%"))
    except InvalidOperation:
        return ""
    if top <= 0:
        return ""
    full = max(1, int((v / top * size).to_integral_value())) if v > 0 else 0
    return "▰" * full + "▱" * (size - full)


def _per_class(rows: list[list[str]], get, h: str, show=_short) -> str:
    """One value when every share class prints the same, else each with its class."""
    vals = [(show(get(r, h)), get(r, "Class")) for r in rows]
    if len({v for v, _ in vals}) == 1:
        return vals[0][0]
    return " · ".join(f"{c}: {v}" for v, c in vals)


def _fund_table(lines: list[str]) -> list[str]:
    """The fund finder's Funds table, compact: one row per fund with its fee
    (and a bar scaled to the highest fee), tracking and dividend withholding;
    a legend; any gap's reason; then each fund's ISINs by share class.
    Domicile, size and the rest stay in "show the tables". Funds keep the
    table's order: issuer, fund, ISIN (RULES.md rule 6)."""
    header, body = _cells(lines[0]), [_cells(ln) for ln in lines[1:]]
    body = [r for r in body if not set("".join(r)) <= set("-: ")]
    col = {h: i for i, h in enumerate(header)}
    get = lambda r, h: r[col[h]] if h in col and col[h] < len(r) else ""  # noqa: E731
    if body and get(body[0], "Issuer") == "None":
        return ["- None found"]
    tracking = next((h for h in header if h.startswith("Tracking difference")), "")
    year = tracking.removeprefix("Tracking difference").strip()
    ters = []
    for r in body:
        try:
            ters.append(Decimal(get(r, "TER").rstrip("%")))
        except InvalidOperation:
            pass
    top = max(ters) if ters else Decimal(0)
    groups: list[list[list[str]]] = []
    for r in body:
        if groups and (get(groups[-1][0], "Issuer"), get(groups[-1][0], "Fund")) == (get(r, "Issuer"), get(r, "Fund")):
            groups[-1].append(r)
        else:
            groups.append([r])
    # Every fund tracks the same index, so when each name is "issuer + one
    # shared rest" the issuer alone names it.
    rests = {get(g[0], "Fund")[len(get(g[0], "Issuer")):].strip()
             for g in groups if get(g[0], "Fund").lower().startswith(get(g[0], "Issuer").lower())}
    by_issuer = len(rests) == 1 and all(
        get(g[0], "Fund").lower().startswith(get(g[0], "Issuer").lower()) for g in groups)
    issuers = [get(g[0], "Issuer") for g in groups]
    by_issuer = by_issuer and len(set(issuers)) == len(issuers)

    def name(g):
        f, i = get(g[0], "Fund"), get(g[0], "Issuer")
        if by_issuer:
            return i
        return f if f.lower().startswith(i.lower()) else f"{i} · {f}"

    def cell(raw: str, kind: str) -> tuple[str, str]:
        """(what the table shows, the reason behind a — if any)."""
        if raw == "Not comparable — swap-based":
            return "swap", ""
        if raw == "Not applicable — no dividend income":
            return "no dividends", ""
        if raw.startswith("Not available"):
            why = raw.removeprefix("Not available").lstrip(" —")
            return ("new", "") if why.startswith("launched") else ("—", why or "not available")
        if kind == "td" and raw.endswith("pp"):
            return raw[:-2] + " pts", ""
        if kind == "wht":
            return raw.split(" (FY")[0], ""
        return raw, ""

    rows, gaps, used_new = [], [], False
    for g in groups:
        out_cells = [f"**{name(g)}**"]
        ter = _per_class(g, get, "TER")
        bar = _bar(ter, top, 5) if " (" not in ter and ": " not in ter else ""
        out_cells.append(f"{bar} {ter}".strip())
        for h, kind, label in ((tracking, "td", f"tracking {year}"),
                               ("Dividend withholding", "wht", "div. tax")):
            vals = [(cell(get(r, h), kind), get(r, "Class")) for r in g]
            if len({v for (v, _), _ in vals}) == 1:
                (shown, why), _ = vals[0]
            else:
                shown = " · ".join(f"{c} {v}" for (v, _), c in vals)
                why = "; ".join(f"{c}: {w}" for (_, w), c in vals if w)
            used_new = used_new or "new" in shown.split()
            if why:
                gaps.append(f"{name(g)} {label}: {why}")
            out_cells.append(shown)
        rows.append(out_cells)
    out = [_row(["Fund", "💸 Fee", f"🎯 vs index {year}", "🧾 Div. tax"]), _row(["---"] * 4)]
    out += [_row(r) for r in rows]
    legend = ["💸 yearly fee", f"🎯 {year} gap to the index, after costs",
              "🧾 dividends lost to foreign tax"]
    if used_new:
        legend.append("new = too new to measure")
    out += ["", "*" + " · ".join(legend) + "*" + ("  " if gaps else "")]
    if gaps:
        out.append("*— " + " · ".join(gaps) + "*")
    out += ["", "**🔖 ISINs**", ""]
    for g in groups:
        out.append(f"- {name(g)} · " + " · ".join(f"{get(r, 'Class')} `{get(r, 'ISIN')}`" for r in g))
    return out


# How a reason left a candidate out, in a word or two (the compact view).
_LEFT_OUT = (("Different index", "on another index"), ("Hedged", "hedged"),
             ("Not UCITS", "not UCITS"), ("Not exchange-traded", "not exchange-traded"),
             ("Closing or merging", "closing or merging"), ("Not confirmed", "not confirmed"),
             ("Not briefed this run", 'not checked yet, say "continue"'))


def _left_out(lines: list[str]) -> list[str]:
    """The finder's Not included table as one line of counts by reason."""
    header, body = _cells(lines[0]), [_cells(ln) for ln in lines[1:]]
    body = [r for r in body if not set("".join(r)) <= set("-: ")]
    ri = header.index("Reason") if "Reason" in header else len(header) - 1
    counts: dict[str, int] = {}
    for r in body:
        reason = r[ri] if ri < len(r) else ""
        if reason in ("", "—", "None") or r[0] == "None":
            continue
        word = next((w for k, w in _LEFT_OUT if reason.startswith(k)), reason)
        counts[word] = counts.get(word, 0) + 1
    if not counts:
        return ["*none*"]
    later = 'not checked yet, say "continue"'  # the one with an action goes last
    counts = dict(sorted(counts.items(), key=lambda kv: kv[0] == later))
    return [" · ".join(f"{n} {w}" for w, n in counts.items())
            + ' · names in **"show the tables"**']


def _result(result: str, cards: bool = True, finder: bool = False,
            keep: list[str] | None = None, hidden: list[str] | None = None) -> list[str]:
    """Every RESULT table under its heading; with `keep`, only those named
    (the first one when `keep` is empty), the rest counted in `hidden`."""
    shown = 0
    lines = result.splitlines()
    out: list[str] = []
    tldr: list[str] = []
    i = 0
    while i < len(lines):
        line = lines[i].strip()
        nxt = lines[i + 1].strip() if i + 1 < len(lines) else ""
        if not line or line.startswith("Mode:"):
            i += 1
            continue
        if line.startswith(TLDR_LABELS) and not nxt.startswith("|"):
            label, rest = line.split(":", 1)
            icon = TLDR_ICONS.get(label.strip(), "▸")
            tldr.append(f"> {icon} **{label}** {_days_in(rest.strip())}")
            i += 1
            continue
        if nxt.startswith("|"):
            name, sub = _heading(line)
            if keep is not None and not (name in keep or (not keep and shown == 0)):
                j = i + 1
                while j < len(lines) and lines[j].strip().startswith("|"):
                    j += 1
                if hidden is not None:
                    hidden.append(name)
                i = j
                continue
            shown += 1
            out += ["", _section(name)]
            compact = cards and _cells(nxt)[:3] == FINDER_COLUMNS or (cards and name == "Not included")
            if sub and not compact:  # the compact view says it already
                sub = _days_in(sub)
                out.append(f"*{sub[0].upper() + sub[1:]}*")
            out.append("")
            j = i + 1
            block = []
            while j < len(lines) and lines[j].strip().startswith("|"):
                block.append(lines[j])
                j += 1
            if cards and name == "Funds" and _cells(block[0])[:3] == FINDER_COLUMNS:
                out += _fund_table(block)
            elif cards and name == "Not included" and finder:
                out += _left_out(block)
            elif name in LIST_TABLES:
                out += _as_list(name, block)
            elif name == "Where it stands":
                out += _table([_short_dates(b) for b in block])
            elif name == "Allocation" and cards:
                out += _table(_compact(block))
            elif name in AS_OF_TABLES:
                out += _table([_as_of_cells(b) for b in block])
            else:
                out += _table(block)
            i = j
            continue
        if nxt == "none":  # a heading with nothing under it, as the spec prints it
            name, sub = _heading(line)
            if keep is not None and name not in keep:
                i += 2
                continue
            out += ["", _section(name), "", "*none*"]
            i += 2
            continue
        out += ["", line]
        i += 1
    if tldr:
        # two trailing spaces keep the box's lines apart
        out = ["", *[t + "  " for t in tldr[:-1]], tldr[-1], *out]
    return out


def _warnings(method: str) -> list[str]:
    found = []
    for raw in method.splitlines():
        line = raw.strip()
        label = line.split(":", 1)[0]
        lower = line.lower()
        value = line.split(":", 1)[1].strip().lower() if ":" in line else ""
        if value in ("none", "none.", "-", "—"):
            continue  # "Conflict: none" is the absence of a warning, not one
        single = (label == "Confirmation" and ("one source" in lower or "single source" in lower)
                  and "not needed" not in lower)
        if label in WARNING_LABELS or single or (label == "Self-check" and "not run" in lower) \
                or ("stale" in lower and label not in ("Build", "Tables")):
            label, _, value = line.partition(":")
            found.append(f"**{label.strip()}:** {' '.join(value.split())}")
    return found[:3]


def _next(method: str) -> str:
    m = re.search(r"^\s*Next:\s*(.+)$", method, re.MULTILINE)
    return m.group(1).strip() if m else ""


def _holdings_file(method: str) -> list[str]:
    """The handed-over holdings file (references/any-broker.md -> Hand it
    over) as a two-line card: what it is and the file, then what to do.

        > 🗂️ **Your holdings, saved** · `holdnote-holdings-2026-12-21.csv`
        > Attach it next time instead of your broker export.

    Two files, `<page>.html and <sheet>.csv`, get a line each, so the user
    sees what the choice is.
    """
    m = re.search(r"^\s*Holdings file:\s*(.+)$", method, re.MULTILINE)
    if not m:
        return []
    name, _, rest = m.group(1).strip().partition(" — ")
    rest = rest.strip().rstrip(".")
    both = re.fullmatch(r"(\S+\.html) and (\S+\.csv)", name.strip())
    if both:
        lines = ["> 🗂️ **Your holdings, saved two ways**",
                 f"> **Holdnote file** · `{both[1]}` · open it to see your portfolio",
                 f"> **Spreadsheet** · `{both[2]}` · opens in Excel"]
        if rest:
            lines.append(f"> {rest[0].upper()}{rest[1:]}.")
        return [ln + "  " for ln in lines[:-1]] + lines[-1:]
    head = f"> 🗂️ **Your holdings, saved** · `{name.strip()}`"
    if not rest:
        return [head]
    return [head + "  ", f"> {rest[0].upper()}{rest[1:]}."]


# The welcome (references/welcome.md): what a new user could try next, less
# whatever they just did. The words live here, so every answer says the same.
WELCOME = {
    "buy": "**Thinking of buying something?** Say \"I'm thinking of buying CSPX\"",
    "own": "**See what you own:** attach your broker's export or a screenshot",
    "brief": "**Check a stock or fund:** say \"quick brief on NVDA\"",
    "thesis": "**Note why you bought something:** say \"write a thesis for VWCE\"",
    "demo": "**See an example:** say \"show me a demo\"",
}


def _welcome(sections: dict[str, str], mode: str) -> list[str]:
    """METHOD's `Welcome: new user` line as a short card, on a completed answer."""
    if not re.search(r"^\s*Welcome:\s*new user\s*$", sections.get("METHOD", ""), re.MULTILINE):
        return []
    if not sections.get("STATUS", "").strip().lower().startswith("complete"):
        return []
    parts = [p.split(" (")[0] for p in mode.split(" + ")]
    if "Demo" in parts:
        return []  # the demo ends on its own invitation
    if {"Portfolio", "Any broker", "Portfolio sync"} & set(parts):
        keys = ["buy", "thesis"]
    elif {"Fund brief", "Stock brief"} & set(parts):
        keys = ["own", "demo"]
    elif "Before you buy" in parts:
        keys = ["own", "demo"]
    else:
        keys = ["buy", "own", "demo"]
    rows = ["👋 **New to Holdnote? Try one of these next**"] + [WELCOME[k] for k in keys]
    return [f"> {r}  " for r in rows[:-1]] + [f"> {rows[-1]}"]


def _line(result: str, label: str) -> str:
    return next((ln.strip().removeprefix(label).strip() for ln in result.splitlines() if ln.strip().startswith(label)), "")


def _kept(method: str) -> list[str]:
    """The page to keep (references/before-you-buy.md -> Part 4), as a card."""
    m = re.search(r"^\s*Page:\s*(holdnote-before-[A-Z0-9-]+\.html)\b", method, re.MULTILINE)
    return ["", f"> 🗂️ **Your page to keep** · `{m[1]}`  ", "> Attach it next time and Holdnote asks less."] if m else []


def _watching(method: str) -> list[str]:
    """What a tapped reason set up. Nothing runs by itself, so it says when it is read."""
    m = re.search(r"^\s*Watching:\s*" + contract.WATCHING + r"\s*$", method, re.MULTILINE)
    if not m:
        return []
    when = "Attach that page and ask" if m["where"] == "page" else "Ask"
    fell = " It's already lower than the year before." if m["fell"] else ""
    return ["", f"> 👁️ **Watching** · {m['what']}.{fell}  ", f"> {when} \"anything changed?\" any time. Say \"don't watch\" to stop."]


def _span(first: str, last: str) -> str:
    """'19 to 22 Dec', '30 Nov to 21 Dec', or the one day."""
    a, b = _day(first, weekday=False), _day(last, weekday=False)
    if a == b:
        return a
    return f"{a.split()[0]} to {b}" if a.split()[1:] == b.split()[1:] else f"{a} to {b}"


def _footer(sections: dict[str, str], short: bool = False) -> str:
    """Build, sources, "show proof". `short`, for the few-line answers: the
    dates as a reader says them, and stale or unverified only when there are any."""
    build = re.search(r"^\s*Build:\s*(.+)$", sections.get("METHOD", ""), re.MULTILINE)
    body = [ln.strip() for ln in sections.get("SOURCES", "").splitlines() if ln.strip()]
    summary = next((ln for ln in body if re.match(r"^\d+ documents? · ", ln)), "")
    if summary:
        sources = summary.split(' · full list on')[0]
        if short:
            sources = re.sub(r" · 0 (?:stale|unverified)\b", "", sources)
            sources = re.sub(r" · published (\S+) to (\S+)", lambda m: ", " + _span(m[1], m[2]), sources)
    elif any(ln.startswith("SOURCES: export only") for ln in body):
        sources = "your export only"
    else:
        rows = [ln for ln in body if ln.startswith("|")][2:] or [ln for ln in body if ln.startswith("- ")]
        sources = _count(len(rows), "source") if rows else "no sources"
    parts = [f"Build {build.group(1).strip()}" if build else "", sources, '**"show proof"** for the working']
    if short:
        parts = [*parts[1:], parts[0]]
    return "*" + " · ".join(p for p in parts if p) + "*"


def _market_lede(sections: dict[str, str]) -> str:
    """A market answer's headline, restated from its Indexes table in the
    table's order: `> 🌐 S&P 500 +0.50% · Nasdaq Composite +0.60% · ...`,
    then the period. No index is singled out (rule 6)."""
    result = sections.get("RESULT", "")
    rows = contract.result_tables(result).get("Indexes")
    if not rows:
        return ""
    header = contract._table_header(result, "Indexes")
    if "Period %" not in header:
        return ""
    col = header.index("Period %")
    bits = []
    for r in rows:
        name = re.sub(r"\s*\([^()]*\)$", "", r[0])
        cell = r[col] if col < len(r) else ""
        bits.append(f"{name} {cell}%" if contract._SIGNED.match(cell) else f"{name} n/a")
    period = _field(sections.get("CONTEXT", ""), "Latest period")
    tail = f" · *{_days_in(period)}*" if period else ""
    return "> 🌐 " + " · ".join(bits) + tail


def _portfolio_lede(sections: dict[str, str], mode: str) -> str:
    """A portfolio answer's first line when there is no story to tell (no
    look-through ran), restated from the Allocation table in its own order:
    `> 💼 Your €6,968.89 is in 3 holdings: EIMI 19.58% · VWCE 64.87% · ...`."""
    result = sections.get("RESULT", "")
    tables = contract.result_tables(result)
    name = next((k for k in tables if k.split(" (")[0] == "Allocation"), None)
    if not name:
        return ""
    header = contract._table_header(result, name)
    if "Ticker" not in header or "Weight (market)" not in header:
        return ""
    ti, wi = header.index("Ticker"), header.index("Weight (market)")
    vi = next((i for i, h in enumerate(header) if h.startswith("Value (")), None)
    rows = [r for r in tables[name] if len(r) > max(ti, wi)]
    held = [r for r in rows if r[ti].lower() != "total" and r[wi] not in ("", "-", "—")]
    total = next((r for r in rows if r[ti].lower() == "total"), None)
    if not held:
        return ""
    who = "This portfolio" if mode.startswith("Demo") else "Your portfolio"
    money = ""
    if vi is not None and total and total[vi] not in ("", "-", "—"):
        ccy = header[vi][len("Value ("):-1]
        money = _money(total[vi], ccy)
        who = ("This portfolio's " if mode.startswith("Demo") else "Your ") + money
    count = _count(len(held), "holding")
    weights = " · ".join(f"{r[ti]} {r[wi]}%" for r in held)
    asof = re.search(r"as of (\d{4}-\d{2}-\d{2})", name)
    tail = f" · *as of {_day(asof.group(1))}*" if asof else ""
    return f"> 💼 {who} is in {count}: {weights}{tail}"


def _lede(sections: dict[str, str], mode: str) -> str:
    """A Price move's answer in one line, restated from its Move table and
    Latest period: **NVDA -6.61%** · S&P 500 -1.95% · the two closes."""
    if mode.split(" + ")[0] == "Market-wide":
        return _market_lede(sections)
    if "Portfolio (Mode C)" in mode.split(" + "):
        return _portfolio_lede(sections, mode)
    if mode.split(" + ")[0] != "Price move":
        return ""
    result = sections.get("RESULT", "")
    rows = contract.result_tables(result).get("Move")
    if not rows:
        return ""
    header = contract._table_header(result, "Move")
    if "Period %" not in header:
        return ""
    col = header.index("Period %")
    bits = []
    for i, r in enumerate(rows):
        name = r[0].removeprefix("Benchmark: ")
        short = re.search(r"\((?P<t>[A-Z0-9.]+),", name) if i == 0 else None
        label = short["t"] if short else re.sub(r"\s*\(.*\)$", "", name)
        cell = r[col] if col < len(r) else ""
        move = f"{cell}%" if contract._SIGNED.match(cell) else cell
        bits.append(f"**{label} {move}**" if i == 0 else f"{label} {move}")
    period = _field(sections.get("CONTEXT", ""), "Latest period")
    if period:
        bits.append(_days_in(re.sub(r"\s*\(.*\)$", "", period)))
    return " · ".join(bits)


def _missing(context: str) -> str:
    """Partial coverage, stated before the results (rule 9)."""
    missing = _field(context, "Not available")
    if not missing or missing.lower() in ("none", "-", "—"):
        return ""
    return f"*Not available: {missing}*"


# Numbers, bold with arrows (chosen 2026-12-10): every figure in bold; a
# change carries ▲ or ▼ in place of its sign. A figure is a percentage, a pp
# or pts gap, a decimal, a thousands figure, an amount in m/bn/x/million, a
# range of them, or a table cell that is a whole number. Years, dates,
# counts in prose, names (S&P 500, Item 2.02), ISINs and code stay plain.
# The arrows show direction only, never good or bad (RULES.md rule 6), and
# `plain()` reads every value back exactly as a sign and digits.
FIGURE = re.compile(
    r"(?<![\w`.,/−+\-])(?<!Item )(?<!item )"  # 8-K Item 2.02 is a name, not a figure
    r"(?:[−+]|-(?=\d))?[€$£]?"
    r"(?:\d{1,3}(?:,\d{3})+(?:\.\d+)?|\d+\.\d+"
    r"|\d+(?:–\d+)?(?=\s?(?:%|pp|pts|bn\b|m\b|x\b|million\b|billion\b)))"
    r"(?:–\d+(?:\.\d+)?)?"  # a range, 15.2–24.0%, stays one figure
    r"(?:%|pp|bn\b|m\b|x\b)?"
    r"(?![\w`%*]|[.,/]\d|-\d)")  # a full stop or comma after a figure is fine
PLAIN_LINES = ("#", "➡️", "> 🗂️", "🔖", "---", "| ---")
# A table cell that is only a whole number (300, -40), but not a lone year
WHOLE = re.compile(r"(?!(?:19|20)\d\d$)[−+\-]?\d+")
# Table columns whose signed numbers are changes, so they get an arrow
CHANGE_COLUMN = re.compile(r"Change|Difference|QoQ|YoY|Period %|vs ", re.IGNORECASE)  # "Change %" too
MINUS = "−"


def _figure(s: str, after: str = "", change: bool = False, bold: bool = True) -> str:
    """One figure styled: ▲ **20.0%**, ▼ **0.09** pts, **−40**, **1,200**."""
    sign = s[0] if s[:1] in "+−-" else ""
    body = s[len(sign):]
    wrap = (lambda x: f"**{x}**") if bold else (lambda x: x)
    zero = not re.search(r"[1-9]", body)
    if sign and not zero and (change or sign == "+" or body.endswith(("%", "pp"))
                              or after.startswith(" pts")):
        return f"{'▲' if sign == '+' else '▼'} {wrap(body)}"
    return wrap((MINUS if sign and sign in "−-" else sign) + body)


def _style_text(text: str, bold: bool, change: bool = False) -> str:
    return FIGURE.sub(lambda m: _figure(m.group(0), m.string[m.end():], change, bold), text)


def _style(line: str, change_cols: set[int] | None = None) -> str:
    """One line with every figure bold and every change arrowed, outside
    code and without nesting bold inside bold."""
    if line.lstrip().startswith(PLAIN_LINES):
        return line
    if line.startswith("|"):  # a table row: style cell by cell, knowing its column
        cells = line.split("|")
        out = []
        for i, c in enumerate(cells):
            change = bool(change_cols) and i in change_cols
            v = c.strip()
            if WHOLE.fullmatch(v):
                out.append(f" {_figure(v, change=change)} ")
            else:
                out.append(_style_line(c, change))
        return "|".join(out)
    return _style_line(line)


def _style_line(line: str, change: bool = False) -> str:
    code = line.split("`")
    for i in range(0, len(code), 2):  # even parts are outside backticks
        strong = code[i].split("**")
        for j in range(len(strong)):  # odd parts are already bold: arrows only
            strong[j] = _style_text(strong[j], bold=j % 2 == 0, change=change)
        code[i] = "**".join(strong)
    return "`".join(code)


def plain(text: str) -> str:
    """The report with its figures as plain signs and digits again (for
    tests and anything that compares the report with the draft's cells).
    A minus prints as −, whichever dash the draft used."""
    def back(m: re.Match) -> str:
        arrow, inner = m.group(1), m.group(2)
        if not re.fullmatch(r"[−+\-]?[€$£]?\d[\d,.–]*(?:%|pp|bn|m|x)?", inner):
            return m.group(0)
        return ({"▲ ": "+", "▼ ": MINUS}.get(arrow or "", "")) + inner
    text = re.sub(r"(▲ |▼ )?\*\*([^*\n]+?)\*\*", back, text)
    text = re.sub(r"(▲ |▼ )([\d€$£][^\s|*]*)",
                  lambda m: ({"▲ ": "+", "▼ ": MINUS}[m.group(1)] + m.group(2)), text)
    return re.sub(r"(?<![\w\d.,/-])-(?=\d)", MINUS, text)


unmono = plain  # the earlier name, kept for the tests


def _monos(lines: list[str]) -> list[str]:
    out, change_cols = [lines[0]], None
    for k, ln in enumerate(lines[1:], start=1):
        nxt = lines[k + 1] if k + 1 < len(lines) else ""
        if ln.startswith("|") and nxt.startswith("| ---"):  # a header row
            change_cols = {i for i, c in enumerate(ln.split("|")) if CHANGE_COLUMN.search(c)}
            out.append(ln)
            continue
        if not ln.startswith("|"):
            change_cols = None
        out.append(_style(ln, change_cols))
    return out


def render(text: str, cards: bool = True, summary: bool = False) -> str:
    sections = contract.split_sections(text)
    year = re.search(r"\b(\d{4})-\d{2}-\d{2}\b", _field(sections.get("CONTEXT", ""), "Data as of"))
    _REF_YEAR[0] = int(year.group(1)) if year else 0
    result = sections.get("RESULT", "")
    mode = re.search(r"^\s*Mode:\s*(.+)$", result, re.MULTILINE)
    mode = mode.group(1).strip() if mode else ""
    # A finder's compact table puts each unit on its figure and each gap's
    # reason under the table, so the units and "Not available" would repeat.
    finder_cards = cards and mode.split(" + ")[0] == "Fund finder"
    out = [_header(sections, mode, units=not finder_cards), _title(text, mode), *_date_note(sections)]
    lede = _lede(sections, mode)
    if lede:
        out += ["", lede]
    missing = "" if finder_cards else _missing(sections.get("CONTEXT", ""))
    if result.strip():
        label = MODE_LABELS.get(mode, mode.split(" + ")[0].split(" (")[0])
        keep = SUMMARY_TABLES.get(label, []) if summary else None
        hidden: list[str] = []
        body = _result(result, cards, finder=mode.split(" + ")[0] == "Fund finder",
                       keep=keep, hidden=hidden)
        # Gaps go right under the answer box, before the first table (rule 9:
        # still ahead of every result), so the answer is the first thing read.
        if missing:
            at = next((i for i, ln in enumerate(body) if ln.startswith("### ")), len(body))
            while at > 0 and not body[at - 1].strip():
                at -= 1
            body = body[:at] + ["", missing] + body[at:]
        out += body
        if hidden:
            out += ["", f"*{_count(len(hidden), 'more table').capitalize()}"
                        f" · say **\"show the tables\"***"]
    else:
        if missing:
            out += ["", missing]
        out += ["", "Nothing was printed because a check stopped the run; "
                    'say **"show proof"** to see which check and why.']
    warnings = _warnings(sections.get("METHOD", ""))
    if warnings:
        out += ["", "### ⚠️ Check first", ""] + [f"- {w}" for w in warnings]
    if mode.split(" + ")[0] in NO_PICK_MODES:
        out += ["", "🤝 **No pick** — your call"]
    held = _holdings_file(sections.get("METHOD", ""))
    if held:
        out += ["", *held]
    nxt = _next(sections.get("METHOD", ""))
    if nxt:
        out += ["", f"➡️ **Next** · {nxt}"]
    hello = _welcome(sections, mode) if summary else []
    if hello:  # once, with the answer; never again under "show the tables"
        out += ["", *hello]
    out = _monos(out)
    out += ["", "---", _footer(sections) + "  ", f"*{DISCLAIMER}*"]
    return "\n".join(out).rstrip() + "\n"


# --- the story view: a portfolio answer in sentences -------------------------
#
# Chosen 2026-12-03: the tables read like a spreadsheet on a phone. A
# portfolio answer now opens with a few sentences, each built from cells the
# draft prints, exactly as printed: no rounding, no sum of the renderer's own,
# no adjective. The tables stay one phrase away ("show the tables"), rendered
# from the same draft, and the story names every one it does not tell.

HOLDINGS_SHOWN = 6  # holdings named on the By holding line; the rest are in Allocation
STORY_PARTS = {"Portfolio (Mode C)", "Demo", "Any broker", "Portfolio sync"}
NUMBER_WORDS = ["no", "one", "two", "three", "four", "five", "six", "seven", "eight",
                "nine", "ten"]


def _count(n: int, word: str) -> str:
    said = NUMBER_WORDS[n] if 0 <= n < len(NUMBER_WORDS) else f"{n:,}"
    return f"{said} {word}{'' if n == 1 else 's'}"


def _list(items: list[str]) -> str:
    return items[0] if len(items) == 1 else ", ".join(items[:-1]) + " and " + items[-1]


def _money(cell: str, ccy: str) -> str:
    symbol = {"EUR": "€", "USD": "$", "GBP": "£"}.get(ccy, "")
    try:
        whole, _, cents = cell.partition(".")
        shown = f"{int(whole):,}" + (f".{cents}" if cents else "")
    except ValueError:
        return f"{cell} {ccy}".strip()
    return f"{symbol}{shown}" if symbol else f"{shown} {ccy}".strip()


def _top_named(rows: list[list[str]], keep: int) -> list[tuple[str, str]]:
    """The largest named buckets of a Countries or Sectors table, cells as printed."""
    header = rows[0]
    if "Total" not in header:
        return []
    ti = header.index("Total")
    named = []
    for r in rows[1:]:
        if r[0] == "Total" or r[0].startswith(("Other", "Cash and other", "Not looked")) \
                or "not stated" in r[0] or ti >= len(r):
            continue
        try:
            named.append((Decimal(r[ti]), r[0], r[ti]))
        except InvalidOperation:
            continue
    named.sort(key=lambda x: (-x[0], x[1]))
    return [(name, cell) for _, name, cell in named[:keep]]


def _route(label: str, cell: str) -> str:
    return f"{cell}% directly" if label == "Direct" else f"{cell}% through {label.removeprefix('via ')}"


def _clauses(line: str) -> list[str]:
    """Split on semicolons, except those inside brackets: a one-source reason
    can hold several ("(London did not answer; Nasdaq did not answer)")."""
    out, depth, start = [], 0, 0
    for i, ch in enumerate(line):
        if ch == "(":
            depth += 1
        elif ch == ")":
            depth = max(0, depth - 1)
        elif ch == ";" and depth == 0:
            out.append(line[start:i].strip())
            start = i + 1
    return [*out, line[start:].strip()]


def _plain(warning: str) -> str:
    """A METHOD warning as the story prints it: a one-source Confirmation
    keeps only its one-source clause, without the bracketed detail, which
    the table view and "show proof" keep. Every other warning is unchanged."""
    m = re.match(r"^\*\*Confirmation:\*\* (.+)$", warning)
    if not m:
        return warning
    clauses = _clauses(m.group(1))
    single = [_one_source(re.sub(r"\s*\([^)]*\)", "", c).strip()) for c in clauses
              if "one source" in c.lower() or "single source" in c.lower()]
    return f"**One source only:** {'; '.join(single)}." if single else warning


def _and(names: list[str]) -> str:
    return names[0] if len(names) == 1 else ", ".join(names[:-1]) + " and " + names[-1]


def _one_source(clause: str) -> str:
    """`SPYI, SPY5 closes rest on one source, Yahoo Finance` -> `the SPYI and
    SPY5 closes, from Yahoo Finance`; `these closes rest on one source: AAPL,
    MSFT` -> `the AAPL and MSFT closes`. The label already says "one source",
    so the clause names what and where. Anything else is kept as written."""
    m = re.match(r"^(.+?) closes rest on one source, (.+)$", clause)
    if m:
        names = [n.strip() for n in m.group(1).split(",") if n.strip()]
        return f"the {_and(names)} close{'s' if len(names) > 1 else ''}, from {m.group(2)}"
    m = re.match(r"^these closes rest on one source: (.+)$", clause)
    if m:
        names = [n.strip() for n in m.group(1).split(",") if n.strip()]
        return f"the {_and(names)} close{'s' if len(names) > 1 else ''}"
    return clause


def story(text: str) -> str | None:
    """The portfolio answer in sentences, or None where a story does not apply:
    another route, a halt, or a draft without the Look-through to tell."""
    import card  # the card's reader: the same checked draft, the same cells

    sections = contract.split_sections(text)
    result = sections.get("RESULT", "")
    mode = re.search(r"^\s*Mode:\s*(.+)$", result, re.MULTILINE)
    mode = mode.group(1).strip() if mode else ""
    if not set(mode.split(" + ")) <= STORY_PARTS or "Portfolio (Mode C)" not in mode:
        return None
    if not sections.get("STATUS", "").strip().lower().startswith("complete"):
        return None
    try:
        c = card.read(text)
    except card.Missing:
        return None
    t = card.tables(result)
    name = lambda raw: card.short_name(raw)  # noqa: E731
    lines: list[str] = []

    # 1. How much, across how many companies
    alloc = t.get("Allocation") or []
    total = ""
    if alloc:
        h = alloc[0]
        vi = next((i for i, x in enumerate(h) if x.startswith("Value (")), None)
        wi = h.index("Weight (market)") if "Weight (market)" in h else None
        ti = h.index("Ticker") if "Ticker" in h else None
        if vi is not None and wi is not None and ti is not None:
            ccy = h[vi][len("Value ("):-1]
            for r in alloc[1:]:
                if r[ti].lower() == "total" and r[wi] == "100.00":
                    total = _money(r[vi], ccy)
    # Stocks are the Look-through rows with a Direct cell; every other
    # Allocation row is a fund, looked through or not (a fund whose file
    # could not be read is still a fund).
    stocks = c.direct
    funds = len(c.holdings) - stocks if c.holdings else len(c.funds)
    what = _list([x for x in (_count(funds, "fund") if funds else "",
                              _count(stocks, "stock") if stocks > 0 else "") if x])
    if total:
        money = f"This portfolio's {total}" if c.demo else f"Your {total}"
    else:
        money = "This portfolio" if c.demo else "Your portfolio"
    if c.companies:
        lines.append(f"🧺 {money} is spread across **{c.companies:,} companies**, through {what}.")
    else:
        lines.append(f"🧺 {money} is held in {what}.")

    # 2. The biggest company, and every route to it
    if c.rows:
        top, cells, total_pct = c.rows[0]
        routes = [(col, cell) for col, cell in zip(c.columns, cells) if cell not in ("-", "—", "")]
        lead = f"🏢 The biggest company is **{name(top)} at {total_pct:.2f}%**."
        owner = "It is owned" if c.demo else "You own it"
        if len(routes) > 1:
            lead += (f" {owner} {NUMBER_WORDS[len(routes)] if len(routes) < 11 else len(routes)}"
                     f" ways: {_list([_route(col, cell) for col, cell in routes])}.")
        elif routes:
            col, _ = routes[0]
            lead += " All of it directly." if col == "Direct" else \
                f" All of it through {col.removeprefix('via ')}."
        lines.append(lead)
        rest = [f"{name(n)} {v:.2f}%" for n, _, v in c.rows[1:5]]
        if rest:
            first, *more = rest
            n0, v0 = first.rsplit(" ", 1)
            nxt = f"🏙️ Next is **{n0} at {v0}**"
            lines.append(nxt + (f", then {_list(more)}." if more else "."))
        if c.partial:
            lines.append("*" + ("Some funds could not be looked through" if "NOT LOOKED" in
                                c.partial_label else "Read from each fund's top 10 only")
                         + ", so each company's real share is at least this.*")

    # 3. Where and what
    for table, label in (("Countries", "🌍 By country"), ("Sectors", "🏭 By sector")):
        if card._available(t, table):
            top3 = _top_named(t[table], 3)
            if top3:
                (n0, v0), *more = top3
                more_s = f", then {_list([f'{n} {v}%' for n, v in more])}" if more else ""
                lines.append(f"{label}: **{n0} {v0}%**{more_s}.")

    # 4. Overlap between funds, in the spec's own meaning of shared weight
    if c.overlap:
        pair, n, shared = c.overlap
        lines.append(f"🔗 {pair} share {int(n):,} companies, **{shared:.2f}%** of each fund.")

    # 5. Each holding against its target, as the Allocation prints them
    if alloc and c.holdings:
        h = alloc[0]
        gi = h.index("Target") if "Target" in h else None
        ti, wi = h.index("Ticker"), h.index("Weight (market)")
        bits = []
        for r in alloc[1:]:
            if r[ti].lower() == "total" or r[wi] in ("", "-"):
                continue
            target = r[gi] if gi is not None and r[gi] not in ("", "-", "—") else ""
            bits.append(f"{r[ti]} {r[wi]}%" + (f" (target {target}%)" if target else ""))
        if len(bits) > HOLDINGS_SHOWN:
            more = len(bits) - HOLDINGS_SHOWN
            bits = bits[:HOLDINGS_SHOWN] + [f"{more} more in Allocation"]
        if bits:
            lines.append("⚖️ By holding: " + " · ".join(bits) + ".")

    year = re.search(r"\b(\d{4})-\d{2}-\d{2}\b", _field(sections.get("CONTEXT", ""), "Data as of"))
    _REF_YEAR[0] = int(year.group(1)) if year else 0
    sections_out = [_header(sections, mode), _title(text, mode), *_date_note(sections)]
    missing = _missing(sections.get("CONTEXT", ""))
    for line in lines:
        sections_out += ["", line]
    if missing:  # under the answer, as in the table view (2026-12-21)
        sections_out += ["", missing]
    warnings = [_plain(w) for w in _warnings(sections.get("METHOD", ""))]
    if warnings:
        sections_out += [""] + [f"> ⚠️ {w}" + ("  " if i < len(warnings) - 1 else "")
                                for i, w in enumerate(warnings)]
    sections_out += ["", f"*{_count(len(t), 'table').capitalize()} behind this · say **\"show the tables\"***"]
    held = _holdings_file(sections.get("METHOD", ""))
    if held:
        sections_out += ["", *held]
    nxt = _next(sections.get("METHOD", ""))
    if nxt:
        sections_out += ["", f"➡️ **Next** · {nxt}"]
    hello = _welcome(sections, mode)
    if hello:
        sections_out += ["", *hello]
    sections_out = _monos(sections_out)
    sections_out += ["", "---", _footer(sections) + "  ", f"*{DISCLAIMER}*"]
    return "\n".join(sections_out).rstrip() + "\n"


# The side option on every Before you buy answer: the lenses that apply, in
# the order of references/lenses.md. Offered, never run unasked.
INVESTORS = {"Price": ["Buffett", "Graham", "Lynch", "Greenblatt", "Piotroski", "Terry Smith", "Munger"],
             "Cost": ["Buffett", "Bogle"]}


OLD_PRICE_DAYS = 7


def _shared(cell: str, count: str, day: str, asked: str = "", who: str = "") -> str:
    """One overlap row, after its name. Nothing is rounded into 100% or 0%.
    `asked` is the one they are thinking of; without it the row is a pair."""
    date = f" *{_day(day, weekday=False)}*"
    beside = f" with {asked}" if asked else ""
    if cell == "Same one":
        return "that's the one you asked about." if asked else "the same one."
    if cell == "Same fund":
        return "the same fund in another version, for example one that pays dividends out."
    if cell in ("Same company", "Different companies"):
        return f"{cell.lower()}."
    if "ask which" in cell:
        name = cell.split("several match ", 1)[-1].removesuffix(", ask which")
        if name.lower() in (who.lower(), ""):
            return "that could be more than one fund or stock. Which one is it?"
        return f"more than one fund or stock goes by {name}. Which one is it?"
    if " of " in cell:
        share, fund = cell.split(" of ", 1)
        under = share.removeprefix("Under ")
        inside = fund == who or who.endswith(f"({fund}'s numbers)")
        if asked and inside:  # a stock asked about, in a fund they hold
            if under != share:
                return f"{asked} isn't one of its ten biggest companies. If it holds {asked}, that's under {under}.{date}"
            return f"{asked} already makes up {share} of it.{date}"
        if under != share:
            return f"not one of {fund}'s ten biggest companies. If {fund} holds it, that's under {under}.{date}"
        return f"already in {fund}{_twin(fund, asked)} at {share}.{date}"
    pct = float(cell.rstrip("%"))
    if cell == "0%":
        return f"no overlap{beside}, not one company in both.{date}"
    both = f"{count} {'company' if count == '1' else 'companies'} in both.{date}"
    if pct >= 95:
        return f"nearly the same fund, {cell} overlap{beside}, {both}"
    if pct < 1:
        return f"less than 1% overlap{beside}, {both}"
    return f"{cell} overlap{beside}, {both}"


# Rows that say the same thing are one line: five shares held are not five lines
ALIKE = {
    "Different companies": ("a different company.", "different companies."),
    "Nothing to compare": ("no companies in it, so nothing to compare.", "no companies in them, so nothing to compare."),
    "Same index": ("follows the same index{as_asked}, so the two are nearly the same.",
                   "follow the same index{as_asked}, so they are nearly the same."),
    "Not available": ("no overlap numbers for this one yet.", "no overlap numbers for these yet."),
}


def _alike(cell: str) -> str:
    return "Not available" if cell.startswith("Not available") and "ask which" not in cell else cell


def _a(name: str) -> str:
    return "an" + name[2:] if name.startswith("An ") else name  # "You own an S&P 500 ETF"


def _twin(fund: str, asked: str) -> str:
    """SPYL asked about, CSPX's numbers used: said once, beside CSPX's name."""
    return ", which follows the same index," if asked and fund == "CSPX" and asked.split()[0] != "CSPX" else ","


def _in_it(rows: list[list[str]], under: bool, together: str, asked: str) -> str:
    """The stocks they hold beside the fund asked about, on one line."""
    fund = rows[0][1].split(" of ", 1)[1]
    date = f" *{_day(rows[0][3], weekday=False)}*"
    if under:
        most = rows[0][1].split("%", 1)[0].removeprefix("Under ")
        names = _or([f"**{r[0]}**" for r in rows], "and")[:-2] + ":**"
        return f"- 🔗 You own {names} not among {fund}'s ten biggest companies. If {fund} holds them, that's under {most}% each.{date}"
    names = _or([f"**{r[0]}** ({r[1].split(' of ', 1)[0]})" for r in rows], "and")
    return f"- 🔗 You own {names}: already in {fund}{_twin(fund, asked)} **{together.split(' of ', 1)[0]} of it** together.{date}"


def _owned(rows: list[list[str]], asked: str, said: dict[str, str] | None = None) -> list[str]:
    """The You own rows as lines, in the order given."""
    out, done = [], set()
    said = said or {}
    exact = contract.in_the_fund(rows) if asked else []
    under = [r for r in rows if asked and r[1].startswith("Under ") and not contract.takes_a_line(r)]
    for row in rows:
        who, cell, count, day = row
        group = next((g for g in (exact, under) if len(g) > 1 and row in g), None)
        if group:
            if row is group[0]:
                out.append(_in_it(group, group is under, said.get("Together:", ""), asked))
            continue
        kind = _alike(cell)
        if kind in ALIKE:
            if kind not in done:
                done.add(kind)
                names = [f"**{_a(r[0])}**" for r in rows if _alike(r[1]) == kind]
                names[-1] = names[-1][:-2] + ":**"
                words = ALIKE[kind][len(names) > 1].replace("{as_asked}", f" as {asked}" if asked else "")
                out.append(f"- 🔗 You own {_or(names, 'and')} {words}")
            continue
        out.append(f"- 🔗 You own **{_a(who)}:** {_shared(cell, count, day, asked, who)}")
    if said.get("Not shown:"):
        out.append(f"- 🔗 You also own {said['Not shown:']}, not compared here.")
    return out


def overlap(text: str) -> str | None:
    """A Fund overlap answer as sentences, or None for any other draft."""
    sections = contract.split_sections(text)
    result = sections.get("RESULT", "")
    mode = contract._mode_line(result) or ""
    if mode != contract.OVERLAP_MODE or contract.overlap_problems(sections):
        return None
    if not sections.get("STATUS", "").strip().lower().startswith("complete"):
        return None
    year = re.search(r"\b(\d{4})-\d{2}-\d{2}\b", _field(sections.get("CONTEXT", ""), "Data as of"))
    _REF_YEAR[0] = int(year.group(1)) if year else 0
    rows = contract.result_tables(result)["Pairs"]
    out = [_header(sections, mode, units=False), "## How much they overlap", ""]
    for who, cell, count, day in rows:
        plain = ALIKE[_alike(cell)][0].replace("{as_asked}", "") if _alike(cell) in ALIKE else _shared(cell, count, day, who=who)
        out.append(f"- 🔗 **{who}:** {plain}")
    out += ["", "*Overlap: for each company in both funds, the smaller of its two shares, added up.*"]
    nxt = _next(sections.get("METHOD", ""))
    if nxt:
        out += ["", f"➡️ **Next** · {nxt}"]
    out = _monos(out)
    out += ["", "---", _footer(sections, short=True) + "  ", f"*{DISCLAIMER}*"]
    return "\n".join(out).rstrip() + "\n"


def before(text: str) -> str | None:
    """A Before you buy answer as a few lines, or None for any other draft.
    Every figure is a cell of the draft, as printed."""
    sections = contract.split_sections(text)
    result = sections.get("RESULT", "")
    mode = contract._mode_line(result) or ""
    if mode != contract.BEFORE_MODE or contract.before_problems(sections):
        return None
    if not sections.get("STATUS", "").strip().lower().startswith("complete"):
        return None
    year = re.search(r"\b(\d{4})-\d{2}-\d{2}\b", _field(sections.get("CONTEXT", ""), "Data as of"))
    _REF_YEAR[0] = int(year.group(1)) if year else 0
    tables = contract.result_tables(result)
    what = next(ln.strip().removeprefix("What it is:").strip() for ln in result.splitlines()
                if ln.strip().startswith("What it is:"))
    out = [_header(sections, mode, units=False), _title(text, mode), "", what, ""]
    if "Cost" in tables:
        (_, _, fee, pays, read), *others = tables["Cost"]
        line = f"- 💸 **Fee: {fee} a year.**" if fee.endswith("%") else f"- 💸 **Fee:** {fee}."
        line += {"Kept in the fund": " Dividends stay in the fund.", "Paid out": " Dividends are paid out to you."}.get(pays, "")
        if others:  # a few, never "all": the ledger does not hold every fund
            groups = []
            for kind, words in (("Kept in the fund", "dividends kept in"), ("Paid out", "dividends paid out"), ("Not available", "")):
                names = _or([f"{r[0]} {r[2]}" for r in others if r[3] == kind], "and")
                if names:
                    groups.append(names + (f" ({words})" if words else "") + ".")
            line += " Some other funds on the same index: " + " ".join(groups)
        out.append(f"{line} *Checked {_day(min([read, *(r[4] for r in others)]), weekday=False)}*")
    else:
        day = contract._PRICE_DAY.search(sections.get("METHOD", ""))[1]
        asof = re.search(r"\d{4}-\d{2}-\d{2}", _field(sections.get("CONTEXT", ""), "Data as of"))
        old = bool(asof) and (dt.date.fromisoformat(asof[0]) - dt.date.fromisoformat(day)).days > OLD_PRICE_DAYS
        for n, (measure, now, past, _) in enumerate(tables["Price"]):
            if now.startswith("Not available"):
                said = "**No profit in the last 12 months**, so price against profit can't be shown." \
                    if "no profit" in now else f"**{measure}:** not available."
            elif measure == "Price to earnings":
                said = f"**The price is {now.removesuffix('x')} times yearly profit** (P/E)."
            elif now == "0%":
                said = "**No dividend for the last year.**"
            else:
                said = f"**Dividend: {now} a year.**"
            tail = f" Before: {past}." if not past.startswith("Not available") else " Its past isn't available."
            dated = f" *Price of {_day(day, weekday=False)}{', the newest found' if old else ''}*" if n == 0 else ""
            out.append(f"- {'🏷️' if measure == 'Price to earnings' else '💸'} {said}{tail}{dated}")
    out += _owned(tables.get("You own", []), _title(text, mode)[3:].split(" · ")[0], contract.own_lines(result))
    owned_on = _line(result, "Owned as of:")
    for fact, source, day in tables["Worth knowing"]:
        out.append(f"- 👀 {fact.rstrip('.')}. *{source}, {_day(day, weekday=False)}*")
    missing = _missing(sections.get("CONTEXT", ""))
    if missing:
        out += ["", missing]
    warnings = _warnings(sections.get("METHOD", ""))
    if warnings:
        out += [""] + [f"> ⚠️ {w}" + ("  " if i < len(warnings) - 1 else "") for i, w in enumerate(warnings)]
    if owned_on:
        when = "earlier today" if owned_on == _field(sections.get("CONTEXT", ""), "Data as of")[:10] else _day(owned_on, weekday=False)
        out += ["", f"*What you own is from {when}. Tell me what changed and I'll use that.*"]
    who = INVESTORS["Cost" if "Cost" in tables else "Price"]
    out += ["", "🤝 **No pick** — your call", "", f"🎩 **Investor check** · say \"check it like {who[0]}\" (or {_or(who[1:])})"]
    nxt = _next(sections.get("METHOD", ""))
    if nxt:
        out += ["", f"➡️ **Next** · {nxt}"]
    hello = _welcome(sections, mode)
    if hello:
        out += ["", *hello]
    out = _monos(out)
    out += ["", "---", _footer(sections, short=True) + "  ", f"*{DISCLAIMER}*"]
    return "\n".join(out).rstrip() + "\n"


def _amount(said: str, rows: list[list[str]]) -> str:
    """'€500: the fee is €0.35 a year. €39 goes into Apple, €27 into Microsoft.'"""
    each = re.sub(r" a (?:week|month|year)$", "", said)
    monthly = each != said
    by = {r[0]: r for r in rows}
    out, dates = [], []
    if "Put in over a year" in by:
        out.append(f"**{by['Put in over a year'][1]}** over a year.")
    if "Fee a year" in by:
        r = by["Fee a year"]
        out.append(f"{'The' if out else 'the'} fund's fee is {r[1]} a year{f' on each {each}' if monthly else ''}.")
        dates.append(f"fee {_day(r[3], weekday=False)}")
    into = [r for r in rows if r[0].startswith("Into ")]
    if into:
        parts = [f"**{r[1]}** {'goes ' if n == 0 else ''}into {r[0].removeprefix('Into ')}" for n, r in enumerate(into)]
        said_so = (f"Of each {each}, " if monthly else "") + _or(parts, "and") + "."
        out.append(re.sub(r"^\W*[a-z]", lambda m: m[0].upper(), said_so))
        dates.append(f"companies {_day(into[0][3], weekday=False)}")
    if "Shares" in by:
        _, count, came, day = by["Shares"]
        close, _, rate = came.split(" at ", 1)[1].partition(", ")
        n = float(count.replace(",", ""))
        many = "exactly 1 share" if n == 1 else f"about {count} shares" if n > 1 else f"less than one share, about {count} of it"
        out.append(f"{'Each ' + each + ' is ' if monthly else ''}{many} at {close}.")
        rate = re.sub(r" on (\d{4}-\d{2}-\d{2})$", lambda m: f" on {_day(m[1], weekday=False)}", rate)
        dates.append(f"price {_day(day, weekday=False)}" + (f", {rate}" if rate else ""))
    if "Last year's dividends" in by:
        paid = by["Last year's dividends"][1]
        out.append(f"Last year's dividends on that many: {paid}.")
    return f"**{said}:** {' '.join(out)} *{dates[0][0].upper()}{'; '.join(dates)[1:]}*"


def answers(text: str) -> str | None:
    """The reply to the three questions as one line per answer, or None."""
    sections = contract.split_sections(text)
    result = sections.get("RESULT", "")
    mode = contract._mode_line(result) or ""
    if mode != contract.ANSWERS_MODE or contract.answers_problems(sections):
        return None
    if not sections.get("STATUS", "").strip().lower().startswith("complete"):
        return None
    year = re.search(r"\b(\d{4})-\d{2}-\d{2}\b", _field(sections.get("CONTEXT", ""), "Data as of"))
    _REF_YEAR[0] = int(year.group(1)) if year else 0
    tables = contract.result_tables(result)
    asked = _title(text, mode)[3:].split(" · ")[0]
    out = [_header(sections, mode, units=False), f"## {asked} · your answers", ""]
    out += _owned(tables.get("You own", []), asked, contract.own_lines(result))
    said_on = _line(result, "Said on:")
    line = next((ln.strip() for ln in result.splitlines() if ln.strip().startswith("Amount:")), "")
    wrote = re.search(r'"(.+)"\)$', line)
    if "Your amount" in tables:
        said = contract._AMOUNT_LINE.fullmatch(line)
        leva = f"{said['leva']} leva is {said['sum']} at the fixed rate. " if said["leva"] else ""
        out.append(f"- 💶 {leva}{_amount(said['sum'] + (said['every'] or ''), tables['Your amount'])}")
    elif "not suggested" in line:
        out.append("- 💶 **How much:** that's yours to decide, Holdnote never suggests an amount. Give one and it does the sums.")
    elif wrote:
        out.append(f"- 💶 **How much:** I couldn't read one amount of money from \"{wrote[1]}\". Write it like \"500\" and I'll do the sums.")
    today = _field(sections.get("CONTEXT", ""), "Data as of")[:10]
    you = "You said" if not said_on else "Earlier today you said" if said_on == today else f"On {_day(said_on, weekday=False)} you said"
    for why, shows, now, source, day in tables.get("Your reason", []):
        why = why.replace("*", "\\*")  # their words, never a mark
        if shows == "-":
            out.append(f"- 📝 **{you}** \u201c{why}\u201d")
        else:
            what = "" if shows == "What a document shows" else f"{shows}: "
            out.append(f"- 📝 **{you} \u201c{why}\u201d.** {what}{now.rstrip('.')}. *{source}, {_day(day, weekday=False)}*")
    missing = _missing(sections.get("CONTEXT", ""))
    if missing:
        out += ["", missing]
    warnings = _warnings(sections.get("METHOD", ""))
    if warnings:
        out += [""] + [f"> ⚠️ {w}" + ("  " if i < len(warnings) - 1 else "") for i, w in enumerate(warnings)]
    if "Your amount" in tables:
        out += ["", "*Before your broker's own costs and any tax.*"]
    out += _kept(sections.get("METHOD", ""))
    out += _watching(sections.get("METHOD", ""))
    nxt = _next(sections.get("METHOD", ""))
    if nxt:
        out += ["", f"➡️ **Next** · {nxt}"]
    out = _monos(out)
    out += ["", "---", _footer(sections, short=True) + "  ", f"*{DISCLAIMER}*"]
    return "\n".join(out).rstrip() + "\n"


def _or(names: list[str], word: str = "or") -> str:
    return "".join(names) if len(names) < 2 else ", ".join(names[:-1]) + f" {word} " + names[-1]


def report(text: str, tables: bool = False) -> str:
    """What the user reads: the story where one applies, else the summary;
    with `tables`, every table in full."""
    if not tables:
        told = before(text) or answers(text) or overlap(text) or story(text)
        if told:
            return told
    return render(text, cards=not tables, summary=not tables)


def main(argv: list[str]) -> int:
    args = [a for a in argv[1:] if a != "--tables"]
    if len(args) != 1 or args[0] in ("-h", "--help"):
        print("usage: python3 scripts/render.py [--tables] <draft file>")
        return 2
    path = Path(args[0])
    if not path.is_file():
        print(f"no such file: {path} (write the draft first, then render it)")
        return 2
    print(report(path.read_text(encoding="utf-8"), tables="--tables" in argv), end="")
    return 0


if __name__ == "__main__":
    sys.exit(main(sys.argv))
