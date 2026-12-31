"""What a fund shares with what the user holds: scripts/before.py own and
overlap, instruments/overlap.json, scripts/build_overlap.py.

Checked on 2026-12-24 by separate code on the issuers' raw files: SPPW and
SPY5 71.27% through 435 companies, exactly as here; CSPX and VWCE 60.94%
through 427, the one difference being Sysco, which got a new ISIN between the
two files' dates (0.04 points).
"""

from __future__ import annotations

import json
import re
import sys
from pathlib import Path

import pytest

ROOT = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(ROOT / "tests"))
sys.path.insert(0, str(ROOT / "scripts"))

import before  # noqa: E402
import build_overlap  # noqa: E402
import contract  # noqa: E402
import render  # noqa: E402

SHIPPED = json.loads((ROOT / "instruments/overlap.json").read_text(encoding="utf-8"))
OWN_FUND = (ROOT / "tests/fixtures/before-cspx-own.md").read_text(encoding="utf-8")
OWN_STOCK = (ROOT / "tests/fixtures/before-aapl-own.md").read_text(encoding="utf-8")
PAIRS = (ROOT / "tests/fixtures/fund-overlap.md").read_text(encoding="utf-8")


@pytest.fixture(autouse=True)
def offline(monkeypatch):
    """Tests read the shipped numbers, never the network."""
    def refuse():
        raise OSError("offline")
    monkeypatch.setattr(before, "_fetch", refuse)
    before.overlaps.cache_clear()
    yield
    before.overlaps.cache_clear()


def pair(a, b):
    return SHIPPED["overlap"]["|".join(sorted((a, b)))]


def test_the_shipped_file_is_whole():
    assert len(SHIPPED["funds"]) >= 23 and len(SHIPPED["overlap"]) == len(SHIPPED["funds"]) * (len(SHIPPED["funds"]) - 1) // 2
    assert build_overlap.problems(SHIPPED) == []


@pytest.mark.parametrize("a,b", [("CSPX", "VWCE"), ("VWCE", "CSPX"), ("CSPX", "SWDA"), ("SPPW", "SPY5")])
def test_a_pair_is_the_shipped_pair_either_way_round(a, b):
    pct, shared = pair(a, b)
    assert before.compare(a, b)[:2] == [f"{pct:.2f}%", f"{shared:,}"]


def test_another_name_or_class_of_a_fund_counts_as_that_fund():
    assert before.compare("CSPX", "IWDA") == before.compare("SXR8", "EUNL")
    assert before.compare("CSPX", "VUAA") == before.compare("CSPX", "VUSA")
    for twin in ("SXR8", "CSP1", "IE00B5BMR087"):
        assert before.compare("CSPX", twin)[0] == "Same one"
    assert before.compare("VUAA", "VUSA")[0] == "Same fund"


def test_the_older_of_two_files_dates_the_row():
    dates = {f["ticker"]: f["as_of"] for f in SHIPPED["funds"]}
    assert before.compare("CSPX", "VWCE")[2] == min(dates["CSPX"], dates["VWCE"])


def test_a_stock_against_a_fund_both_ways():
    apple = next(w for n, w, k in next(f for f in SHIPPED["funds"] if f["ticker"] == "VWCE")["top10"] if n.startswith("Apple"))
    assert before.compare("AAPL", "VWCE")[0] == f"{apple:.2f}% of VWCE"
    assert before.compare("VWCE", "AAPL")[0] == f"{apple:.2f}% of VWCE"
    tenth = next(f for f in SHIPPED["funds"] if f["ticker"] == "VWCE")["top10"][9][1]
    assert before.compare("NVO", "VWCE")[0] == f"Under {tenth:.2f}% of VWCE"


def test_a_foreign_share_and_its_us_receipt_are_one_company():
    assert re.fullmatch(r"\d\.\d\d% of VWCE", before.compare("TSM", "VWCE")[0])


def test_what_has_no_numbers_says_so():
    assert before.compare("CSPX", "BND")[0] == before.NO_NUMBERS
    assert "ask which" in before.compare("CSPX", "TSCO")[0]
    assert before.compare("AAPL", "MSFT")[0] == "Different companies"
    assert before.compare("AAPL", "US0378331005")[0] == "Same one"
    assert before.compare("GOOG", "GOOGL")[0] == "Same company"


def test_newer_sound_numbers_are_used_and_broken_ones_are_not(monkeypatch):
    new = json.loads(json.dumps(SHIPPED))
    new["generated"] = "2099-01-01T00:00:00Z"
    new["overlap"]["CSPX|VWCE"] = [12.34, 56]
    monkeypatch.setattr(before, "_fetch", lambda: json.dumps(new).encode())
    before.overlaps.cache_clear()
    assert before.compare("CSPX", "VWCE")[0] == "12.34%"
    for damage in (b"<html>blocked</html>", b"{}", json.dumps({**new, "funds": new["funds"][:3]}).encode(),
                   json.dumps({**new, "generated": "2020-01-01T00:00:00Z"}).encode()):
        monkeypatch.setattr(before, "_fetch", lambda d=damage: d)
        before.overlaps.cache_clear()
        assert before.compare("CSPX", "VWCE")[:2] == [f"{pair('CSPX', 'VWCE')[0]:.2f}%", str(pair("CSPX", "VWCE")[1])]


