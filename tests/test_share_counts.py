"""A first Trading 212 export: the share count is right, or it is asked about.

Trading 212 writes a split as two rows since December 2024 and not at all
before, so NVIDIA bought in January 2024 came out at a tenth of what is held
(2026-12-22). Dividend rows state the shares they were paid on, which catches it.
"""

from __future__ import annotations

import io
import sys
from contextlib import redirect_stdout
from decimal import Decimal
from pathlib import Path

import pytest

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT / "tests"))
sys.path.insert(0, str(ROOT / "scripts"))

import import_holdings as ih  # noqa: E402
import t212_holdings as t  # noqa: E402
from test_t212_holdings import buy, sell, write_export  # noqa: E402

NVDA, AMZN = "US67066G1040", "US0231351067"


def at(day: str) -> str:
    return f"{day} 10:00:00+00:00"


def b(qty, day, isin=NVDA, ticker="NVDA"):
    return buy(isin=isin, ticker=ticker, name=ticker, qty=qty, time=at(day), tx_id=f"B{ticker}{day}")


def split(kind, qty, day):
    r = b(qty, day)
    return {**r, "Action": f"Stock split {kind}", "ID": f"S{kind}{day}"}


def dividend(qty, day):
    return {**b(qty, day), "Action": "Dividend (Dividend)", "ID": ""}


def run(tmp_path, rows, *args) -> tuple[int, str, dict[str, Decimal]]:
    data = tmp_path / "data"
    data.mkdir(exist_ok=True)
    write_export(data, "a.csv", rows)
    out = tmp_path / "h.csv"
    with redirect_stdout(io.StringIO()) as buf:
        code = t.main(["--data-dir", str(data), "--ownership", str(tmp_path / "no.md"), "--holdings-only",
                       "--holdings-csv", str(out), *(args or ["--own-account"])])
    held = {h.isin: h.quantity for h in ih.load_holdings(out).holdings} if out.exists() else {}
    return code, buf.getvalue(), held


@pytest.mark.parametrize("rows, want", [
    ([b("1.2345678", "2025-01-05"), split("close", "1.2345678", "2025-06-10"),
      split("open", "12.345678", "2025-06-10"), b("2", "2025-07-05")], "14.345678"),
    ([b("50", "2025-01-05"), split("close", "50", "2025-06-10"), split("open", "2", "2025-06-10")], "2"),
    ([b("1", "2025-01-05"), split("close", "1", "2025-06-10"), split("open", "2", "2025-06-10"),
      split("close", "2", "2025-09-10"), split("open", "6", "2025-09-10")], "6"),
], ids=["ten for one", "reverse", "two in a row"])
def test_a_split_with_its_rows_is_applied(tmp_path, rows, want):
    code, text, held = run(tmp_path, rows)
    assert code == 0, text
    assert held == {NVDA: Decimal(want)}


def test_a_split_scales_only_what_is_theirs_in_a_shared_account(tmp_path):
    rows = [b("2", "2025-01-05"), b("1", "2025-11-05"), split("close", "3", "2025-11-10"),
            split("open", "30", "2025-11-10")]
    code, text, held = run(tmp_path, rows, "--cutoff", "2025-10-12")
    assert code == 0 and held == {NVDA: Decimal("10")}
    assert "the app shows everybody's shares" in text


def test_a_split_trading212_left_out_is_caught_by_the_dividend(tmp_path):
    rows = [b("3", "2024-01-05"), dividend("30", "2025-03-27")]
    code, text, held = run(tmp_path, rows)
    assert code == 2 and not held
    assert "paid on 30 shares, but the trades add up to 3" in text
    code, text, held = run(tmp_path, rows, "--own-account", "--shares", "NVDA=30")
    assert code == 0 and held == {NVDA: Decimal("30")} and "From the app" in text


def test_an_old_stock_nothing_confirms_is_named(tmp_path):
    code, text, _ = run(tmp_path, [b("3", "2024-01-05", AMZN, "AMZN")])
    assert code == 0 and "Check first: AMZN" in text
    code, text, _ = run(tmp_path, [b("3", "2024-01-05"), dividend("3", "2025-03-27")])
    assert code == 0 and "Check first" not in text


def test_a_smaller_dividend_count_is_no_alarm(tmp_path):
    # Shares on loan are paid on a row of their own; and shares sold after the
    # record date were still paid.
    lent = [b("5", "2025-01-05"), dividend("2", "2025-03-27"), dividend("3", "2025-03-28")]
    assert run(tmp_path, lent)[2] == {NVDA: Decimal("5")}
    sold = [b("5", "2025-01-05"), sell(isin=NVDA, ticker="NVDA", name="NVDA", qty="4", time=at("2025-03-20"),
                                       tx_id="X1"), dividend("5", "2025-03-27")]
    assert run(tmp_path, sold)[2] == {NVDA: Decimal("1")}


