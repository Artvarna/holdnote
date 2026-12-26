"""The demo: references/demo.md, scripts/demo.py, RULES.md v13.

Runs on the committed snapshot in demo/data/, so it also guards each monthly
refresh: .github/workflows/demo-data.yml runs this file before committing a
new snapshot. The portfolio is synthetic; the snapshot's figures are public
data with their sources, read here only to check their shape.
"""

from __future__ import annotations

import csv
import json
import re
import subprocess
import sys
import zipfile
from decimal import Decimal
from pathlib import Path

import pytest

REPO = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(Path(__file__).resolve().parent))
sys.path.insert(0, str(REPO / "scripts"))

import contract  # noqa: E402
import demo  # noqa: E402
import render  # noqa: E402
import fund_holdings as fh  # noqa: E402

DATA = REPO / "demo" / "data"


def holdings_rows() -> tuple[str, list[dict]]:
    text = (REPO / "demo" / "holdings.csv").read_text()
    as_of = re.search(r"^# as_of: (\S+)$", text, re.MULTILINE).group(1)
    body = [ln for ln in text.splitlines() if ln and not ln.startswith("#")]
    return as_of, list(csv.DictReader(body))


@pytest.fixture(scope="module")
def run(tmp_path_factory):
    folder = tmp_path_factory.mktemp("demo")

    def _run(*args: str) -> tuple[int, str, str]:
        draft = folder / f"draft-{len(list(folder.iterdir()))}.md"
        out = subprocess.run([sys.executable, str(REPO / "scripts" / "demo.py"),
                              "--draft", str(draft), *args],
                             capture_output=True, text=True, cwd=folder)
        return out.returncode, out.stdout, draft.read_text() if draft.exists() else ""
    return _run


# --- the snapshot -------------------------------------------------------------

def test_portfolio_is_synthetic_and_targets_sum_to_100():
    _, rows = holdings_rows()
    assert sum(Decimal(r["target_pct"]) for r in rows) == 100
    assert "synthetic" in (REPO / "demo" / "holdings.csv").read_text().splitlines()[1]


def test_snapshot_is_one_session_date_throughout():
    as_of, rows = holdings_rows()
    prices = json.loads((DATA / "prices.json").read_text())
    assert prices["as_of"] == as_of, "demo/holdings.csv as_of must move with the snapshot"
    assert {r["isin"] for r in rows} == set(prices["prices"])
    assert {p["date"] for p in prices["prices"].values()} == {as_of}
    assert {f["date"] for f in prices["fx"].values()} == {as_of}


def test_fund_report_covers_every_fund_from_its_full_file():
    funds = fh.load_funds(REPO / "demo" / "funds.md")  # not use_funds: no global state
    meta = json.loads((DATA / "funds.json").read_text())["funds"]
    report = (DATA / "fund_report.txt").read_text()
    assert set(meta) == {s.ticker for s in funds.values()}
    for ticker, m in meta.items():
        assert m["equity_rows"] >= 100, f"{ticker}: not a full holdings file"
        assert f"Holdings file {ticker}: SSGA daily holdings file (read by the snapshot job, not kept)" in report
    for table in ("Holdings", "Look-through", "Countries", "Sectors", "Currencies"):
        assert re.search(rf"^{table} \(", report, re.MULTILINE), f"no {table} table in the fund report"


def test_no_issuer_holdings_file_is_shipped_or_tracked():
    # SSGA's files may not be reproduced or passed on (DECISIONS.md, 2026-10-15).
    tracked = subprocess.run(["git", "ls-files", "demo"], cwd=REPO, capture_output=True,
                             text=True, check=True).stdout.split()
    assert not [t for t in tracked if t.endswith((".xlsx", ".xls")) or "/holdings/" in t]
    assert not list(DATA.rglob("*.xlsx"))


def test_fund_report_was_computed_from_the_shipped_portfolio_and_prices():
    import hashlib
    inputs = json.loads((DATA / "funds.json").read_text())["inputs"]
    for path, digest in inputs.items():
        assert hashlib.sha256((REPO / path).read_bytes()).hexdigest() == digest, (
            f"{path} changed after the fund report was computed: run the Demo data workflow")


def test_every_close_names_its_source_and_any_second_source():
    for p in json.loads((DATA / "prices.json").read_text())["prices"].values():
        assert p["source"]
        if p.get("confirmed_by"):
            assert abs(Decimal(p["confirmed_by"]["diff_pct"])) <= Decimal("0.10")
        else:
            assert p.get("unconfirmed"), "a single-source close says why"


