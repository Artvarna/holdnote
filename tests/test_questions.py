"""The three questions and the reply: references/before-you-buy.md, scripts/questions.py."""

from __future__ import annotations

import json
import re
import sys
from decimal import Decimal
from pathlib import Path

import pytest

ROOT = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(ROOT / "scripts"))
sys.path.insert(0, str(ROOT / "tests"))

import before  # noqa: E402
import contract  # noqa: E402
import questions as q  # noqa: E402
import render  # noqa: E402

FIX = ROOT / "tests" / "fixtures"
CSPX, AAPL = (FIX / "answers-cspx.md").read_text(encoding="utf-8"), (FIX / "answers-aapl.md").read_text(encoding="utf-8")
PRICE = ["--price", "342.43", "USD", "2026-12-23", "--rate", "1.1745", "2026-12-23", "--dividend", "1.06"]


@pytest.fixture(autouse=True)
def frozen(monkeypatch):
    """The overlap numbers of 2026-12-23, and no network."""
    monkeypatch.setattr(before, "OVERLAP", FIX / "overlap-2026-12-23.json")
    monkeypatch.setattr(before, "_fetch", lambda: (_ for _ in ()).throw(OSError()))
    before.overlaps.cache_clear()
    yield
    before.overlaps.cache_clear()


def problems(text: str) -> list[str]:
    return contract.answers_problems(contract.split_sections(text))


def run(capsys, *args: str) -> str:
    assert q.main(["reply", *args]) == 0
    return capsys.readouterr().out


# --- the card -------------------------------------------------------------------

def labels(*args, **kw) -> list[list[str]]:
    return [[o["label"] for o in c["options"]] for c in q.card(*args, **kw)]


def test_the_card_is_the_approved_one():
    assert labels("CSPX", "ETF") == [
        ["It's spread out", "I want this area", "The fee is low", "I heard about it"],
        ["Nothing yet", "VWCE", "IWDA", "An S&P 500 ETF"],
        ["Just looking", "€100", "€500", "€1,000"]]
    assert labels("AAPL", "stock")[0] == ["It's growing", "It looks cheap", "It pays dividends", "I heard about it"]


def test_the_card_fits_the_question_tool():
    for asked, kind in (("CSPX", "ETF"), ("AAPL", "stock"), ("VWCE", "ETF")):
        card = q.card(asked, kind)
        assert len(card) == 3 and [c["multiSelect"] for c in card] == [False, True, False]
        for c in card:
            assert 2 <= len(c["options"]) <= 4 and len(c["header"]) <= 12
            assert not any(re.search("else|skip", o["label"], re.I) for o in c["options"])  # the tool adds its own


@pytest.mark.parametrize("asked", ["VWCE", "IE00BK5BQT80", "vwce.de"])
def test_the_fund_asked_about_is_not_offered_as_a_holding(asked):
    assert labels(asked, "ETF")[1] == ["Nothing yet", "I already own this one", "IWDA", "An S&P 500 ETF"]
    assert labels("IWDA", "ETF")[1] == ["Nothing yet", "I already own this one", "VWCE", "An S&P 500 ETF"]


def test_what_they_said_is_not_asked_again(capsys):
    assert [c["header"] for c in q.card("CSPX", "ETF", ("own", "amount"))] == ["Reason"]
    assert q.main(["card", "CSPX", "--known", "why,own,amount"]) == 0
    assert "straight to reply" in capsys.readouterr().out
    assert q.main(["card", "CSPX", "--known", "size"]) == 2


def test_the_card_as_json_and_as_text(capsys):
    q.main(["card", "AAPL", "--currency", "usd"])
    assert json.loads(capsys.readouterr().out)["questions"][2]["options"][1] == {"label": "$100"}
    q.main(["card", "AAPL", "--text"])
    assert capsys.readouterr().out.startswith("Three quick questions. Skip any")


# --- how much ---------------------------------------------------------------------

