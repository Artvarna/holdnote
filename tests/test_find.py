"""Which stock or ETF is meant: scripts/find.py, references/finding.md.

The wrong picks below all happened on 2026-12-24 while it was being built.
"""

from __future__ import annotations

import subprocess
import sys
import time
from pathlib import Path

import pytest

ROOT = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(ROOT / "scripts"))

import find  # noqa: E402
import import_holdings as ih  # noqa: E402


def one(q: str) -> str:
    how, got = find.find(q)
    assert how == "found", (q, how, [o.name for o in got[:3]])
    return got[0].isin


@pytest.mark.parametrize("q,isin", [
    ("AAPL", "US0378331005"), ("VUAA", "IE00BFMXXD54"), ("SPYL", "IE000XZSV718"), ("CSPX", "IE00B5BMR087"),
    ("SXR8", "IE00B5BMR087"), ("VWRL", "IE00B3RBWM25"), ("WEBN", "IE0003XJA0J9"), ("WBTC", "GB00BJYDH287"),
    ("SAP", "DE0007164600"), ("SHEL", "GB00BP6MXD84"), ("ANT", "US03703U1079"), ("SPCX", "US84615Q1031"),
    ("GOOGL", "US02079K3059"), ("GOOG", "US02079K1079"),
])
def test_a_ticker_with_one_meaning(q, isin):
    assert one(q) == isin


@pytest.mark.parametrize("q,isin", [
    ("VUAAl_EQ", "IE00BFMXXD54"), ("AAPL_US_EQ", "US0378331005"), ("SXR8 GY", "IE00B5BMR087"),
    ("LSE:VUSA", "IE00B3XXRP09"), ("RR.L", "GB00B63H8491"), ("$TSLA", "US88160R1014"), ("vwce.de", "IE00BK5BQT80"),
    ("BRK.B", "US0846707026"), ("BRK-B", "US0846707026"), ("BRK/B", "US0846707026"), ("us0378331005", "US0378331005"),
    ("700.HK", "KYG875721634"), ("0700.HK", "KYG875721634"),
])
def test_every_way_brokers_write_one(q, isin):
    assert one(q) == isin


@pytest.mark.parametrize("q,isin", [
    ("Apple", "US0378331005"), ("rolls royce", "GB00B63H8491"), ("LVMH", "FR0000121014"), ("tesla", "US88160R1014"),
    ("vanguard s&p 500 acc", "IE00BFMXXD54"), ("SpaceX", "US84615Q1031"), ("facebook", "US30303M1027"),
    ("coca-cola", "US1912161007"), ("Софарма", "BG11SOSOBT18"), ("Химимпорт", "BG1100046066"), ("ПИБ", "BG1100106050"),
    ("himimport", "BG1100046066"), ("Монбат", "BG1100075065"),
])
def test_names_in_both_alphabets(q, isin):
    assert one(q) == isin


@pytest.mark.parametrize("q,isins", [
    ("JEDI", {"IE000YU9K6K2", "US26922B3942"}), ("BA", {"US0970231058", "GB0002634946"}),
    ("TSCO", {"GB00BLGZ9862", "US8923561067"}), ("MC", {"FR0000121014", "US60786M1053"}),
    ("SMH", {"IE00BMC38736", "US92189F6768"}), ("AI", {"FR0000120073", "US12468P1049"}),
])
def test_two_real_meanings_are_asked_about(q, isins):
    how, got = find.find(q)
    assert how == "ask" and isins <= {o.isin for o in got}


@pytest.mark.parametrize("q,right,wrong", [
    ("CMC", "Commercial Metals", "JPMorgan"),  # JPMorgan's code in Vienna and on Xetra
    ("AMG", "Affiliated Managers", "Amgen"),
    ("BMW", "Bayerische Motoren Werke AG", "Pref"),
    ("RR", "Rolls", "Richtech"),
])
def test_a_side_listing_never_wins(q, right, wrong):
    _how, got = find.find(q)
    assert right in got[0].name and wrong not in got[0].name


@pytest.mark.parametrize("q", ["V.L", "CCZ"])
def test_no_silent_swap_when_nothing_trades_there(q):
    assert find.find(q)[0] == "ask"


@pytest.mark.parametrize("q", ["gold", "bitcoin", "dividend", "small cap"])
def test_a_kind_of_thing_is_not_a_thing(q):
    assert find.find(q) == ("ask", [])


def test_unknown_means_look_it_up_never_that_it_does_not_exist():
    out = subprocess.run([sys.executable, str(ROOT / "scripts/find.py"), "QQZZ9", "IE00XXXXXXX1"],
                         capture_output=True, text=True, check=True).stdout
    assert out.count("LOOK UP") == 2 and "finding.md" in out and "exist" not in out


def test_every_fund_and_stock_we_already_knew():
    for ticker, isin in ih.catalog_tickers().items():
        how, got = find.find(ticker)
        assert how != "look up" and got[0].isin == isin, ticker
    for isin, (ticker, _name) in ih.stock_catalog().items():
        assert find.by_isin()[isin]
        if ticker:
            assert find.find(ticker)[1][0].isin == isin, ticker


def test_our_checked_isins_beat_the_big_list():
    assert one("VEVE") == "IE00BKX55T58"  # pays out; the big list had the accumulating class
    assert one("XOM") == "US30233Q1085"  # new shares since 2026-07-01
    assert find.by_isin()["US30231G1022"].name.startswith("Exxon")  # an old broker file still reads


def test_the_list_is_whole_and_sound():
    every = find.everything()
    assert sum(o.live for o in every) > 70_000 and sum(o.kind == "ETF" for o in every) > 8_000
    assert all(ih.isin_valid(o.isin) for o in every if o.isin and o.isin.startswith(("BG", "IE", "US", "DE")))


def test_it_is_quick():
    start = time.time()
    for q in ("Apple", "vanguard all world", "VUAA", "novo nordisk"):
        find.find(q)
    assert time.time() - start < 8


# --- broker files ------------------------------------------------------------

def test_a_file_with_tickers_only_gets_its_isins():
    assert ih.listed(ticker="VOO") == ("US9229083632", "fund", "Vanguard S&P 500 ETF")
    assert ih.listed(ticker="VOO", name="VANGUARD S&P 500 ETF")[1] == "fund"


def test_a_file_whose_name_disagrees_settles_nothing():
    assert ih.listed(ticker="AAPL", name="Ground beef futures") == ("", "", "")


def test_a_ticker_with_two_meanings_settles_nothing_without_a_name():
    assert ih.listed(ticker="JEDI")[0] == "" and ih.listed(ticker="RR")[0] == ""


def test_a_trust_is_still_asked_about():
    assert ih.listed("GB00BLDYK618")[1] == ""  # Scottish Mortgage holds other companies
