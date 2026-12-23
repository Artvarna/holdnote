"""render.py's story view: a portfolio answer in sentences (RULES.md
v17, 2026-12-03). Every figure in it is a cell the draft prints, exactly as
printed; it names every table it does not tell; it carries every warning; and
it never applies outside a complete portfolio answer."""
from __future__ import annotations

import re
import sys
from pathlib import Path

import pytest

REPO = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(REPO / "scripts"))
sys.path.insert(0, str(REPO / "tests"))

import contract  # noqa: E402
import demo  # noqa: E402
import render  # noqa: E402


class view:  # the report with figures read out of their monospace again
    report = staticmethod(lambda *a, **k: render.unmono(render.report(*a, **k)))
    render = staticmethod(lambda *a, **k: render.unmono(render.render(*a, **k)))
import test_brief_layout as tb  # noqa: E402

NUMBER = re.compile(r"\d[\d,]*(?:\.\d+)?")


@pytest.fixture(scope="module")
def draft() -> str:
    text, _ = demo.build(demo.ORDER, proof=False)
    return text


def body(out: str) -> str:
    return out.split("\n---\n")[0]


def test_a_portfolio_answer_opens_as_a_story(draft):
    out = view.report(draft)
    assert "### " not in body(out)  # no table headings
    assert re.search(r"is spread across \*\*[\d,]+ companies\*\*, through two funds and two stocks", out)
    assert re.search(r"The biggest company is \*\*.+ at \d+\.\d{2}%\*\*", out)
    assert "By country: **" in out and "By sector: **" in out


def test_every_figure_is_a_cell_of_the_draft(draft):
    out = body(view.report(draft))
    printed = {n.replace(",", "") for n in NUMBER.findall(draft)}
    for n in NUMBER.findall(out):
        assert n.replace(",", "") in printed, f"{n} is not in the draft"


def test_the_story_counts_its_tables_and_keeps_every_warning(draft):
    out = view.report(draft)
    result = contract.split_sections(draft)["RESULT"]
    import card
    n = len(card.tables(result))
    assert f"*{render._count(n, 'table').capitalize()} behind this · say **\"show the tables\"***" in out
    for w in render._warnings(contract.split_sections(draft)["METHOD"]):
        assert render._plain(w) in out
    assert '"show the tables"' in out


def test_no_word_of_judgement(draft):
    assert contract.banned_hits(view.report(draft)) == []
    low = view.report(draft).lower()
    for word in ("too much", "risky", "concentrated", "overweight", "underweight",
                 "rebalance", "diversified", "you should"):
        assert word not in low


def test_show_the_tables_prints_every_table_from_the_same_draft(draft):
    out = view.report(draft, tables=True)
    assert out == view.render(draft, cards=False)  # every column (2026-12-21)
    import card
    for name in card.tables(contract.split_sections(draft)["RESULT"]):
        assert render._section(name) + "\n" in out


def test_a_brief_is_a_summary_and_show_the_tables_prints_them_all():
    brief = tb.brief(tb.FULL + tb.NOTES)
    assert render.story(brief) is None
    assert view.report(brief) == view.render(brief, summary=True)
    assert view.report(brief, tables=True) == view.render(brief, cards=False)


def test_a_halt_keeps_the_table_view(draft):
    halted = draft.replace("STATUS: Complete.", "STATUS: Halted - weights do not sum (99.10)", 1)
    assert halted != draft
    assert render.story(halted) is None


def test_the_command_line_takes_tables(draft, tmp_path, capsys):
    path = tmp_path / "draft.md"
    path.write_text(draft, encoding="utf-8")
    assert render.main(["render.py", str(path)]) == 0
    assert "The biggest company is" in capsys.readouterr().out
    assert render.main(["render.py", "--tables", str(path)]) == 0
    assert render._section("Look-through") in capsys.readouterr().out


@pytest.mark.parametrize("mode,title,label", [
    ("Any broker + Portfolio (Mode C)", "## Your portfolio", "💼 **HOLDNOTE** · Portfolio, from your export · "),
    ("Portfolio (Mode C)", "## Your portfolio", "💼 **HOLDNOTE** · Portfolio · "),
])
def test_a_users_portfolio_is_titled_in_words(draft, mode, title, label):
    # "Any broker + Portfolio (Mode C)" printed as the title until 2026-12-03
    mine = draft.replace("Mode: Demo + Portfolio (Mode C)", f"Mode: {mode}")
    for out in (view.report(mine), view.render(mine)):
        assert out.splitlines()[0].startswith(label)
        assert out.splitlines()[1] == title
    told = view.report(mine)
    assert "Your €" in told and "You own it" in told
    assert "This portfolio" not in told


def test_one_source_warning_reads_plainly():
    w = ("**Confirmation:** SPYI, SPY5 closes rest on one source, Yahoo Finance (the "
         "London Stock Exchange did not answer); KO, AMZN match Yahoo Finance (KO 0.000%)")
    assert render._plain(w) == "**One source only:** the SPYI and SPY5 closes, from Yahoo Finance."
    one = "**Confirmation:** AAA closes rest on one source, the exchange (no second source)"
    assert render._plain(one) == "**One source only:** the AAA close, from the exchange."
    # two reasons inside one bracket: the demo line since 2026-12-23
    both = ("**Confirmation:** SPYI, SPY5, KO, AMZN closes rest on one source, Yahoo Finance "
            "(the London Stock Exchange did not answer the snapshot job; Nasdaq did not answer "
            "the snapshot job); GOOGL match Yahoo Finance (GOOGL 0.000%)")
    assert render._plain(both) == ("**One source only:** the SPYI, SPY5, KO and AMZN closes, "
                                   "from Yahoo Finance.")
    mirror = "**Confirmation:** these closes rest on one source: AAPL, MSFT, NVDA"
    assert render._plain(mirror) == "**One source only:** the AAPL, MSFT and NVDA closes."
    assert render._plain("**Stale:** factsheet 2026-08-31") == "**Stale:** factsheet 2026-08-31"


def test_a_long_holding_line_is_cut_and_says_where_the_rest_are(draft):
    import card
    result = contract.split_sections(draft)["RESULT"]
    shown = render.HOLDINGS_SHOWN
    try:
        render.HOLDINGS_SHOWN = 2
        out = view.report(draft)
    finally:
        render.HOLDINGS_SHOWN = shown
    line = next(ln for ln in out.splitlines() if ln.startswith("⚖️ By holding:"))
    n = len([r for r in card.tables(result)["Allocation"][1:] if r[1].lower() != "total"])
    assert line.count("(target") == 2 and f"{n - 2} more in Allocation" in line


def test_each_story_line_opens_with_its_icon(draft):
    out = body(view.report(draft))
    for icon, start in (("🧺", "This portfolio"), ("🏢", "The biggest company"),
                        ("🏙️", "Next is"), ("🌍", "By country"), ("🏭", "By sector"),
                        ("🔗", "SPYI and SPY5"), ("⚖️", "By holding")):
        assert any(ln.startswith(f"{icon} {start}") for ln in out.splitlines()), start
    assert "(target 60.00%)" in out
