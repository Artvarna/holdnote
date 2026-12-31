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
    assert "<script" not in text and text.count("</pre>") == 2  # the checks, and what is watched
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
        text = re.sub(r'<section id="watching">.*?</section>', "", text)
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
    assert rows[0]["own_from"] == "" and checks.known("CSPX", rows, dt.date(2026, 12, 28))[1] == (["VWCE"], DAY, "")


PIES = """# Portfolio

Last updated: {day}

## Pie 1

| Ticker | ISIN | Fund | Class | In pie | Of portfolio |
|---|---|---|---|---|---|
| VUSA / VUSD | IE00B3XXRP09 | Vanguard S&P 500 | Dist | 40% | 30.00% |
| VWCE | IE00BK5BQT80 | Vanguard FTSE All-World | Acc | 60% | 45.00% |

## Pie 2

| Ticker | Company | In pie | Of portfolio |
|---|---|---|---|
| **KO** | Coca-Cola | 100% | 25.00% |
| Total | | 100% | 25.00% |

## Watchlist

| Ticker / ISIN | Fund or company | Why |
|---|---|---|
| AAPL | Apple | looking |
"""
LIST = """# as_of: {day}
# source: test
isin,ticker,name,kind,quantity,group,target_pct,value,value_ccy
IE00B4L5Y983,IWDA,iShares MSCI World,fund,1,P,,100,EUR
US5949181045,MSFT,Microsoft,stock,1,P,,300,EUR
US67066G1040,NVDA,NVIDIA,stock,0,P,,0,EUR
"""


def files(tmp_path, pies: str, listed: str) -> tuple[Path, Path]:
    a, b = tmp_path / "portfolio.md", tmp_path / "holdings.csv"
    a.write_text(PIES.format(day=pies), encoding="utf-8")
    b.write_text(LIST.format(day=listed), encoding="utf-8")
    return a, b


def nexts(capsys, *paths: Path, today: str = "2026-12-28") -> str:
    assert checks.main(["next", "CSPX", *map(str, paths), "--today", today]) == 0
    return capsys.readouterr().out


def test_the_newest_file_says_what_they_own(tmp_path, capsys):
    """26 Dec, live: a list from September was used with nobody told."""
    a, b = files(tmp_path, "2026-11-01", "2026-12-20")
    out = nexts(capsys, a, b)
    assert "what they own: holdings.csv, 2026-12-20" in out and "before.py own CSPX MSFT IWDA," in out  # largest first, none sold
    assert out == nexts(capsys, b, a) and "card: --known own\n" in out
    assert "save: --own MSFT --own IWDA --own-from 2026-12-20" in out and "--before" not in out
    a, b = files(tmp_path, "2026-12-21", "2026-12-20")
    assert "before.py own CSPX VWCE VUSA KO," in nexts(capsys, a, b)  # and never the watchlist


def test_a_name_with_a_comma_comes_back_as_one_holding():
    """31 Dec: LVMH and Amazon were saved, and gone the next time."""
    for name in ("LVMH", "amazon", "procter & gamble"):
        back = checks.owned(checks.held("CSPX", [name]))
        assert len(back) == 1 and questions.lookup(back[0])[1].isin == questions.lookup(name)[1].isin
        assert questions.told(back) == back


def test_a_newer_page_beats_an_older_file(tmp_path, capsys):
    page = save(tmp_path, "CSPX", "--own", "VWCE", "--why", "The fee is low")
    capsys.readouterr()
    a, b = files(tmp_path, "2026-09-16", "2026-12-20")
    out = nexts(capsys, page, a, b)
    assert "before.py own CSPX VWCE," in out and f"Owned as of: {DAY}" in out and "card: --known why,own" in out
    a, b = files(tmp_path, "2026-09-16", DAY)
    assert "what they own: holdings.csv" in nexts(capsys, page, a, b)  # on one day, the file


def test_an_old_file_is_never_used_in_silence(tmp_path, capsys):
    a, b = files(tmp_path, "2026-09-16", "2026-08-01")
    out = nexts(capsys, a, b)
    assert "NOTE portfolio.md is from 2026-09-16" in out and "ask all three" in out and "before.py" not in out and "--own-from" not in out


def test_a_file_that_can_not_be_read_is_named_and_the_rest_used(tmp_path, capsys):
    a, b = files(tmp_path, "2026-12-01", "2026-12-20")
    a.write_text("# Portfolio\n", encoding="utf-8")
    assert "NOTE left out portfolio.md" in (out := nexts(capsys, a, b)) and "holdings.csv, 2026-12-20" in out
    b.write_text(b.read_text(encoding="utf-8").replace("# as_of: 2026-12-20\n", ""), encoding="utf-8")
    assert checks.main(["next", "CSPX", str(a), str(b)]) == 2 and "what day it is from" in capsys.readouterr().out
    assert checks.main(["next", "CSPX", str(tmp_path / "gone.csv")]) == 2


