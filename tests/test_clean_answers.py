"""Clean answers (2026-12-21): one date style in every reader view, a
headline line on market answers, the gaps line under the answer box, and
every market table shown. The draft keeps ISO dates for "show proof"."""

from __future__ import annotations

import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
sys.path[:0] = [str(ROOT / "tests"), str(ROOT / "scripts")]

import render  # noqa: E402
import test_brief_layout as bl  # noqa: E402
import test_market_contract as m  # noqa: E402

MARKET = render.render(m.market_output(), summary=True)


def test_a_market_answer_opens_with_every_index_move_in_table_order():
    line = next(ln for ln in MARKET.splitlines() if ln.startswith("> 🌐"))
    plain = render.plain(line)
    assert plain.startswith("> 🌐 S&P 500 +0.50% · Nasdaq Composite +0.60% · Dow Jones")
    assert "MSCI EM +1.00%" in plain and '*Fri 18 Sep to Fri 25 Sep ("this week")*' in plain
    assert "**S&P 500" not in line  # no index is singled out (rule 6)


def test_a_market_answer_shows_all_its_tables_with_icons():
    for head in ("### 📈 Indexes", "### 🏭 Sectors", "### 🏦 Rates & FX"):
        assert head in MARKET
    assert "more table" not in MARKET


def test_as_of_cells_read_as_days():
    assert "| Fri 25 Sep · NYSE close |" in MARKET
    assert "| Fri 25 Sep |" in MARKET  # a bare date (Rates & FX)
    assert "2026-09-25" not in MARKET


def test_the_header_date_is_a_day_with_its_year_and_keeps_the_time():
    assert MARKET.splitlines()[0] == ("🌐 **HOLDNOTE** · Market · Sun 27 Sep 2026, 13:14 EEST · "
                                      "index points, % change")


def test_the_gaps_line_sits_under_the_answer_box_and_above_the_tables():
    out = render.render(bl.brief(bl.FULL), summary=True).splitlines()
    box = max(i for i, ln in enumerate(out) if ln.startswith("> "))
    gap = next(i for i, ln in enumerate(out) if ln.startswith("*Not available:"))
    table = next(i for i, ln in enumerate(out) if ln.startswith("### "))
    assert box < gap < table


def test_dates_out_of_a_text():
    assert render.undated("Fri 25 Sep · 2026-09-25 · 31 Dec 2025").split() == ["·", "·"]


def test_the_year_shows_only_when_it_is_not_the_runs():
    render._REF_YEAR[0] = 2026
    assert render._day("2026-12-23") == "Wed 23 Dec"
    assert render._day("2027-01-01") == "Fri 1 Jan 2027"
    assert render._day("2026-12-23", year=True) == "Wed 23 Dec 2026"


def test_the_week_ahead_backdrop_reads_its_date_as_a_day():
    draft = (ROOT / "tests" / "fixtures" / "week-ahead-sp500.md").read_text(encoding="utf-8")
    view = render.render(draft)
    assert "| Federal Reserve FOMC statement |" in view
    assert "| Wed 9 Dec | Federal Reserve FOMC statement |" in view
    assert "2026-12-09" not in view


# --- a portfolio answer without look-through (test run of 2026-12-21) -------

EXPORT_ANSWER = (ROOT / "tests" / "fixtures" / "portfolio-from-export.md").read_text(encoding="utf-8")


def test_a_plain_portfolio_answer_opens_with_its_answer():
    view = render.report(EXPORT_ANSWER)
    first = next(ln for ln in view.splitlines() if ln.startswith("> 💼"))
    assert render.plain(first) == ("> 💼 Your €6,968.89 is in three holdings: EIMI 19.58% · "
                                   "VWCE 64.87% · APPLE INC. - COMMON ST 15.55% · *as of Fri 18 Dec*")
    assert view.index("> 💼") < view.index("### ⚖️ Allocation")


def test_the_summary_drops_empty_columns_and_a_lone_group():
    view = render.report(EXPORT_ANSWER)
    assert "| Ticker | Quantity | Value (EUR) | Weight (market) |" in view
    full = render.report(EXPORT_ANSWER, tables=True)
    assert "| Group | Ticker | Quantity | Close | Value (EUR) | Weight (market) | Target | Diff (pp) |" in full


def test_the_exports_own_values_are_not_a_warning():
    assert "Check first" not in render.report(EXPORT_ANSWER)


def test_two_groups_keep_the_group_column():
    two = EXPORT_ANSWER.replace("| Portfolio | APPLE", "| Stocks | APPLE")
    assert "| Group | Ticker |" in render.report(two)
