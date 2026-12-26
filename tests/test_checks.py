"""The page to keep and what it remembers: scripts/checks.py,
references/before-you-buy.md -> First and Part 4."""

from __future__ import annotations

import datetime as dt
import re
import sys
from pathlib import Path

import pytest

ROOT = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(ROOT / "scripts"))
sys.path.insert(0, str(ROOT / "tests"))

import before  # noqa: E402
import checks  # noqa: E402
import contract  # noqa: E402
import questions  # noqa: E402
import render  # noqa: E402

FIX = ROOT / "tests" / "fixtures"
DAY = "2026-12-24"


@pytest.fixture(autouse=True)
def frozen(monkeypatch):
    monkeypatch.setattr(before, "OVERLAP", FIX / "overlap-2026-12-23.json")
    monkeypatch.setattr(before, "_fetch", lambda: (_ for _ in ()).throw(OSError()))
    before.overlaps.cache_clear()
    yield
    before.overlaps.cache_clear()


def save(out: Path, asked: str = "CSPX", *more: str) -> Path:
    name = asked.lower()
    assert checks.main(["save", asked, "--answer", str(FIX / f"before-{name}.md"), "--reply", str(FIX / f"answers-{name}.md"),
                        "--out", str(out), *more]) == 0
    return out / f"holdnote-before-{asked}-{DAY}.html"


def after(capsys, asked: str, file: Path, today: str = "2026-12-28") -> str:
    assert checks.main(["next", asked, str(file), "--today", today]) == 0
    return capsys.readouterr().out


def test_it_asks_less_every_time(tmp_path, capsys):
    page = save(tmp_path, "CSPX", "--why", "The fee is low", "--own", "VWCE, 10 apple", "--amount", "€500")
    capsys.readouterr()
    new = after(capsys, "AAPL", page)  # a new one: two questions
    assert "card: --known own\n" in new and "reply:" not in new and "Owned as of: 2026-12-24" in new
    again = after(capsys, "SXR8", page)  # CSPX's name in Frankfurt: one question
    assert "card: --known why,own\n" in again and "--why 'The fee is low' --why-from 2026-12-24" in again
    assert [c["header"] for c in questions.card("SXR8", "ETF", ("why", "own"))] == ["Amount"]


def test_what_they_own_is_asked_again_after_three_months_or_when_it_was_nothing(tmp_path, capsys):
    page = save(tmp_path, "CSPX", "--why", "The fee is low", "--own", "VWCE")
    capsys.readouterr()
    assert "--known why\n" in after(capsys, "CSPX", page, "2027-04-01")
    page = save(tmp_path, "CSPX", "--own", "Nothing yet")
    capsys.readouterr()
    assert "nothing known for this one" in after(capsys, "CSPX", page)


def test_the_newest_page_carries_every_check(tmp_path, capsys):
    first = save(tmp_path, "CSPX", "--why", "The fee is low", "--own", "VWCE")
    second = save(tmp_path, "AAPL", "--why", "It's growing", "--before", str(first))
    text = second.read_text(encoding="utf-8")
    assert [r["ticker"] for r in checks.parse(text)] == ["CSPX", "AAPL"]
    assert "Checked before" in text and "you said “The fee is low”" in text
    capsys.readouterr()
    assert "before.py own CSPX VWCE" in after(capsys, "CSPX", second)  # said at the first check, still known


def test_the_same_one_twice_in_a_day_is_one_row(tmp_path):
    first = save(tmp_path, "CSPX", "--why", "The fee is low")
    again = save(tmp_path, "CSPX", "--why", "I want this area", "--before", str(first))
    assert [r["why"] for r in checks.parse(again.read_text(encoding="utf-8"))] == ["I want this area"]


def test_the_folder_keeps_the_same_rows(tmp_path):
    me = tmp_path / "me"
    me.mkdir()
    save(tmp_path, "CSPX", "--why", "The fee is low", "--folder", str(me))
    page = save(tmp_path, "AAPL", "--why", "It's growing", "--folder", str(me))
    kept = (me / "checks.csv").read_text(encoding="utf-8")
    assert checks.parse(kept) == checks.parse(page.read_text(encoding="utf-8")) and kept.count("\n") == 3


