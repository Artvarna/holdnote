"""Render a checked Holdnote draft as the report the user reads.

    python3 scripts/render.py draft.md

The draft is the strict RULES.md Part IV output: six sections, checked by
scripts/check_output.py, kept in the run journal, quoted by "show proof".
This script turns it into the chat view, the same way every time, in the
"Ledger + icons" look (chosen 2026-12-10): a HOLDNOTE masthead with the
mode's icon, one status line, the TL;DR in a box with an icon per label,
ruled section heads (▌), figures in monospace, every RESULT table under its own heading with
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
    "Buffett checklist": "Buffett checklist", "Market-wide": "Market",
    "Index construction (Mode B)": "Index construction", "Portfolio (Mode C)": "Portfolio",
    "Demo + Portfolio (Mode C)": "Synthetic portfolio",
    "Any broker + Portfolio (Mode C)": "Portfolio, from your export",
    "Portfolio sync + Portfolio (Mode C)": "Portfolio, from your Trading 212 export",
    "Earnings recap": "Earnings recap", "Head-to-head": "Head-to-head",
    "Fund finder": "Fund finder",
}
# The look (chosen 2026-12-10: "Ledger + icons"). A masthead in the brand's
# ledger style, a mode icon, ruled section heads and one icon per kind of
# number. Decoration only: no icon or bar ever marks one row over another.
RULE = "━" * 12  # short enough that the masthead stays one line on a phone
MODE_ICONS = {
    "Why it moved": "🧭", "Stock brief": "📈", "Quick brief": "⚡", "Fund brief": "📘",
    "Buffett checklist": "🎩", "Market": "🌐", "Index construction": "🧱",
    "Portfolio": "💼", "Synthetic portfolio": "🧪", "Earnings recap": "📊",
    "Head-to-head": "🆚", "Fund finder": "🔎", "Thesis journal": "📝",
    "Decision Mirror": "🪞", "Thesis Watchdog": "🐕",
}
TLDR_ICONS = {
    "Scorecard": "🎩", "Changed": "🔁", "Red flags": "🚩", "Filters": "🧰", "Position": "📍",
    "Thesis": "📝", "Results": "📊", "Estimates": "🗒️", "Outlook": "🔭", "Overlap": "🔗",
    "Found": "🔎", "TER range": "💸",
}
HEAD = "▌ "  # every section heading
# Routes that answer "which one?": the footer says out loud that Holdnote does not pick
NO_PICK_MODES = {"Fund finder", "Head-to-head"}


def _masthead(mode: str) -> str:
    label = MODE_LABELS.get(mode, mode.split(" + ")[0].split(" (")[0]) or "Holdnote"
    icon = next((v for k, v in MODE_ICONS.items() if label.startswith(k)), "📒")
    return f"{icon} ━━ **HOLDNOTE** {RULE}"


# Tables whose rows are sentences read as a list on a phone: (lead column,
# main column, columns after it). Every cell is kept; only the shape changes.
LIST_TABLES = {
    "Dated events": ("Date", "Event", ["Source"]),
    "Reported reasons": ("Source", "Reason as reported", ["Premise"]),
    "Management said": ("Topic", "Said", ["Speaker", "Source"]),
}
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
               "Found:", "TER range:")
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
    return f"## {names.get(mode.split(' + ')[0], mode or 'Holdnote')}"


def _status(sections: dict[str, str], mode: str, units: bool = True) -> str:
    """One quiet line under the title: what ran, as of when, in what units.

    A complete run needs no badge; only a stop is announced, and first."""
    status = sections.get("STATUS", "").strip()
    context = sections.get("CONTEXT", "")
    asof = _field(context, "Data as of")
    # The units' first clause only. The full field stays in the draft, which
    # "show proof" prints.
    units = (_field(context, "Currency / units") or _field(context, "Currency/units")) if units else ""
    units = units.split(";")[0].split(" · ")[0].strip()
    label = MODE_LABELS.get(mode, mode.split(" + ")[0].split(" (")[0])
    bits = [b for b in (label, f"data as of {asof}" if asof else "", units) if b]
    line = "*" + " · ".join(bits) + "*" if bits else ""
    if not status.lower().startswith("complete"):
        stop = f"⛔ **Stopped** · {status.removeprefix('Halted - ').removeprefix('halted - ')}"
        return stop + ("  \n" + line if line else "")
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
        bits = [f"**{get(lead)}**"] if get(lead) not in ("", "—") else []
        if len(abouts) > 1:
            bits.append(get("About"))
        if name == "Reported reasons" and get("Published") not in ("", "—"):
            bits.append(get("Published"))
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
FINDER_CARD_COLUMNS = ["Issuer", "Fund", "ISIN"]


_SHORT = {"Not comparable — swap-based": "not comparable (swap)",
          "Not applicable — no dividend income": "n/a (no dividends)"}


def _short(cell: str) -> str:
    """A card's cell: the value, or `n/a` — the reason is in the table view."""
    if cell in _SHORT:
        return _SHORT[cell]
    return "n/a" if cell.startswith("Not available") or cell in ("", "—") else cell


