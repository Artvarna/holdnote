"""Before you buy: references/before-you-buy.md, scripts/before.py.

The two fixtures are real answers from 2026-12-24, every figure from the
document its row names.
"""

from __future__ import annotations

import datetime as dt
import re
import sys
from decimal import Decimal
from pathlib import Path

import pytest

ROOT = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(ROOT / "tests"))
sys.path.insert(0, str(ROOT / "scripts"))

import before  # noqa: E402
import contract  # noqa: E402
import render  # noqa: E402

CSPX = (ROOT / "tests/fixtures/before-cspx.md").read_text(encoding="utf-8")
AAPL = (ROOT / "tests/fixtures/before-aapl.md").read_text(encoding="utf-8")


def found(text: str) -> list[str]:
    return contract.before_problems(contract.split_sections(text))


@pytest.mark.parametrize("draft", [CSPX, AAPL])
def test_the_real_answers_pass_every_check(draft):
    assert contract.output_problems(draft) == []


def test_the_mode_name_is_the_only_buy_allowed():
    assert any("bbuy" in p for p in contract.output_problems(CSPX.replace("| Technology companies", "| Buy it: technology companies")))


@pytest.mark.parametrize("old,new,why", [
    ("Dividends stay inside the fund and are reinvested, not paid out to you", "It is a cheap fund", "verdict word"),
    ("| IUSA | IE0031442068 | 0.07% | 2026-12-19 |\n| SPY5 | IE00B6YX5C33 | 0.03% | 2026-12-19 |",
     "| SPY5 | IE00B6YX5C33 | 0.03% | 2026-12-19 |\n| IUSA | IE0031442068 | 0.07% | 2026-12-19 |", "A to Z"),
    ("0.03%", "low", "not a percentage"),
    ("about 500 of the biggest in the US", "about 500 of the biggest in the US " + "and more " * 10, "at most 25"),
    ("| iShares holdings file | 2026-12-21 |", "| iShares holdings file | recent |", "no source or date"),
    ("Worth knowing\n", "Also\n", "tables are"),
])
def test_a_broken_answer_is_caught(old, new, why):
    assert old in CSPX
    assert any(why in p for p in found(CSPX.replace(old, new, 1)))


def test_a_stock_price_is_only_set_beside_its_own_past():
    assert any("three year ends" in p for p in found(AAPL.replace("37.5x (Sep 2024), 34.2x (Sep 2025), 38.0x (Sep 2026)", "market 25.1x")))


def test_a_company_with_no_profit_says_so():
    text = AAPL.replace("| 38.1x |", "| Not available — no profit in the last 12 months |")
    assert found(text) == []
    assert "No profit in the last 12 months" in render.report(text)


@pytest.mark.parametrize("draft,who,not_who", [(CSPX, "Bogle", "Graham"), (AAPL, "Munger", "Bogle")])
def test_the_report_is_short_and_offers_only_investors_that_apply(draft, who, not_who):
    out = render.report(draft)
    offer = next(ln for ln in out.splitlines() if "Investor check" in ln)
    assert "Buffett" in offer and who in offer and not_who not in offer
    assert "No pick" in out and "| ---" not in out
    # Two phone screens, about 1,100 characters each, the links and sources line included
    assert len(re.sub(r"[*#`]", "", out)) < 1500


@pytest.mark.parametrize("draft", [CSPX, AAPL])
def test_every_figure_in_the_report_is_in_the_draft(draft):
    figures = re.findall(r"\d+\.\d+", render.report(draft))
    assert figures and all(f in draft for f in figures)


def test_show_the_tables_still_prints_them():
    assert "| SPY5 |" in render.report(CSPX, tables=True)


def test_the_investors_offered_are_the_lenses_holdnote_has():
    lenses = {n.removesuffix(" lens") for n in contract.LENS_TABLES}
    assert set(render.INVESTORS["Price"][1:]) | set(render.INVESTORS["Cost"][1:]) == lenses
    assert set(render.INVESTORS["Cost"][1:]) == {n.removesuffix(" lens") for n in contract.FUND_LENSES}


def test_peers_puts_the_asked_fund_first_then_a_to_z():
    index, rows = before.peers("cspx")
    assert index == "S&P 500"
    assert [r[0] for r in rows] == ["CSPX", "IUSA", "SPY5", "VUSA"]
    for r in rows:
        assert f"| {r[0]} | {r[1]} | {r[2]} | {r[3]} |" in CSPX


def test_peers_answers_to_the_name_the_person_used():
    assert before.peers("IWDA")[1][0][0] == "IWDA"
    assert before.peers("IE00B4L5Y983")[1][0][1] == "IE00B4L5Y983"
    assert len(before.peers("VWCE")[1]) == 1
    assert before.peers("NOPE") is None


def test_every_same_index_fund_has_a_fee_and_a_ticker():
    fees, names = before.fees(), before.tickers()
    for group in before.SAME_INDEX.values():
        assert all(i in fees and i in names for i in group)


def test_past_does_apples_sums():
    years = [(dt.date(2024, 9, 27), Decimal("227.79"), Decimal("6.08"), Decimal("0.98")),
             (dt.date(2025, 9, 26), Decimal("255.46"), Decimal("7.46"), Decimal("1.02")),
             (dt.date(2026, 9, 25), Decimal("341.07"), Decimal("8.98"), Decimal("1.06"))]
    for r in before.past(Decimal("342.43"), years):
        assert "| " + " | ".join(r) + " |" in AAPL


def test_past_with_a_loss_and_no_dividend():
    rows = before.past(Decimal(10), [(dt.date(2025, 12, 31), Decimal(8), Decimal("0.5"), Decimal(0)),
                                     (dt.date(2026, 12, 31), Decimal(9), Decimal("-1"), Decimal(0))])
    assert rows == [["Price to earnings", "Not available — no profit in the last 12 months",
                     "16.0x (Dec 2025), no profit (Dec 2026)"]]


def test_past_refuses_figures_it_cannot_read(capsys):
    assert before.main(["past", "--price", "1,342", "--year", "2026-09-25", "341.07", "8.98", "1.06"]) == 2
    assert "without commas" in capsys.readouterr().out


@pytest.mark.parametrize("line", [
    "Best Buy sells electronics and appliances in shops and online.",
    "It holds the biggest companies of Great Britain.",
    "Waste Management collects solid waste and recycling from homes.",
    "It makes consumer goods for homes.",
])
def test_names_that_hold_a_leaning_word_are_fine(line):
    was = next(ln for ln in AAPL.splitlines() if ln.startswith("What it is:"))
    assert contract.output_problems(AAPL.replace(was, "What it is: " + line)) == []


def test_best_buy_the_shop_is_allowed_and_a_best_buy_is_not():
    assert contract.banned_hits("Best Buy Co., Inc.") == []
    assert contract.banned_hits("this one is the best buy") != []


def test_the_directory_edition_keeps_its_own_route():
    import build_plugin
    edits = {k: v for k, v in build_plugin.EDITS.items()}
    assert ("Mode: Before you buy\n", "") in edits["RULES.md"]
    assert "references/before-you-buy.md" not in build_plugin.SKILL_FILES
    assert "before-you-buy" not in edits["references/checklist.md"][0][1]
