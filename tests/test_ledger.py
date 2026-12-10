"""The shared ledger (ledger/, scripts/ledger.py): measured figures, as printed.

The shipped rows are real readings of issuer documents (ledger/README.md);
the tests below that change them work on copies in a temporary folder.
"""
from __future__ import annotations

import datetime as dt
import shutil
import sys
from pathlib import Path

import pytest

REPO = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(REPO / "scripts"))

import build_zip  # noqa: E402
import ledger  # noqa: E402


@pytest.fixture
def copy(tmp_path, monkeypatch):
    for name in ("withholding.csv", "tracking.csv"):
        shutil.copy(REPO / "ledger" / name, tmp_path / name)
    monkeypatch.setattr(ledger, "WITHHOLDING", tmp_path / "withholding.csv")
    monkeypatch.setattr(ledger, "TRACKING", tmp_path / "tracking.csv")
    return tmp_path


def _edit(path: Path, old: str, new: str) -> None:
    text = path.read_text(encoding="utf-8")
    assert old in text, old
    path.write_text(text.replace(old, new, 1), encoding="utf-8")


def test_the_shipped_ledger_passes_its_check():
    assert ledger.check() == []


def test_the_ledger_ships_in_the_zip():
    for name in ("scripts/ledger.py", "ledger/withholding.csv", "ledger/tracking.csv", "ledger/README.md"):
        assert name in build_zip.FILES


def test_withholding_cells_rederive_from_the_row():
    got = ledger.lookup(["IE00B4L5Y983"], today=dt.date(2026, 12, 9))["IE00B4L5Y983"]
    w = got["withholding"]
    assert w["cell"] == "12.1% (FY to 2026-06)"          # 257,495 / 2,130,931
    assert w["drag"] == "0.20pp (FY to 2026-06)"         # / avg(111,685,951, 145,614,080)
    assert w["working"] == "USD 257,495 ÷ USD 2,130,931 (thousands)"
    assert w["pages"] == "124 200 242" and not w["stale"]


def test_every_share_class_of_a_sub_fund_reads_its_row():
    a = ledger.lookup(["IE00B4L5Y983", "IE00BKBF6H24"])
    assert a["IE00B4L5Y983"]["withholding"]["cell"] == a["IE00BKBF6H24"]["withholding"]["cell"]


def test_tracking_is_fund_minus_index_at_the_coarser_precision():
    t = ledger.lookup(["IE00B0M62Q58"], year=2025)["IE00B0M62Q58"]["tracking"]
    assert t["cell"] == "−0.34pp" and t["working"] == "20.75 − 21.09"
    assert ledger.tracking_cell({"fund_return": "21.2", "index_return": "21.09"}) == "+0.1pp"


def test_an_isin_not_in_the_ledger_is_null_so_it_is_fetched():
    got = ledger.lookup(["IE00BJ0KDQ92"])["IE00BJ0KDQ92"]
    assert got == {"withholding": None, "tracking": None}


def test_an_old_reading_is_flagged_stale():
    w = ledger.lookup(["IE00B0M62Q58"], today=dt.date(2027, 12, 1))["IE00B0M62Q58"]["withholding"]
    assert w["stale"]


def test_a_misread_rate_is_caught(copy):
    _edit(copy / "withholding.csv", ",138354,16827,", ",138354,96827,")
    assert any("misread" in p for p in ledger.check())


def test_a_bad_isin_is_caught(copy):
    _edit(copy / "withholding.csv", "IE00B0M62Q58", "IE00B0M62Q59")
    assert any("not a valid ISIN" in p for p in ledger.check())


def test_figures_are_as_printed(copy):
    _edit(copy / "withholding.csv", ",138354,", ",138,354,")
    assert ledger.check()  # a comma inside a figure breaks the row


def test_no_invented_publication_date(copy):
    _edit(copy / "withholding.csv", ",not stated,", ",sometime,")
    assert any("published" in p for p in ledger.check())


def test_one_isin_one_row_per_year(copy):
    text = (copy / "tracking.csv").read_text(encoding="utf-8")
    last = text.strip().splitlines()[-1]
    (copy / "tracking.csv").write_text(text + last + "\n", encoding="utf-8")
    assert any("two rows" in p for p in ledger.check())


def test_no_dividends_is_not_applicable():
    row = {"dividend_income": "0", "withholding_tax": "0", "fy_end": "2026-03-31",
           "net_assets_open": "1", "net_assets_close": "1"}
    assert ledger.withholding_cells(row)["rate"] == "Not applicable — no dividend income"


def test_a_first_part_year_has_no_drag():
    row = {"dividend_income": "100", "withholding_tax": "12", "fy_end": "2026-03-31",
           "net_assets_open": "0", "net_assets_close": "1000"}
    cells = ledger.withholding_cells(row)
    assert cells["rate"] == "12.0% (FY to 2026-03)"
    assert cells["drag"] == "Not available — first part year"


