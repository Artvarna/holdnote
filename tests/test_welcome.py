"""A new user's first minutes (references/welcome.md, setup.md), 2026-12-22.

The welcome card prints once, under a completed answer, without what the user
just did; setup is one file and one screen; and a first Trading 212 export,
with no pies.md, gives the holdings instead of a halt.
"""

from __future__ import annotations

import io
import re
import sys
from contextlib import redirect_stdout
from decimal import Decimal
from pathlib import Path

import pytest

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT / "tests"))
sys.path.insert(0, str(ROOT / "scripts"))

import contract  # noqa: E402
import import_holdings as ih  # noqa: E402
from register import cfi  # noqa: E402
import render  # noqa: E402
import t212_holdings as t  # noqa: E402
from test_t212_holdings import buy, sell, write_export  # noqa: E402

WORLD = "IE00BFY0GT14"
APPLE = "US0378331005"
PORTFOLIO = (ROOT / "tests" / "fixtures" / "portfolio-from-export.md").read_text(encoding="utf-8")
MARKET = (ROOT / "tests" / "fixtures" / "week-ahead-sp500.md").read_text(encoding="utf-8")


def welcomed(draft: str) -> str:
    return draft.replace("\nSOURCES\n", "\nWelcome:         new user\n\nSOURCES\n", 1)


# --- the card ----------------------------------------------------------------


def test_a_new_user_sees_what_to_try_next_after_the_answer():
    view = render.report(welcomed(MARKET))
    assert view.count("👋") == 1
    for key in ("buy", "own", "demo"):
        assert render.WELCOME[key] in view
    assert view.index("➡️ **Next**") < view.index("👋") < view.index("\n---\n")


def test_no_card_without_the_line():
    assert "👋" not in render.report(MARKET) and "👋" not in render.report(PORTFOLIO)


def test_the_card_leaves_out_what_they_just_did():
    view = render.report(welcomed(PORTFOLIO))
    assert render.WELCOME["buy"] in view and render.WELCOME["thesis"] in view
    assert render.WELCOME["own"] not in view and render.WELCOME["demo"] not in view
    done = {"STATUS": "Complete.", "METHOD": "Welcome: new user"}
    brief = "\n".join(render._welcome(done, "Fund brief (Mode A, quick)"))
    assert "See what you own" in brief and "Check a stock" not in brief
    buying = "\n".join(render._welcome(done, "Before you buy"))
    assert "See what you own" in buying and "Thinking of buying" not in buying


def test_before_you_buy_comes_first():
    text = (ROOT / "references" / "welcome.md").read_text(encoding="utf-8")
    choices = re.findall(r"^  - `([^`]+)` →", text, re.MULTILINE)
    assert choices == ["Check something before I buy", "See what I own", "Show me an example"]
    assert list(render.WELCOME)[0] == "buy" and render.report(welcomed(MARKET)).index("Thinking of buying") < render.report(welcomed(MARKET)).index("See what you own")


def test_no_card_on_a_halt_a_demo_or_the_tables():
    done = {"STATUS": "Complete.", "METHOD": "Welcome: new user"}
    assert render._welcome({**done, "STATUS": "HALTED - x"}, "Stock brief") == []
    assert render._welcome(done, "Demo + Portfolio (Mode C)") == []
    assert "👋" not in render.report(welcomed(MARKET), tables=True)


def test_the_line_passes_the_contract():
    for draft in (PORTFOLIO, MARKET):
        assert contract.output_problems(welcomed(draft)) == contract.output_problems(draft)


def test_the_reference_and_the_renderer_agree_on_the_line():
    text = (ROOT / "references" / "welcome.md").read_text(encoding="utf-8")
    assert "\nWelcome: new user\n" in text


# --- setup stays short -------------------------------------------------------


def test_setup_is_one_file_and_one_screen():
    text = (ROOT / "references" / "setup.md").read_text(encoding="utf-8")
    steps = text[text.index("## 1. Attach"):text.index("## Full look-through, later")]
    assert re.findall(r"^## (\d)\.", steps, re.MULTILINE) == ["1", "2", "3"]
    screen = steps[steps.index("## 2."):steps.index("## 3.")]
    assert len(re.findall(r"^\d\. \*\*", screen, re.MULTILINE)) == 2
    assert "GitHub" not in steps


