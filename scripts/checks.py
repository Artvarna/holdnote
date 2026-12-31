#!/usr/bin/env python3
"""What someone looked at before buying, kept: a page to open, and the same
rows Holdnote reads back next time (references/before-you-buy.md -> Part 4).

Follow RULES.md.

    python3 scripts/checks.py save CSPX --answer answer.md --reply reply.md --out <dir> \
        --why "The fee is low" --own VWCE --amount "€500" [--before <their last page or checks.csv>]
    python3 scripts/checks.py next CSPX <every file they have: page, checks.csv, holdings>

The reason in --reply sets up what is watched, with no question about it
(references/before-you-buy.md -> Part 4): a stock's yearly sales, profit or
dividend, a fund's fee, index and closing. The rows are scripts/watchdog.py's,
kept in the page, and in me/watch.md with --folder. --no-watch leaves them out;
--index names a fund's index where Holdnote has none for it.

`save` writes holdnote-before-CSPX-<date>.html: the answer and the reply in
the words they were given in, and every check so far. --answer and --reply are
the checked drafts; no --reply when every question was skipped. --before is
the page they attached, or me/checks.csv; its rows are carried over. With
--folder <me> it also writes me/checks.csv.

`next` says what need not be asked again, and prints the arguments for the
answer, the card and the reply. It takes every file there is: their page,
checks.csv, me/holdings.csv, a holdnote-portfolio page or me/portfolio.md. What
they own comes from the newest of them, and is asked again after three months,
or when they owned nothing. An old file is never used in silence.

The page has no script, no font and no web address in it: it opens offline on
any phone and sends nothing anywhere. A saved row is what they said, word for
word, and is never edited: a new check is a new row.
"""

from __future__ import annotations

import argparse
import csv
import datetime as dt
import html
import io
import re
import shlex
import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent))

import before  # noqa: E402
import find as finder  # noqa: E402
import questions  # noqa: E402
import render  # noqa: E402
import watchdog  # noqa: E402
from portfolio_page import CLIP, CSS, MONTHS  # noqa: E402

MARK = "holdnote-checks"
_DATA = re.compile(r'<pre\b[^>]*\bid="?' + MARK + r'"?[^>]*>(.*?)</pre>', re.S | re.I)
FIELDS = ["date", "ticker", "isin", "name", "kind", "why", "own", "amount", "own_from"]
MAX_ROWS = 60  # a page is text Claude reads, and that counts toward their limits
FRESH_DAYS = 92
MAX_TEXT = 400
MAX_HELD = 40

MORE_CSS = """
h1{overflow-wrap:anywhere}.w{margin:24px 4px 0;font-size:19px}
section li{display:block;padding:10px 0 0}section ul{margin:0;padding:0}
section li b,section li span:nth-child(2){font-weight:600}
section li small:nth-child(n){display:block;text-align:left;color:#624132;font-size:14px}
#watching p{margin-top:16px}"""


class Unreadable(ValueError):
    """The file is not one Holdnote wrote; the message says what to do."""


# --- the rows -----------------------------------------------------------------

def _day(text: str) -> bool:
    """A real day, and not one ahead: a day of time zones, no more."""
    try:
        return dt.date.fromisoformat(text) <= dt.date.today() + dt.timedelta(days=1)
    except (TypeError, ValueError):
        return False


def _real(row: dict[str, str]) -> bool:
    return _day(row["date"]) and bool(re.fullmatch(r"[A-Z0-9][A-Z0-9.\-]{0,14}", row["ticker"] or "")) and row["kind"] in ("stock", "ETF") \
        and (not row["isin"] or finder.isin_ok(row["isin"]))


def parse(text: str) -> list[dict[str, str]]:
    """The checks in a page or a checks.csv, oldest first. A row that is not
    one Holdnote writes is left out, never repaired."""
    m = _DATA.search(text)
    if m:
        text = html.unescape(m[1])
    text = text.replace("\r\n", "\n").lstrip("\ufeff\n")
    if not text.startswith(",".join(FIELDS[:8])):  # own_from came later
        raise Unreadable("no saved checks in this file. It takes a holdnote-before page or checks.csv; "
                         "a holdnote-portfolio page is read by import_holdings.py")
    rows = [{k: (r.get(k) or "").strip()[:MAX_TEXT if k != "own" else None] for k in FIELDS} for r in csv.DictReader(io.StringIO(text))]
    return sorted(filter(_real, rows), key=lambda r: r["date"])