@pytest.mark.parametrize("words", ['</pre><script>alert(1)</script>', 'a, "b"; c=d', "**bold** *x*", "=1+1", "евтин е; приятел каза", "line1\nline2", "x" * 900])
def test_their_words_come_back_as_they_were(tmp_path, words):
    page = save(tmp_path, "CSPX", "--why", words, "--own", "my uncle's farm; VWCE")
    text = page.read_text(encoding="utf-8")
    assert "<script" not in text and text.count("</pre>") == 1
    assert checks.parse(text)[0]["why"] == " ".join(words.split())[:checks.MAX_TEXT]


def test_the_page_opens_anywhere(tmp_path):
    text = save(tmp_path, "CSPX", "--why", "The fee is low", "--own", "VWCE").read_text(encoding="utf-8")
    assert not re.search(r"https?://|<script|<link|@import|url\(", text)
    assert "**" not in text and len(text) < 8000 and 'name="viewport"' in text
    for line in ("<b>Fee: 0.07% a year.</b>", "<b>€500:</b> the fund's fee is <b>€0.35</b> a year.", "<small>Fee 19 Dec; companies 21 Dec</small>"):
        assert line in text


def test_every_line_of_the_report_is_on_the_page(tmp_path):
    for asked in ("CSPX", "AAPL"):
        text = save(tmp_path, asked).read_text(encoding="utf-8")
        shown = render.report((FIX / f"before-{asked.lower()}.md").read_text(encoding="utf-8")) \
            + render.report((FIX / f"answers-{asked.lower()}.md").read_text(encoding="utf-8"))
        assert text.count("<li>") == len({ln for ln in shown.splitlines() if ln.startswith("- ")})


def test_a_file_that_is_not_ours(tmp_path, capsys):
    for name, body in (("a.html", "<p>hi</p>"), ("b.csv", "isin,ticker\nX,Y\n"), ("c.html", "")):
        (tmp_path / name).write_text(body, encoding="utf-8")
        assert checks.main(["next", "CSPX", str(tmp_path / name)]) == 2
        assert "Can't use that file" in capsys.readouterr().out


def test_a_row_someone_broke_is_left_out():
    head = ",".join(checks.FIELDS)
    good = "2026-12-24,CSPX,IE00B5BMR087,iShares,ETF,The fee is low,VWCE=IE00BK5BQT80,€500"
    bad = ["yesterday,CSPX,,x,ETF,,,", "2026-12-24,CSPX; rm -rf,,x,ETF,,,", "2026-12-24,CSPX,IE00B5BMR088,x,ETF,,,", "2026-12-24,CSPX,,x,coin,,,", "2026-12-24", "2026-12-24,CSPX,abc,x,ETF,,,", "2099-01-01,CSPX,,x,ETF,,,"]
    assert [r["ticker"] for r in checks.parse("\n".join([head, *bad, good]))] == ["CSPX"]


def test_a_ticker_that_changed_its_meaning_comes_back_as_its_isin():
    assert checks.owned("SPYD=IE00B6YX5D40; VWCE=IE00BK5BQT80; An S&P 500 ETF; gold") == ["IE00B6YX5D40", "VWCE", "An S&P 500 ETF", "gold"]
    assert before.identify("IE00B3RBWM25")[0] == "VWRL"  # not VWCE, whose numbers it shares


def test_a_saved_sp500_etf_reads_back(capsys):
    assert before.main(["own", "AAPL", "An S&P 500 ETF", "gold"]) == 0
    out = capsys.readouterr().out
    assert "| An S&P 500 ETF (CSPX's numbers) | 7.84% of CSPX |" in out and "| gold | Nothing to compare |" in out