@pytest.mark.parametrize("wrote,read", [
    ("1.000", "€1,000"), ("1 000", "€1,000"), ("1,000", "€1,000"), ("12,50", "€12.50"), ("12.50", "€12.50"), ("1.000,50", "€1,000.50"),
    ("10 000 лв", "10,000 BGN"), ("1,5 хил", "€1,500"), ("5 хиляди евро", "€5,000"), ("2k", "€2,000"), ("$250", "$250"),
    ("about 300 euros", "€300"), ("is 500 too much?", "€500"), ("500 mkd", "500 MKD"), ("1 000 000", "€1,000,000")])
def test_amounts_as_people_write_them(wrote, read):
    how, value, currency, every = q.amount(wrote)
    assert how == "money" and q.exact(value, currency) == read and not every


@pytest.mark.parametrize("wrote", ["100 a month", "€100/month", "100 евро на месец", "100 месечно"])
def test_a_monthly_amount(wrote):
    assert q.amount(wrote) == ("money", Decimal(100), "EUR", "month")


@pytest.mark.parametrize("wrote", ["100-200", "100 or 200", "10%", "3 shares", "2 акции", "0", "-50", "five hundred", "1.2345", "500 now and 100 later",
                                   "€100 or $100", "5OO", "₿1", "100 every 2 weeks", "€5 a day", "50 a quarter"])
def test_what_is_not_one_amount_is_never_guessed(wrote):
    assert q.amount(wrote)[:2] == ("unclear", None)


@pytest.mark.parametrize("wrote", ["how much should I put in?", "колко да сложа?", "you decide", "what do you recommend"])
def test_how_much_should_i_put_in_gets_no_amount(wrote, capsys):
    assert q.amount(wrote)[:2] == ("asked", None)
    out = run(capsys, "CSPX", "--amount", wrote)
    assert "Your amount" not in out and not re.search(r"[€$£]\d", out)


def test_the_sums_by_hand():
    # 500 x 0.07% = 0.35; 500 x 7.84% = 39.20; 1000 x 1.1745 / 342.43 = 3.4299; 3.43 x 1.06 / 1.1745 = 3.0956
    assert q.sums_fund("CSPX", Decimal(500), "EUR")[:2] == [
        ["Fee a year", "€0.35", "0.07% of €500", "2026-12-19"], ["Into Apple", "€39", "7.84% of €500", "2026-12-21"]]
    rows = q.sums_stock(Decimal(1000), "EUR", ("342.43", "USD", "2026-12-23"), ("1.1745", "2026-12-22"), "1.06")
    assert [r[1] for r in rows] == ["3.43", "€3.10"] and rows[0][3] == "2026-12-23"
    assert rows[0][2].endswith("1 EUR = 1.1745 USD on 2026-12-22")  # each its own day
    same = q.sums_stock(Decimal(1000), "EUR", ("342.43", "USD", "2026-12-23"), ("1.1745", "2026-12-23"))
    assert same[0][2].endswith("1 EUR = 1.1745 USD")


def test_sums_that_can_not_be_done_say_why(capsys):
    for args, said in ((["AAPL", "--amount", "500"], "--price"), (["AAPL", "--amount", "500", "--price", "342.43", "USD", "2026-12-23"], "--rate"),
                       (["SPYL", "--amount", "500"], "--fee"), (["AAPL", "--amount", "500", "--price", "30000", "GBX", "2026-12-23"], "pence"),
                       (["AAPL", "--amount", "500", "--price", "342,43", "EUR", "2026-12-23"], "commas")):
        assert q.main(["reply", *args]) == 2
        assert said in capsys.readouterr().out


# --- what they own ------------------------------------------------------------------

@pytest.mark.parametrize("wrote,held", [
    ("i have 10 shares of apple, procter & gamble and VWCE; gold", ["apple", "procter & gamble", "VWCE", "gold"]),
    ("VWCE AAPL", ["VWCE", "AAPL"]), ("VWCE/IWDA", ["VWCE", "IWDA"]), ("имам VWCE и малко Apple", ["VWCE", "Apple"]),
    ("johnson and johnson", ["johnson and johnson"]), ("AT&T", ["AT&T"]), ("S&P 500", ["S&P 500"]), ("3M", ["3M"]),
    ("a few tesla shares", ["tesla"]), ("cash and bitcoin", ["cash", "bitcoin"]), ("200 euro in vwce", ["vwce"])])