def as_csv(rows: list[dict[str, str]]) -> str:
    out = io.StringIO()
    w = csv.DictWriter(out, FIELDS, lineterminator="\n")
    w.writeheader()
    w.writerows(rows)
    return out.getvalue()


def holding(name: str) -> str:
    """One thing they own as it is kept: VWCE=IE00BK5BQT80, or their words."""
    if questions.SP500_WORDS.fullmatch(name.strip()):
        return questions.SP500
    if questions.no_companies(name):
        return name.strip()
    called, _, one, _ = before.identify(name)
    return f"{called}={one.isin}" if one and one.isin else name


def held(asked: str, answers: list[str]) -> str:
    kept: list[str] = []
    for name in questions.told(answers):
        if name.strip().lower() in questions.NONE or questions.GENERIC.fullmatch(name.strip()):
            continue  # "some stocks" names nothing to remember
        kept.append(holding(asked if name == questions.THIS_ONE else name).replace(";", ","))
    said_none = any(a.strip().lower() in questions.NONE for a in answers)
    return "; ".join([*dict.fromkeys(kept)][:MAX_HELD]) or ("nothing" if said_none else "")


def owned(cell: str) -> list[str]:
    """Back to names questions.py reads: the ticker where it still means that
    ISIN, else the ISIN. "Amazon.com, Inc." has a comma, and would be read as two."""
    out = []
    for item in filter(None, (p.strip() for p in cell.split(";"))):
        name, _, isin = item.rpartition("=")
        if not name or not finder.isin_ok(isin):
            out.append(item)
            continue
        one = before.identify(name)[2]
        out.append(name if one and one.isin == isin and questions.told([name]) == [name] else isin)
    return out if cell != "nothing" else []


def join(old: list[dict[str, str]], new: dict[str, str]) -> list[dict[str, str]]:
    """The rows by day, the new one last. The same thing checked twice in one
    day is one row: what was said later counts, and what was only said the
    first time stays."""
    def key(r: dict[str, str]) -> tuple[str, str]:
        return r["date"], r["isin"] or r["ticker"]
    rows: dict[tuple[str, str], dict[str, str]] = {}
    for r in [*old, new]:
        first = rows.pop(key(r), {})
        rows[key(r)] = {k: r[k] or first.get(k, "") for k in FIELDS} | ({"own_from": r["own_from"]} if r["own"] else {})
    last = rows.pop(key(new))
    return [*sorted(rows.values(), key=lambda r: r["date"]), last][-MAX_ROWS:]


# --- what is watched ------------------------------------------------------------

def _cells(result: str, table: str) -> list[str]:
    return next(iter(render.contract.result_tables(result).get(table, [])), [])


def watched(row: dict[str, str], answer: str, reply: str, index: str = "") -> tuple[list[watchdog.Wire], str]:
    """(the rows the reason sets up, why there are none). Every figure is one
    the answer or the reply already printed, with its document and its day."""
    why = _cells(reply, "Your reason")
    if not why:
        return [], ""
    words, _, now, source, day = why

    def wire(metric: str, definition: str, test: str, value: str, on: str, where: str) -> watchdog.Wire:
        return watchdog.Wire(row["ticker"], row["ticker"], row["isin"], f"{watchdog.TAPPED} {row['date']}", words, metric, definition, test, value, on, where)
    if row["kind"] == "stock":
        metric = questions.WATCHED.get(questions.tapped("stock", words) or "")
        if not metric:
            return [], ""
        years = questions.two_years(now)
        if not years:
            return [], f'Not watched: the reply says "{now}". Write it as "$416.2B in fiscal 2025, $391.0B the year before" and run both again'
        name = watchdog.NAMES[metric]
        return [wire(metric, f"{name[0].upper()}{name[1:]} in {years[2]}, annual report", "falls", years[0], day, source)], ""
    fee = _cells(answer, "Cost")
    if len(fee) < 5 or not re.fullmatch(r"\d+(?:\.\d+)?%", fee[2]):
        return [], "Not watched: the answer has no yearly fee to compare the next one with"
    known = before.fee_on(row["isin"]) if row["isin"] else None
    doc = known[2] if known and known[1] == fee[4] else f"{row['ticker']} factsheet or KID"
    index = index or next((i for i, group in before.SAME_INDEX.items() if row["isin"] in group), "") or before.class_index(row["ticker"]) or ""
    rows = [wire("ter", "Ongoing charges a year, factsheet or KID", "rises", fee[2].rstrip("%"), fee[4], doc)]
    if index:
        rows.append(wire("index", "Index the fund follows, factsheet or KID", "changes", index, fee[4], doc))
    rows.append(wire("fund_status", "Open, or what the issuer says about closing or merging it", "changes", "Open", fee[4], doc))
    return rows, "" if index else "Index not watched: run again with --index \"<the index its document names>\""