def test_the_answer_and_the_reply_say_when_it_was_said():
    own = (FIX / "before-cspx-own.md").read_text(encoding="utf-8").replace("\nYou own\n|", "\nOwned as of: 2026-12-02\n\nYou own\n|", 1)
    assert not contract.output_problems(own) and "What you own is from 2 Dec." in render.report(own)
    assert contract.output_problems(own.replace("Owned as of: 2026-12-02", "Owned as of: last week"))
    reply = (FIX / "answers-cspx.md").read_text(encoding="utf-8").replace("\nYour reason\n|", "\nSaid on: 2026-10-02\n\nYour reason\n|", 1)
    reply = reply.replace("Next: ", f"Page:           holdnote-before-CSPX-{DAY}.html — attach it next time and Holdnote asks less\nNext: ", 1)
    assert not contract.output_problems(reply)
    shown = render.report(reply)
    assert "On 2 Oct you said “The fee is low”." in shown and f"**Your page to keep** · `holdnote-before-CSPX-{DAY}.html`" in shown


def test_a_row_dated_far_ahead_is_not_believed(tmp_path):
    page = save(tmp_path, "CSPX")
    text = page.read_text(encoding="utf-8").replace("\n2026-12-24,CSPX", "\n2099-01-05,CSPX")
    (tmp_path / "later.html").write_text(text, encoding="utf-8")
    assert save(tmp_path, "AAPL", "--before", str(tmp_path / "later.html")).is_file()
    assert "CSPX" not in (tmp_path / f"holdnote-before-AAPL-{DAY}.html").read_text(encoding="utf-8")


def test_dates_are_real():
    assert checks.day_text(DAY) == "24 Dec 2026" and dt.date.fromisoformat(DAY)


def test_the_holdings_reader_says_what_the_page_is(tmp_path, capsys):
    import import_holdings
    page = save(tmp_path, "CSPX")
    assert import_holdings.main([str(page), "-o", str(tmp_path / "h.csv")]) != 0
    assert "scripts/checks.py reads it" in "".join(capsys.readouterr())


# --- bug hunt, 2026-12-24 --------------------------------------------------------------

def test_checking_the_same_one_twice_in_a_day_forgets_nothing(tmp_path, capsys):
    first = save(tmp_path, "CSPX", "--why", "The fee is low", "--own", "VWCE", "--amount", "€500")
    save(tmp_path, "CSPX", "--amount", "200", "--before", str(first))
    row = checks.parse(first.read_text(encoding="utf-8"))
    assert len(row) == 1 and (row[0]["why"], row[0]["own"], row[0]["amount"]) == ("The fee is low", "VWCE=IE00BK5BQT80", "200")


@pytest.mark.parametrize("wrote,kept", [
    ("sp500", "An S&P 500 ETF"), ("All-World", ""), ("some stocks", ""), ("bonds", "bonds"), ("bitcoin etf", "bitcoin etf"), ("Nothing yet", "nothing"),
    ("a=b", "a=b"), ("VWCE and All-World", "VWCE=IE00BK5BQT80")])
def test_only_what_they_named_is_remembered(wrote, kept):
    assert checks.held("CSPX", [wrote]) == kept
    assert checks.owned("a=b") == ["a=b"]


def test_a_long_list_is_kept_whole(tmp_path):
    many = "VWCE, AAPL, MSFT, NVDA, TSLA, KO, PG, JNJ, V, MA, JPM, XOM, LLY, AVGO, META, AMZN, GOOGL, ASML, NVO, SAP, AZN"
    page = save(tmp_path, "CSPX", "--own", many)
    again = save(tmp_path, "AAPL", "--before", str(page))  # read back and written once more
    assert len(checks.owned(checks.parse(again.read_text(encoding="utf-8"))[0]["own"])) == 21


def test_a_page_and_a_folder_that_differ_become_one(tmp_path):
    me = tmp_path / "me"
    me.mkdir()
    save(tmp_path, "CSPX", "--why", "one", "--folder", str(me))
    page = save(tmp_path, "CSPX", "--why", "two")
    save(tmp_path, "AAPL", "--before", str(page), "--folder", str(me))
    assert [(r["ticker"], r["why"]) for r in checks.parse((me / "checks.csv").read_text(encoding="utf-8"))] == [("CSPX", "two"), ("AAPL", "")]


