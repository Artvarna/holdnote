#!/usr/bin/env python3
"""The Holdnote file: the user's holdings as a page they can open, and attach
next time (references/any-broker.md -> Hand it over).

Follow RULES.md.

``holdnote-portfolio-<date>.html`` shows the portfolio in any browser, on a
phone too, and carries the same ``holdings.csv`` inside it, word for word.
Attached in a new chat it reads back exactly like the spreadsheet.

HTML and not a file type of our own: phones cannot open an unknown extension,
and the Claude app may not accept one. No script, no web address and no font
in it, so it works offline, sends nothing anywhere and stays a few KB: an
attached page is text Claude reads, and that counts toward the user's limits.
"""

from __future__ import annotations

import html
import re
from datetime import date
from decimal import Decimal

MARK = "holdnote-holdings"
_DATA = re.compile(r'<pre\b[^>]*\bid="?' + MARK + r'"?[^>]*>(.*?)</pre>', re.S | re.I)
SIGNS = {"EUR": "€", "GBP": "£", "USD": "$"}
MONTHS = "Jan Feb Mar Apr May Jun Jul Aug Sep Oct Nov Dec".split()
CLIP = ("M64 212V63A25 25 0 0 1 114 63V134A42 42 0 0 1 198 134V183"
        "A29 29 0 0 1 140 183V163.9")

CSS = """*{box-sizing:border-box}body{margin:0;background:#f6f3ee;color:#22150f;
font:17px/1.5 'Instrument Sans',system-ui,-apple-system,'Segoe UI',sans-serif}
main{max-width:680px;margin:0 auto;padding:20px 16px 48px}
header{background:#22150f;color:#f6f3ee;border-radius:20px;padding:28px 26px}
header svg{display:block;height:40px;margin-bottom:22px}
h1{margin:0;font-size:40px;line-height:1.05;letter-spacing:-.03em;font-weight:600}
header p{margin:8px 0 0;color:#cdb9ad}
ul{list-style:none;margin:26px 0 0;padding:0 4px}
li{display:grid;grid-template-columns:minmax(0,1fr) auto;gap:0 16px;padding:14px 0 0}
li b,li span:nth-child(2){font-weight:600}li b{overflow-wrap:anywhere}
li span:nth-child(2),li small:nth-child(4){text-align:right}
li small{color:#624132;font-size:14px}
i{grid-column:1/-1;height:5px;margin-top:10px;border-radius:3px;background:#d97757;min-width:3px}
section{margin-top:32px;border:1px solid #dccac1;border-radius:16px;padding:20px 22px}
h2{margin:0 0 6px;font-size:20px;letter-spacing:-.01em}section p{margin:0}
footer{margin-top:22px;font-size:14px;color:#624132}
@media print{body{background:#fff}header,i{-webkit-print-color-adjust:exact;print-color-adjust:exact}}"""


def page_name(as_of: date) -> str:
    """Letters, digits and dashes, dated so the newest is easy to pick."""
    return f"holdnote-portfolio-{as_of.isoformat()}.html"


def embedded(text: str) -> str | None:
    """The holdings.csv inside a Holdnote file, or None when this isn't one."""
    m = _DATA.search(text)
    return html.unescape(m.group(1)).replace("\r\n", "\n").lstrip("\n") if m else None


def _num(value: Decimal, places: int | None = None) -> str:
    if places is not None:
        return f"{value:,.{places}f}"
    whole, _, rest = format(value.normalize(), "f").partition(".")
    return f"{int(whole):,}" + (f".{rest}" if rest else "")


def _money(value: Decimal, ccy: str) -> str:
    return f"{SIGNS[ccy]}{_num(value, 2)}" if ccy in SIGNS else f"{_num(value, 2)} {ccy}".strip()


def page(holdings: list, as_of: date, csv_text: str) -> str:
    """The page. A weight or a total prints only when every holding has a
    value in one stated currency: otherwise it would be a guess."""
    esc = html.escape
    ccys = {h.value_ccy for h in holdings if h.value is not None}
    total = sum((h.value for h in holdings if h.value is not None), Decimal(0))
    summed = all(h.value is not None for h in holdings) and len(ccys) == 1 and "" not in ccys and total > 0
    ccy = next(iter(ccys)) if summed else ""
    n = len(holdings)
    count = f"{n} holding" + ("" if n == 1 else "s")
    day = f"{as_of.day} {MONTHS[as_of.month - 1]} {as_of.year}"
    order = sorted(holdings, key=lambda h: -h.value) if summed else holdings
    top = max((h.value for h in holdings), default=Decimal(1)) if summed else Decimal(1)
    rows = []
    for h in order:
        sub = [x for x in (h.ticker, h.kind) if x]
        if h.group and h.group != "Portfolio":
            sub.append(h.group)
        sub.append(f"{_num(h.quantity)} share" + ("" if h.quantity == 1 else "s"))
        right = f"{h.value / total * 100:.2f}%" if summed else (
            _money(h.value, h.value_ccy) if h.value is not None else "")
        under = _money(h.value, ccy) if summed else ""
        if h.target is not None:
            under += (" · " if under else "") + f"target {_num(h.target)}%"
        rows.append(f"<li><b>{esc(h.name or h.ticker or h.isin)}</b><span>{esc(right)}</span>"
                    f"<small>{esc(' · '.join(sub))}</small><small>{esc(under)}</small>"
                    + (f'<i style="width:{h.value / top * 100:.1f}%"></i>' if summed else "") + "</li>")
    head = _money(total, ccy) if summed else count
    line = (f"in {count}, " if summed else "") + f"as of {day}"
    return f"""<!doctype html>
<html lang="en"><head><meta charset="utf-8">
<meta name="viewport" content="width=device-width,initial-scale=1">
<title>Holdnote portfolio, {day}</title>
<style>{CSS}</style></head><body><main>
<header><svg viewBox="52 26 158 198" role="img" aria-label="Holdnote"><path d="{CLIP}" fill="none" stroke="#d97757" stroke-width="22" stroke-linecap="round"/></svg>
<h1>{esc(head)}</h1><p>{esc(line)}</p></header>
<ul>
{chr(10).join(rows)}
</ul>
<section><h2>Next time</h2><p>Attach this file in Claude and ask “Holdnote, what do I own?” No broker export needed.</p></section>
<footer>This file holds your quantities and values, so keep it to yourself. To change something, tell Holdnote or edit the spreadsheet. Not financial advice.</footer>
</main>
<pre hidden id="{MARK}">{html.escape(csv_text, quote=False)}</pre>
</body></html>
"""