# --- the page -----------------------------------------------------------------

def day_text(iso: str) -> str:
    d = dt.date.fromisoformat(iso)
    return f"{d.day} {MONTHS[d.month - 1]} {d.year}"


def _html(line: str) -> str:
    """One bullet of a report as HTML: no icon, bold kept, the source under it."""
    line = line.replace("\\*", "\0")  # a star they typed, not a mark
    text = html.escape(re.sub(r"^- (?:[^\w\s*“\"€$£]+\s+)?", "", line), quote=False)
    source = re.search(r"\s\*(?!\*)((?:[^*]|\*\*)+)\*$", text)
    if source:
        text = text[:source.start()]
    text = re.sub(r"\*\*(.+?)\*\*", r"<b>\1</b>", text)
    return (f"<li>{text}" + (f"<small>{source[1].replace('**', '')}</small>" if source else "") + "</li>").replace("\0", "*")


def bullets(report: str) -> list[str]:
    return [_html(ln) for ln in report.splitlines() if ln.startswith("- ")]


def page(ticker: str, name: str, what: str, answer: list[str], reply: list[str], rows: list[dict[str, str]],
         wires: list[watchdog.Wire] | None = None) -> str:
    esc = html.escape
    now, earlier = rows[-1], rows[:-1][::-1]
    parts = [f'<p class="w">{esc(what)}</p>', "<section><h2>What the documents show</h2><ul>", *answer, "</ul></section>"]
    if reply:
        parts += ["<section><h2>Your answers</h2><ul>", *reply, "</ul></section>"]
    if wires:
        parts.append(f'<section id="watching">{watchdog.shown(wires)}</section>')
    if earlier:
        parts += ["<section><h2>Checked before</h2><ul>", *(
            f"<li><b>{esc(r['ticker'])}</b> {esc(r['name'])}<small>{day_text(r['date'])}"
            + (f" · you said “{esc(r['why'])}”" if r["why"] else "") + "</small></li>" for r in earlier), "</ul></section>"]
    kept = f'\n<pre hidden id="{watchdog.MARK}">{html.escape(watchdog.as_table(wires), quote=False)}</pre>' if wires else ""
    return f"""<!doctype html>
<html lang="en"><head><meta charset="utf-8">
<meta name="viewport" content="width=device-width,initial-scale=1">
<title>{esc(ticker)}, before you buy, {day_text(now['date'])}</title>
<style>{CSS}{MORE_CSS}</style></head><body><main>
<header><svg viewBox="52 26 158 198" role="img" aria-label="Holdnote"><path d="{CLIP}" fill="none" stroke="#d97757" stroke-width="22" stroke-linecap="round"/></svg>
<h1>{esc(ticker)}</h1><p>{esc(name)}<br>checked {day_text(now['date'])}</p></header>
{chr(10).join(parts)}
<section><h2>Next time</h2><p>Attach your newest page in Claude and say “I’m thinking of buying …”. Holdnote remembers what you own and what you said, so it asks less.</p></section>
<footer>This page holds what you own and what you’re thinking of, so keep it to yourself. The figures are from the day it was made. Not financial advice.</footer>
</main>
<pre hidden id="{MARK}">{html.escape(as_csv(rows), quote=False)}</pre>{kept}
</body></html>
"""


