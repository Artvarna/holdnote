"""Tests for scripts/card.py: the shareable portfolio card.

The card is drawn from a checked Mode C draft. It must carry only the draft's
own percentages -- never a quantity, close, value or amount -- label the demo
as synthetic, and refuse a draft whose look-through is Not available.
"""

from __future__ import annotations

import re
import sys
from pathlib import Path

import pytest

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT / "scripts"))
sys.path.insert(0, str(ROOT / "tests"))

import card  # noqa: E402
import demo  # noqa: E402


@pytest.fixture(scope="module")
def demo_draft(tmp_path_factory) -> Path:
    path = tmp_path_factory.mktemp("demo") / "draft.md"
    draft, _ = demo.build(demo.ORDER, proof=False)
    path.write_text(draft, encoding="utf-8")
    return path


def svg_text(svg: str) -> str:
    return " ".join(re.findall(r">([^<]+)</text>", svg))


def test_demo_card_draws_the_drafts_own_figures(demo_draft, tmp_path):
    written = card.make(demo_draft, tmp_path)
    assert written[0].name == "card.svg"
    text = svg_text(written[0].read_text(encoding="utf-8"))
    assert "DEMO · SYNTHETIC PORTFOLIO" in text
    # Expected figures come from the draft, so a new snapshot changes nothing here
    t = card.tables(demo_draft.read_text(encoding="utf-8").split("RESULT", 1)[1])
    bets = [r for r in t["Hidden bets"][1:] if r[0] != "none"]
    hero = max(bets, key=lambda r: card.Decimal(r[4]))  # most Added by the others
    assert f"{hero[0]}: {hero[3]}% of the portfolio, reached through 3 holdings" in text
    routes = dict(part.rsplit(" ", 1) for part in hero[1].split(" · "))
    assert (f"{routes['Direct']}% owned directly, {routes['via SPYI']}% through SPYI and "
            f"{routes['via SPY5']}% through SPY5") in text
    us = next(r for r in t["Countries"][1:] if r[0] == "United States")
    assert f"United States {us[-1]}%" in text
    pair = t["Holdings"][1]
    n = pair[1].split()[0]
    assert f"FUND OVERLAP {pair[-1]}% SPYI and SPY5 share {n} companies" in text  # labels are set in caps
    # The top 10 table prints Look-through's own cells
    first = sorted(t["Look-through"][1:], key=lambda r: -card.Decimal(r[-1]))[0]
    assert f"1 {first[0]} " + " ".join(f"{c}%" if c != "-" else "–" for c in first[1:]) in text
    assert "not financial advice" in text


def test_hidden_bets_panel_says_which_companies_it_counts(demo_draft, tmp_path):
    # Hidden bets lists companies of 1.00% or more; the two funds alone share
    # hundreds. "10 companies reached twice or more" undercounted (2026-12-03).
    text = svg_text(card.make(demo_draft, tmp_path)[0].read_text(encoding="utf-8"))
    t = card.tables(demo_draft.read_text(encoding="utf-8").split("RESULT", 1)[1])
    n = len([r for r in t["Hidden bets"][1:] if r[0] != "none"])
    assert f"{n} companies of 1%+ in 2+ holdings" in text
    assert "reached twice or more" not in text


def test_mirror_card_uses_one_minus_sign(tmp_path):
    summary = {"twin": "lazy", "as_of": "2026-10-30", "from": "2025-09-01",
               "benchmark": "a demo fund", "gap_pct": "-5.70%", "basis": "money deposited",
               "picks_pct": "-0.32%", "waiting_pct": "-6.02%",
               "holdings_pct": {"AAA": "-2.24%", "BBB": "+1.00%"},
               "months": 13, "trades": 8, "demo": True}
    ops = card.mirror_layout(summary, card.Fonts())
    shown = " ".join(o.s for o in ops if isinstance(o, card.Text))
    assert "-" not in re.sub(r"[A-Za-z]-[A-Za-z]|\d{4}-\d{2}-\d{2}", "", shown).replace(" - ", " ")
    assert "\u22125.70%" in shown and "\u22122.24%" in shown and "\u22126.02%" in shown


