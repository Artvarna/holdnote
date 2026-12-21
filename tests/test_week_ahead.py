"""Week ahead: references/market-context.md -> Week ahead, RULES.md v20.

"What can I expect next week from the S&P 500" asks for a forecast. The
route says no forecast out loud, then prints where the index stands and the
week's calendar. These tests hold the contract and the rendered view to the
fixes of 2026-12-21: a This week table that held January dates, a
`variant not stated` label on the S&P 500, a headline that was only a
`Not available` line, and a Next line that offered "the addends".
"""

from __future__ import annotations

import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(ROOT / "tests"))
sys.path.insert(0, str(ROOT / "scripts"))

import contract  # noqa: E402
import render  # noqa: E402

DRAFT = (ROOT / "tests" / "fixtures" / "week-ahead-sp500.md").read_text(encoding="utf-8")


def problems(text: str) -> list[str]:
    return contract.output_problems(text)


def week(text: str) -> list[str]:
    return contract.week_ahead_problems(contract.split_sections(text))


def test_the_fixture_passes_the_whole_contract():
    assert problems(DRAFT) == []


def test_a_date_after_the_window_under_this_week_is_caught():
    text = DRAFT.replace(
        "| 2026-12-25 | NYSE closed · Christmas Day | NYSE holiday calendar |",
        "| 2026-12-25 | NYSE closed · Christmas Day | NYSE holiday calendar |\n"
        "| 2027-01-01 | NYSE closed · New Year's Day | NYSE holiday calendar |", 1)
    assert any("2027-01-01 is outside the window" in p for p in week(text))


def test_a_date_inside_the_window_under_after_this_week_is_caught():
    text = DRAFT.replace("| 2027-01-01 | NYSE closed", "| 2026-12-24 | NYSE closed", 1)
    assert any("2026-12-24 is inside the window" in p for p in week(text))


def test_the_answer_line_must_come_first_and_say_no_forecast():
    text = DRAFT.replace("Answer: No forecast — ", "Answer: ", 1)
    assert any("Answer line" in p for p in week(text))
    gone = "\n".join(ln for ln in DRAFT.splitlines() if not ln.startswith("Answer:"))
    assert any("Answer line" in p for p in week(gone))


def test_an_outlook_anywhere_is_caught():
    text = DRAFT.replace("NYSE closes early · 13:00 ET (20:00 Sofia)",
                         "NYSE closes early; stocks historically rise into the holiday", 1)
    assert any("an outlook, not a fact" in p for p in week(text))
    answer = DRAFT.replace("GDP and PCE are out Wed 23 Dec.",
                           "the index tends to rise in the last week of December.", 1)
    assert any("adds an outlook" in p for p in week(answer))


def test_change_percent_is_recomputed_from_the_closes():
    text = DRAFT.replace("| 7,066.17 (2026-12-11) | 7,301.33 (2026-12-18) | +3.33 |",
                         "| 7,066.17 (2026-12-11) | 7,301.33 (2026-12-18) | +3.30 |", 1)
    assert any("Last week Change % is +3.30, the closes give +3.33" in p for p in week(text))


def test_rows_and_columns_are_fixed():
    text = DRAFT.replace("| Year to date |", "| Since inception |", 1)
    assert any("rows are" in p for p in week(text))


def test_a_market_wide_table_is_not_a_week_ahead_table():
    text = DRAFT.replace(
        "\nBackdrop\n",
        "\nIndexes\n| Instrument | Level | Period % | As of |\n|---|---|---|---|\n"
        "| S&P 500 (price, USD) | 7301.33 | +3.33 | 2026-12-18 (NYSE close) |\n\nBackdrop\n", 1)
    assert any("'Indexes' is not a week-ahead table" in p for p in week(text))


def test_untraded_sessions_are_not_listed_as_not_available():
    text = DRAFT.replace("Not available:    none",
                         "Not available:    S&P 500 for 2026-12-21 to 2026-12-25 (not yet traded; no forecast)", 1)
    assert any("Not available lists the forecast" in p for p in week(text))


def test_the_window_and_week_ahead_lines_are_required():
    text = "\n".join(ln for ln in DRAFT.splitlines()
                     if not ln.startswith(("Window:", "Week ahead:")))
    found = week(text)
    assert any("no 'Window:" in p for p in found)
    assert any("Week ahead: on" in p for p in found)


def test_a_headline_index_never_reads_variant_not_stated():
    text = DRAFT.replace("Where it stands — S&P 500 (price, USD)",
                         "Where it stands — S&P 500 (variant not stated, USD)", 1)
    assert any("S&P 500 (variant not stated, USD) is a headline index" in p for p in week(text))


def test_the_headline_rule_holds_in_the_indexes_table_too():
    sections = {
        "CONTEXT": "Not available:    S&P 500 variant",
        "RESULT": "Mode: Market-wide\n\nIndexes\n| Instrument | Level | Period % | As of |\n"
                  "|---|---|---|---|\n| S&P 500 (variant not stated, USD) | 7301.33 | +3.33 | "
                  "2026-12-18 (NYSE close) |",
    }
    assert contract.variant_problems(sections) == [
        "Indexes: S&P 500 is a headline index; print (price, USD) under the headline convention"]


def test_msci_still_reads_variant_not_stated_when_listed():
    sections = {
        "CONTEXT": "Not available:    MSCI World variant",
        "RESULT": "Mode: Market-wide\n\nIndexes\n| Instrument | Level | Period % | As of |\n"
                  "|---|---|---|---|\n| MSCI World (variant not stated, USD) | 4400.10 | +1.00 | "
                  "2026-12-18 (MSCI close) |",
    }
    assert contract.variant_problems(sections) == []


