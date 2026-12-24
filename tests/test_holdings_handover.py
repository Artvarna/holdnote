"""Hand it over: every time Holdnote reads someone's holdings it gives back
holdnote-holdings-<date>.csv, and next time that file is all they attach
(references/any-broker.md -> Hand it over; portfolio-sync.md). 2026-12-21.

The loop is the point: export -> confirmed import -> handed-over file ->
re-attached in a new chat -> the same holdings, with no question asked.
"""

from __future__ import annotations

import io
import sys
from contextlib import redirect_stdout
from decimal import Decimal
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT / "tests"))
sys.path.insert(0, str(ROOT / "scripts"))

import import_holdings as ih  # noqa: E402
from register import cfi  # noqa: E402
import render  # noqa: E402
import t212_holdings as t  # noqa: E402
from test_t212_holdings import buy, write_export, write_ownership, write_pies  # noqa: E402

WORLD = "IE00BFY0GT14"
APPLE = "US0378331005"
EXPORT = ("Ticker,ISIN,Name,Quantity,Price,Value,Date\n"
          f"SPPW,{WORLD},SPDR MSCI World UCITS ETF,12.5,40.1,501.25,2026-12-18\n"
          f"AAPL,{APPLE},Apple Inc,3,230,690,2026-12-18\n")


def run(*args: str) -> tuple[int, str]:
    buf = io.StringIO()
    with redirect_stdout(buf):
        code = ih.main([*args, *cfi()])
    return code, buf.getvalue()


def test_an_import_hands_over_a_dated_file(tmp_path):
    export = tmp_path / "Portfolio.csv"
    export.write_text(EXPORT, encoding="utf-8")
    out, given = tmp_path / "me" / "holdings.csv", tmp_path / "outputs"
    code, text = run(str(export), "-o", str(out), "--handover", str(given), "--as-of", "2026-12-18")
    assert code == 0, text
    files = sorted(given.iterdir())
    assert [f.name for f in files] == ["holdnote-holdings-2026-12-18.csv", "holdnote-portfolio-2026-12-18.html"]
    assert files[0].read_text() == out.read_text()
    assert "Hand over: " in text


def test_the_handed_over_file_comes_back_unchanged_and_unquestioned(tmp_path):
    export = tmp_path / "Portfolio.csv"
    export.write_text(EXPORT, encoding="utf-8")
    first, given = tmp_path / "chat1" / "holdings.csv", tmp_path / "outputs"
    assert run(str(export), "-o", str(first), "--handover", str(given), "--as-of", "2026-12-18")[0] == 0
    handed = given / "holdnote-holdings-2026-12-18.csv"

    # a new chat: no saved files, only the file they attach
    second = tmp_path / "chat2" / "holdings.csv"
    code, text = run(str(handed), "-o", str(second))
    assert code == 0, text
    assert second.read_text() == first.read_text()
    assert "Holdnote holdings file: already checked" in text
    loaded = {h.isin: h for h in ih.load_holdings(second).holdings}
    assert loaded[WORLD].quantity == Decimal("12.5")
    assert ih.load_holdings(second).as_of.isoformat() == "2026-12-18"


def test_targets_and_kinds_survive_the_round_trip(tmp_path):
    f = tmp_path / "holdnote-holdings-2026-12-18.csv"
    f.write_text("# as_of: 2026-12-18\n# source: Portfolio.csv (positions)\n"
                 "isin,ticker,name,kind,quantity,group,target_pct,value,value_ccy\n"
                 f"{WORLD},SPPW,SPDR MSCI World UCITS ETF,fund,12.5,ETF,60,,\n"
                 f"{APPLE},AAPL,Apple Inc,stock,3,Stock,40,,\n", encoding="utf-8")
    out = tmp_path / "holdings.csv"
    code, text = run(str(f), "-o", str(out))
    assert code == 0, text
    got = {h.isin: h for h in ih.load_holdings(out).holdings}
    assert got[WORLD].target == Decimal("60") and got[WORLD].group == "ETF"
    assert got[APPLE].kind == "stock" and "(guessed)" not in text


def test_a_broker_export_is_not_taken_for_holdnotes_file(tmp_path):
    export = tmp_path / "Portfolio.csv"
    export.write_text(EXPORT, encoding="utf-8")
    code, text = run(str(export), "-o", str(tmp_path / "h.csv"))
    assert code == 0 and "already checked" not in text


def test_the_name_is_safe_to_save_anywhere():
    from datetime import date
    name = ih.handover_name(date(2026, 12, 21))
    assert name == "holdnote-holdings-2026-12-21.csv"
    assert all(c.isalnum() or c in ".-" for c in name)


# --------------------------------------------------------------------------
# Trading 212: the sync hands over the same file, with only what is theirs
# --------------------------------------------------------------------------