def test_the_disclaimer_is_still_shown_in_full():
    text = (ROOT / "references" / "setup.md").read_text(encoding="utf-8")
    for line in ("Holdnote is a research tool, not a financial adviser.",
                 "it never says buy, sell or hold.", "It can be wrong.",
                 "It is not affiliated with or endorsed by Warren Buffett or Berkshire Hathaway."):
        assert line in text


def test_both_editions_answer_start_holdnote():
    full = (ROOT / "SKILL.md").read_text(encoding="utf-8")
    directory = (ROOT / "plugin" / "SKILL.md").read_text(encoding="utf-8")
    assert "`references/welcome.md`" in full
    new = directory[directory.index("## New users"):directory.index("## Route the request")]
    assert "welcome.md" not in directory
    assert not re.search(r"attach|export|screenshot", new, re.IGNORECASE)  # it can't read one


# --- a first Trading 212 export ----------------------------------------------


def first_run(tmp_path, *args: str, rows=None, copies: int = 1) -> tuple[int, str, Path]:
    data = tmp_path / "data"
    data.mkdir(exist_ok=True)
    rows = rows or [
        buy(isin=WORLD, name="SPDR MSCI World UCITS ETF", qty="2.0", total="92.05",
            time="2025-11-03 10:00:00+00:00", tx_id="EOF1"),
        buy(isin=APPLE, ticker="AAPL", name="Apple", qty="1.5", price="230.0000000000",
            total="345.00", time="2025-12-01 10:00:00+00:00", tx_id="EOF2")]
    for n in range(copies):
        write_export(data, f"export{n}.csv", rows)
    out, buf = tmp_path / "holdings.csv", io.StringIO()
    with redirect_stdout(buf):
        code = t.main(["--data-dir", str(data), "--ownership", str(tmp_path / "none.md"),
                       "--holdings-only", "--holdings-csv", str(out), *cfi(), *args])
    return code, buf.getvalue(), out


def test_a_first_export_needs_no_pies_file(tmp_path):
    code, text, out = first_run(tmp_path, "--own-account")
    assert code == 0, text
    held = {h.isin: h for h in ih.load_holdings(out).holdings}
    assert held[WORLD].quantity == Decimal("2") and held[WORLD].kind == "fund"
    assert held[APPLE].quantity == Decimal("1.5") and held[APPLE].kind == "stock"
    assert "anything bought before 2025-11-03 is missing" in text


def test_overlapping_exports_count_each_trade_once(tmp_path):
    code, _, out = first_run(tmp_path, "--own-account", copies=2)
    assert code == 0
    assert {h.isin: h.quantity for h in ih.load_holdings(out).holdings}[WORLD] == Decimal("2")


def test_whose_account_it_is_is_asked_never_assumed(tmp_path):
    code, text, out = first_run(tmp_path)
    assert code == 1 and "only theirs" in text and not out.exists()


def test_a_shared_account_counts_from_their_first_deposit(tmp_path):
    code, _, out = first_run(tmp_path, "--cutoff", "2025-11-20")
    assert code == 0 and [h.isin for h in ih.load_holdings(out).holdings] == [APPLE]


def test_everything_sold_leaves_no_file(tmp_path):
    rows = [buy(isin=APPLE, qty="1.0", time="2025-11-03 10:00:00+00:00", tx_id="EOF1"),
            sell(isin=APPLE, qty="1.0", time="2025-12-03 10:00:00+00:00", tx_id="EOF2")]
    code, text, out = first_run(tmp_path, "--own-account", rows=rows)
    assert code == 1 and "nothing is held" in text and not out.exists()


def test_the_two_ownership_answers_exclude_each_other(tmp_path):
    with pytest.raises(SystemExit):
        first_run(tmp_path, "--own-account", "--cutoff", "2025-11-20")


@pytest.mark.parametrize("column", ["Time", "Time (UTC)"])
def test_the_importer_knows_old_and_current_trading212_files(tmp_path, column):
    f = tmp_path / "t212.csv"
    f.write_text(f"Action,{column},ISIN,Ticker,Name,No. of shares\n"
                 f"Market buy,2026-01-02 10:00:00,{APPLE},AAPL,Apple,1\n", encoding="utf-8")
    buf = io.StringIO()
    with redirect_stdout(buf):
        code = ih.main([str(f), "-o", str(tmp_path / "h.csv")])
    assert code == 1 and "Trading 212, first time" in buf.getvalue()