def page_name(ticker: str, day: str) -> str:
    return f"holdnote-before-{re.sub(r'[^A-Z0-9]+', '-', ticker.upper()).strip('-')}-{day}.html"


def save(args: argparse.Namespace) -> list[str]:
    draft = args.answer.read_text(encoding="utf-8")
    shown = render.before(draft)
    if not shown:
        raise Unreadable("--answer takes a checked Before you buy draft (scripts/check_output.py)")
    head = re.match(r"=== ([^—]+?)\s+—\s+([^·=]+)", draft.strip())
    asof = re.search(r"^Data as of:\s*(\d{4}-\d{2}-\d{2})", draft, re.MULTILINE)
    if not head or not asof:
        raise Unreadable("--answer has no title line or no Data as of date")
    replied = ""
    if args.reply:
        replied = render.answers(args.reply.read_text(encoding="utf-8")) or ""
        if not replied:
            raise Unreadable("--reply takes a checked Your answers draft (scripts/check_output.py)")
    ticker, name = head[1].split()[0], head[2].strip()  # "VUSA (Dist)" is VUSA
    one = questions.lookup(args.asked)[1]
    printed = next(filter(finder.isin_ok, re.findall(r"\b[A-Z]{2}[A-Z0-9]{9}\d\b", draft.strip().splitlines()[0])), "")
    kind = one.kind if one else "ETF" if "\nCost\n" in draft else "stock"
    row = {"date": asof[1], "ticker": ticker, "isin": printed or (one.isin if one else ""), "name": name, "kind": kind,
           "why": " ".join(args.why.split())[:MAX_TEXT], "own": held(args.asked, args.own), "amount": " ".join(args.amount.split())[:MAX_TEXT], "own_from": args.own_from if args.own else ""}
    if args.own_from and not _day(args.own_from):
        raise Unreadable(f"--own-from {args.own_from!r} is not a day like 2026-12-22")
    if not _real(row):
        raise Unreadable(f"{ticker!r} in the title line is not a ticker")
    old = parse(args.before.read_text(encoding="utf-8")) if args.before else []
    mine = args.folder / "checks.csv" if args.folder else None
    if mine and mine.is_file():
        old = [*parse(mine.read_text(encoding="utf-8")), *old]
    rows = join(old, row)
    what = next(ln for ln in draft.splitlines() if ln.startswith("What it is:")).removeprefix("What it is:").strip()
    said = args.reply.read_text(encoding="utf-8") if args.reply else ""
    parts = [render.contract.split_sections(t).get("RESULT", "") for t in (draft, said)]
    new, unwatched = ([], "") if args.no_watch else watched(row, *parts, index=args.index)
    try:
        wires = watchdog.load(args.before) if args.before and args.before.suffix.lower() in (".html", ".htm") else []
        listed = args.folder / "watch.md" if args.folder else None
        filed = watchdog.load(listed) if listed else []
    except watchdog.Refused as exc:
        raise Unreadable(f"what it watches can't be read: {exc}")
    # the folder knows best what is still watched; the page follows it
    seen = {r["isin"] or r["ticker"] for r in old}
    carried = [w for w in (filed if listed and listed.is_file() else (w for w in wires if (w.isin or w.holding) in seen)) if w.tapped]
    if args.no_watch:
        carried = [w for w in carried if not (w.isin == row["isin"] if w.isin and row["isin"] else w.holding == ticker)]
        filed = [w for w in filed if not w.tapped or w in carried]
    on_page = watchdog.merge(carried, new)
    args.out.mkdir(parents=True, exist_ok=True)
    target = args.out / page_name(ticker, row["date"])
    answer = bullets(shown)
    target.write_text(page(ticker, name, what, answer, [b for b in bullets(replied) if b not in answer], rows, on_page), encoding="utf-8")
    out = [f"Page: {target}"]
    if listed and (new or args.no_watch and listed.is_file()):
        watchdog.save(listed, watchdog.merge(filed, new))
        out.append(f"Saved: {listed}")
    if unwatched:
        out.append(f"NOTE {unwatched}")
    if mine:
        mine.write_text(as_csv(rows), encoding="utf-8")
        out.append(f"Saved: {mine} ({len(rows)} check{'' if len(rows) == 1 else 's'})")
    lines = [f"Page: {target.name} — attach it next time and Holdnote asks less"]
    if new:
        lines.append(f"Watching: if {watchdog.promise(new)} ({'folder' if listed else 'page'})")
        years = questions.two_years(_cells(parts[1], "Your reason")[2])
        if row["kind"] == "stock" and years and watchdog.number(years[0], "now") < watchdog.number(years[1], "before"):
            lines[-1] += " — already lower than the year before"
    return [*out, f"METHOD line{'s' if len(lines) > 1 else ''}:", *lines]