BAR = 15  # cells in a fee bar: the highest TER in the table fills it


def _bar(value: str, top: Decimal) -> str:
    """▰▰▰▱▱ for a TER, scaled to the table's highest. Length only: no colour,
    no mark, and the rows keep the table's order (RULES.md rule 6)."""
    try:
        v = Decimal(value.rstrip("%"))
    except InvalidOperation:
        return ""
    if top <= 0:
        return ""
    full = max(1, int((v / top * BAR).to_integral_value())) if v > 0 else 0
    return "▰" * full + "▱" * (BAR - full)


def _why(cell: str) -> str:
    """A gap with its reason, short: `n/a (launched 2026-05-07)`."""
    if cell in _SHORT:
        return _SHORT[cell]
    if cell.startswith("Not available — "):
        return f"n/a ({cell.removeprefix('Not available — ')})"
    return _short(cell)


def _per_class(rows: list[list[str]], get, h: str, show=_short) -> str:
    """One value when every share class prints the same, else each with its class."""
    vals = [(show(get(r, h)), get(r, "Class")) for r in rows]
    if len({v for v, _ in vals}) == 1:
        return vals[0][0]
    return " · ".join(f"{c}: {v}" for v, c in vals)


def _fund_cards(lines: list[str]) -> list[str]:
    """The fund finder's Funds table as one block per fund: its share classes
    on one line, then 💸 fee with a bar, 🎯 tracking, 🧾 withholding, 🏦 facts
    and 🔖 ISINs. Every cell is kept; a gap reads n/a and the facts line names
    it. Funds stay in the table's order: issuer, fund, ISIN."""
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
    out: list[str] = []
    for rows in groups:
        first = rows[0]
        name = get(first, "Fund")
        if not name.lower().startswith(get(first, "Issuer").lower()):
            name = f"{get(first, 'Issuer')} · {name}"
        classes = " · ".join(get(r, "Class") for r in rows)
        out += ([""] if out else []) + [f"**▌{name}** · {classes}  "]
        ter = _per_class(rows, get, "TER")
        bar = _bar(ter, top) if " (" not in ter else ""
        out.append(f"💸 {bar + ' ' if bar else ''}{ter} a year  ")
        td = _per_class(rows, get, tracking, _why)
        if td[:1] in "+−-0" and td.endswith("pp"):
            out.append(f"🎯 {td.replace('pp', ' pts')} vs index, {year}  ")
        else:
            out.append(f"🎯 tracking {year}: {td.replace('pp', ' pts')}  ")
        wht = _per_class(rows, get, "Dividend withholding", _why)
        m = re.match(r"^(\d+(?:\.\d+)?%) \((FY to [\d-]+)\)$", wht)
        out.append(f"🧾 {m[1]} of dividends to foreign tax · {m[2]}  " if m
                   else f"🧾 tax on dividends: {wht}  ")
        facts, missing = [], []
        for label, h in (("domicile", "Domicile"), ("replication", "Replication"),
                         ("fund size", "Fund size"), ("inception", "Inception")):
            v = _per_class(rows, get, h)
            if v == "n/a":
                missing.append(label)
            elif h == "Inception":
                facts.append(f"since {v}" if ": " not in v else f"launched {v}")
            else:
                facts.append(v)
        tail = " · ".join(facts)
        if missing:
            tail += (" · " if tail else "") + "n/a: " + ", ".join(missing)
        out.append(f"🏦 *{tail}*  ")
        out.append("🔖 " + " · ".join(f"`{get(r, 'ISIN')}` {get(r, 'Class')}" for r in rows))
    return out


