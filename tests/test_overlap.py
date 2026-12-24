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
    assert len(SHIPPED["funds"]) == 23 and len(SHIPPED["overlap"]) == 253
    assert build_overlap.problems(SHIPPED) == []


@pytest.mark.parametrize("a,b", [("CSPX", "VWCE"), ("VWCE", "CSPX"), ("CSPX", "SWDA"), ("SPPW", "SPY5")])
def test_a_pair_is_the_shipped_pair_either_way_round(a, b):
    pct, shared = pair(a, b)
    assert before.compare(a, b)[:2] == [f"{pct:.2f}%", f"{shared:,}"]


def test_another_name_or_class_of_a_fund_counts_as_that_fund():
    assert before.compare("CSPX", "IWDA") == before.compare("SXR8", "EUNL")
    assert before.compare("CSPX", "VUAA") == before.compare("CSPX", "VUSA")
    for twin in ("SXR8", "CSP1", "IE00B5BMR087"):
        assert before.compare("CSPX", twin)[0] == "Same fund"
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
    assert before.compare("AAPL", "US0378331005")[0] == "Same company"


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


def test_the_fixtures_are_what_the_script_prints(capsys):
    before.main(["own", "CSPX", "VWCE", "VUAA", "AAPL"])
    before.main(["own", "AAPL", "VWCE", "SPYW"])
    before.main(["overlap", "CSPX", "VWCE"])
    rows = [ln for ln in capsys.readouterr().out.splitlines() if ln.startswith("| ") and "Overlap" not in ln]
    everything = OWN_FUND + OWN_STOCK + PAIRS
    assert len(rows) == 6 and all(r in everything for r in rows)


def test_the_sentences():
    fund, stock, both = render.report(OWN_FUND), render.report(OWN_STOCK), render.report(PAIRS)
    assert "You own **VWCE:** **60.94%** of the two is the same, through 427 companies both hold" in fund
    assert "nearly the same fund" in fund and "AAPL is already **5.04%** of it" in stock
    assert "isn't among its ten biggest companies" in stock and "no company in common" in both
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