def test_every_source_has_a_url_and_both_dates():
    for s in json.loads((DATA / "sources.json").read_text()):
        assert s["url"].startswith("https://")
        assert s["published"] and re.match(r"^\d{4}-\d{2}-\d{2} \d{2}:\d{2} UTC$", s["retrieved"])


def test_stocks_have_edgar_filings():
    _, rows = holdings_rows()
    stocks = json.loads((DATA / "stocks.json").read_text())
    for r in rows:
        if r["kind"] == "stock":
            s = stocks[r["isin"]]
            assert s["cik"] and any(f["form"] in ("10-K", "10-Q") for f in s["filings"])


# --- the report ---------------------------------------------------------------

def test_demo_prints_a_report_that_passes_the_contract(run):
    code, out, draft = run()
    assert code == 0, out
    assert contract.output_problems(draft) == []
    assert out.splitlines()[1] == "## Demo portfolio"
    assert "demo snapshot, frozen — not today's prices" in out
    # The story counts the tables it carries; "show the tables" prints them
    assert f"*{render._count(len(demo.DEFAULT), 'table').capitalize()} behind this" in out
    assert "Currencies" not in out
    _, tables, _ = run("--show-tables")
    for table in demo.DEFAULT:
        assert f" {table}\n" in tables
    assert "Not financial advice" in out
    assert 'say "set up Holdnote"' in out


def test_mode_line_and_data_as_of_are_the_snapshots(run):
    _, _, draft = run()
    sections = contract.split_sections(draft)
    assert "Mode: Demo + Portfolio (Mode C)" in sections["RESULT"]
    as_of, _ = holdings_rows()
    assert contract._data_as_of(sections).isoformat() == as_of
    assert re.search(r"^Demo: .*nothing was fetched in this run", sections["METHOD"], re.MULTILINE)


def test_lookthrough_counts_a_stock_held_directly_and_through_funds(run):
    _, _, draft = run()
    tables = contract.result_tables(contract.split_sections(draft)["RESULT"])
    rows = next(v for k, v in tables.items() if k.startswith("Look-through"))
    amazon = next(r for r in rows if r[0].startswith("Amazon"))
    direct, *via, total = amazon[1:]
    assert direct != "-" and all(v != "-" for v in via)
    assert Decimal(total) > Decimal(direct)


def test_hidden_bets_show_what_no_single_holding_does(run):
    _, out, draft = run("--show-tables")
    assert render._section("Hidden bets") in out
    tables = contract.result_tables(contract.split_sections(draft)["RESULT"])
    rows = next(v for k, v in tables.items() if k.startswith("Hidden bets"))
    amazon = next(r for r in rows if r[0].startswith("Amazon"))
    assert amazon[1].startswith("Direct ") and amazon[2].startswith("Direct ")
    lt = next(v for k, v in tables.items() if k.startswith("Look-through"))
    assert amazon[3] == next(r for r in lt if r[0].startswith("Amazon"))[-1]
    # A fund-only company: reached through both funds, no direct shares
    assert any(r[1].startswith("via ") and " · via " in r[1] for r in rows)
    method = contract.split_sections(draft)["METHOD"]
    assert "Hidden bets: companies with a Look-through Total of 1.00 or more" in method


def test_hidden_bets_from_a_short_lookthrough_are_not_available():
    # The snapshot's Look-through must print every company of 1.00 or more;
    # when the smallest fund-only row printed is 1.00 or more, some may be missing.
    lt = ["Look-through (market weights, as of 2026-10-15)",
          "| Company | Direct | via A | via B | Total |", "|---|---|---|---|---|",
          "| X | - | 0.70 | 0.60 | 1.30 |", "| Y | - | 0.60 | 0.50 | 1.10 |"]
    rows, method = demo.hidden_bets_block({"Look-through": lt}, [])
    assert rows[-1].startswith("| all | Not available - the snapshot's Look-through table")
    assert method == []
    # A snapshot that already carries the table is used as printed
    printed = ["Hidden bets (x)", "| Company | Through | Largest part | Total | Added by the others |"]
    assert demo.hidden_bets_block({"Look-through": lt, "Hidden bets": printed}, [])[0] == printed


def test_draft_keeps_full_sources_and_proof_while_report_shows_one_line(run):
    _, out, draft = run()
    sections = contract.split_sections(draft)
    assert "PROOF" in sections
    n = len(json.loads((DATA / "sources.json").read_text())) + 2
    assert len([ln for ln in sections["SOURCES"].splitlines() if ln.startswith("| ")]) == n + 1
    assert re.search(rf"\b{n} documents · published ", out)