def test_card_carries_no_amounts(demo_draft, tmp_path):
    draft = demo_draft.read_text(encoding="utf-8")
    text = svg_text(card.make(demo_draft, tmp_path)[0].read_text(encoding="utf-8"))
    alloc = card.tables(draft.split("RESULT", 1)[1])["Allocation"]
    header = alloc[0]
    # Quantities are small integers a rank or count can equal; the bare-number
    # check below covers them
    for column in ("Close", "Value (EUR)"):
        i = header.index(column)
        for row in alloc[1:]:
            value = row[i].split()[-1] if row[i] else ""
            if value:
                assert not re.search(rf"(?<![\d.,]){re.escape(value)}(?![\d.,%])", text), \
                    f"{column} {row[i]} is on the card"
    assert "EUR" not in text and "USD" not in text
    # Every bare number is a count or the date, never an amount
    c = card.read(draft)
    bare = re.findall(r"(?<![\w.,])\d[\d,]*(?:\.\d+)?(?![\d.,%]|-\d)",
                      text.replace(card._date(c.as_of), ""))
    counts = {f"{c.companies:,}", str(len(c.funds)), str(c.direct), f"{int(c.overlap[1]):,}",
              str(c.hidden[0]), str(len(c.hero[1])),  # companies and routes counted
              *(str(i) for i in range(1, 11))}  # the table's ranks
    assert set(bare) <= counts, bare


def test_every_percentage_on_the_card_is_in_the_draft(demo_draft, tmp_path):
    draft = demo_draft.read_text(encoding="utf-8")
    text = svg_text(card.make(demo_draft, tmp_path)[0].read_text(encoding="utf-8"))
    c = card.read(draft)
    # The folded Other parts: the Total row minus the named ones
    others = {f"{v:.2f}" for label, v in c.countries + c.sectors if label == "Other"}
    for value in re.findall(r"(\d+\.\d{2})%", text):
        assert value in draft or value in others, f"{value}% is not a figure of the draft"


def test_card_refuses_a_draft_without_lookthrough(demo_draft, tmp_path, capsys):
    draft = demo_draft.read_text(encoding="utf-8")
    broken = re.sub(r"Look-through \(market weights[^\n]*\n(\|[^\n]*\n)+",
                    "Look-through\n| Company | Total |\n|---|---|\n"
                    "| all | Not available - no --prices file, so no market weights |\n", draft)
    path = tmp_path / "broken.md"
    path.write_text(broken, encoding="utf-8")
    assert card.main([str(path), "--out", str(tmp_path / "out")]) == 1
    assert "No card: Look-through is Not available - no --prices file" in capsys.readouterr().out
    assert not (tmp_path / "out" / "card.svg").exists()


def test_fund_only_hero_says_none_is_owned_directly():
    c = card.Card(as_of="2026-10-15", demo=False, funds=["A", "B"], direct=0, companies=3000,
                  top=[("NVIDIA Corporation", card.Decimal("4.57"))],
                  hero=("NVIDIA Corporation", [("via A", card.Decimal("2.60")),
                                               ("via B", card.Decimal("1.97"))],
                        card.Decimal("4.57"), card.Decimal("1.97")),
                  countries=[], sectors=[], overlap=None)
    text = svg_text(card.svg(card.layout(c, card.Fonts())))
    assert "2.60% through A and 1.97% through B" in text
    assert "owned directly" not in text
    assert "DEMO" not in text
    assert "3,000 companies inside 2 funds" in text and "As of 15 Oct 2026" in text


def test_without_pillow_the_svg_is_still_written(demo_draft, tmp_path, monkeypatch):
    monkeypatch.setattr(card.Fonts, "__init__", lambda self: (setattr(self, "ok", False),
                                                              setattr(self, "cache", {}))[0])
    written = card.make(demo_draft, tmp_path)
    assert [p.name for p in written] == ["card.svg", "story.svg", "wide.svg"]