def test_a_broken_site_file_is_refused(tmp_path):
    bad = json.loads(json.dumps(SHIPPED))
    del bad["overlap"]["CSPX|VWCE"]
    f = tmp_path / "f.json"
    f.write_text(json.dumps(bad), encoding="utf-8")
    was = build_overlap.OUT.read_bytes()
    assert build_overlap.main(["x", str(f)]) == 1 and build_overlap.OUT.read_bytes() == was


@pytest.mark.parametrize("draft", [OWN_FUND, OWN_STOCK, PAIRS])
def test_the_answers_pass_every_check(draft):
    assert contract.output_problems(draft) == []


def test_the_fixtures_are_what_the_script_prints(capsys, monkeypatch):
    # The numbers of 2026-12-23, frozen: the monthly refresh changes the shipped ones
    monkeypatch.setattr(before, "OVERLAP", ROOT / "tests/fixtures/overlap-2026-12-23.json")
    before.overlaps.cache_clear()
    before.main(["own", "CSPX", "VWCE", "VUAA", "AAPL"])
    before.main(["own", "AAPL", "VWCE", "SPYW"])
    before.main(["overlap", "CSPX", "VWCE"])
    rows = [ln for ln in capsys.readouterr().out.splitlines() if ln.startswith("| ") and "Overlap" not in ln]
    everything = OWN_FUND + OWN_STOCK + PAIRS
    assert len(rows) == 6 and all(r in everything for r in rows)


def test_the_sentences():
    fund, stock, both = render.report(OWN_FUND), render.report(OWN_STOCK), render.report(PAIRS)
    assert "You own **VWCE:** **60.94%** overlap with CSPX, 427 companies in both." in fund
    assert "nearly the same fund" in fund and "AAPL already makes up **5.04%** of it" in stock
    assert "isn't one of its ten biggest companies" in stock and "not one company in both" in both
    for out in (fund, stock, both):
        assert "100%" not in out and " 0%" not in out and "| ---" not in out


@pytest.mark.parametrize("old,new,why", [
    ("| VWCE | 60.94% |", "| VWCE | a lot |", "not a cell"), ("| 427 |", "| many |", "not a count"),
])
def test_a_loose_cell_is_caught(old, new, why):
    assert any(why in p for p in contract.output_problems(OWN_FUND.replace(old, new)))


def test_you_own_comes_second():
    a, b = OWN_FUND.index("\nYou own\n"), OWN_FUND.index("\nWorth knowing\n")
    c = OWN_FUND.index("\nMETHOD\n")
    moved = OWN_FUND[:a] + OWN_FUND[b:c] + OWN_FUND[a:b] + OWN_FUND[c:]
    assert any("tables are" in p for p in contract.output_problems(moved))


def test_two_to_four_funds(capsys):
    assert before.main(["overlap", "CSPX"]) == 2
    assert before.main(["overlap", "CSPX", "VWCE", "IWDA", "EIMI", "ISF"]) == 2
    assert before.main(["overlap", "CSPX", "VWCE", "IWDA", "EIMI"]) == 0
    assert capsys.readouterr().out.count(" and ") == 6


# --- bug hunt, 2026-12-24 -------------------------------------------------------

@pytest.mark.parametrize("other", ["GB00BDCPN049", "CH0198251305", "US1910981026"])  # Europacific, HBC, Consolidated
def test_a_company_with_a_similar_name_is_not_the_company(other):
    vhyl = before.compare(other, "VHYL")[0]
    assert vhyl.startswith("Under ")
    assert before.compare(other, "KO")[0] == "Different companies"


def test_santander_chile_is_not_santander():
    import find
    assert not find.same_company("Banco Santander, S.A.", "Banco Santander Chile")
    assert find.same_company("Taiwan Semiconductor Manufacturing Co Ltd", "Taiwan Semiconductor Manufacturing Co. Ltd. (ADR)")
    assert find.same_company("Iberdrola SA", "Iberdrola, S.A.")
    assert find.same_company("Anthropic PBC", "ANTHROPIC PBC-CL A")
    assert find.same_company("NN Group NV", "NN Group N.V.") and not find.same_company("NN Group NV", "NN, Inc.")
    assert not find.same_company("Advanced Micro Devices Inc", "Advanced Micro-Fabrication Equipment Inc. China")


@pytest.mark.parametrize("code,isin", [("SPYD", "IE00B6YX5D40"), ("SPYI", "IE00B3YLTY66")])
def test_a_ticker_two_etfs_share_is_asked_about(code, isin):
    assert "ask which" in before.compare("CSPX", code)[0]
    assert re.fullmatch(r"\d+\.\d\d%", before.compare("CSPX", isin)[0])


