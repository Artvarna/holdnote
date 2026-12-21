"""Fund finder: references/fund-finder.md, RULES.md rule 6 v18.

SYNTHETIC. The issuers, funds, ISINs' figures and every number are invented;
the ISINs are valid by their check digit only. Nothing here is a record of a
run (RULES.md rule 15).
"""

from __future__ import annotations

import re
import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent))
sys.path.insert(0, str(Path(__file__).resolve().parent.parent / "scripts"))

import contract  # noqa: E402
import render  # noqa: E402


class view:  # the report with figures read out of their monospace again
    report = staticmethod(lambda *a, **k: render.unmono(render.report(*a, **k)))
    render = staticmethod(lambda *a, **k: render.unmono(render.render(*a, **k)))

REPO = Path(__file__).resolve().parent.parent

TLDR = [
    "Found:     4 share classes of 3 funds from 3 issuers",
    "TER range: 0.12% to 0.45%",
    "",
]
HEADER = ("| Issuer | Fund | ISIN | Class | Domicile | Replication | TER | "
          "Tracking difference 2025 | Dividend withholding | Fund size | Inception |")
FUNDS = [
    "Funds (tracking Index One, 4 share classes)",
    HEADER,
    "|---|---|---|---|---|---|---|---|---|---|---|",
    "| Issuer A | Fund A Index One | IE00B441G979 | Dist | Ireland | Physical, sampled | 0.20% "
    "| −0.10pp | 13.8% (FY to 2026-06) | USD 107,200m (2026-09-30) | 2010-09-30 |",
    "| Issuer A | Fund A Index One | IE00B4L5Y983 | Acc | Ireland | Physical, sampled | 0.20% "
    "| −0.12pp | 13.8% (FY to 2026-06) | USD 107,200m (2026-09-30) | 2009-09-25 |",
    "| Issuer B | Fund B Index One | IE00BFY0GT14 | Acc | Ireland | Physical, sampled | 0.12% "
    "| −0.06pp | 14.4% (FY to 2026-03) | USD 13,900m (2026-10-31) | 2019-02-28 |",
    "| Issuer C | Fund C Index One Swap | LU0274208692 | Acc | Luxembourg | Synthetic (swap) "
    "| 0.45% | +0.08pp | Not comparable — swap-based | USD 4,900m (2026-10-31) | 2006-12-22 |",
    "",
]
EXCLUDED = [
    "Not included",
    "| Candidate | ISIN | Reason |",
    "|---|---|---|",
    "| Fund A Index One ESG | IE00BFNM3J75 | Different index: Index One ESG Screened |",
    '| Fund D Index One Hedged | IE00BZ1BS790 | Hedged share class (say "include hedged") |',
    "",
]
METHOD = [
    "METHOD",
    "Build:             test",
    "Index:             Index One (net), as the user named it",
    "Discovery:         catalogue 2 · Issuer A 2 · Issuer B 1 · Issuer C 1 · database 6 "
    "(discovery only)",
    "Confirmed by:      each row's KID or factsheet names the index; ISIN on the document "
    "matches the row",
    "Order:             issuer A–Z, then fund, then ISIN; never by a figure (RULES.md rule 6)",
    'Share classes:     unhedged only — 1 hedged class not shown (say "include hedged")',
    "Tracking basis:    calendar year 2025 for every row",
    "Ledger:            2 rows from ledger/ (scripts/ledger.py), 2 fetched this run",
    "Withholding basis: fund level — withholding tax ÷ gross dividend income in each "
    "sub-fund's last audited annual report; the investor's own tax is out of scope",
    "Confirmation:      all rows checked",
    "Conflict:          none",
    "Columns suppressed: none",
    'Next:              say "quick brief on IE00BFY0GT14" for one fund',
    "",
]


def output(body: list[str], *, method: list[str] | None = None) -> str:
    lines = [
        "=== Index One — UCITS ETFs tracking it · fund finder ===",
        "STATUS: Complete.",
        "",
        "CONTEXT",
        "Data as of:       2026-12-09",
        "Latest period:    factsheets as of 2026-09-30 to 2026-10-31; tracking difference "
        "calendar year 2025",
        "Currency / units: TER and dividend withholding in %; tracking difference in pp; "
        "fund size in each fund's base currency, millions, not converted",
        "Not available:    none",
        "Coverage:         4 share classes briefed of 6 candidates found · 3 issuers searched",
        "",
        "RESULT",
        "Mode: Fund finder",
        *body,
        *(METHOD if method is None else method),
        "SOURCES",
        "| URL | Title | Published | Retrieved (UTC) |",
        "|---|---|---|---|",
        "| https://example.com/a.pdf | Fund A factsheet | 2026-09-30 | 2026-12-09 10:00 UTC |",
        "| https://example.com/b.pdf | Fund B factsheet | 2026-10-31 | 2026-12-09 10:01 UTC |",
    ]
    return "\n".join(lines) + "\n"