def test_the_portfolio_page_is_read_too(tmp_path, capsys):
    import import_holdings
    _, b = files(tmp_path, "2026-12-01", "2026-12-20")
    assert "before.py own CSPX MSFT IWDA," in nexts(capsys, import_holdings.write_page(b))


def test_the_own_button_beside_another_tap_is_saved_by_name():
    assert checks.held("VWCE", ["I already own this one, IWDA"]) == checks.held("VWCE", ["I already own this one", "IWDA"])
    assert "this one" not in checks.held("VWCE", ["I already own this one, IWDA"])


# --- what a tapped reason watches (3.5, step 5) ---------------------------------------------

import json  # noqa: E402

import watchdog  # noqa: E402

FIGURES = {"date": "2027-10-29", "source": "Apple 10-K", "evidence": "0000320193-27-000001"}


def values(tmp_path: Path, watch: Path, **figures: dict) -> Path:
    """todo's file, filled the way a run fills it."""
    out = tmp_path / "values.json"
    assert watchdog.main(["todo", "--watch", str(watch), "--out", str(out)]) == 0
    spec = json.loads(out.read_text(encoding="utf-8"))
    for key, got in figures.items():
        spec["values"][key.replace("_", "-")].update(got)
    out.write_text(json.dumps(spec), encoding="utf-8")
    return out


def test_a_tap_sets_up_its_own_check(tmp_path, capsys):
    page = save(tmp_path, "AAPL")
    out = capsys.readouterr().out
    assert "Watching: if its yearly sales fall (page)" in out
    (row,) = watchdog.load(page)
    assert (row.metric, row.test, row.baseline, row.words) == ("yearly_sales", "falls", "416.2", "It's growing")
    assert row.definition == "Yearly sales in $B, annual report" and row.baseline_date == "2026-11-03" and row.isin == "US0378331005"
    page = save(tmp_path, "CSPX")
    assert [(w.metric, w.test, w.baseline) for w in watchdog.load(page)] == [("ter", "rises", "0.07"), ("index", "changes", "S&P 500"), ("fund_status", "changes", "Open")]
    assert "if its fee goes up, its index changes or it closes or merges (page)" in capsys.readouterr().out


def test_anything_changed_from_the_page_alone(tmp_path, capsys):
    page = save(tmp_path, "AAPL")
    fell = values(tmp_path, page, AAPL_1={"value": "400.1", "before": "416.2", **FIGURES})
    capsys.readouterr()
    copy = tmp_path / "new"
    assert watchdog.main(["check", "--watch", str(page), "--values", str(fell), "--write", "--out", str(copy)]) == 0
    said = capsys.readouterr().out
    assert "1 thing you're watching has changed." in said
    assert 'AAPL: Its yearly sales fell to $400.1B, from $416.2B the year before. (29 Oct 2027, Apple 10-K) You said: "It\'s growing"' in said
    assert watchdog.load(page)[0].baseline == "416.2"  # what they attached is not touched
    (after_,) = watchdog.load(copy / page.name)
    assert (after_.baseline, after_.baseline_date, after_.state) == ("400.1", "2027-10-29", "armed")
    # the same report again says nothing; the next fall is news again
    watchdog.main(["check", "--watch", str(copy / page.name), "--values", str(fell)])
    assert "Nothing you're watching has changed." in capsys.readouterr().out
    again = values(tmp_path, copy / page.name, AAPL_1={"value": "390.0", "before": "400.1", "date": "2028-10-28", "source": "Apple 10-K", "evidence": "x"})
    watchdog.main(["check", "--watch", str(copy / page.name), "--values", str(again)])
    assert "fell to $390.0B" in capsys.readouterr().out
    assert checks.parse((copy / page.name).read_text(encoding="utf-8")) == checks.parse(page.read_text(encoding="utf-8"))


def test_a_split_is_not_a_cut_and_the_same_report_is_not_news(tmp_path, capsys):
    page = save(tmp_path, "AAPL")
    split = values(tmp_path, page, AAPL_1={"value": "104.5", "before": "104.05", **FIGURES})
    old = values(tmp_path, page, AAPL_1={"date": "2026-11-03", "evidence": "a"})
    capsys.readouterr()
    for file, said in ((old, "no new document since 3 Nov 2026"),):
        watchdog.main(["check", "--watch", str(page), "--values", str(file)])
        assert said in capsys.readouterr().out
    split = values(tmp_path, page, AAPL_1={"value": "104.5", "before": "104.05", **FIGURES})
    capsys.readouterr()
    watchdog.main(["check", "--watch", str(page), "--values", str(split)])
    assert "Nothing you're watching has changed." in capsys.readouterr().out


