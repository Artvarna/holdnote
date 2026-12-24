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
    ("Technology companies make up 35.08% of it", "It is a cheap fund", "verdict word"),
    ("| IUSA | IE0031442068 | 0.07% | Paid out | 2026-12-19 |\n| SPY5 | IE00B6YX5C33 | 0.03% | Paid out | 2026-12-19 |",
     "| SPY5 | IE00B6YX5C33 | 0.03% | Paid out | 2026-12-19 |\n| IUSA | IE0031442068 | 0.07% | Paid out | 2026-12-19 |", "A to Z"),
    ("| 0.07% | Kept in the fund |", "| 0.07% | yes |", "Dividends 'yes'"),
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
        assert "| " + " | ".join(r) + " |" in CSPX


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
    assert ("Mode: Before you buy\nMode: Your answers\nMode: Fund overlap\n", "") in edits["RULES.md"]
    assert "references/before-you-buy.md" not in build_plugin.SKILL_FILES
    assert "before-you-buy" not in edits["references/checklist.md"][0][1]


# --- flaws found on 2026-12-24, each kept fixed ------------------------------

def _year(day, close, eps, paid):
    return dt.date.fromisoformat(day), Decimal(close), Decimal(eps), Decimal(paid)


def test_a_dividend_that_stopped_is_shown_not_dropped():
    rows = before.past(Decimal(10), [_year("2025-12-31", "8", "1", "0.4"), _year("2026-12-31", "9", "1", "0")])
    assert rows[1] == ["Dividend yield", "0%", "5.00% (Dec 2025), 0% (Dec 2026)"]
    was = next(ln for ln in AAPL.splitlines() if ln.startswith("| Dividend yield"))
    text = AAPL.replace(was, "| " + " | ".join(rows[1]) + " | closes |")
    assert found(text) == []
    assert "No dividend for the last year" in render.report(text)


def test_a_london_price_in_pence_is_refused(capsys):
    args = ["past", "--price", "2500", "--year", "2025-12-31", "2400", "1.5", "0.6", "--year", "2026-12-31", "2450", "1.6", "0.7"]
    assert before.main(args) == 2
    assert "pence" in capsys.readouterr().out


def test_only_the_last_three_year_ends_are_kept():
    rows = before.past(Decimal(10), [_year(f"{y}-12-31", "8", "1", "0") for y in (2022, 2023, 2024, 2025, 2026)])
    assert rows[0][2] == "8.0x (Dec 2024), 8.0x (Dec 2025), 8.0x (Dec 2026)"


@pytest.mark.parametrize("name", ["VUAA", "IE00BFMXXD54"])
def test_a_class_the_ledger_lacks_still_gets_its_neighbours(name, capsys):
    assert before.main(["peers", name]) == 0
    out = capsys.readouterr().out
    assert "read its own fee" in out and "| CSPX |" in out and "Same index: S&P 500" in out


def test_an_unknown_fund_takes_the_index_by_name(capsys):
    assert before.main(["peers", "SPYL", "--index", "s&p 500"]) == 0
    assert "| SPY5 |" in capsys.readouterr().out
    assert before.main(["peers", "IE00BLNMYC90"]) == 1


def test_every_compared_fund_says_what_it_does_with_dividends():
    for group in before.SAME_INDEX.values():
        assert all(before.dividends(i) in ("Kept in the fund", "Paid out") for i in group)
    assert before.dividends("IE00B3XXRP09") == "Paid out"  # its catalogue row also names the Acc class


def test_the_report_does_not_pass_a_few_funds_off_as_all_and_says_who_pays_out():
    fee = next(ln for ln in render.report(CSPX).splitlines() if "Fee:" in ln)
    assert "Some other funds" in fee and "Dividends stay in the fund" in fee and "(dividends paid out)" in fee


def test_old_fees_are_named(monkeypatch, capsys):
    monkeypatch.setattr(before, "OLD_DAYS", -9999)
    before.main(["peers", "CSPX"])
    assert "Old: CSPX, IUSA, SPY5, VUSA" in capsys.readouterr().out


def test_a_stopped_run_owes_no_tables():
    head, _, rest = AAPL.replace("Complete.", "Halted - no price could be read").partition("Price\n|")
    text = head + "METHOD" + rest.partition("METHOD")[2]
    assert found(text) == []
    assert "Stopped" in render.report(text)


@pytest.mark.parametrize("line", ["Great-West Lifeco sells insurance in Canada.", "Good Energy sells power to homes."])
def test_company_names_that_open_with_a_leaning_word(line):
    was = next(ln for ln in AAPL.splitlines() if ln.startswith("What it is:"))
    assert found(AAPL.replace(was, "What it is: " + line)) == []
    assert found(AAPL.replace(was, "What it is: A good company that sells power.")) != []


# --- values from other countries, 2026-12-24 ---------------------------------

def test_a_report_in_leva_against_a_price_in_euro():
    rows = before.past(Decimal("2.00"), [_year("2025-12-31", "3.80", "0.3911660", "0.1955830")], rate=Decimal("1.95583"))
    assert rows[0][1] == "10.0x" and rows[1][1] == "5.00%"