def finder(tldr: list[str] = TLDR, funds: list[str] = FUNDS,
           excluded: list[str] = EXCLUDED) -> str:
    return output(tldr + funds + excluded)


def problems(text: str) -> list[str]:
    return contract.fund_finder_problems(contract.split_sections(text))


def swap(rows: list[str], old: str, new: str) -> list[str]:
    assert any(old in r for r in rows), old
    return [r.replace(old, new) for r in rows]


def test_a_fund_finder_passes_every_contract_check():
    assert contract.output_problems(finder()) == []


def test_nothing_found_is_a_valid_result():
    funds = FUNDS[:3] + ["| None | — | — | — | — | — | — | — | — | — | — |", ""]
    funds[0] = "Funds (tracking Index One, 0 share classes)"
    excluded = EXCLUDED[:3] + ["| None | — | — |", ""]
    assert contract.output_problems(finder(["Found: none", ""], funds, excluded)) == []


def test_rows_are_ordered_by_name_never_by_a_figure():
    by_ter = FUNDS[:3] + [FUNDS[5], FUNDS[3], FUNDS[4], FUNDS[6], ""]
    assert any("never ordered by a figure" in p for p in problems(finder(funds=by_ter)))


def test_both_tables_print():
    assert any("missing tables" in p for p in problems(finder(excluded=[])))


def test_the_tracking_year_is_in_the_header():
    funds = swap(FUNDS, "Tracking difference 2025", "Tracking difference")
    assert any("tracking year" in p for p in problems(finder(funds=funds)))


def test_one_tracking_period_for_the_column():
    funds = swap(FUNDS, "| −0.06pp |", "| −0.06pp (1 year to 2026-09-30) |")
    assert any("tracking difference" in p for p in problems(finder(funds=funds)))
    funds = swap(FUNDS, "| −0.06pp |",
                 "| Not available — factsheet gives 12 months to 2026-09-30 only |")
    assert problems(finder(funds=funds)) == []


def test_a_bad_isin_is_caught():
    funds = swap(FUNDS, "IE00BFY0GT14", "IE00BFY0GT15")
    assert any("not a valid ISIN" in p for p in problems(finder(funds=funds)))


def test_one_isin_is_one_row():
    funds = swap(FUNDS, "IE00B441G979", "IE00B4L5Y983")
    assert any("on two rows" in p for p in problems(finder(funds=funds)))


def test_the_heading_counts_the_rows():
    funds = swap(FUNDS, "4 share classes)", "5 share classes)")
    assert any("heading says 5" in p for p in problems(finder(funds=funds)))


def test_a_swap_fund_withholding_is_not_comparable():
    funds = swap(FUNDS, "Not comparable — swap-based", "0.0% (FY to 2025-12)")
    assert any("substitute basket" in p for p in problems(finder(funds=funds)))


def test_withholding_carries_its_fiscal_year():
    funds = swap(FUNDS, "14.4% (FY to 2026-03)", "15%")
    assert any("Dividend withholding" in p for p in problems(finder(funds=funds)))


def test_every_exclusion_has_a_listed_reason():
    excluded = swap(EXCLUDED, "Different index: Index One ESG Screened", "Too small")
    assert any("is not one of" in p for p in problems(finder(excluded=excluded)))


def test_no_winner_in_words_or_marks():
    tldr = swap(TLDR, "0.12% to 0.45%", "0.12% to 0.45% (cheapest: Fund B)")
    assert any("a winner" in p for p in problems(finder(tldr=tldr)))
    funds = swap(FUNDS, "| 0.12% |", "| **0.12%** |")
    assert any("a mark on one row" in p for p in problems(finder(funds=funds)))


def test_the_tldr_restates_the_table():
    tldr = swap(TLDR, "from 3 issuers", "from 4 issuers")
    assert any("TL;DR Found:" in p for p in problems(finder(tldr=tldr)))
    tldr = swap(TLDR, "0.12% to 0.45%", "0.10% to 0.45%")
    assert any("TER range" in p for p in problems(finder(tldr=tldr)))