# --- next time ------------------------------------------------------------------

def _pies(text: str) -> tuple[str, str]:
    """(holdings, the day) of a Trading 212 sync's portfolio.md, largest first.
    Its watchlist is not owned and has no 'Of portfolio' column."""
    rows, head = [], []
    for line in text.splitlines():
        cells = [c.strip().strip("*").strip() for c in line.strip().strip("|").split("|")] if line.lstrip().startswith("|") else []
        if "Ticker" in cells:
            head = cells
        elif not cells:
            head = []
        elif "Of portfolio" in head and len(cells) == len(head) and re.match(r"[A-Z0-9]", cells[0]) and not cells[0].lower().startswith(("total", "sum")):
            got = dict(zip(head, cells))
            size = re.match(r"\d+(?:\.\d+)?", got["Of portfolio"])
            isin = got.get("ISIN", "")
            rows.append((float(size[0]) if size else 0.0, re.split(r"\s*/\s*", got["Ticker"])[0], isin if finder.isin_ok(isin) else ""))
    day = re.search(r"^Last updated:\s*(\d{4}-\d{2}-\d{2})", text, re.MULTILINE)
    rows.sort(key=lambda r: -r[0])
    return "; ".join(f"{t}={i}" if i else t for _, t, i in rows), day[1] if day else ""


def holdings(path: Path) -> tuple[str, str]:
    """(what they hold as a saved cell, the day it is from), largest first where
    the file says how much each is worth."""
    import import_holdings as imports
    if path.suffix.lower() == ".md":
        cell, day = _pies(path.read_text(encoding="utf-8"))
        if not cell:
            raise Unreadable("no holdings table in it")
        return cell, day
    try:
        f = imports.load_holdings(path)
    except imports.Refused as exc:
        raise Unreadable(str(exc))
    rows = [h for h in f.holdings if h.quantity > 0]
    if all(h.value is not None for h in rows) and len({h.value_ccy for h in rows}) == 1:
        rows.sort(key=lambda h: -h.value)
    elif any(h.target is not None for h in rows):
        rows.sort(key=lambda h: -(h.target or 0))
    return "; ".join(f"{h.ticker or h.isin}={h.isin}" for h in rows), f.as_of.isoformat() if f.as_of else ""


def read(paths: list[Path]) -> tuple[list[dict[str, str]], list[tuple[str, str, str]], list[str]]:
    """(every check, [(day, holdings, file)], why a file was left out)."""
    rows: list[dict[str, str]] = []
    files, bad = [], []
    for path in paths:
        try:
            text = path.read_text(encoding="utf-8")
            if _DATA.search(text) or text.lstrip("\ufeff\n").startswith(",".join(FIELDS[:8])):
                for r in parse(text):
                    rows = join(rows, r)
                continue
            cell, day = holdings(path)
            if _day(day):
                files.append((day, cell, path.name))
            else:
                bad.append(f"{path.name}: it doesn't say what day it is from")
        except (OSError, UnicodeDecodeError, Unreadable) as exc:
            bad.append(f"{path.name}: {exc}")
    return sorted(rows, key=lambda r: r["date"]), files, bad