def test_a_partial_lookthrough_is_said_on_the_card(demo_draft, tmp_path):
    draft = demo_draft.read_text(encoding="utf-8").replace(
        "Look-through (market weights, as of", "Look-through (top-10 depth, partial; market weights, as of", 1)
    assert card.read(draft).partial
    path = tmp_path / "partial.md"
    path.write_text(draft, encoding="utf-8")
    text = svg_text(card.make(path, tmp_path)[0].read_text(encoding="utf-8"))
    assert "PARTIAL · TOP-10 DEPTH" in text or "DEMO · SYNTHETIC PORTFOLIO" in text
    c = card.read(draft)
    c.demo = False
    assert "PARTIAL · TOP-10 DEPTH" in svg_text(card.svg(card.layout(c, card.Fonts())))


def test_whole_portfolio_parts_add_to_100_on_the_card():
    # Cells rounded one by one can leave a Total row at 100.04 (the demo's
    # Sectors on 2026-10-16); the card's Other is what the named parts leave.
    rows = [["Sector", "Direct", "via A", "Total"],
            ["Tech", "-", "27.41", "27.41"], ["Discretionary", "7.21", "7.33", "14.54"],
            ["Staples", "8.46", "4.07", "12.53"], ["Financials", "-", "12.51", "12.51"],
            ["Industrials", "-", "11.00", "11.00"], ["Health Care", "-", "11.00", "11.00"],
            ["Energy", "-", "11.05", "11.05"], ["Total", "15.67", "84.37", "100.04"]]
    parts = card._buckets(rows, 3)
    assert parts[-1] == ("Other", card.Decimal("45.52"))
    assert sum(v for _, v in parts) == 100


def test_a_partial_table_keeps_its_own_total():
    rows = [["Sector", "via A", "Total"], ["Tech", "30.00", "30.00"], ["Rest", "20.00", "20.00"],
            ["Total", "50.00", "50.00"]]
    assert card._buckets(rows, 1) == [("Tech", card.Decimal("30.00")), ("Other", card.Decimal("20.00"))]


def test_own_shares_read_as_shares_not_a_place():
    c = card.Card(as_of="2026-10-15", demo=False, funds=["A"], direct=1, companies=3000,
                  top=[("NVIDIA Corporation", card.Decimal("5.00"))],
                  hero=("NVIDIA Corporation", [("Direct", card.Decimal("1.00")),
                                               ("via A", card.Decimal("4.00"))],
                        card.Decimal("5.00"), card.Decimal("1.00")),
                  countries=[], sectors=[], overlap=None)
    text = svg_text(card.svg(card.layout(c, card.Fonts())))
    assert "4.00% through A and 1.00% owned directly" in text
    assert "inside your own shares" not in text


def test_mirror_card_draws_percentages_and_no_amount(tmp_path):
    import json as _json
    import subprocess as _sp
    repo = Path(__file__).resolve().parents[1]
    summary = tmp_path / "m.json"
    _sp.run([sys.executable, str(repo / "scripts" / "mirror.py"), "report", "--demo",
             "--nav", str(repo / "demo/mirror/nav.csv"),
             "--prices", str(repo / "demo/mirror/prices.json"),
             "--transactions", str(repo / "demo/mirror/transactions.csv"),
             "--label", "a synthetic demo index fund", "--json", str(summary)],
            check=True, capture_output=True)
    data = _json.loads(summary.read_text())
    proc = _sp.run([sys.executable, str(repo / "scripts" / "card.py"), "--mirror", str(summary),
                    "--out", str(tmp_path / "out")], capture_output=True, text=True)
    assert proc.returncode == 0, proc.stdout
    drawn = (tmp_path / "out" / "mirror-card.svg").read_text()
    assert data["gap_pct"].replace("-", "\u2212", 1) in drawn and "DEMO · SYNTHETIC" in drawn  # a true minus sign
    # Only the drawn words: the inlined fonts' base64 can spell "EUR" by chance
    text = _drawn_text(drawn)
    for amount in [data["picks_eur"], data["waiting_eur"], *data["holdings"].values()]:
        assert amount.lstrip("-") not in text, amount
    assert "EUR" not in text and "€" not in text