def test_a_trading212_sync_hands_over_only_the_users_shares(tmp_path):
    data = tmp_path / "data" / "t212"
    data.mkdir(parents=True)
    write_ownership(tmp_path / "ownership.md", cutoff="2025-10-13")
    write_export(data, "export.csv", [
        buy(isin=WORLD, ticker="SPPW", qty="2.0", total="92.05", time="2025-11-03 10:00:00+00:00",
            tx_id="EOF1"),
        buy(isin=APPLE, ticker="AAPL", name="Apple", qty="1.5", price="230.0000000000",
            total="345.00", time="2025-12-01 10:00:00+00:00", tx_id="EOF2"),
    ])
    pies = write_pies(tmp_path / "pies.md")
    out = tmp_path / "outputs" / "holdnote-holdings-2025-12-01.csv"
    buf = io.StringIO()
    with redirect_stdout(buf):
        code = t.main(["--data-dir", str(data), "--pies", str(pies),
                       "--ownership", str(tmp_path / "ownership.md"),
                       "-o", str(tmp_path / "draft.txt"), "--holdings-csv", str(out), *cfi()])
    assert code == 0, buf.getvalue()
    f = ih.load_holdings(out)
    got = {h.isin: h for h in f.holdings}
    assert got[WORLD].quantity == Decimal("2.0") and got[WORLD].group == "ETF"
    assert got[APPLE].quantity == Decimal("1.5") and got[APPLE].group == "Stock"
    assert got[WORLD].target == Decimal("75.00") and got[APPLE].target == Decimal("25.00")
    assert got[WORLD].kind == "fund" and got[APPLE].kind == "stock"
    assert f.as_of.isoformat() == "2025-12-01"
    assert "yours from 2025-10-13" in f.source
    # and it reads back as Holdnote's own file, as does the page beside it
    assert ih.is_holdnote_file(out)
    page = out.with_name("holdnote-portfolio-2025-12-01.html")
    assert ih.is_holdnote_file(page) and ih.own_text(page) == out.read_text()


def test_a_halted_trading212_sync_hands_over_nothing(tmp_path):
    data = tmp_path / "data" / "t212"
    data.mkdir(parents=True)
    write_export(data, "export.csv", [buy(isin=WORLD, ticker="SPPW", qty="2.0",
                                          time="2025-11-03 10:00:00+00:00")])
    out = tmp_path / "outputs" / "h.csv"
    with redirect_stdout(io.StringIO()):
        code = t.main(["--data-dir", str(data), "--pies", str(tmp_path / "missing.md"),
                       "--ownership", str(tmp_path / "missing.md"), "--holdings-csv", str(out)])
    assert code == 1 and not out.exists()


# --------------------------------------------------------------------------
# The report tells them, above Next
# --------------------------------------------------------------------------


def test_the_report_names_the_file_above_next():
    draft = (ROOT / "tests" / "fixtures" / "week-ahead-sp500.md").read_text(encoding="utf-8")
    draft = draft.replace(
        "Next:           say",
        "Holdings file:  holdnote-holdings-2026-12-21.csv — attach it next time instead of your "
        "broker export\nNext:           say", 1)
    view = render.render(draft)
    lines = [ln for ln in view.splitlines() if ln.strip()]
    i = next(k for k, ln in enumerate(lines) if ln.startswith("> 🗂️"))
    assert lines[i] == "> 🗂️ **Your holdings, saved** · `holdnote-holdings-2026-12-21.csv`  "
    assert lines[i + 1] == "> Attach it next time instead of your broker export."
    assert lines[i + 2].startswith("➡️ **Next**")


def test_the_trading212_note_keeps_its_brackets():
    lines = render._holdings_file(
        "Holdings file: holdnote-holdings-2026-12-18.csv — attach it next time instead of "
        "your Trading 212 export (the lazy twin still needs the export)")
    assert lines[1] == ("> Attach it next time instead of your Trading 212 export "
                        "(the lazy twin still needs the export).")


def test_the_portfolio_story_names_the_file_too(tmp_path):
    import demo
    draft = tmp_path / "demo.md"
    with redirect_stdout(io.StringIO()):
        demo.main(["--draft", str(draft)])
    text = draft.read_text(encoding="utf-8").replace(
        "\nNext:", "\nHoldings file:  holdnote-holdings-2026-12-01.csv — attach it next time "
                   "instead of your broker export\nNext:", 1)
    view = render.story(text)
    assert view is not None
    assert "> 🗂️ **Your holdings, saved** · `holdnote-holdings-2026-12-01.csv`" in view
    assert view.index("🗂️") < view.index("➡️ **Next**")


