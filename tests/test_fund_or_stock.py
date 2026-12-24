"""Fund or stock is stated by something, never guessed (2026-12-22).

The importer used to read it off the name: Invesco Ltd, WisdomTree Inc. and
Amundi SA came out as funds, and an L&G ETF as a stock. Now a holding is not
written until the fund catalogue, the user's own file, UCITS or ETF in the
name, ESMA's register, or a primary source the run names has said which.
"""

from __future__ import annotations

import io
import sys
from contextlib import redirect_stdout
from pathlib import Path

import pytest

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT / "tests"))
sys.path.insert(0, str(ROOT / "scripts"))

import import_holdings as ih  # noqa: E402
import t212_holdings as t  # noqa: E402
from register import CFI  # noqa: E402
from test_t212_holdings import buy, write_export  # noqa: E402

ALLIANZ, INVESCO = "DE0008404005", "BMG491BT1088"  # neither is in the stock list


def run(tmp_path, rows: list[tuple[str, str]], *args: str) -> tuple[int, str, dict[str, str]]:
    f = tmp_path / "p.csv"
    f.write_text("ISIN,Name,Quantity\n" + "".join(f"{i},{n},1\n" for i, n in rows), encoding="utf-8")
    out, buf = tmp_path / "holdings.csv", io.StringIO()
    with redirect_stdout(buf):
        code = ih.main([str(f), "-o", str(out), *args])
    kinds = {h.isin: h.kind for h in ih.load_holdings(out).holdings} if out.exists() else {}
    return code, buf.getvalue(), kinds


@pytest.mark.parametrize("isin, name, kind", [
    (INVESCO, "Invesco Ltd", "stock"), ("US97717P1049", "WisdomTree Inc", "stock"),
    ("FR0004125920", "Amundi SA", "stock"), ("US7561091049", "Realty Income", "stock"),
    ("IE00BYPLS672", "L&G Cyber Security", "fund"), ("US92189F6768", "VanEck Semiconductor", "fund"),
    ("IE00B4ND3602", "iShares Physical Gold ETC", "fund"),
    ("JE00B1VS3770", "WisdomTree Physical Gold ETC", "fund")])
def test_the_register_decides_not_the_brand(tmp_path, isin, name, kind):
    code, text, kinds = run(tmp_path, [(isin, name)], "--cfi", f"{isin}={CFI[isin]}")
    assert code == 0, text
    assert kinds == {isin: kind}


# Valid ISINs no list holds: Allianz and Invesco are recognised since 2026-12-24
NEW_DE, NEW_GB = "DE0000000017", "GB0000000025"


def test_nothing_is_written_until_it_is_known(tmp_path):
    code, text, kinds = run(tmp_path, [(NEW_DE, "Neue"), (NEW_GB, "Newco Ltd")])
    assert code == 2 and not kinds
    assert "fund or stock not known for Neue, Newco Ltd" in text
    assert f"q=isin:({NEW_DE}%20{NEW_GB})" in text and "guess" not in text


def test_a_listed_company_needs_no_lookup(tmp_path):
    code, _, kinds = run(tmp_path, [(ALLIANZ, "Allianz"), (INVESCO, "Invesco Ltd")])
    assert code == 0 and kinds == {ALLIANZ: "stock", INVESCO: "stock"}


def test_no_lookup_where_it_is_already_stated(tmp_path):
    code, _, kinds = run(tmp_path, [("IE00BK5BQT80", "Vanguard FTSE All-World"),  # in the catalogue
                                    ("LU0000000017", "Some World UCITS ETF")])  # its legal name
    assert code == 0 and set(kinds.values()) == {"fund"} and len(kinds) == 2


def test_the_users_own_answer_stands_on_the_next_import(tmp_path):
    assert run(tmp_path, [(ALLIANZ, "Allianz")], "--kind", f"{ALLIANZ}=stock")[0] == 0
    code, _, kinds = run(tmp_path, [(ALLIANZ, "Allianz")])
    assert code == 0 and kinds == {ALLIANZ: "stock"}