def test_written_holdings_are_split(wrote, held):
    assert q.split_held(wrote) == held


def test_nothing_yet_beside_a_written_holding():
    assert [r[0] for r in q.owned("CSPX", ["Nothing yet", "VWCE"])[0]] == ["VWCE"]
    assert q.owned("CSPX", ["Nothing yet"]) == ([], []) == q.owned("CSPX", ["нищо"])


def test_an_sp500_etf():
    assert q.owned("SPYL", ["An S&P 500 ETF"])[0][0][:2] == ["An S&P 500 ETF", "Same index"]
    assert q.owned("AAPL", ["An S&P 500 ETF"])[0][0][:2] == ["An S&P 500 ETF (CSPX's numbers)", "7.84% of CSPX"]
    assert [before.tracks_sp500(t) for t in ("CSPX", "VUSA", "VUAA", "SPYL", "VOO")] == [True] * 5
    assert not any(before.tracks_sp500(t) for t in ("XDEW", "IUIT", "XZSP", "IE00B6YX5D40", "3USL", "VWCE", "AAPL"))


def test_nothing_they_own_is_left_out_unsaid():
    """26 Dec, live: five rows was the limit, and two stocks went missing in silence."""
    rows, left = q.owned("CSPX", ["VWCE", "vwce, AAPL, MSFT, NVDA, TSLA, KO, cash"])
    assert [r[0] for r in rows] == ["VWCE", "AAPL", "MSFT", "NVDA", "TSLA", "KO", "cash"] and not left
    rows, left = q.owned("CSPX", ["VWCE, IWDA, EIMI, MEUD, VHYL, CNDX, INRG, AAPL"])  # funds take a line each
    assert [r[0] for r in rows] == ["VWCE", "IWDA", "EIMI", "MEUD", "VHYL", "AAPL"] and left == ["CNDX", "INRG"]
    assert q.under_table(rows, left) == ["", "Not shown: CNDX, INRG"]
    assert q.under_table([], [f"X{n}" for n in range(13)])[1].endswith("X9 and 3 more")
    many = "AAPL MSFT NVDA TSLA KO PEP WMT JPM HD DIS NKE MCD IBM ORCL CSCO INTC CAT BA GE XOM"
    rows, left = q.owned("CSPX", many.split())
    assert len(rows) == 15 and len(rows) + len(left) == 20


@pytest.mark.parametrize("held, line", [
    (["AAPL", "MSFT"], True), (["AAPL"], False), (["AAPL", "KO"], False), (["GOOGL", "GOOG"], False), (["VWCE", "IWDA"], False)])
def test_their_stocks_are_added_up_and_nothing_else_is(held, line):
    rows, left = q.owned("CSPX", held)
    under = q.under_table(rows, left)
    assert bool(under) == line
    if line:
        assert under[1] == f"Together: {sum(Decimal(r[1].split('%')[0]) for r in rows)}% of CSPX"


def test_one_company_is_counted_once():
    rows, _ = q.owned("CSPX", ["GOOGL, AAPL, GOOG"])
    assert [r[0] for r in rows] == ["GOOGL + GOOG", "AAPL"]
    rows, left = q.owned("SPYL", ["GOOGL, AAPL"])  # its numbers are CSPX's; a stock's cell says so itself
    assert [r[0] for r in rows] == ["GOOGL", "AAPL"] and q.under_table(rows, left)[1].endswith("% of CSPX")
    assert not q.under_table(*q.owned("AAPL", ["VWCE", "CSPX"]))  # a stock asked about: two funds are never added up


# --- the reply -----------------------------------------------------------------------

def test_the_fixtures_are_what_the_script_prints(capsys):
    a = run(capsys, "CSPX", "--why", "The fee is low", "--own", "VWCE", "--amount", "€500")
    b = run(capsys, "AAPL", "--why", "It's growing", "--own", "Nothing yet", "--own", "procter & gamble and VWCE; gold", "--amount", "1.000", *PRICE,
            "--now", "$416.2B in fiscal 2025, $391.0B the year before", "--source", "Apple 10-K", "--day", "2026-11-03")
    assert a.strip() in CSPX and b.strip() in AAPL