def test_tables_can_be_picked_and_proof_shown(run):
    code, out, draft = run("--tables", "Holdings", "--proof")
    assert code == 0, out
    assert render._section("Holdings") in out and "Allocation" not in out.split("---")[0].split("Holdings", 1)[0]
    assert "Tables: Holdings (demo, asked: Holdings)" in draft


def test_all_tables(run):
    code, out, _ = run("--tables", "all", "--show-tables")
    assert code == 0, out
    assert render._section("Currencies") in out


def test_a_report_for_another_portfolio_is_refused(run, tmp_path, monkeypatch):
    holdings = REPO / "demo" / "holdings.csv"
    original = holdings.read_text()
    try:
        holdings.write_text(original.replace(",8,Portfolio,7", ",9,Portfolio,7"))
        code, out, _ = run()
    finally:
        holdings.write_text(original)
    assert code == 1 and "computed from a different demo/holdings.csv" in out


def test_unknown_table_is_refused(run):
    code, out, _ = run("--tables", "Performance")
    assert code == 2 and "not a demo table: Performance" in out


def test_single_source_closes_are_said_on_the_confirmation_line(run):
    prices = json.loads((DATA / "prices.json").read_text())["prices"]
    single = [p for p in prices.values() if not p.get("confirmed_by")]
    _, out, draft = run()
    line = re.search(r"^Confirmation: (.*)$", draft, re.MULTILINE).group(1)
    if single:
        assert "rest on one source" in line and "⚠️" in out
        assert f"· {len(single)} unverified ·" in out
    else:
        assert "one source" not in line


# --- shipping -------------------------------------------------------------------

def test_zip_ships_the_demo(tmp_path):
    import build_zip
    names = set(build_zip.demo_files())
    assert {"demo/data/prices.json", "demo/data/stocks.json", "demo/data/sources.json"} <= names
    assert {"demo/data/fund_report.txt", "demo/data/funds.json"} <= names
    assert not [n for n in names if n.endswith(".xlsx")]
    for path in ("scripts/demo.py", "demo/holdings.csv", "demo/funds.md", "references/demo.md"):
        assert path in build_zip.FILES
    target = build_zip.build(tmp_path / "b.zip")
    with zipfile.ZipFile(target) as z:
        listed = set(z.namelist())
    assert "holdnote/demo/data/prices.json" in listed
    assert "holdnote/scripts/demo.py" in listed
    assert not [n for n in listed if n.endswith((".xlsx", ".xls"))]


def test_demo_share_makes_both_stories_first(tmp_path):
    import subprocess as _sp
    repo = Path(__file__).resolve().parents[1]
    out = _sp.run([sys.executable, str(repo / "scripts" / "demo.py"), "--draft", str(tmp_path / "d.md"),
                   "--share", str(tmp_path / "share")], capture_output=True, text=True)
    assert out.returncode == 0, out.stdout + out.stderr
    for name in ("story", "mirror-story", "wide", "mirror-wide"):
        assert (tmp_path / "share" / f"{name}.svg").exists(), name
    assert "share image:" in out.stderr and "share image:" not in out.stdout  # the report stays clean
    story = (tmp_path / "share" / "mirror-story.svg").read_text()
    assert "My lazy twin" in story and "DEMO · SYNTHETIC" in story


def test_no_reference_hard_codes_the_demo_company_count():
    # The demo snapshot refreshes, so a count written into prose goes stale:
    # demo.md said "I own 5,965 companies" while the v3.0.0 demo printed 5,011
    # (live run, 2026-12-20). The figure comes from card.py, never from text.
    import re
    root = Path(__file__).resolve().parent.parent
    for rel in ("references/demo.md", "references/cards.md", "scripts/card.py"):
        text = (root / rel).read_text(encoding="utf-8")
        hit = re.search(r"I own [\d,]+ companies", text)
        assert not hit, f"{rel}: {hit.group(0)!r}"


def test_before_you_buy_demo_runs_on_shipped_numbers(run):
    code, out, draft = run("--before")
    assert code == 0, out
    assert not contract.output_problems(draft)
    for said in ("I'm thinking of buying CSPX", "**Fee: 0.07% a year.**", "You own **VWCE:**", "**€500:** the fund's fee is **€0.35** a year.", "“The fee is low”"):
        assert said in out
    assert "holdnote-before-" not in out and "Watching" not in out  # nothing made up is remembered
