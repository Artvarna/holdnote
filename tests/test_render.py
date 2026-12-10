"""scripts/render.py: the chat view of a checked draft (RULES.md Part IV v12).

SYNTHETIC drafts from test_brief_layout; no figure is a record of a run.
"""

from __future__ import annotations

import re
import sys
from pathlib import Path

REPO = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(REPO / "scripts"))
sys.path.insert(0, str(REPO / "tests"))

import contract  # noqa: E402
import render  # noqa: E402


class view:  # the report with figures read out of their monospace again
    report = staticmethod(lambda *a, **k: render.unmono(render.report(*a, **k)))
    render = staticmethod(lambda *a, **k: render.unmono(render.render(*a, **k)))
import test_brief_layout as tb  # noqa: E402

BRIEF = tb.brief(tb.FULL + tb.NOTES)
CHECKLIST = tb.brief(tb.CHECKLIST, mode="Buffett checklist")
NUMBER = re.compile(r"[-+−]?\d[\d,]*(?:\.\d+)?%?")


def test_every_result_table_survives_under_a_plain_heading():
    # Headings carry no emoji since 2026-10-21: the icons stay in result cells.
    out = view.render(BRIEF)
    for name in contract.result_tables(contract.split_sections(BRIEF)["RESULT"]):
        assert re.search(rf"^{re.escape(render._section(name))}$", out, re.MULTILINE), name


def test_no_number_is_invented_and_none_is_lost():
    draft_result = contract.split_sections(BRIEF)["RESULT"]
    out = view.render(BRIEF)
    body = out.split("\n---\n")[0]
    assert set(NUMBER.findall(draft_result)) <= set(NUMBER.findall(body))
    allowed = set(NUMBER.findall(BRIEF))
    assert set(NUMBER.findall(body)) <= allowed


def test_results_become_icons_and_the_scorecard_folds_its_label():
    out = view.render(BRIEF)
    assert "| **Moat** · Gross margin, FY2016–FY2025 | 38.1% → 46.2% | Stable or rising | ✅ |" in out
    assert "| **Margin of safety** · Owner-earnings yield vs 10y Treasury | 3.1% vs 4.2% | Yield above Treasury | ❌ |" in out
    assert "| 📄 Filing | Supply concentration in one region | 10-K FY2025, Item 1A | 🆕 New |" in out


def test_tldr_is_a_box_and_the_header_is_one_line():
    out = view.render(BRIEF).splitlines()
    # one header line: the mode's icon, the brand, the route, the date, the units
    assert out[0] == "📈 **HOLDNOTE** · Stock brief · 2026-10-11 · USD millions"
    assert out[1] == "## AAA · Company A Inc."
    assert "Complete" not in view.render(BRIEF)
    assert "> 🎩 **Scorecard** 4 of 6 met · 1 not met · 1 not available  " in out


def test_every_report_ends_with_the_disclaimer_and_proof_hint():
    for draft in (BRIEF, CHECKLIST):
        out = view.render(draft)
        assert out.rstrip().endswith(f"*{render.DISCLAIMER}*")
        assert "Not financial advice" in render.DISCLAIMER
        assert "Buffett" not in render.DISCLAIMER  # removed from every report 2026-10-21
        assert '**"show proof"** for the working' in out


def test_warnings_surface_and_routine_method_lines_do_not():
    draft = BRIEF.replace("Columns suppressed: none\n",
                          "Columns suppressed: none\nConflict: price 229.28 [Nasdaq] vs 230.48 [Yahoo]\n")
    out = view.render(draft)
    assert "### ⚠️ Check first" in out
    assert "- **Conflict:** price 229.28 [Nasdaq] vs 230.48 [Yahoo]" in out
    assert "Detail tables" not in out and "Columns suppressed" not in out


def test_the_checklist_renders_its_filters():
    out = view.render(CHECKLIST)
    assert render._section("Four filters") in out and render._section("Your position") in out
    assert "> 🧰 **Filters** 2 yes · 1 not sure · scorecard 4 of 6 met  " in out
    assert "| 2. Lasting economics | Moat Met, Capital efficiency Met | Met |" in out  # Answer stays words