def test_a_next_line_never_offers_the_addends():
    text = DRAFT.replace('or "show proof" for the working',
                         'or "show proof" for the addends', 1)
    assert any("addends" in p for p in problems(text))
    named = DRAFT.replace('or "show proof" for the working', "or see PROOF", 1)
    assert any("names the PROOF section" in p for p in problems(named))


# --------------------------------------------------------------------------
# The rendered view
# --------------------------------------------------------------------------

VIEW = render.render(DRAFT)


def test_the_view_opens_with_the_index_and_the_answer():
    lines = [ln for ln in VIEW.splitlines() if ln.strip()]
    assert lines[0].startswith("🗓️ **HOLDNOTE** · Week ahead · Mon 21 Dec 2026, 10:30 EET")
    assert lines[1] == "## S&P 500 · the week ahead"
    assert lines[2].startswith("> 💬 **Answer** No forecast")
    assert "Not available" not in VIEW


def test_calendar_rows_lead_with_the_weekday():
    assert "- **Wed 23 Dec** — GDP, Q3 2026 third estimate" in VIEW
    assert "- **Fri 1 Jan 2027** — NYSE closed · New Year's Day" in VIEW
    assert "- **Tue 26 – Wed 27 Jan 2027** — Next Fed meeting" in VIEW


def test_where_it_stands_reads_short_dates_and_arrows():
    assert "| Last week | **7,066.17** (11 Dec) | **7,301.33** (18 Dec) | ▲ **3.33** |" in VIEW
    assert "| Year to date | **6,845.50** (31 Dec 2025) | **7,301.33** (18 Dec) | ▲ **6.66** |" in VIEW
    assert "| Month to date | **7,344.73** (30 Nov) | **7,301.33** (18 Dec) | ▼ **0.59** |" in VIEW


def test_january_never_sits_under_this_week():
    this_week = VIEW.split("### 📅 This week", 1)[1].split("###", 1)[0]
    assert "Jan" not in this_week


def test_the_view_says_nothing_about_addends_or_variants():
    assert "addends" not in VIEW
    assert "variant not stated" not in VIEW


# --------------------------------------------------------------------------
# v3.1.1: what the first live run of v3.1.0 got wrong (2026-12-21)
# --------------------------------------------------------------------------


def test_a_time_in_the_date_cell_is_caught():
    text = DRAFT.replace(
        "| 2026-12-23 | GDP, Q3 2026 third estimate · 08:30 ET (15:30 Sofia) |",
        "| 2026-12-23 08:30 ET (15:30 Sofia) | GDP, Q3 2026 third estimate |", 1)
    assert any("the time goes in Event" in p for p in week(text))


def test_a_minor_statistics_release_is_caught():
    text = DRAFT.replace(
        "| 2027-01-01 | NYSE closed",
        "| 2026-12-30 | Metropolitan Area Employment and Unemployment · 10:00 ET (17:00 Sofia) "
        "| BLS release calendar |\n| 2027-01-01 | NYSE closed", 1)
    assert any("Metropolitan Area Employment" in p and "not a headline release" in p
               for p in week(text))


def test_headline_releases_pass():
    text = DRAFT.replace(
        "| 2027-01-01 | NYSE closed · New Year's Day | NYSE holiday calendar |",
        "| 2027-01-01 | NYSE closed · New Year's Day | NYSE holiday calendar |\n"
        "| 2027-01-08 | Employment Situation, December 2026 · 08:30 ET (15:30 Sofia) | BLS release calendar |\n"
        "| 2027-01-13 | Consumer Price Index, December 2026 · 08:30 ET (15:30 Sofia) | BLS release calendar |", 1)
    assert week(text) == []


def test_after_this_week_is_capped():
    extra = "".join(f"| 2027-01-{d:02d} | NYSE closed · test | NYSE holiday calendar |\n"
                    for d in range(2, 8))
    text = DRAFT.replace("| 2027-01-26 to 2027-01-27 |", extra + "| 2027-01-26 to 2027-01-27 |", 1)
    assert any("at most 6" in p for p in week(text))


def test_a_change_in_the_answer_needs_its_unit():
    text = DRAFT.replace("December is -0.59% so far", "Last week +3.33", 1)
    assert any("'+3.33' in the Answer line has no unit" in p for p in week(text))
    assert week(DRAFT.replace("December is -0.59% so far", "the Fed raised +0.25 pp", 1)) == []


def test_dates_and_words_in_the_answer_are_not_changes():
    text = DRAFT.replace("GDP and PCE are out Wed 23 Dec.",
                         "GDP and PCE are out 2026-12-23, Q3 2026.", 1)
    assert week(text) == []


def test_a_time_in_a_date_cell_still_renders_as_a_weekday():
    render._REF_YEAR[0] = 2026
    assert render._weekday("2026-12-23 08:30 ET (15:30 Sofia)") == "Wed 23 Dec · 08:30 ET (15:30 Sofia)"
    assert render._weekday("2027-01-26 to 2027-01-27") == "Tue 26 – Wed 27 Jan 2027"
    assert render._weekday("2026-12-31 to 2027-01-04") == "Thu 31 Dec – Mon 4 Jan 2027"
    assert render._weekday("Fri 25 Dec") == "Fri 25 Dec"