# --- the review of 2026-12-22 ------------------------------------------------


def saved(tmp_path) -> Path:
    path = tmp_path / "holdings.csv"
    path.write_text("# as_of: 2025-11-10\n# source: x\n"
                    "isin,ticker,name,kind,quantity,group,target_pct,value,value_ccy\n"
                    f"{WORLD},SPPW,World,fund,1,ETF,80,,\n"
                    f"{APPLE},AAPL,Apple,fund,1,Mine,15,,\n"
                    "US67066G1040,NVDA,NVIDIA,stock,1,Mine,5,,\n", encoding="utf-8")
    return path


def test_a_new_export_keeps_the_users_kinds_groups_and_targets(tmp_path):
    saved(tmp_path)
    code, text, out = first_run(tmp_path, "--own-account")
    assert code == 0, text
    held = {h.isin: h for h in ih.load_holdings(out).holdings}
    assert (held[WORLD].quantity, held[WORLD].group, held[WORLD].target) == (Decimal("2"), "ETF", Decimal("80"))
    assert (held[APPLE].kind, held[APPLE].group, held[APPLE].target) == ("fund", "Mine", Decimal("15"))
    assert "No longer held, removed: NVDA" in text


@pytest.mark.parametrize("rows", [
    [buy(isin=APPLE, qty="1.0", time="2025-11-03 10:00:00+00:00", tx_id="EOF1"),
     sell(isin=APPLE, qty="1.0", time="2025-12-03 10:00:00+00:00", tx_id="EOF2")],
    [sell(isin=APPLE, qty="1.0", time="2025-12-03 10:00:00+00:00", tx_id="EOF2")]])
def test_a_refused_export_leaves_the_saved_file_alone(tmp_path, rows):
    before = saved(tmp_path).read_text(encoding="utf-8")
    code, _, out = first_run(tmp_path, "--own-account", rows=rows)
    assert code in (1, 2) and out.read_text(encoding="utf-8") == before
    assert not list(tmp_path.glob("*.new"))


def test_setup_works_with_nothing_to_attach():
    text = (ROOT / "references" / "setup.md").read_text(encoding="utf-8")
    assert 'Say "later".' in text and "keep theses or tripwires" in text


def test_targets_are_never_a_question_of_their_own():
    text = (ROOT / "references" / "any-broker.md").read_text(encoding="utf-8")
    assert "Ask once whether they want target" not in text


def test_a_shared_account_is_never_read_from_a_screenshot():
    # The holdings screen shows everybody's shares (review, 2026-12-22).
    text = (ROOT / "references" / "any-broker.md").read_text(encoding="utf-8")
    first = text[text.index("## Trading 212, first time"):text.index("## The file")]
    assert "**Shared account:** never a screenshot" in " ".join(first.split())
    assert "Trading 212 included" in (ROOT / "SKILL.md").read_text(encoding="utf-8")


def test_the_typed_example_gives_a_first_report_anywhere(tmp_path):
    # The example in the setup message, as any-broker step 1 writes it down:
    # with values it weighs without a price fetched (second review, 2026-12-22).
    import market_weights as mw
    text = (ROOT / "references" / "setup.md").read_text(encoding="utf-8")
    assert '"VWCE 12 shares €1,596, AAPL 3.5 shares €672"' in text
    typed, out = tmp_path / "holdings-input.csv", tmp_path / "h.csv"
    typed.write_text('ticker,name,isin,quantity,value\nVWCE,,,12,"€1,596"\nAAPL,,,3.5,€672\n', encoding="utf-8")
    with redirect_stdout(io.StringIO()):
        assert ih.main([str(typed), "-o", str(out)]) == 0
    with redirect_stdout(io.StringIO()) as buf:
        assert mw.main(["--holdings", str(out)]) == 0
    assert "| 70.37 |" in buf.getvalue() and "| 29.63 |" in buf.getvalue()


def test_the_handed_over_trading212_file_carries_the_day_it_was_confirmed(tmp_path):
    _, _, out = first_run(tmp_path, "--own-account")
    with redirect_stdout(io.StringIO()):
        assert ih.main([str(out), "-o", str(out), "--handover", str(tmp_path / "given"),
                        "--as-of", "2026-12-22"]) == 0
    assert (tmp_path / "given" / "holdnote-holdings-2026-12-22.csv").is_file()
    assert "Trading 212 history export" in ih.load_holdings(out).source