def known(asked: str, rows: list[dict[str, str]], today: dt.date, files: list[tuple[str, str, str]] = ()) -> tuple[tuple[str, str], tuple[list[str], str, str]]:
    """((why they looked at this one before, its day), (what they own, its day, the
    file it is from)); empty where not known. The newest wins; on one day, a file."""
    one = questions.lookup(asked)[1]
    isin, code = one.isin if one else "", asked.strip().upper()
    same = [r for r in rows if (r["isin"] == isin if isin and r["isin"] else r["ticker"] == code) and r["why"]]
    told = sorted([*((r["own_from"] if _day(r["own_from"]) else r["date"], r["own"], "") for r in rows if r["own"]), *files], key=lambda t: t[0])
    fresh = told and (today - dt.date.fromisoformat(told[-1][0])).days <= FRESH_DAYS
    names = owned(told[-1][1]) if fresh else []
    return (same[-1]["why"], same[-1]["date"]) if same else ("", ""), (names, told[-1][0] if told else "", told[-1][2] if told else "")


def main(argv: list[str] | None = None) -> int:
    ap = argparse.ArgumentParser(description=__doc__.splitlines()[0])
    sub = ap.add_subparsers(dest="cmd", required=True)
    s = sub.add_parser("save", help="the page to keep")
    s.add_argument("asked")
    s.add_argument("--answer", type=Path, required=True)
    s.add_argument("--reply", type=Path)
    s.add_argument("--before", type=Path)
    s.add_argument("--folder", type=Path, help="their me/ folder, when they keep checks there")
    s.add_argument("--out", type=Path, required=True)
    s.add_argument("--why", default="")
    s.add_argument("--own", action="append", default=[])
    s.add_argument("--own-from", default="", help="the day of the file, when what they own came from one")
    s.add_argument("--amount", default="")
    s.add_argument("--index", default="", help="the index a fund's own document names")
    s.add_argument("--no-watch", action="store_true", help="they said not to watch it")
    n = sub.add_parser("next", help="what need not be asked again")
    n.add_argument("asked")
    n.add_argument("file", type=Path, nargs="+")
    n.add_argument("--today", type=dt.date.fromisoformat, default=None)
    args = ap.parse_args(argv)
    try:
        if args.cmd == "save":
            print("\n".join(save(args)))
            return 0
    except (OSError, UnicodeDecodeError, Unreadable) as exc:
        print(f"Can't use that file: {exc}")
        return 2
    rows, files, bad = read(args.file)
    if len(bad) == len(args.file):
        print(f"Can't use {'that file' if len(bad) == 1 else 'those files'}: {'; '.join(bad)}")
        return 2
    if questions.lookup(args.asked)[0] == "ask":
        print(f"{args.asked} is more than one thing: ask which, then run this with its ISIN")
        return 2
    (why, why_day), (names, own_day, own_file) = known(args.asked, rows, args.today or dt.date.today(), files)
    for reason in bad:
        print(f"NOTE left out {reason}")
    if not rows and not files:
        print("No checks in it yet: ask all three questions")
        return 0
    if rows:
        last = max(reversed(rows), key=lambda r: r["date"])
        print(f"{len(rows)} saved check{'' if len(rows) == 1 else 's'}, the newest {last['ticker']} on {last['date']}")
    if own_file and names:
        print(f"what they own: {own_file}, {own_day}")
    elif own_file:
        print(f"NOTE {own_file} is from {own_day}, over three months ago: not used, so the card asks. "
              "Say so in one line with the card, and that a new export or \"update my holdings\" replaces it")
    if names:
        print(f"answer: before.py own {shlex.join([args.asked, *names])}, with the line 'Owned as of: {own_day}' above its table")
    keys = [k for k, v in (("why", why), ("own", names)) if v]
    print(f"card: --known {','.join(keys)}" if keys else "card: nothing known for this one, ask all three")
    if why:
        print(f"reply: {shlex.join(['--why', why, '--why-from', why_day])}")
    if rows:
        print("save: --before their page or checks.csv; --why and --own only for what they say today")
    if own_file and names:
        print(f"save: {shlex.join([x for n in names for x in ('--own', n)] + ['--own-from', own_day])}, when they add nothing today")
    return 0


if __name__ == "__main__":
    sys.exit(main())