def _result(result: str, cards: bool = True) -> list[str]:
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
            tldr.append(f"> {icon} **{label}** {rest.strip()}")
            i += 1
            continue
        if nxt.startswith("|"):
            name, sub = _heading(line)
            out += ["", f"### {HEAD}{name}"]
            finder_cards = cards and name == "Funds" and _cells(nxt)[:3] == FINDER_CARD_COLUMNS
            if sub and not finder_cards:  # the cards say it already
                out.append(f"*{sub[0].upper() + sub[1:]}*")
            out.append("")
            j = i + 1
            block = []
            while j < len(lines) and lines[j].strip().startswith("|"):
                block.append(lines[j])
                j += 1
            if cards and name == "Funds" and _cells(block[0])[:3] == FINDER_CARD_COLUMNS:
                out += _fund_cards(block)
            elif name in LIST_TABLES:
                out += _as_list(name, block)
            else:
                out += _table(block)
            i = j
            continue
        if nxt == "none":  # a heading with nothing under it, as the spec prints it
            name, sub = _heading(line)
            out += ["", f"### {HEAD}{name}", "", "*none*"]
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
        single = label == "Confirmation" and ("one source" in lower or "single source" in lower)
        if label in WARNING_LABELS or single or (label == "Self-check" and "not run" in lower) \
                or ("stale" in lower and label not in ("Build", "Tables")):
            label, _, value = line.partition(":")
            found.append(f"**{label.strip()}:** {' '.join(value.split())}")
    return found[:3]


def _next(method: str) -> str:
    m = re.search(r"^\s*Next:\s*(.+)$", method, re.MULTILINE)
    return m.group(1).strip() if m else ""


def _footer(sections: dict[str, str]) -> str:
    build = re.search(r"^\s*Build:\s*(.+)$", sections.get("METHOD", ""), re.MULTILINE)
    body = [ln.strip() for ln in sections.get("SOURCES", "").splitlines() if ln.strip()]
    summary = next((ln for ln in body if re.match(r"^\d+ documents? · ", ln)), "")
    if summary:
        sources = summary.split(' · full list on')[0]
    elif any(ln.startswith("SOURCES: export only") for ln in body):
        sources = "your export only"
    else:
        rows = [ln for ln in body if ln.startswith("|")][2:] or [ln for ln in body if ln.startswith("- ")]
        sources = _count(len(rows), "source") if rows else "no sources"
    parts = [f"Build {build.group(1).strip()}" if build else "", sources,
             '**"show proof"** for the working']
    return "*" + " · ".join(p for p in parts if p) + "*"


def _lede(sections: dict[str, str], mode: str) -> str:
    """A Price move's answer in one line, restated from its Move table and
    Latest period: **NVDA -6.61%** · S&P 500 -1.95% · the two closes."""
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
        bits.append(re.sub(r"\s*\(.*\)$", "", period))
    return " · ".join(bits)


def _missing(context: str) -> str:
    """Partial coverage, stated before the results (rule 9)."""
    missing = _field(context, "Not available")
    if not missing or missing.lower() in ("none", "-", "—"):
        return ""
    return f"*Not available: {missing}*"


# Figures in monospace ("terminal numbers", chosen 2026-12-10): a percentage,
# a pp or pts gap, a decimal, a thousands figure or an amount in m/bn/x.
# Bare small integers (years, counts, "S&P 500"), dates, ISINs and anything
# already in backticks stay as they are; the value itself never changes.
FIGURE = re.compile(
    r"(?<![\w`.,/−+\-])"
    r"(?:[−+]|-(?=\d))?[€$£]?"
    r"(?:\d{1,3}(?:,\d{3})+(?:\.\d+)?|\d+\.\d+|\d+(?=\s?(?:%|pp|pts|bn\b|m\b|x\b)))"
    r"(?:–\d+(?:\.\d+)?)?"  # a range, 15.2–24.0%, stays one figure
    r"(?:%|pp|bn\b|m\b|x\b)?"
    r"(?![\w`%]|[.,/]\d|-\d)")  # a full stop or comma after a figure is fine