def test_the_reply_as_it_is_read():
    assert not problems(CSPX) and not problems(AAPL)
    shown = render.report(CSPX)
    assert "**€500:** the fund's fee is **€0.35** a year. **€39** goes into Apple, **€27** into NVIDIA and **€27** into Microsoft." in shown
    assert "You said “The fee is low”." in shown and "overlap with CSPX, 427 companies in both" in shown
    shown = render.report(AAPL)
    assert "about **3.43** shares at **$342.43**" in shown and "**gold:** no companies in it" in shown
    for text in (render.report(CSPX), shown):
        assert not re.search(r"\b(?:saved|watch|good|fair|great)\b", text, re.I) and "| ---" not in text


@pytest.mark.parametrize("args", [["--own", "VWCE"], ["--amount", "€100"], ["--why", "The fee is low"], ["--amount", "100-200"],
                                  ["--amount", "how much?"], ["--why", "my uncle | said it's the best"]])
def test_any_question_can_be_skipped(args, capsys):
    body = run(capsys, "CSPX", *args)
    draft = CSPX[:CSPX.index("Mode:")] + body + CSPX[CSPX.index("\nMETHOD"):]
    assert not problems(draft)
    assert render.report(draft).count("\n- ") == 1


def test_all_skipped_is_one_sentence(capsys):
    for args in ([], ["--own", "Nothing yet", "--amount", "Just looking"]):
        assert "one plain sentence" in run(capsys, "CSPX", *args)


@pytest.mark.parametrize("old,new,said", [
    ("| €0.35 |", "| €3.50 |", "is not 0.07% of €500"), ("| €39 |", "| €93 |", "is not 7.84% of €500"),
    ("0.07% of €500", "0.07% of €5,000", "not a share of €500"), ("Amount: €500", "Amount: €500, a sensible start", "is not an amount of money"),
    ("| 0.07% |", "| FILL |", "FILL"), ("| 0.07% |", "| 0.07%, cheap |", "verdict word"), ("| Fee a year |", "| You should put in |", "is not a row")])
def test_a_changed_reply_is_caught(old, new, said):
    assert old in CSPX
    assert any(said in p for p in problems(CSPX.replace(old, new, 1)))


@pytest.mark.parametrize("old,new", [("| 3.43 |", "| 4.33 |"), ("| €3.10 |", "| €3.64 |"), (", 1 EUR = 1.1745 USD | 2026", " | 2026")])
def test_a_changed_share_count_is_caught(old, new):
    assert problems(AAPL.replace(old, new, 1))


def test_their_own_words_are_never_judged():
    assert not problems(CSPX.replace("| The fee is low | Its yearly fee | 0.07% |", "| it's cheap and the best | Its yearly fee | 0.07% |"))


def test_the_script_ships_and_the_directory_edition_leaves_it_out():
    import build_plugin
    assert '"scripts/questions.py": "scripts/questions.py"' in (ROOT / "scripts" / "build_zip.py").read_text(encoding="utf-8")
    assert "scripts/questions.py" not in build_plugin.SKILL_FILES


# --- bug hunt, 2026-12-24 --------------------------------------------------------------

@pytest.mark.parametrize("wrote,row", [("50 a week", ["Put in over a year", "€2,600", "52 x €50"]), ("100 a month", ["Put in over a year", "€1,200", "12 x €100"]),
                                       ("1200 годишно", ["Put in over a year", "€1,200", "1 x €1,200"])])
def test_a_rhythm_is_never_read_as_one_payment(wrote, row, capsys):
    body = run(capsys, "CSPX", "--amount", wrote)
    assert "| " + " | ".join(row) + " |" in body
    draft = CSPX[:CSPX.index("Mode:")] + body + CSPX[CSPX.index("\nMETHOD"):]
    assert not problems(draft) and problems(draft.replace(row[2], "9" + row[2]))