def test_a_company_with_no_year_end_on_the_market():
    rows = before.past(Decimal("152.91"), [], eps=Decimal("-9.15"), listed="Nov 2026")
    assert rows == [["Price to earnings", "Not available — no profit in the last 12 months",
                     "Not available — listed since Nov 2026"]]
    lines = AAPL.splitlines()
    drop = [ln for ln in lines if ln.startswith(("| Price to earnings", "| Dividend yield"))]
    text = AAPL.replace(drop[0] + "\n" + drop[1], "| " + " | ".join(rows[0]) + " | S-1; close |")
    assert found(text) == [] and "No profit in the last 12 months" in render.report(text)


def test_the_prices_date_is_always_printed():
    assert "*Price of 23 Dec*" in render.report(AAPL)
    assert any("close of" in p for p in found(AAPL.replace("close of 2026-12-23", "342.43 on the 23rd")))


def test_an_old_price_is_called_the_newest_found():
    assert "*Price of 23 Oct, the newest found*" in render.report(AAPL.replace("close of 2026-12-23", "close of 2026-10-23"))


def test_a_date_that_does_not_exist_is_a_problem_not_a_crash():
    text = AAPL.replace("close of 2026-12-23", "close of 2026-13-45")
    assert any("close of" in p for p in found(text))
    render.report(text)


@pytest.mark.parametrize("fact", ["Това е много евтин фонд", "Това е добър фонд", "Цената е прекалено висока"])
def test_a_verdict_in_bulgarian_is_caught_too(fact):
    assert any("verdict word" in p for p in found(CSPX.replace("Technology companies make up 35.08% of it", fact)))


def test_dividends_of_every_fund_in_the_ledger():
    """Written out by hand on 2026-12-24. VWCE and VHVG once read as paying
    out, because their catalogue rows also name the sister class."""
    paid = {"VUSA", "VHYL", "IUSA", "ISF", "INRG", "SPY5", "SPYD", "USDV", "SPYW"}
    kept = {"VWCE", "VHVG", "SWDA", "CSPX", "SSAC", "CNDX", "EIMI", "SMEA", "WSML", "IUIT", "SPPW", "SPYI", "MEUD", "MWRD", "PRAW"}
    seen = {before.tickers()[i][0]: before.dividends(i) for i in before.fees()}
    assert len(seen) == 23 and set(seen) <= paid | kept
    assert {t for t, d in seen.items() if d == "Paid out"} == paid & set(seen)
    assert {t for t, d in seen.items() if d == "Kept in the fund"} == kept
    assert before.main(["peers", "VWCE"]) == 0


def test_an_sp500_fund_the_ledger_lacks_needs_no_index(capsys):
    assert before.main(["peers", "SPYL"]) == 0
    assert "| CSPX |" in capsys.readouterr().out


# --- the first run in a new chat, 2026-12-24 -------------------------------------------

OWN = (ROOT / "tests/fixtures/before-cspx-own.md").read_text(encoding="utf-8")


def test_one_company_never_has_two_weights():
    """That run said Apple is 7.82% of CSPX (its holdings file) and 8.15% (the
    factsheet of 30 November) in one answer."""
    assert not contract.output_problems(OWN)
    mixed = OWN.replace("| iShares holdings file | 2026-12-21 |", "| iShares factsheet | 2026-11-30 |")
    assert mixed != OWN and any("before.py biggest" in p for p in contract.output_problems(mixed))


def test_the_ten_biggest_row(capsys, monkeypatch):
    monkeypatch.setattr(before, "OVERLAP", ROOT / "tests/fixtures/overlap-2026-12-23.json")
    monkeypatch.setattr(before, "_fetch", lambda: (_ for _ in ()).throw(OSError()))
    before.overlaps.cache_clear()
    assert before.main(["biggest", "SXR8"]) == 0
    row = capsys.readouterr().out.strip()
    assert row == "| The ten biggest companies make up 38.3% of it; Apple alone is 7.84% | iShares holdings file | 2026-12-21 |" and len(row.split("|")[1].split()) <= contract.BEFORE_FACT_WORDS
    assert before.main(["biggest", "SPYL"]) == 1
    for f in before.overlaps()["funds"]:
        assert len(before.biggest(f["isins"][0])[0].split()) <= contract.BEFORE_FACT_WORDS
    before.overlaps.cache_clear()


def test_no_warning_that_repeats_a_source():
    line = "Confirmation:   the technology share rests on the product page alone (single source)\nConflict:"
    assert any("prints its own source" in p for p in contract.output_problems(OWN.replace("Conflict:", line, 1)))
    price = "Confirmation:   the price rests on one source, the company's page\nConflict:"
    assert not contract.output_problems(AAPL.replace("Conflict:", price, 1))


def test_the_sources_line_covers_every_figure():
    assert any("a figure is dated 2026-12-22" in p for p in contract.output_problems(OWN.replace("to 2026-12-22 ·", "to 2026-12-20 ·")))