def test_a_class_that_is_neither_is_not_forced_into_one(tmp_path):
    code, text, kinds = run(tmp_path, [(ALLIANZ, "Some Bond 2030")], "--cfi", f"{ALLIANZ}=DBFTFB")
    assert code == 2 and not kinds and "neither a fund nor a share" in text
    assert run(tmp_path, [(ALLIANZ, "Allianz")], "--cfi", f"{ALLIANZ}=stock")[0] == 1  # not a CFI code


def test_every_address_is_short_enough_to_fetch():
    # WebFetch refused a longer one on 2026-12-22 and took these.
    urls = ih.register_urls([ALLIANZ] * 20)
    assert len(urls) == 4 and max(map(len, urls)) <= 250


def test_a_first_trading212_export_asks_the_same_way(tmp_path):
    data = tmp_path / "data"
    data.mkdir()
    write_export(data, "a.csv", [buy(isin=NEW_DE, ticker="NEUE", name="Neue")])
    out, buf = tmp_path / "h.csv", io.StringIO()
    args = ["--data-dir", str(data), "--ownership", str(tmp_path / "no.md"), "--holdings-only",
            "--own-account", "--holdings-csv", str(out)]
    with redirect_stdout(buf):
        assert t.main(args) == 2
    assert "registers.esma.europa.eu" in buf.getvalue() and not out.exists()
    assert not list(tmp_path.glob("*.new"))
    with redirect_stdout(io.StringIO()):
        assert t.main([*args, "--cfi", f"{NEW_DE}=ESVUFR"]) == 0
    assert ih.load_holdings(out).holdings[0].kind == "stock"


# --- the stock list, 2026-12-22 ----------------------------------------------


def test_the_stock_list_is_sound():
    stocks = ih.stock_catalog()
    assert len(stocks) >= 60 and all(ih.isin_valid(i) and name for i, (_, name) in stocks.items())
    tickers = [x for x, _ in stocks.values() if x]
    assert len(tickers) == len(set(tickers)) and not set(tickers) & set(ih.catalog_tickers())
    rows = (ROOT / "templates" / "stock-catalog.csv").read_text(encoding="utf-8").splitlines()
    body = [r for r in rows if not r.startswith("#")][1:]
    assert {ih.kind_from_cfi(r.rsplit(",", 1)[1]) for r in body} == {"stock"}


def test_a_typed_ticker_gets_its_name_to_confirm(tmp_path):
    f = tmp_path / "typed.csv"
    f.write_text("ticker,name,isin,quantity,value\nVWCE,,,12,\nAAPL,,,3.5,\n", encoding="utf-8")
    with redirect_stdout(io.StringIO()) as buf:
        assert ih.main([str(f), "-o", str(tmp_path / "h.csv")]) == 0
    assert "Apple Inc." in buf.getvalue()


def test_a_ticker_with_another_companys_name_settles_nothing():
    assert ih.stock_isin("F", "Ford Motor") == "US3453708600"
    assert ih.stock_isin("F", "Fraport AG") == ""
    assert ih.stock_isin("SAP", "") == ""  # Frankfurt or the ADR


def test_a_company_with_etf_in_its_name_is_looked_up():
    assert ih.known_kind("ETF Partners Capital Inc") == ""
    assert ih.known_kind("Vanguard S&P 500 ETF") == "fund"
    assert ih.kind_from_cfi("EMXXXX") == ""


@pytest.mark.parametrize("code, kind", [("EDSXFR", "stock"), ("CEOIMS", "fund"), ("CEOICS", "fund"),
                                        ("EYAYFM", "fund"), ("EYAYMT", "fund")])
def test_adrs_and_gold_and_bitcoin_products(code, kind):
    # Arm and TSMC ADRs, IBIT, GLD, 21Shares Bitcoin, Xetra-Gold, as registered.
    assert ih.kind_from_cfi(code) == kind


def test_a_coin_can_be_left_out(tmp_path):
    f = tmp_path / "p.csv"
    f.write_text("Ticker,Name,Quantity\nBTC,Bitcoin,0.5\nAAPL,Apple,1\n", encoding="utf-8")
    with redirect_stdout(io.StringIO()) as buf:
        assert ih.main([str(f), "-o", str(tmp_path / "h.csv")]) == 2
        assert ih.main([str(f), "-o", str(tmp_path / "h.csv"), "--skip", "BTC"]) == 0
    assert "Left out, say so in the answer: BTC" in buf.getvalue()