@pytest.mark.parametrize("wrote,held", [
    ("VWCE 50%, AAPL 50%", ["VWCE", "AAPL"]), ("VWCE (500€), Apple (3)", ["VWCE", "Apple"]), ("vwce - 200", ["vwce"]), ("10 VWCE 5 AAPL", ["VWCE", "AAPL"]),
    ("just VWCE", ["VWCE"]), ("всичко в VWCE", ["VWCE"]), ("I dont own anything", []), ("🙂", []), ("FTSE 100", ["FTSE 100"])])
def test_holdings_with_weights_and_extra_words(wrote, held):
    assert q.split_held(wrote) == held


@pytest.mark.parametrize("wrote,cell", [
    ("SPYL", "Same index"), ("SPY", "Same index"), ("sp500", "Same index"), ("IBIT", "Nothing to compare"), ("gold etf", "Nothing to compare"),
    ("bonds", "Nothing to compare"), ("All-World", "Not available — several match All-World, ask which"), ("some stocks", "Not available — several match some stocks, ask which"),
    ("EQQQ", before.NO_NUMBERS)])
def test_what_is_not_one_holding(wrote, cell):
    assert q.owned("CSPX", [wrote])[0][0][1] == cell


def test_an_sp500_fund_outside_the_23_is_counted_with_cspx():
    assert before.row("SPYL", "VWCE")[:3] == ["VWCE (CSPX's numbers)", "60.94%", "427"] == before.row("CSPX", "VWCE")[:0] + ["VWCE (CSPX's numbers)", *before.row("CSPX", "VWCE")[1:3]]
    assert before.row("AAPL", "SPYL")[:2] == ["SPYL (CSPX's numbers)", "7.84% of CSPX"]
    assert before.row("CSPX", "GDX")[1] != "Nothing to compare"  # gold miners are companies


@pytest.mark.parametrize("why", ["the fee is low", "The fee is low.", "The fee is low!"])
def test_a_reason_typed_like_the_choice_is_the_choice(why):
    assert q.reason("CSPX", "ETF", why)[1:3] == ["Its yearly fee", "0.07%"]
    assert q.reason("CSPX", "ETF", "It’s spread out")[1] == "How many companies it holds"


def test_a_dash_is_not_a_figure():
    assert any("no source or date" in p for p in problems(CSPX.replace("| 0.07% | iShares", "| - | iShares")))


def test_the_reference_prints_the_same_card():
    text = (ROOT / "references/before-you-buy.md").read_text(encoding="utf-8")
    for asked, kind in (("AAPL", "stock"), ("CSPX", "ETF")):
        for c in q.card(asked, kind):
            assert c["question"] in text and " · ".join(o["label"] for o in c["options"]) in text


def test_the_commands_in_the_reference_run(capsys):
    """Every example with real arguments, as an agent would copy it."""
    import shlex
    text = (ROOT / "references/before-you-buy.md").read_text(encoding="utf-8").replace("\\\n", " ")
    lines = [ln for ln in text.splitlines() if ln.startswith("python3 <skill>/scripts/questions.py reply")]
    assert len(lines) == 2
    for ln in lines:
        assert q.main(shlex.split(ln)[2:]) == 0
        assert "Mode: Your answers" in capsys.readouterr().out


def test_the_short_footer():
    foot = next(ln for ln in render.report(CSPX).splitlines() if '"show proof"' in ln)
    assert foot.startswith("*3 documents, 30 Nov to 23 Dec") and "stale" not in foot
    old = render.report(CSPX.replace("0 stale", "1 stale"))
    assert "1 stale" in old
    assert render._span("2026-12-19", "2026-12-22") == "19 to 22 Dec" and render._span("2026-12-22", "2026-12-22") == "22 Dec"


def test_the_finder_index_reads_like_the_slow_way():
    import find
    for want in (["apple"], ["coca", "cola"], ["world"], ["vangu"], ["zzzz"]):
        slow = [o for o in find.everything() if o.live and all(
            any(h == w or len(w) > 3 and h.startswith(w) for h in find.words(f"{o.name} {o.alias}")) for w in want)]
        assert find.carrying(want) == slow