def test_method_lines_are_required():
    method = [m for m in METHOD if not m.startswith("Withholding basis:")]
    assert any("Withholding basis:" in p for p in problems(output(TLDR + FUNDS + EXCLUDED,
                                                                  method=method)))


def test_the_render_names_the_mode_and_keeps_every_row():
    out = view.render(finder())
    assert "Fund finder" in out
    assert "> 🔎 **Found** 4 share classes of 3 funds from 3 issuers" in out
    for isin in ("IE00B4L5Y983", "IE00B441G979", "IE00BFY0GT14", "LU0274208692"):
        assert isin in out


def test_the_spec_and_routing_name_the_mode():
    skill = (REPO / "SKILL.md").read_text(encoding="utf-8")
    rules = (REPO / "RULES.md").read_text(encoding="utf-8")
    assert "references/fund-finder.md" in skill
    assert "`Mode: Fund finder`" in skill
    assert "Mode: Fund finder" in rules
    assert (REPO / "references" / "fund-finder.md").is_file()


# -- review fixes, 2026-12-09 -----------------------------------------------


def test_an_index_called_leaders_is_not_a_winner():
    excluded = swap(EXCLUDED, "Different index: Index One ESG Screened",
                    "Different index: Index One ESG Leaders")
    assert problems(finder(excluded=excluded)) == []


def test_a_fund_with_no_dividends_is_not_applicable():
    funds = swap(FUNDS, "14.4% (FY to 2026-03)", "Not applicable — no dividend income")
    assert problems(finder(funds=funds)) == []


def test_the_report_prints_a_compact_table_and_the_tables_view_prints_the_full_one():
    out = view.report(finder())
    assert "| Fund | 💸 Fee | 🎯 vs index 2025 | 🧾 Div. tax |" in out
    # Fund A's two share classes share one row; a value that differs names its class
    assert "| **Issuer A · Fund A Index One** | ▰▰▱▱▱ 0.20% | Dist −0.10 pts · Acc −0.12 pts | 13.8% |" in out
    assert "| **Issuer B · Fund B Index One** | ▰▱▱▱▱ 0.12% | −0.06 pts | 14.4% |" in out
    assert "| **Issuer C · Fund C Index One Swap** | ▰▰▰▰▰ 0.45% | +0.08 pts | swap |" in out
    assert "- Issuer A · Fund A Index One · Dist `IE00B441G979` · Acc `IE00B4L5Y983`" in out
    assert "*💸 yearly fee · 🎯 2025 gap to the index, after costs · 🧾 dividends lost to foreign tax*" in out
    assert "| Issuer | Fund | ISIN |" not in out
    assert "| Issuer | Fund | ISIN |" in view.report(finder(), tables=True)


def test_fee_bars_scale_to_the_highest_ter_and_mark_no_fund():
    out = view.report(finder())
    bars = re.findall(r"\| ([▰▱]+) (\S+%) \|", out)
    assert [ter for _, ter in bars] == ["0.20%", "0.12%", "0.45%"]  # table order, not fee order
    assert all(len(b) == 5 for b, _ in bars)
    assert bars[2][0] == "▰" * 5  # the highest fills the bar
    assert bars[1][0].count("▰") == 1  # 0.12 / 0.45 * 5 = 1
    rows = [ln for ln in out.splitlines() if ln.startswith("| **")]
    assert all(ln.count("**") == 2 for ln in rows)  # every name bold alike, nothing else


def test_a_short_name_is_the_issuer_when_every_fund_is_issuer_plus_the_index():
    names = swap(swap(FUNDS, "Fund A Index One", "Issuer A Index One"), "Fund B Index One", "Issuer B Index One")
    names = swap(names, "Fund C Index One Swap", "Issuer C Index One")
    out = view.report(finder(funds=names))
    assert "| **Issuer A** |" in out and "- Issuer C · Acc `LU0274208692`" in out


def test_a_gap_shows_new_or_a_dash_with_its_reason_and_the_tables_keep_every_cell():
    gaps = swap(FUNDS, "| −0.06pp |", "| Not available — launched 2025-06-12 |")
    gaps = swap(gaps, "| 14.4% (FY to 2026-03) |", "| Not available — annual report not mapped |")
    out = view.report(finder(funds=gaps))
    assert "| **Issuer B · Fund B Index One** | ▰▱▱▱▱ 0.12% | new | — |" in out
    assert "new = too new to measure*" in out
    assert "*— Issuer B · Fund B Index One div. tax: annual report not mapped*" in out
    tables = view.report(finder(funds=gaps), tables=True)
    for line in gaps[3:7]:
        for cell in [c.strip() for c in line.strip("|").split("|")]:
            assert cell in tables, cell


