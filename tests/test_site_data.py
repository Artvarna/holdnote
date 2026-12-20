"""Tests for scripts/site_data.py: the website's fund facts, from the same
issuer-shaped fixtures as test_fund_holdings.py, so every figure is the one
worked by hand there."""

from __future__ import annotations

import json
import sys
from pathlib import Path

REPO = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(REPO / "scripts"))
sys.path.insert(0, str(REPO / "tests"))

import site_data  # noqa: E402
from test_fund_holdings import (  # noqa: E402,F401
    amundi_bytes, holdings_dir, ishares_bytes, ssga_bytes, vanguard_bytes)

CATALOGUE = """# Fund catalogue

## Funds

| Ticker | ISIN | Issuer | Holdings file | Also | Tickers | Fund |
|---|---|---|---|---|---|---|
| SPPW | IE00BFY0GT14 | ssga |  |  | SPPW, SWRD = IE00BFY0GT14 | SPDR MSCI World |
| EIMI | IE00BKM4GZ66 | ishares |  |  | EIMI, EMIM = IE00BKM4GZ66 | iShares Core MSCI EM IMI |
| VUSA | IE00B3XXRP09 | vanguard |  | IE00BFMXXD54 | VUSA = IE00B3XXRP09; VUAA = IE00BFMXXD54 | Vanguard S&P 500 |
| MEUD | LU0908500753 | amundi |  |  | MEUD = LU0908500753 | Amundi Core Stoxx Europe 600 |
"""

TER = """# test
isin,ter,source_url,source_title,published,retrieved
IE00BFY0GT14,0.12,https://example.invalid/sppw.pdf,SPDR factsheet,2026-11-30,2026-12-19
"""


def run(tmp_path, holdings_dir):
    cat = tmp_path / "catalogue.md"
    cat.write_text(CATALOGUE, encoding="utf-8")
    ter = tmp_path / "ter.csv"
    ter.write_text(TER, encoding="utf-8")
    out = tmp_path / "site" / "funds.json"
    code = site_data.main(["--holdings-dir", str(holdings_dir), "--catalogue", str(cat),
                           "--ter", str(ter), "-o", str(out)])
    assert code == 0
    return json.loads(out.read_text(encoding="utf-8"))


def test_overlap_is_the_sum_of_minimums(tmp_path, holdings_dir):
    data = run(tmp_path, holdings_dir)
    pairs = data["overlap"]
    # NVIDIA 5 + Apple 4 + Alphabet min(2.80, 3.70), as test_fund_holdings works it
    assert pairs["SPPW|VUSA"] == [11.8, 3]
    # PKO min(0.40, 0.19) + National Bank of Greece min(0.30, 0.11)
    assert pairs["EIMI|MEUD"] == [0.3, 2]
    assert pairs["EIMI|SPPW"] == [0.0, 0]


def test_fund_facts_and_aliases(tmp_path, holdings_dir):
    data = run(tmp_path, holdings_dir)
    funds = {f["ticker"]: f for f in data["funds"]}
    assert set(funds) == {"SPPW", "EIMI", "VUSA", "MEUD"}
    vusa = funds["VUSA"]
    assert vusa["isins"] == ["IE00B3XXRP09", "IE00BFMXXD54"]
    assert vusa["tickers"] == ["VUAA", "VUSA"]
    assert len(vusa["top10"]) <= 10
    assert vusa["top10"] == sorted(vusa["top10"], key=lambda r: -r[1])
    # one company, one id and one name in every fund
    nvda_v = next(r for r in vusa["top10"] if r[2] == "cusip:67066G")
    nvda_s = next(r for r in funds["SPPW"]["top10"] if r[2] == "cusip:67066G")
    assert nvda_v[0] == nvda_s[0]
    # a Vanguard file states no sector: they are borrowed, so some are named
    assert any(name != "Sector not stated" for name, _ in vusa["sectors"])
    assert funds["SPPW"]["ter"]["value"] == 0.12
    assert funds["EIMI"]["ter"] is None


def test_no_raw_rows_are_published(tmp_path, holdings_dir):
    data = run(tmp_path, holdings_dir)
    for f in data["funds"]:
        assert set(f) == {"ticker", "isin", "isins", "tickers", "name", "issuer", "page", "ter",
                          "as_of", "companies", "top10", "top10_total", "countries", "sectors"}
        assert len(f["top10"]) <= site_data.TOP_N