@pytest.mark.parametrize("ter,index,status,said", [
    ("0.07", "S&P 500 Index", "Open", "Nothing you're watching has changed."),
    ("0.07", "S&P 500 Net Total Return USD", "open", "Nothing you're watching has changed."),
    ("0.10", "S&P 500", "Open", "Its yearly fee went up to 0.10%, from 0.07%."),
    ("0.05", "S&P 500", "Open", "down to 0.05%, from 0.07%"),
    ("0.07", "S&P 500 ESG", "Open", "It follows another index now: S&P 500 ESG. Before: S&P 500."),
    ("0.07", "S&P 500", "Merging into IUSA on 2027-03-01", "The fund's status changed: Merging into IUSA on 2027-03-01. Before: Open.")])
def test_a_fund_is_watched_for_three_things(tmp_path, capsys, ter, index, status, said):
    page = save(tmp_path, "CSPX")
    doc = {"date": "2027-03-01", "source": "iShares KID", "evidence": "KID 2027-03-01"}
    file = values(tmp_path, page, CSPX_1={"value": ter, **doc}, CSPX_2={"value": index, **doc}, CSPX_3={"value": status, **doc})
    capsys.readouterr()
    assert watchdog.main(["check", "--watch", str(page), "--values", str(file)]) == 0
    assert said in capsys.readouterr().out


def test_nothing_read_is_never_an_all_clear(tmp_path, capsys):
    page = save(tmp_path, "CSPX")
    file = values(tmp_path, page)
    capsys.readouterr()
    watchdog.main(["check", "--watch", str(page), "--values", str(file)])
    assert "Nothing could be checked, so this is not an all-clear." in capsys.readouterr().out
    doc = {"date": "2027-03-01", "source": "iShares KID", "evidence": "KID"}
    file = values(tmp_path, page, CSPX_1={"value": "0.07", **doc})
    capsys.readouterr()
    watchdog.main(["check", "--watch", str(page), "--values", str(file)])
    assert "Nothing changed in what could be checked. 2 of 3 could not be." in capsys.readouterr().out


def test_the_next_page_and_the_folder_carry_it(tmp_path, capsys):
    me = tmp_path / "me"
    me.mkdir()
    watchdog.main(["add", "--watch", str(me / "watch.md"), "--holding", "AAPL", "--words", "If margins fall under 40% I was wrong", "--metric", "gross_margin",
                   "--definition", "gross margin, quarter", "--test", "< 40", "--baseline", "46", "--baseline-date", "2026-11-03", "--baseline-source", "10-K"])
    first = save(tmp_path, "CSPX", "--folder", str(me))
    save(tmp_path, "AAPL", "--folder", str(me), "--before", str(first))
    rows = watchdog.load(me / "watch.md")
    assert [w.id for w in rows] == ["AAPL-1", "CSPX-1", "CSPX-2", "CSPX-3", "AAPL-2"]
    save(tmp_path, "AAPL", "--folder", str(me))  # again: replaced, never doubled, and their own words stay
    assert [w.id for w in watchdog.load(me / "watch.md")] == ["AAPL-1", "CSPX-1", "CSPX-2", "CSPX-3", "AAPL-2"]
    second = save(tmp_path / "p", "AAPL", "--before", str(first))
    assert {w.holding for w in watchdog.load(second)} == {"CSPX", "AAPL"}
    capsys.readouterr()
    assert watchdog.main(["stop", "--watch", str(me / "watch.md"), "--holding", "aapl"]) == 0
    assert "AAPL-1" in [w.id for w in watchdog.load(me / "watch.md")] and "AAPL-2" not in [w.id for w in watchdog.load(me / "watch.md")]


def test_do_not_watch(tmp_path, capsys):
    page = save(tmp_path, "CSPX", "--no-watch")
    assert "Watching" not in capsys.readouterr().out and watchdog.load(page) == [] and "Watching" not in page.read_text(encoding="utf-8")
    page = save(tmp_path, "CSPX")
    assert watchdog.main(["stop", "--watch", str(page), "--holding", "CSPX", "--out", str(tmp_path / "s")]) == 0
    assert watchdog.load(tmp_path / "s" / page.name) == [] and "You asked Holdnote to stop." in (tmp_path / "s" / page.name).read_text(encoding="utf-8")
    assert len(watchdog.load(page)) == 3