@pytest.mark.parametrize("rows, says", [
    ([b("2", "2025-01-05"), split("open", "20", "2025-06-10")], "only one of its two rows"),
    ([b("2", "2025-01-05"), split("close", "5", "2025-06-10"), split("open", "50", "2025-06-10")],
     "counted 5 shares before the split"),
    ([sell(isin=NVDA, ticker="NVDA", name="NVDA", qty="1", time=at("2025-01-05"), tx_id="X1")], "more shares sold"),
])
def test_missing_trades_are_named_not_papered_over(tmp_path, rows, says):
    code, text, held = run(tmp_path, rows)
    assert code == 2 and says in text and not held


def test_the_app_count_must_be_a_count_of_something_in_the_export(tmp_path):
    rows = [b("2", "2025-01-05")]
    for bad in ("AMZN=3", "NVDA=lots", "NVDA=-1"):
        assert run(tmp_path, rows, "--own-account", "--shares", bad)[0] == 1


def test_an_older_export_reads_too(tmp_path):
    data = tmp_path / "data"
    data.mkdir()
    write_export(data, "a.csv", [b("2", "2025-01-05")])
    f = data / "a.csv"
    f.write_text(f.read_text(encoding="utf-8").replace("Time (UTC)", "Time"), encoding="utf-8")
    out = tmp_path / "h.csv"
    with redirect_stdout(io.StringIO()):
        assert t.main(["--data-dir", str(data), "--holdings-only", "--own-account", "--holdings-csv", str(out)]) == 0


def test_every_other_run_still_stops_at_a_split(tmp_path):
    data = tmp_path / "data"
    data.mkdir()
    write_export(data, "a.csv", [b("2", "2025-01-05"), split("close", "2", "2025-06-10")])
    with pytest.raises(t.Halt, match="unrecognised Action"):
        t.load_transactions(data)


WORLD = "IE00BFY0GT14"


def test_one_gap_makes_every_count_suspect(tmp_path):
    # The shape of a real one-year export: NVDA proves it starts too late, and
    # SPPW, which pays nothing out, is short with nothing to show it.
    rows = [b("1", "2026-02-09"), b("1", "2026-02-09", WORLD, "SPPW"), dividend("4", "2026-06-26")]
    code, text, held = run(tmp_path, rows)
    assert code == 2 and not held
    assert "EVERY count can be too low" in text and "from the day the account was opened" in text
    code, text, held = run(tmp_path, rows, "--own-account", "--shares", "NVDA=4")
    assert code == 0 and "Check first: SPPW" in text
    code, text, _ = run(tmp_path, rows, "--own-account", "--shares", "NVDA=4", "--shares", "SPPW=3")
    assert code == 0 and "Check first" not in text


def test_the_missing_export_settles_it(tmp_path):
    data = tmp_path / "data"
    data.mkdir()
    write_export(data, "b.csv", [b("3", "2025-11-03"), b("2", "2025-11-03", WORLD, "SPPW")])
    rows = [b("1", "2026-02-09"), b("1", "2026-02-09", WORLD, "SPPW"), dividend("4", "2026-06-26")]
    code, text, held = run(tmp_path, rows)
    assert code == 0 and held == {NVDA: Decimal("4"), WORLD: Decimal("3")} and "Check first" not in text


def test_something_the_app_no_longer_shows_is_zero(tmp_path):
    # Sold right after a shared account changed hands: bought before the export.
    gone = sell(isin=AMZN, ticker="AMZN", name="AMZN", qty="2", time=at("2025-10-15"), tx_id="X9")
    rows = [gone, b("1", "2025-10-16")]
    code, text, _ = run(tmp_path, rows, "--cutoff", "2025-10-12")
    assert code == 2 and "0 when the app no longer shows it" in text
    code, _, held = run(tmp_path, rows, "--cutoff", "2025-10-12", "--shares", "AMZN=0")
    assert code == 0 and held == {NVDA: Decimal("1")}


def test_a_dividend_with_no_exchange_rate_does_not_stop_the_import(tmp_path):
    # Trading 212 writes "Not available" there for a dividend in another
    # currency (community.trading212.com/t/exportable-data/704, page 6).
    rows = [b("3", "2025-01-05"), {**dividend("3", "2025-03-27"), "Exchange rate": "Not available"}]
    code, text, held = run(tmp_path, rows)
    assert code == 0, text
    assert held == {NVDA: Decimal("3")}