PLAIN_LINES = ("#", "➡️", "🔖", "---", "| ---")


def _mono(line: str) -> str:
    """One line with every figure in backticks, outside existing code."""
    if line.lstrip().startswith(PLAIN_LINES):
        return line
    parts = line.split("`")
    for i in range(0, len(parts), 2):  # even parts are outside backticks
        parts[i] = FIGURE.sub(lambda m: f"`{m.group(0)}`", parts[i])
    return "`".join(parts)



def unmono(text: str) -> str:
    """The report with its figures out of their backticks again (for tests
    and anything that compares the report with the draft's cells)."""
    return re.sub(r"`([^`\n]+)`",
                  lambda m: m.group(1) if FIGURE.fullmatch(m.group(1)) else m.group(0), text)

def _monos(lines: list[str]) -> list[str]:
    return [lines[0]] + [_mono(ln) for ln in lines[1:]]


def render(text: str, cards: bool = True) -> str:
    sections = contract.split_sections(text)
    result = sections.get("RESULT", "")
    mode = re.search(r"^\s*Mode:\s*(.+)$", result, re.MULTILINE)
    mode = mode.group(1).strip() if mode else ""
    out = [_masthead(mode), _title(text, mode)]
    # A finder's cards put each unit on its figure and each gap's reason on
    # its card, so the units clause and the "Not available" line would repeat.
    finder_cards = cards and mode.split(" + ")[0] == "Fund finder"
    status = _status(sections, mode, units=not finder_cards)
    if status:
        out.append(status)
    lede = _lede(sections, mode)
    if lede:
        out += ["", lede]
    missing = "" if finder_cards else _missing(sections.get("CONTEXT", ""))
    if missing:
        out += ["", missing]
    if result.strip():
        out += _result(result, cards)
    else:
        out += ["", "Nothing was printed because a check stopped the run; "
                    'say **"show proof"** to see which check and why.']
    warnings = _warnings(sections.get("METHOD", ""))
    if warnings:
        out += ["", "### ▌ ⚠️ Check first", ""] + [f"- {w}" for w in warnings]
    if mode.split(" + ")[0] in NO_PICK_MODES:
        out += ["", "🤝 **No pick** — your call"]
    nxt = _next(sections.get("METHOD", ""))
    if nxt:
        out += ["", f"➡️ **Next** · {nxt}"]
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


def _plain(warning: str) -> str:
    """A METHOD warning as the story prints it: a one-source Confirmation
    keeps only its one-source clause, without the bracketed detail, which
    the table view and "show proof" keep. Every other warning is unchanged."""
    m = re.match(r"^\*\*Confirmation:\*\* (.+)$", warning)
    if not m:
        return warning
    clauses = [c.strip() for c in m.group(1).split(";")]
    single = [re.sub(r"\s*\([^)]*\)", "", c).strip() for c in clauses
              if "one source" in c.lower() or "single source" in c.lower()]
    return f"**One source only:** {'; '.join(single)}." if single else warning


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

    sections_out = [_masthead(mode), _title(text, mode)]
    status = _status(sections, mode)
    if status:
        sections_out.append(status)
    missing = _missing(sections.get("CONTEXT", ""))
    if missing:
        sections_out += ["", missing]
    for line in lines:
        sections_out += ["", line]
    warnings = [_plain(w) for w in _warnings(sections.get("METHOD", ""))]
    if warnings:
        sections_out += [""] + [f"> ⚠️ {w}" + ("  " if i < len(warnings) - 1 else "")
                                for i, w in enumerate(warnings)]
    sections_out += ["", f"*{_count(len(t), 'table').capitalize()} behind this · say **\"show the tables\"***"]
    nxt = _next(sections.get("METHOD", ""))
    if nxt:
        sections_out += ["", f"➡️ **Next** · {nxt}"]
    sections_out = _monos(sections_out)
    sections_out += ["", "---", _footer(sections) + "  ", f"*{DISCLAIMER}*"]
    return "\n".join(sections_out).rstrip() + "\n"


def report(text: str, tables: bool = False) -> str:
    """What the user reads: the story where one applies, else every table."""
    if not tables:
        told = story(text)
        if told:
            return told
    return render(text, cards=not tables)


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