def test_values_keep_their_currency_when_the_file_comes_back(tmp_path):
    """The test run of 2026-12-21: a re-attached file lost value_ccy, so the
    weights could not be computed and Holdnote would have asked the user
    which currency their values were in -- the question the file exists to
    spare them."""
    src = ROOT / "tests" / "fixtures" / "exports" / "degiro_nl.csv"
    given = tmp_path / "outputs"
    first = tmp_path / "chat1" / "holdings.csv"
    code, _ = run(str(src), "-o", str(first), "--handover", str(given), "--as-of", "2026-12-18")
    assert code == 0
    second = tmp_path / "chat2" / "holdings.csv"
    code, text = run(str(given / "holdnote-holdings-2026-12-18.csv"), "-o", str(second))
    assert code == 0, text
    assert "(currency?)" not in text and "does not say in which currency" not in text
    assert "every holding's value is in the export, in EUR" in text
    strip = lambda f: [ln for ln in f.read_text().splitlines() if not ln.startswith("#")]  # noqa: E731
    assert strip(second) == strip(first)


# --------------------------------------------------------------------------
# The Holdnote file: the same holdings as a page (2026-12-24)
# --------------------------------------------------------------------------


def _page(tmp_path, text=EXPORT):
    export = tmp_path / "Portfolio.csv"
    export.write_text(text, encoding="utf-8")
    first, given = tmp_path / "chat1" / "holdings.csv", tmp_path / "outputs"
    code, out = run(str(export), "-o", str(first), "--handover", str(given), "--as-of", "2026-12-18",
                    "--value-currency", "EUR")
    assert code == 0, out
    return first, given / "holdnote-portfolio-2026-12-18.html"


def test_the_page_comes_back_like_the_spreadsheet(tmp_path):
    first, page = _page(tmp_path)
    second = tmp_path / "chat2" / "holdings.csv"
    code, text = run(str(page), "-o", str(second))
    assert code == 0, text
    assert "Holdnote holdings file: already checked" in text
    assert second.read_text() == first.read_text()


def test_the_page_shows_weights_and_needs_nothing_from_the_web(tmp_path):
    page = _page(tmp_path)[1].read_text(encoding="utf-8")
    assert "€1,191.25" in page and "57.92%" in page and "42.08%" in page  # 690 and 501.25
    assert "18 Dec 2026" in page
    assert "<script" not in page and "http" not in page and "url(" not in page
    assert len(page) < 8000  # attached, it is read into the conversation


def test_no_weight_is_guessed_when_values_are_missing_or_mixed(tmp_path):
    from datetime import date
    import portfolio_page
    h = [ih.Holding(WORLD, "SPPW", "World", "fund", Decimal(2), "Portfolio", None, Decimal(50), "EUR"),
         ih.Holding(APPLE, "AAPL", "Apple", "stock", Decimal(1), "Portfolio", None, Decimal(50), "USD")]
    body = portfolio_page.page(h, date(2026, 12, 18), "x").split("<header>")[1]
    assert "%" not in body and "2 holdings" in body and "$50.00" in body
    h[1].value = None
    assert "%" not in portfolio_page.page(h, date(2026, 12, 18), "x").split("<header>")[1]


def test_a_name_with_markup_stays_text_and_survives(tmp_path):
    odd = "A&amp;B </pre><b>Fund</b>"
    first, page = _page(tmp_path, EXPORT.replace("Apple Inc", odd))
    text = page.read_text(encoding="utf-8")
    assert "<b>Fund</b>" not in text and text.count("</pre>") == 1
    assert ih.own_text(page) == first.read_text(encoding="utf-8")


def test_some_other_web_page_is_refused_in_words(tmp_path):
    f = tmp_path / "broker.html"
    f.write_text("<html><table><tr><td>ISIN</td></tr></table></html>", encoding="utf-8")
    code, text = run(str(f), "-o", str(tmp_path / "h.csv"))
    assert code == 1 and "a web page, not an export or a Holdnote file" in text


def test_the_card_names_both_files():
    lines = render._holdings_file(
        "Holdings file: holdnote-portfolio-2026-12-21.html and holdnote-holdings-2026-12-21.csv — "
        "attach either one next time instead of your broker export")
    assert lines == [
        "> 🗂️ **Your holdings, saved two ways**  ",
        "> **Holdnote file** · `holdnote-portfolio-2026-12-21.html` · open it to see your portfolio  ",
        "> **Spreadsheet** · `holdnote-holdings-2026-12-21.csv` · opens in Excel  ",
        "> Attach either one next time instead of your broker export."]


def test_a_line_break_inside_a_name_does_not_split_its_row(tmp_path):
    """Some exports wrap long names inside the cell (fuzzing, 2026-12-24)."""
    for brk in ("\n", "\r\n", "\u2028", "\x0b"):
        first, page = _page(tmp_path, EXPORT.replace("Apple Inc", f'"Apple{brk}Inc"'))
        for f in (first, page):
            assert {h.isin: h.name for h in ih.load_holdings(f).holdings}[APPLE] == "Apple Inc", repr(brk)