def test_a_halt_says_so_and_points_to_proof():
    halted = ("STATUS: Halted - weight sum 97.2 outside 99.9-100.1\n\nCONTEXT\nData as of: 2026-10-11\n\n"
              "METHOD\nBuild: test\n\nPROOF\nsum 97.2\n\nSOURCES\n- local file x.csv n/a — local file\n")
    out = view.render(halted)
    assert out.splitlines()[1].startswith("⛔ **Stopped** · weight sum 97.2")
    assert 'say **"show proof"** to see which check' in out


def test_reworded_risk_gets_its_own_icon():
    draft = tb.brief(tb.SCORECARD + tb.KEY_NUMBERS + tb.WHAT_CHANGED + tb.REWORDED)
    assert "✏️ Reworded" in view.render(draft)


def test_the_header_keeps_only_the_first_units_clause():
    draft = BRIEF.replace("Currency / units: USD millions · reported, not adjusted",
                          "Currency / units: USD millions; cash never summed across currencies")
    line = view.render(draft).splitlines()[0]
    assert line == "📈 **HOLDNOTE** · Stock brief · 2026-10-11 · USD millions"


# Terminal numbers (2026-12-10): every figure in monospace, nothing else.

def test_figures_print_in_monospace():
    out = render.render(BRIEF)
    assert "`38.1%` → `46.2%`" in out
    assert "`15.2–24.0%`" in out  # a range stays one figure
    for line in ("💸 ▰ `0.14%` fee a year", "TER range `0.07%` to `0.15%`",
                 "USD `4,781m` (2026-07-31)", "**Amazon at `10.13%`**",
                 "| TER | `0.22%` | `0.20%` | `-0.02pp` |", "🎯 `−0.06` pts vs the index"):
        assert render._mono(render.unmono(line)) == line, line


def test_years_dates_counts_names_and_isins_stay_plain():
    for line in ("S&P 500 since 2019-07-23, 6 share classes", "FY2016–FY2025 · 4/7",
                 "`IE00B3RBWM25` Dist", "outside 99.9-100.1", "Tracking 2025: n/a (launched 2026)"):
        assert render._mono(line) == line, line
    out = render.render(BRIEF)
    head, foot = out.split("\n---\n")
    assert "`" not in foot  # the footer and disclaimer are untouched
    assert all("`" not in ln for ln in head.splitlines()
               if ln.startswith(("#", "➡️", "📈 **HOLDNOTE**")))


def test_monospace_changes_no_value():
    out = render.render(BRIEF)
    assert render.unmono(out).count("`") <= out.count("`")
    assert render.unmono(out) == view.render(BRIEF)
    for line in out.splitlines():
        assert render._mono(line) == line  # a second pass adds nothing


def test_a_figure_ending_a_sentence_or_carrying_a_currency_sign_is_still_one_figure():
    assert render._mono("then Apple 4.70%, NVIDIA 3.40% and Microsoft 3.14%.") == \
        "then Apple `4.70%`, NVIDIA `3.40%` and Microsoft `3.14%`."
    assert render._mono("This portfolio's €24,729.83 is") == "This portfolio's `€24,729.83` is"
    assert render._mono("version 1.2.3 · 1,2345") == "version 1.2.3 · 1,2345"


def test_whole_numbers_in_a_table_are_figures_but_item_numbers_and_years_are_not():
    assert render._mono("| Operating income | 300 | -40 | 2019 |") == "| Operating income | `300` | `-40` | 2019 |"
    assert render._mono("Filing: 8-K, Item 2.02 Results") == "Filing: 8-K, Item 2.02 Results"
    assert render._mono("USD 900–950 million") == "USD `900–950` million"
    assert render.unmono(render._mono("| x | 300 | -40 |")) == "| x | 300 | -40 |"


def test_every_section_the_renderer_prints_has_an_icon():
    import test_head_to_head as h, test_price_move as pm, test_earnings_recap as er
    for draft in (BRIEF, CHECKLIST, h.funds(), h.stocks(), pm.stock(), er.output()):
        for tables in (False, True):
            heads = [ln for ln in render.report(draft, tables=tables).splitlines() if ln.startswith("### ")]
            for head in heads:
                assert not head[4].isascii(), head  # an icon, not a bare name
