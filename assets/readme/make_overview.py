#!/usr/bin/env python3
"""Rebuild assets/readme/holdnote-overview.png, the README's top image.

    python3 assets/readme/make_overview.py

Every figure on it comes from the built-in demo (scripts/demo.py and the
Decision Mirror demo), read through scripts/card.py, so the image can never
show a number Holdnote does not produce. Drawn with card.py's own palette,
fonts and logo. Not shipped in the skill zip.
"""

from __future__ import annotations

import json
import subprocess
import sys
import tempfile
from decimal import Decimal
from pathlib import Path

REPO = Path(__file__).resolve().parents[2]
sys.path.insert(0, str(REPO / "scripts"))

import card  # noqa: E402
from card import (ACCENT, ACCENT_TEXT, INK, MUTED, ON_ACCENT, PANEL, PAPER, RULE,  # noqa: E402
                  SEGMENTS, Fonts, Rect, Text, _logo, _minus, pct, short_name)

W, H = 1600, 1000
PAD = 80
OUT = REPO / "assets" / "readme" / "holdnote-overview.png"


def demo_inputs(tmp: Path) -> tuple[card.Card, dict]:
    draft = tmp / "draft.md"
    subprocess.run([sys.executable, str(REPO / "scripts" / "demo.py"), "--draft", str(draft)],
                   check=True, capture_output=True)
    summary = tmp / "mirror.json"
    subprocess.run([sys.executable, str(REPO / "scripts" / "mirror.py"), "report", "--demo",
                    "--nav", str(REPO / "demo/mirror/nav.csv"),
                    "--prices", str(REPO / "demo/mirror/prices.json"),
                    "--transactions", str(REPO / "demo/mirror/transactions.csv"),
                    "--label", "a synthetic demo index fund", "--json", str(summary)],
                   check=True, capture_output=True)
    return card.read(draft.read_text(encoding="utf-8")), json.loads(summary.read_text())


def panel(ops: list, fonts: Fonts, x: float, y: float, w: float, h: float,
          label: str, figure: str, caption: str, accent: bool = False) -> None:
    fill, ink, sub, lab = ((ACCENT, ON_ACCENT, ON_ACCENT, ON_ACCENT) if accent
                           else (PANEL, INK, MUTED, ACCENT_TEXT))
    ops.append(Rect(x, y, w, h, fill, 20))
    ops.append(Text(x + 32, y + 50, label, 16, "mono", lab, spacing=0.8))
    size = card._fit(fonts, [figure], 96, w - 64, face="mono", spacing=-3, floor=48)
    ops.append(Text(x + 30, y + 160, figure, size, "mono", ink, spacing=-3))
    for i, ln in enumerate(card._wrap(fonts, caption, 22, w - 64)[:2]):
        ops.append(Text(x + 32, y + 212 + i * 30, ln, 22, "sans", sub))


def layout(c: card.Card, m: dict, fonts: Fonts) -> list:
    ops: list = [Rect(0, 0, W, H, PAPER)]
    room = W - 2 * PAD
    _logo(ops, PAD, 70, 40)
    tag = "FREE · OPEN SOURCE · CLAUDE SKILL"
    tw = fonts.width(tag, 15, "mono", 0.8) + 40
    ops.append(Rect(W - PAD - tw, 68, tw, 44, PANEL, 22))
    ops.append(Text(W - PAD - 20, 96, tag, 15, "mono", MUTED, "end", 0.8))

    ops.append(Text(PAD, 262, "Know what you hold.", 104, "display", INK, spacing=-2.6))
    ops.append(Text(PAD, 330, "Read the filing, not the feed.", 36, "display-semi", ACCENT_TEXT,
                    spacing=-0.4))
    ops.append(Text(PAD, 384, "Holdnote reads fund holdings files, company filings and KIDs, "
                    "then shows you what you actually own.", 24, "sans", MUTED))

    gap = 32
    pw = (room - 2 * gap) / 3
    y, ph = 452, 290
    held = len(c.funds) + c.direct
    panel(ops, fonts, PAD, y, pw, ph, "LOOK-THROUGH", f"{c.companies:,}",
          f"companies inside the {held} things this demo portfolio bought", accent=True)
    name, routes, total, _ = c.hero
    panel(ops, fonts, PAD + pw + gap, y, pw, ph, "HIDDEN BETS", pct(total),
          f"is {short_name(name)}, owned through {len(routes)} holdings at once")
    panel(ops, fonts, PAD + 2 * (pw + gap), y, pw, ph, "DECISION MIRROR", _minus(m["gap_pct"]),
          "me vs a lazy twin who bought the S&P\u00a0500 and never touched it")

    # the hero's routes, as the bar the share cards draw
    by = y + ph + 56
    ops.append(Text(PAD, by, f"How {short_name(name)} gets in", 22, "sans-bold", INK))
    bx = PAD
    ordered = sorted(routes, key=lambda r: -r[1])
    for i, (label, v) in enumerate(ordered):
        seg = float(v / total) * room
        ops.append(Rect(bx, by + 22, max(seg - 6, 4), 26, SEGMENTS[i % len(SEGMENTS)], 6))
        bx += seg
    lx = PAD
    for i, (label, v) in enumerate(ordered):
        text = card._route_label(label)
        ops.append(Rect(lx, by + 76, 16, 16, SEGMENTS[i % len(SEGMENTS)], 4))
        ops.append(Text(lx + 26, by + 91, text, 20, "sans", INK))
        ops.append(Text(lx + 26 + fonts.width(text, 20) + 10, by + 91, pct(v), 20, "mono", INK))
        lx += 26 + fonts.width(text, 20) + fonts.width(pct(v), 20, "mono") + 48

    ops.append(Rect(PAD, H - 92, room, 1, RULE))
    ops.append(Text(PAD, H - 50, "Built-in demo portfolio, synthetic · every number sourced · "
                    "never says buy or sell", 19, "sans", MUTED))
    ops.append(Text(W - PAD, H - 50, card.REPO, 19, "sans-bold", ACCENT_TEXT, "end"))
    return ops


def main() -> int:
    fonts = Fonts()
    if not fonts.ok:
        print("Pillow and the bundled fonts are needed")
        return 1
    with tempfile.TemporaryDirectory() as tmp:
        c, m = demo_inputs(Path(tmp))
    if not (c.companies and c.hero):
        print("the demo draft lacks the look-through count or the hidden-bets hero")
        return 1
    card.png(layout(c, m, fonts), fonts, OUT)
    print(OUT.relative_to(REPO).as_posix())
    return 0


if __name__ == "__main__":
    sys.exit(main())