@pytest.mark.parametrize("held,label", [("vwce etf", "VWCE"), ("IE00BK5BQT80", "VWCE"), ("LSE:VUSA", "VUSA"), ("PRAW", "PRAW")])
def test_what_it_is_called(held, label):
    assert before.identify(held)[0] == label


def test_a_fund_given_by_isin_is_named_in_the_cell():
    assert before.compare("IE00B5BMR087", "aapl")[0].endswith("% of CSPX")


def test_at_most_five_rows():
    row = "| VWCE | 60.94% | 427 | 2026-11-30 |\n"
    assert any("at most 5" in p for p in contract.output_problems(OWN_FUND.replace(row, row * 5)))


OWN_STOCKS = OWN_FUND.replace("| AAPL | 7.84% of CSPX | - | 2026-12-21 |\n",
                              "| AAPL | 7.84% of CSPX | - | 2026-12-21 |\n| NVDA | 7.02% of CSPX | - | 2026-12-21 |\n"
                              "| KO | Under 1.61% of CSPX | - | 2026-12-21 |\n| PEP | Under 1.61% of CSPX | - | 2026-12-21 |\n"
                              "\nTogether: 14.86% of CSPX\nNot shown: INRG\n")


def test_their_stocks_share_a_line_with_their_total():
    import render
    assert not contract.output_problems(OWN_STOCKS)
    out = render.before(OWN_STOCKS).replace("**", "")
    assert "You own AAPL (7.84%) and NVDA (7.02%): already in CSPX, 14.86% of it together." in out
    assert "You own KO and PEP: not among CSPX's ten biggest companies. If CSPX holds them, that's under 1.61% each." in out
    assert "You also own INRG, not compared here." in out


@pytest.mark.parametrize("was, now, says", [
    ("Together: 14.86% of CSPX\n", "", "Together is None"), ("14.86%", "15.86%", "Together is '15.86% of CSPX'"),
    ("Not shown: INRG", "Not shown:", "names nothing")])
def test_the_lines_under_it_are_the_scripts(was, now, says):
    assert any(says in p for p in contract.output_problems(OWN_STOCKS.replace(was, now)))


def test_a_holding_named_with_a_verdict_word_is_a_name():
    assert not contract.output_problems(OWN_FUND.replace("| VWCE | 60.94%", "| SAFE | 60.94%"))


def test_an_old_list_of_what_they_own_is_refused():
    """26 Dec, live: a file from September was quoted in December."""
    def since(day):
        return contract.output_problems(OWN_FUND.replace("\nYou own\n|", f"\nOwned as of: {day}\n\nYou own\n|", 1))
    assert not since("2026-09-23") and any("over three months old" in p for p in since("2026-09-16"))


def test_a_name_reads_as_a_name():
    for name, said in (("ANTHROPIC PBC-CL A", "Anthropic"), ("Alphabet Inc. Class A", "Alphabet"), ("NVIDIA Corp", "NVIDIA"), ("BASF SE", "BASF"), ("Siemens Aktiengesellschaft", "Siemens"),
                       ("Novo Nordisk A/S", "Novo Nordisk"), ("S&P Global Inc", "S&P Global"), ("Procter & Gamble Co/The", "Procter & Gamble")):
        assert before.short(name) == said


def test_an_sp500_fund_outside_the_23_says_whose_numbers_they_are():
    import render
    assert "already in CSPX, which follows the same index, at 7.84%." in render._shared("7.84% of CSPX", "-", "2026-12-21", "SPYL", "AAPL")
    assert "already in CSPX, at 7.84%." in render._shared("7.84% of CSPX", "-", "2026-12-21", "CSPX", "AAPL")


def test_a_foreign_subsidiary_is_not_the_company():
    assert before.compare("INE003A01024", "DE0007236101")[0] == "Different companies"  # Siemens Ltd, Mumbai
    assert before.compare("INE003A01024", "MEUD")[0].startswith("Under ")


def test_every_overlap_line_reads_as_a_sentence():
    import render
    for asked, held in (("CSPX", "gold"), ("SPYD", "CSPX"), ("CSPX", "S&P 500")):
        cell, count, day = before.compare(asked, held)
        line = render._shared(cell, count, day, asked, before.identify(held)[0])
        assert "more than one fund or stock" in line and line.endswith("Which one is it?") and "ask which" not in line
    assert render._shared("Same one", "-", "2026-12-21") == "the same one."


def test_rows_that_say_the_same_are_one_line():
    import render
    rows = [["VWCE", "60.94%", "427", "2026-11-30"], ["Coca-Cola", "Different companies", "-", "2026-12-23"], ["gold", "Nothing to compare", "-", "2026-12-23"],
            ["MSFT", "Different companies", "-", "2026-12-23"], ["An S&P 500 ETF", "Same index", "-", "2026-12-23"]]
    out = render._owned(rows, "CSPX")
    assert len(out) == 4
    assert out[1] == "- 🔗 You own **Coca-Cola** and **MSFT:** different companies."
    assert out[3] == "- 🔗 You own **an S&P 500 ETF:** follows the same index as CSPX, so the two are nearly the same."