def test_the_reply_says_what_is_watched_and_only_as_the_script_does():
    text = (FIX / "answers-aapl.md").read_text(encoding="utf-8")
    line = "Page: holdnote-before-AAPL-2026-12-24.html\nWatching: if its yearly sales fall (page)\nNext:  "
    good = text.replace("Next:  ", line, 1)
    assert not contract.answers_problems(contract.split_sections(good))
    assert 'Attach that page and ask "anything changed?" any time.' in render.report(good)
    fell = good.replace("(page)", "(folder) — already lower than the year before")
    assert "It's already lower than the year before." in render.report(fell) and '> Ask "anything changed?"' in render.report(fell)
    for bad in (good.replace("if its yearly sales fall (page)", "if its price drops (page)"), good.replace("Page: holdnote-before-AAPL-2026-12-24.html\n", "")):
        assert contract.answers_problems(contract.split_sections(bad))


@pytest.mark.parametrize("now,read", [
    ("$416.2B in fiscal 2025, $391.0B the year before", ("416.2", "391.0", "$B", "fiscal 2025")), ("$2.04 in 2025, $1.94 the year before", ("2.04", "1.94", "$", "2025")),
    ("-€1.2B in 2025, €0.3B the year before.", ("-1.2", "0.3", "€B", "2025")), ("45.1M BGN in 2025, 40M BGN the year before", ("45.1", "40", "BGNM", "2025")),
    ("$1.2B in 2025, $900M the year before", None), ("$2.04 in 2025", None), ("up a lot", None)])
def test_two_years_are_read_or_refused(now, read):
    assert questions.two_years(now) == read


def test_a_reason_nothing_can_show_is_not_watched(tmp_path, capsys):
    reply = (FIX / "answers-aapl.md").read_text(encoding="utf-8")
    for words in ("I heard about it", "Warren Buffett owns it"):
        file = tmp_path / "r.md"
        file.write_text(re.sub(r"\| It's growing \|.*", f"| {words} | - | - | - | - |", reply), encoding="utf-8")
        assert checks.main(["save", "AAPL", "--answer", str(FIX / "before-aapl.md"), "--reply", str(file), "--out", str(tmp_path)]) == 0
        assert "Watching" not in capsys.readouterr().out


def test_a_reason_is_quoted_only_beside_what_it_is_about(tmp_path, capsys):
    page = save(tmp_path, "CSPX")  # "The fee is low"
    doc = {"date": "2027-03-01", "source": "iShares KID", "evidence": "KID"}
    file = values(tmp_path, page, CSPX_1={"value": "0.10", **doc}, CSPX_2={"value": "MSCI USA", **doc}, CSPX_3={"value": "Open", **doc})
    capsys.readouterr()
    watchdog.main(["check", "--watch", str(page), "--values", str(file)])
    fee, index = [ln for ln in capsys.readouterr().out.splitlines() if ln.startswith("- CSPX: I")]
    assert 'You said: "The fee is low"' in fee and "You said" not in index


def test_a_mix_of_tapped_rows_and_their_own_words(tmp_path, capsys):
    me = tmp_path / "me"
    me.mkdir()
    watch = me / "watch.md"
    watchdog.main(["add", "--watch", str(watch), "--holding", "AAPL", "--words", "If margins fall under 40% I was wrong", "--metric", "gross_margin",
                   "--definition", "gross margin, quarter", "--test", "< 40", "--baseline", "46", "--baseline-date", "2026-11-03", "--baseline-source", "10-K"])
    save(tmp_path, "AAPL", "--folder", str(me))
    file = values(tmp_path, watch, AAPL_1={"value": "39", "date": "2027-02-01", "source": "Apple 10-Q", "evidence": "q"}, AAPL_2={"value": "400", "before": "416.2", **FIGURES})
    capsys.readouterr()
    assert watchdog.main(["check", "--watch", str(watch), "--values", str(file), "--write", "--email", str(tmp_path / "m.json")]) == 0
    out, mail = capsys.readouterr().out, json.loads((tmp_path / "m.json").read_text(encoding="utf-8"))
    assert "2 things you're watching have changed." in out and 'You wrote: "If margins fall under 40% I was wrong"' in out and "fell to $400B" in out
    assert mail["subject"] == "Holdnote weekly: 2 things you're watching changed" and "a condition you wrote has been met" in mail["body"]
    watchdog.main(["check", "--watch", str(watch), "--values", str(file)])
    assert "Subject: Holdnote weekly: nothing new changed (1 still met)" in capsys.readouterr().out