def test_wide_mirror_card_is_x_shaped_with_percentages_only(tmp_path):
    import json as _json
    import re as _re
    import subprocess as _sp
    repo = Path(__file__).resolve().parents[1]
    summary = tmp_path / "m.json"
    _sp.run([sys.executable, str(repo / "scripts" / "mirror.py"), "report", "--demo",
             "--nav", str(repo / "demo/mirror/nav.csv"),
             "--prices", str(repo / "demo/mirror/prices.json"),
             "--transactions", str(repo / "demo/mirror/transactions.csv"),
             "--label", "a synthetic demo index fund", "--json", str(summary)],
            check=True, capture_output=True)
    data = _json.loads(summary.read_text())
    _sp.run([sys.executable, str(repo / "scripts" / "card.py"), "--mirror", str(summary),
             "--out", str(tmp_path / "out")], check=True, capture_output=True)
    drawn = (tmp_path / "out" / "mirror-wide.svg").read_text()
    assert 'width="1200" height="675"' in drawn
    assert "beat me by" in drawn and data["gap_pct"].lstrip("-") in drawn and data["picks_pct"] in drawn  # the sign is in the words
    text = " ".join(_re.findall(r">([^<]+)</text>", drawn))
    for amount in [data["picks_eur"], data["waiting_eur"], *data["holdings"].values()]:
        assert amount.lstrip("-") not in text, amount
    assert "EUR" not in text and "€" not in text



def _mirror_summary(tmp_path):
    import json as _json
    import subprocess as _sp
    repo = Path(__file__).resolve().parents[1]
    summary = tmp_path / "m.json"
    _sp.run([sys.executable, str(repo / "scripts" / "mirror.py"), "report", "--demo",
             "--nav", str(repo / "demo/mirror/nav.csv"),
             "--prices", str(repo / "demo/mirror/prices.json"),
             "--transactions", str(repo / "demo/mirror/transactions.csv"),
             "--label", "a synthetic demo index fund", "--json", str(summary)],
            check=True, capture_output=True)
    return _json.loads(summary.read_text())


def _drawn_text(svg_text):
    import re as _re
    return " ".join(_re.findall(r">([^<]+)</text>", svg_text))


def test_mirror_story_says_who_won_in_words_and_carries_no_amount(tmp_path):
    import card
    data = _mirror_summary(tmp_path)
    fonts = card.Fonts()
    for gap, words in [("-5.70%", "My lazy twin beat me by 5.70%"),
                       ("+0.61%", "I beat my lazy twin by 0.61%"),
                       ("0.00%", "My lazy twin and I tied at 0.00%")]:
        text = _drawn_text(card.svg(card.mirror_story_layout({**data, "gap_pct": gap}, fonts)))
        assert words in text, (gap, text[:200])
        for amount in [data["picks_eur"], data["waiting_eur"], *data["holdings"].values()]:
            assert amount.lstrip("-") not in text, amount
        assert "EUR" not in text and "€" not in text
    picks = _drawn_text(card.svg(card.mirror_story_layout({**data, "twin": "picks"}, fonts)))
    assert "The index beat my picks by" in picks and "Best:" in picks


def test_share_images_fit_their_formats(tmp_path):
    import card
    data = _mirror_summary(tmp_path)
    fonts = card.Fonts()
    story = card.svg(card.mirror_story_layout(data, fonts))
    wide = card.svg(card.mirror_wide_layout(data, fonts))
    assert 'width="1080" height="1920"' in story and 'width="1200" height="675"' in wide
    # a story keeps its text clear of the apps' own buttons: y 250 to 1650
    import re as _re
    ys = [float(y) for y in _re.findall(r'<text x="[^"]+" y="([^"]+)"', story)]
    assert min(ys) >= 250 and max(ys) <= 1650, (min(ys), max(ys))


def test_portfolio_story_from_the_demo(demo_draft):
    import card
    c = card.read(demo_draft.read_text())
    text = _drawn_text(card.svg(card.portfolio_story_layout(c, card.Fonts())))
    held = len(c.funds) + c.direct
    assert f"I bought {held} things." in text and f"{c.companies:,}" in text
    name, routes, total, _ = c.hero
    assert f"{card.short_name(name)}: {card.pct(total)} of everything," in text
    assert f"through {len(routes)} holdings." in text