def test_every_answer_has_the_header_and_a_finder_says_it_does_not_pick():
    out = view.report(finder())
    assert out.splitlines()[0] == "🔎 **HOLDNOTE** · Fund finder · Wed 9 Dec 2026"
    assert "🤝 **No pick** — your call" in out
    assert render._section("Funds") in out and render._section("Not included") in out
    assert "1 on another index · 1 hedged · names in **\"show the tables\"**" in out


def test_the_market_wide_router_sends_finder_questions_to_the_finder():
    text = (REPO / "references" / "market-context.md").read_text(encoding="utf-8")
    test_0b = text.index("0b. **Every fund tracking an index asked for**")
    assert test_0b < text.index("1. **Possessive or first-person ownership scope**")
    assert "references/fund-finder.md" in text[test_0b:test_0b + 400]


def test_no_list_in_the_portfolio_view_is_sorted_by_ter():
    text = (REPO / "references" / "portfolio-view.md").read_text(encoding="utf-8")
    assert "sorted by TER" not in text and "Sort by TER" not in text


# -- live-run fixes, 2026-12-09 ---------------------------------------------


def test_a_share_class_over_the_run_cap_is_not_briefed_yet():
    excluded = EXCLUDED[:3] + [
        '| Fund E Index One | IE00B3YLTY66 | Not briefed this run — say "continue" |', ""]
    assert problems(finder(excluded=excluded)) == []


def test_the_ledger_line_is_required():
    method = [m for m in METHOD if not m.startswith("Ledger:")]
    assert any("Ledger:" in p for p in problems(output(TLDR + FUNDS + EXCLUDED, method=method)))


def test_the_spec_maps_each_issuer_route_and_caps_the_run():
    spec = (REPO / "references" / "fund-finder.md").read_text(encoding="utf-8")
    assert "scripts/ledger.py lookup" in spec
    assert "At most 8 share classes are fetched per run" in spec
    assert "1-GENERIC-EN-AR-IRISH-SPDR-I.pdf" in spec
    assert "Non-reclaimable overseas income withholding tax" in spec
    assert "never a document" in spec  # third-party data pages


def test_ledger_cells_pass_the_finders_cell_check():
    import ledger
    for isin, entry in ledger.lookup(["IE00B4L5Y983", "IE00B0M62Q58", "IE00BFY0GT14"],
                                     year=2025).items():
        funds = swap(FUNDS, "13.8% (FY to 2026-06)", entry["withholding"]["cell"])
        funds = swap(funds, "| −0.12pp |", f"| {entry['tracking']['cell']} |")
        assert problems(finder(funds=funds)) == [], isin


# -- final touches -----------------------------------------------------------


def test_the_specs_own_example_passes_the_checker():
    """The spec's example tables are what a run copies: they must pass."""
    import re
    spec = (REPO / "references" / "fund-finder.md").read_text(encoding="utf-8")
    blocks = re.findall(r"```\n(.*?)```", spec, re.S)
    funds = next(b for b in blocks if b.startswith("Funds ("))
    excluded = next(b for b in blocks if b.startswith("Not included"))
    tldr = next(b for b in blocks if b.startswith("Found:"))
    method = next(b for b in blocks if b.startswith("Build:"))
    text = output([*tldr.splitlines(), "", *funds.splitlines(), "", *excluded.splitlines(), ""],
                  method=["METHOD", *method.splitlines(), ""])
    assert contract.fund_finder_problems(contract.split_sections(text)) == []


def test_a_ledger_reading_has_an_issue_form():
    form = (REPO / ".github" / "ISSUE_TEMPLATE" / "ledger.yml").read_text(encoding="utf-8")
    assert "as printed" in form and "printed page" in form
    assert "ledger.yml" in (REPO / "references" / "fund-finder.md").read_text(encoding="utf-8")


def test_the_compact_view_does_not_repeat_what_the_table_says():
    out = view.report(finder())
    tables = view.report(finder(), tables=True)
    assert "*Not available:" not in out and "*Tracking " not in out
    assert out.splitlines()[0].count(" · ") == 2  # no units: each figure carries its own
    assert "*Tracking " in tables  # the tables view keeps its caption