def test_a_page_from_the_next_day_somewhere_else_still_works():
    row = dict.fromkeys(checks.FIELDS, "") | {"ticker": "CSPX", "kind": "ETF"}
    old = [row | {"date": "2026-12-25", "isin": "A"}, row | {"date": "2026-12-01", "isin": "B"}]
    assert [r["date"] for r in checks.join(old, row | {"date": DAY, "isin": "C"})] == ["2026-12-01", "2026-12-25", DAY]


def test_said_earlier_today():
    reply = (FIX / "answers-cspx.md").read_text(encoding="utf-8").replace("\nYour reason\n|", f"\nSaid on: {DAY}\n\nYour reason\n|", 1)
    assert "Earlier today you said “The fee is low”." in render.report(reply)


def test_a_star_they_typed_is_a_star(tmp_path):
    reply = (FIX / "answers-cspx.md").read_text(encoding="utf-8").replace("| The fee is low | Its yearly fee |", "| my *best* **friend** | Its yearly fee |")
    assert not contract.output_problems(reply) and r"\*best\*" in render.report(reply)
    (tmp_path / "r.md").write_text(reply, encoding="utf-8")
    page = save(tmp_path, "CSPX", "--reply", str(tmp_path / "r.md"))
    assert "<b>You said “my *best* **friend**”.</b>" in page.read_text(encoding="utf-8")


def test_a_reason_stays_with_the_fund_it_was_for(tmp_path, capsys):
    """SPYD is one ETF in Europe and another in the US."""
    draft = (FIX / "before-cspx.md").read_text(encoding="utf-8")
    first, rest = draft.split("\n", 1)
    (tmp_path / "a.md").write_text("=== SPYD (Dist) — SPDR S&P U.S. Dividend Aristocrats UCITS ETF · IE00B6YX5D40 ===\n" + rest, encoding="utf-8")
    assert checks.main(["save", "IE00B6YX5D40", "--answer", str(tmp_path / "a.md"), "--out", str(tmp_path), "--why", "dividends"]) == 0
    page = tmp_path / f"holdnote-before-SPYD-{DAY}.html"
    capsys.readouterr()
    assert "--known why" in after(capsys, "IE00B6YX5D40", page)
    assert "nothing known" in after(capsys, "US78468R7888", page)
    assert checks.main(["next", "SPYD", str(page)]) == 2 and "ask which" in capsys.readouterr().out


# --- the first run in a new chat, 2026-12-24 ------------------------------------------

def test_holdings_from_a_file_are_known_next_time_from_the_files_day(tmp_path, capsys):
    page = save(tmp_path, "CSPX", "--own", "SPPW", "--own", "AAPL", "--own-from", "2026-12-22")
    capsys.readouterr()
    out = after(capsys, "AAPL", page)
    assert "before.py own AAPL SPPW AAPL" in out and "Owned as of: 2026-12-22" in out
    assert "nothing known" in after(capsys, "AAPL", page, "2027-03-25")  # three months from the file, not from the check
    assert checks.main(["save", "CSPX", "--answer", str(FIX / "before-cspx.md"), "--out", str(tmp_path), "--own", "VWCE", "--own-from", "last week"]) == 2


def test_a_page_made_before_the_file_day_was_kept_still_reads():
    old = checks.FIELDS[:8]
    rows = checks.parse(",".join(old) + "\n2026-12-24,CSPX,IE00B5BMR087,iShares,ETF,The fee is low,VWCE=IE00BK5BQT80,€500\n")
    assert rows[0]["own_from"] == "" and checks.known("CSPX", rows, dt.date(2026, 12, 28))[1] == (["VWCE"], DAY)


def test_the_own_button_beside_another_tap_is_saved_by_name():
    assert checks.held("VWCE", ["I already own this one, IWDA"]) == checks.held("VWCE", ["I already own this one", "IWDA"])
    assert "this one" not in checks.held("VWCE", ["I already own this one, IWDA"])
