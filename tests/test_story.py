"""render.py's story view: a portfolio answer in sentences (RULES.md Part IV
v13, 2026-12-03). Every figure in it is a cell the draft prints, exactly as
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
import test_brief_layout as tb  # noqa: E402

NUMBER = re.compile(r"\d[\d,]*(?:\.\d+)?")


@pytest.fixture(scope="module")
def draft() -> str:
    text, _ = demo.build(demo.ORDER, proof=False)
    return text


def body(out: str) -> str:
    return out.split("\n---\n")[0]


def test_a_portfolio_answer_opens_as_a_story(draft):
    out = render.report(draft)
    assert "### " not in body(out)  # no table headings
    assert re.search(r"is spread across \*\*[\d,]+ companies\*\*, through two funds and two stocks", out)
    assert re.search(r"The biggest company is \*\*.+ at \d+\.\d{2}%\*\*", out)
    assert "By country: **" in out and "By sector: **" in out


def test_every_figure_is_a_cell_of_the_draft(draft):
    out = body(render.report(draft))
    printed = {n.replace(",", "") for n in NUMBER.findall(draft)}
    for n in NUMBER.findall(out):
        assert n.replace(",", "") in printed, f"{n} is not in the draft"


def test_the_story_names_every_table_and_keeps_every_warning(draft):
    out = render.report(draft)
    result = contract.split_sections(draft)["RESULT"]
    import card
    for name in card.tables(result):
        assert name in out.split("*The tables: ", 1)[1]
    for w in render._warnings(contract.split_sections(draft)["METHOD"]):
        assert w in out
    assert '"show the tables"' in out


def test_no_word_of_judgement(draft):
    assert contract.banned_hits(render.report(draft)) == []
    low = render.report(draft).lower()
    for word in ("too much", "risky", "concentrated", "overweight", "underweight",
                 "rebalance", "diversified", "you should"):
        assert word not in low


def test_show_the_tables_prints_every_table_from_the_same_draft(draft):
    out = render.report(draft, tables=True)
    assert out == render.render(draft)
    import card
    for name in card.tables(contract.split_sections(draft)["RESULT"]):
        assert f"### {name}\n" in out


def test_a_brief_keeps_its_tables():
    brief = tb.brief(tb.FULL + tb.NOTES)
    assert render.story(brief) is None
    assert render.report(brief) == render.render(brief)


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
    assert "### Look-through" in capsys.readouterr().out