def _rewrite(path: Path, change) -> None:
    """Edit a ledger copy through the csv module: `lines` holds commas."""
    import csv
    with path.open(encoding="utf-8", newline="") as f:
        rows = list(csv.DictReader(f))
        fields = list(rows[0].keys())
    change(rows)
    with path.open("w", encoding="utf-8", newline="") as f:
        w = csv.DictWriter(f, fieldnames=fields, lineterminator="\n")
        w.writeheader()
        w.writerows(rows)


def test_every_row_names_the_lines_it_was_read_from(copy):
    _rewrite(copy / "withholding.csv", lambda rows: rows[0].update(lines=""))
    problems = ledger.check()
    assert any("lines must name" in p for p in problems)
    assert len(problems) == 1, problems  # nothing else broke


def test_the_csv_round_trips_unchanged(copy):
    before = (copy / "withholding.csv").read_text(encoding="utf-8")
    _rewrite(copy / "withholding.csv", lambda rows: None)
    assert (copy / "withholding.csv").read_text(encoding="utf-8") == before


def test_a_us_only_fund_lands_just_under_the_us_treaty_rate():
    """A sanity check on the method, not on any rule: S&P 500 near 15%, world funds lower."""
    got = ledger.lookup(["IE00BFMXXD54", "IE00BK5BQT80", "IE00B4X9L533"])
    rate = lambda i: float(got[i]["withholding"]["cell"].split("%")[0])  # noqa: E731
    assert 13.0 <= rate("IE00BFMXXD54") <= 15.0
    assert rate("IE00BK5BQT80") < rate("IE00BFMXXD54")
    assert rate("IE00B4X9L533") < rate("IE00BFMXXD54")


def test_new_issuer_routes_are_mapped():
    spec = (REPO / "references" / "fund-finder.md").read_text(encoding="utf-8")
    for route in ("fund-docs.vanguard.com/etf-annual-report.pdf",
                  "api/v1/download/document/<isin, lower case>/gb/en/annual%20report",
                  "_INT_OFF_ETF_EN.pdf", "Scostamento"):
        assert route in spec, route


LISTED = {  # short name used in README and fund-finder.md -> an ISIN of that sub-fund
    "HSBC MSCI World": "IE00B4X9L533",
    "iShares Core MSCI World": "IE00B4L5Y983",
    "iShares MSCI World": "IE00B0M62Q58",
    "State Street SPDR ACWI IMI": "IE00B3YLTY66",
    "State Street SPDR MSCI World": "IE00BFY0GT14",
    "Vanguard FTSE All-World": "IE00BK5BQT80",
    "Vanguard S&P 500": "IE00BFMXXD54",
}


@pytest.mark.parametrize("doc", ["README.md", "references/fund-finder.md"])
def test_listed_figures_match_the_ledger_and_are_by_name(doc):
    import re
    text = re.sub(r"\s+", " ", (REPO / doc).read_text(encoding="utf-8"))
    got = ledger.lookup(list(LISTED.values()))
    positions = []
    for name, isin in LISTED.items():
        rate = got[isin]["withholding"]["cell"].split(" ")[0]
        needle = f"{name} {rate}"
        assert needle in text, f"{doc}: {needle!r} not found or out of date"
        positions.append(text.index(needle))
    assert positions == sorted(positions), f"{doc}: ledger figures not listed by fund name"


def test_every_withholding_row_is_listed():
    held = {i for r in ledger._rows(ledger.WITHHOLDING) for i in r["isins"].split()}
    assert {v for v in LISTED.values()} <= held
    subfunds = {r["sub_fund"] for r in ledger._rows(ledger.WITHHOLDING)}
    assert len(subfunds) == len(LISTED), "a new ledger row needs its README and spec line"


def test_the_table_is_by_fund_name():
    lines = ledger.table().splitlines()[2:]
    names = [ln.split("|")[1].strip().casefold() for ln in lines]
    assert names == sorted(names)


def test_vanguard_share_classes_of_one_sub_fund_share_its_withholding():
    got = ledger.lookup(["IE00B3RBWM25", "IE00BK5BQT80"])
    assert got["IE00B3RBWM25"]["withholding"]["cell"] == got["IE00BK5BQT80"]["withholding"]["cell"]


def test_the_ftse_all_world_live_run_passes_the_checker():
    """The 2026-12-10 live answer, kept as a fixture, must keep passing."""
    import contract
    text = (REPO / "tests" / "fixtures" / "finder-ftse-all-world.md").read_text(encoding="utf-8")
    assert contract.output_problems(text) == []