def test_the_card_carries_what_it_covers(capsys):
    """24 Dec, live: the card covered the answer above it on a phone."""
    for name, asked, title, fact in (
            ("before-cspx", "CSPX", "CSPX: 0.07% a year, dividends stay in the fund", "Worth knowing: The ten biggest companies make up 38.26% of it"),
            ("before-aapl", "AAPL", "AAPL: 38.1 times yearly profit, dividend 0.31% a year", "Worth knowing: Apple says memory and storage parts are short")):
        assert q.main(["card", asked, "--from", str(FIX / f"{name}.md")]) == 0
        out = json.loads(capsys.readouterr().out)
        assert out["title"] == title and out["questions"][0]["description"].startswith(fact)
        assert len(out["title"]) <= 80 and len(out["questions"]) == 3
    assert q.main(["card", "CSPX", "--from", str(FIX / "answers-cspx.md")]) == 2  # not an answer
    assert "No card" in capsys.readouterr().out


def test_the_card_of_a_company_with_no_profit():
    draft = (FIX / "before-aapl.md").read_text(encoding="utf-8").replace("| 38.1x |", "| Not available — no profit in the last 12 months |")
    draft = draft.replace("| Dividend yield | 0.31% |", "| Dividend yield | 0% |")
    assert q.gist(draft)[0] == "AAPL: no profit in the last 12 months, no dividend for the last year"


# --- the test of 2026-12-25 ---------------------------------------------------------------

def reply_draft(base: str, out: str) -> str:
    """The fixture with another RESULT in it."""
    return re.sub(r"(RESULT\n\n).*?(\n\nMETHOD)", lambda m: m[1] + out.split("\n\nNOTE")[0].strip() + m[2], base, flags=re.DOTALL)


@pytest.mark.parametrize("answers", [["I already own this one, An S&P 500 ETF"], ["An S&P 500 ETF; i already own this one."],
                                     ["I already own this one", "An S&P 500 ETF"], ["вече го имам, An S&P 500 ETF"]])
def test_the_own_button_works_beside_another_tap(answers):
    assert sorted(r[0] for r in q.owned("VWCE", answers)[0]) == ["An S&P 500 ETF (CSPX's numbers)", "VWCE"]


def test_taps_on_one_line_split_like_written_ones():
    assert q.told(["Nothing yet, AAPL, 3M"]) == ["Nothing yet", "AAPL", "3M"]
    assert q.told(["I own Apple, gold"]) == q.split_held("I own Apple, gold")


def test_the_price_keeps_its_day_when_the_rate_is_older(capsys):
    out = run(capsys, "AAPL", "--amount", "€500", "--price", "342.43", "USD", "2026-12-23", "--rate", "1.1745", "2026-12-21", "--dividend", "1.06")
    draft = reply_draft(AAPL, out)
    assert not problems(draft)
    assert "Price 23 Dec, 1 EUR = **1.1745** USD on 21 Dec" in (render.answers(draft) or "")


def test_a_rate_newer_than_the_sources_line_is_caught(capsys):
    out = run(capsys, "AAPL", "--amount", "€500", "--price", "342.43", "USD", "2026-12-23", "--rate", "1.1745", "2026-12-24")
    assert any("rate" in p or "2026-12-24" in p for p in problems(reply_draft(AAPL, out)))


@pytest.mark.parametrize("wrote,line,shares", [
    ("200 лв", 'Amount: €102.26 (from 200 BGN at 1 EUR = 1.95583 BGN; you wrote "200 лв")', "0.35"),
    ("100 лева на месец", 'Amount: €51.13 a month (from 100 BGN at 1 EUR = 1.95583 BGN; you wrote "100 лева на месец")', "0.18")])
def test_leva_become_euro_at_the_fixed_rate(wrote, line, shares, capsys):
    # 200 / 1.95583 = 102.258; 102.26 x 1.1745 / 342.43 = 0.3507
    out = run(capsys, "AAPL", "--amount", wrote, *PRICE)
    assert line in out and f"| Shares | {shares}" in out
    draft = reply_draft(AAPL, out)
    assert not problems(draft)
    assert "leva is €" in (render.answers(draft) or "").replace("**", "")
    assert problems(draft.replace("from 200 BGN", "from 300 BGN").replace("from 100 BGN", "from 300 BGN"))
