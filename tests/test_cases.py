"""Tests for scripts/cases.py: Agent mode case files (references/case-files.md)."""

from __future__ import annotations

import subprocess
import sys
from pathlib import Path

REPO = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(REPO / "scripts"))

import cases  # noqa: E402

SOURCE = ("| 1 | Vanguard S&P 500 UCITS ETF KID | 2026-12-12 | 2026-12-14 | p. 2, Ongoing costs "
          "| \"Management fees and other administrative or operating costs 0.12%\" |")


def run(args, cwd):
    p = subprocess.run([sys.executable, str(REPO / "scripts" / "cases.py"), *args],
                       cwd=cwd, capture_output=True, text=True, encoding="utf-8")
    return p.returncode, p.stdout + p.stderr


def open_case(cwd, trigger="event: new KID for VUSA", holdings=("VUSA:IE00B3XXRP09",),
              opened="2026-12-14 08:00"):
    args = ["open", "--cases", "cases", "--trigger", trigger, "--question",
            "Does the new ongoing charge hit a tripwire?", "--opened", opened]
    for h in holdings:
        args += ["--holding", h]
    return run(args, cwd)


def fill(cwd, n=1, findings="The new KID puts the ongoing charge at **0.12%**.",
         source_row=SOURCE, action=""):
    """Write the body sections the way the agent would: edit the file in place."""
    path = cwd / "cases" / f"{n:03d}.md"
    text = path.read_text(encoding="utf-8")
    case = cases.parse(text, path.name)
    case.sections["Plan"] = "- Read the new KID."
    case.sections["Findings"] = findings
    rows = cases.HINTS["Sources"] + ("\n" + source_row if source_row else "")
    case.sections["Sources"] = rows
    case.sections["Proposed action"] = action
    path.write_text(cases.render(case), encoding="utf-8")


KID_TEXT = ("Key Information Document\nWhat are the costs?\n"
            "Management fees and other administrative or operating costs  0.12%\n")


def evidence(cwd, text=KID_TEXT, name="vusa-kid.txt"):
    """The text of the document the agent re-read, as close --evidence takes it."""
    path = cwd / name
    path.write_text(text, encoding="utf-8")
    return name


def close(cwd, verdict, n=1, closed="2026-12-14 08:06", proof=()):
    args = ["close", "--cases", "cases", "--id", str(n), "--verdict", verdict,
            "--closed", closed]
    for e in proof:
        args += ["--evidence", e]
    return run(args, cwd)


def check(cwd):
    return run(["check", "--cases", "cases"], cwd)


def test_open_numbers_from_one_and_writes_file_and_index(tmp_path):
    code, out = open_case(tmp_path)
    assert code == 0, out
    assert "Case #001 opened" in out
    case = cases.read_case(tmp_path / "cases", 1)
    assert case.fields["Verdict"] == "open"
    assert case.fields["Holdings"] == "VUSA · IE00B3XXRP09"
    rows = cases.load_index(tmp_path / "cases")
    assert [r["ID"] for r in rows] == ["#001"] and rows[0]["Verdict"] == "open"
    code, out = open_case(tmp_path)
    assert "Case #002 opened" in out
    assert check(tmp_path) == (0, "ok\n")


def test_a_deleted_case_never_frees_its_number(tmp_path):
    open_case(tmp_path)
    open_case(tmp_path)
    (tmp_path / "cases" / "002.md").unlink()
    code, out = open_case(tmp_path)
    assert "Case #003 opened" in out
    code, out = check(tmp_path)
    assert code == 1 and "#002: in the index, but 002.md is missing" in out


def test_open_refuses_bad_trigger_holding_and_time(tmp_path):
    assert "Trigger" in open_case(tmp_path, trigger="rumour: someone said so")[1]
    assert "not an ISIN" in open_case(tmp_path, holdings=("VUSA:IE00B3",))[1]
    assert "at least one --holding" in open_case(tmp_path, holdings=())[1]
    assert "YYYY-MM-DD HH:MM" in open_case(tmp_path, opened="14/12/2026")[1]
    assert not (tmp_path / "cases" / "001.md").exists()


def test_close_needs_findings_and_a_dated_source(tmp_path):
    open_case(tmp_path)
    code, out = close(tmp_path, "Silent")
    assert code == 1 and "needs findings" in out
    fill(tmp_path, source_row="")
    code, out = close(tmp_path, "Silent")
    assert code == 1 and "at least one source" in out
    fill(tmp_path, source_row=SOURCE.replace("2026-12-12", "December"))
    code, out = close(tmp_path, "Silent")
    assert code == 1 and "Dated 'December' is not YYYY-MM-DD" in out
    fill(tmp_path)
    code, out = close(tmp_path, "Silent")
    assert code == 0, out
    assert "Push: no - logged in the index only." in out
    assert check(tmp_path) == (0, "ok\n")


def test_silent_with_an_action_is_refused(tmp_path):
    open_case(tmp_path)
    fill(tmp_path, action="Draft thesis change: ...")
    code, out = close(tmp_path, "Silent")
    assert code == 1 and "Silent means nothing to act on" in out


def test_alert_needs_a_quoted_locator_and_a_proposed_action(tmp_path):
    open_case(tmp_path)
    fill(tmp_path, source_row=SOURCE.replace("p. 2, Ongoing costs", ""),
         action="Draft thesis change: note the higher charge.")
    code, out = close(tmp_path, "Alert")
    assert code == 1 and "couldn't verify" in out
    fill(tmp_path)
    code, out = close(tmp_path, "Alert")
    assert code == 1 and "proposed action" in out
    fill(tmp_path, action="Draft thesis change: note the higher charge.")
    code, out = close(tmp_path, "Alert")
    assert code == 1 and "--evidence" in out
    code, out = close(tmp_path, "Alert", proof=[evidence(tmp_path)])
    assert code == 0, out
    assert "Quote found in: vusa-kid.txt." in out
    assert 'Push: yes' in out and "Case #001 · VUSA: The new KID" in out
    assert "Waiting for your decision: Approved, Edited, Dismissed." in out
    assert cases.read_case(tmp_path / "cases", 1).fields["Your decision"] == "pending"
    code, out = close(tmp_path, "Alert")
    assert code == 1 and "already closed" in out


def test_blind_needs_only_what_failed(tmp_path):
    open_case(tmp_path, trigger="clock: daily watch")
    fill(tmp_path, findings="fetch.log is 3 days old: the holdings fetch did not run.",
         source_row="")
    code, out = close(tmp_path, "Blind")
    assert code == 0, out
    assert "Push: yes" in out


def test_cases_the_user_started_never_push(tmp_path):
    open_case(tmp_path, trigger="check: \"VUSA pays no dividends\"")
    fill(tmp_path, action="Correction to the claim: ...")
    code, out = close(tmp_path, "Alert", proof=[evidence(tmp_path)])
    assert code == 0, out
    assert "Push: no - a case you started answers in the chat." in out


def test_a_closed_case_edited_afterwards_breaks_its_seal(tmp_path):
    open_case(tmp_path)
    fill(tmp_path)
    close(tmp_path, "Silent")
    path = tmp_path / "cases" / "001.md"
    path.write_text(path.read_text(encoding="utf-8").replace("0.12%", "0.10%"),
                    encoding="utf-8")
    code, out = check(tmp_path)
    assert code == 1 and "#001: changed after it was closed" in out


def test_decide_appends_and_keeps_the_seal(tmp_path):
    open_case(tmp_path)
    fill(tmp_path, action="Draft thesis change: note the higher charge.")
    assert close(tmp_path, "Alert", proof=[evidence(tmp_path)])[0] == 0
    code, out = run(["decide", "--cases", "cases", "--id", "#001", "--decision", "Edited",
                     "--date", "2026-12-14", "--note", "kept 0.10% as the limit"], tmp_path)
    assert code == 0, out
    code, out = run(["decide", "--cases", "cases", "--id", "1", "--decision", "Approved",
                     "--date", "2026-12-15"], tmp_path)
    assert code == 0, out
    case = cases.read_case(tmp_path / "cases", 1)
    assert case.fields["Your decision"] == "Approved 2026-12-15"
    assert case.sections["Your decision"].splitlines() == [
        "- 2026-12-14: Edited - kept 0.10% as the limit", "- 2026-12-15: Approved"]
    assert cases.load_index(tmp_path / "cases")[0]["Your decision"] == "Approved 2026-12-15"
    assert check(tmp_path) == (0, "ok\n")


def test_decide_refuses_what_does_not_fit_the_case(tmp_path):
    open_case(tmp_path)
    code, out = run(["decide", "--cases", "cases", "--id", "1", "--decision", "Approved"],
                    tmp_path)
    assert code == 1 and "still open" in out
    fill(tmp_path)
    close(tmp_path, "Silent")
    code, out = run(["decide", "--cases", "cases", "--id", "1", "--decision", "Approved"],
                    tmp_path)
    assert code == 1 and "proposes no action" in out
    code, out = run(["decide", "--cases", "cases", "--id", "1", "--decision", "Bought"],
                    tmp_path)
    assert code == 1 and "pre-trade" in out
    code, out = run(["decide", "--cases", "cases", "--id", "1", "--decision", "Sell"],
                    tmp_path)
    assert code == 1 and "is not one of" in out


def test_pre_trade_case_takes_a_trade_decision(tmp_path):
    open_case(tmp_path, trigger="pre-trade: about to buy EIMI",
              holdings=("EIMI:IE00BKM4GZ66",))
    fill(tmp_path, findings="Ongoing charge **0.18%**; overlap with what you hold **3%**.",
         action="Pre-trade check card: ...")
    close(tmp_path, "Heads-up")
    code, out = run(["decide", "--cases", "cases", "--id", "1", "--decision", "Waiting",
                     "--date", "2026-12-14"], tmp_path)
    assert code == 0, out


def test_list_filters(tmp_path):
    open_case(tmp_path)
    open_case(tmp_path, holdings=("EIMI:IE00BKM4GZ66",))
    open_case(tmp_path, holdings=("VUSA",))
    fill(tmp_path, n=1, action="Draft thesis change: ...")
    close(tmp_path, "Heads-up", n=1)
    code, out = run(["list", "--cases", "cases", "--holding", "vusa"], tmp_path)
    assert "#001" in out and "#003" in out and "#002" not in out
    code, out = run(["list", "--cases", "cases", "--since", "#001"], tmp_path)
    assert "#001" not in out and "#002" in out
    code, out = run(["list", "--cases", "cases", "--open"], tmp_path)
    assert "#001" not in out and "#002" in out
    code, out = run(["list", "--cases", "cases", "--pending"], tmp_path)
    assert "#001" in out and "#002" not in out
    code, out = run(["list", "--cases", "cases", "--holding", "MEUD"], tmp_path)
    assert out.strip() == "No cases."


def test_index_out_of_step_with_a_case_is_reported(tmp_path):
    open_case(tmp_path)
    index = tmp_path / "cases" / "index.md"
    index.write_text(index.read_text(encoding="utf-8").replace("| open |", "| Silent |"),
                     encoding="utf-8")
    code, out = check(tmp_path)
    assert code == 1 and "index says Verdict 'Silent', the case says 'open'" in out


def test_template_index_is_what_the_script_writes():
    template = (REPO / "templates" / "me" / "cases" / "index.md").read_text(encoding="utf-8")
    assert template == cases.index_text([])


def test_new_files_ship_in_the_zip():
    sys.path.insert(0, str(REPO / "scripts"))
    import build_zip
    for path in ("scripts/cases.py", "references/case-files.md", "templates/me/cases/index.md"):
        assert path in build_zip.FILES


# --------------------------------------------------------------------------
# Hardening: found by trying to break the first version
# --------------------------------------------------------------------------


def test_alert_quote_must_be_in_the_evidence(tmp_path):
    open_case(tmp_path)
    fill(tmp_path, action="Draft thesis change: note the higher charge.")
    code, out = close(tmp_path, "Alert", proof=[evidence(tmp_path, text="A different KID.")])
    assert code == 1 and "the quote is not in the evidence text" in out
    code, out = close(tmp_path, "Alert", proof=["missing.txt"])
    assert code == 1 and "no such file" in out
    assert not cases.read_case(tmp_path / "cases", 1).closed


def test_alert_quote_match_ignores_spacing_case_and_curly_quotes(tmp_path):
    open_case(tmp_path)
    fill(tmp_path, action="Draft thesis change: note the higher charge.",
         source_row=SOURCE.replace('"Management', "\u201cMANAGEMENT").replace(
             '0.12%"', "0.12%\u201d"))
    code, out = close(tmp_path, "Alert", proof=[evidence(tmp_path)])
    assert code == 0, out


def test_a_junk_quote_is_not_a_quote(tmp_path):
    open_case(tmp_path)
    fill(tmp_path, action="Draft thesis change: ...",
         source_row="| 1 | KID | 2026-12-12 | 2026-12-14 | y | x |")
    code, out = close(tmp_path, "Alert", proof=[evidence(tmp_path, text="x y")])
    assert code == 1 and "at least 12 characters" in out


def test_source_dates_must_be_possible(tmp_path):
    open_case(tmp_path)
    fill(tmp_path, source_row=SOURCE.replace("2026-12-12", "2031-01-01"))
    code, out = close(tmp_path, "Heads-up")
    assert code == 1 and "after it was read" in out
    fill(tmp_path, source_row=SOURCE.replace("2026-12-14 |", "2026-12-20 |"))
    code, out = close(tmp_path, "Heads-up")
    assert code == 1 and "after the case closed" in out
    fill(tmp_path)
    assert close(tmp_path, "Heads-up")[0] == 0


def test_isin_check_digit_is_checked(tmp_path):
    code, out = open_case(tmp_path, holdings=("VUSA:IE00B3XXRP08",))
    assert code == 1 and "check digit" in out
    assert not (tmp_path / "cases" / "001.md").exists()


def test_a_number_is_never_handed_out_twice(tmp_path):
    open_case(tmp_path)
    open_case(tmp_path)
    folder = tmp_path / "cases"
    (folder / "002.md").unlink()
    index = folder / "index.md"
    index.write_text("".join(line for line in index.read_text(encoding="utf-8")
                             .splitlines(keepends=True) if not line.startswith("| #002")),
                     encoding="utf-8")
    code, out = open_case(tmp_path)
    assert code == 0 and "Case #003 opened" in out


def test_runs_opening_cases_at_once_lose_nothing(tmp_path):
    procs = [subprocess.Popen([sys.executable, str(REPO / "scripts" / "cases.py"), "open",
                               "--cases", "cases", "--trigger", f"event: run {i}",
                               "--holding", "VUSA:IE00B3XXRP09", "--question", "q",
                               "--opened", "2026-12-14 08:00"],
                              cwd=tmp_path, stdout=subprocess.PIPE, stderr=subprocess.PIPE)
             for i in range(12)]
    assert all(p.wait() == 0 for p in procs)
    folder = tmp_path / "cases"
    assert sorted(p.name for p in folder.glob("[0-9]*.md")) == [f"{n:03d}.md"
                                                                for n in range(1, 13)]
    triggers = {cases.read_case(folder, n).fields["Trigger"] for n in range(1, 13)}
    assert triggers == {f"event: run {i}" for i in range(12)}
    assert check(tmp_path) == (0, "ok\n")


def test_a_lock_file_left_behind_does_not_block(tmp_path):
    folder = tmp_path / "cases"
    folder.mkdir()
    (folder / ".lock").write_text("12345", encoding="utf-8")  # a run that crashed
    code, out = open_case(tmp_path)
    assert code == 0, out


def test_a_held_lock_makes_a_writer_wait_then_refuse(tmp_path, monkeypatch):
    folder = tmp_path / "cases"
    folder.mkdir()
    monkeypatch.setattr(cases, "LOCK_WAIT", 0.2)
    with cases.case_lock(folder):
        holder = subprocess.Popen(
            [sys.executable, "-c", "import sys, time; sys.path.insert(0, sys.argv[1]); "
             "import cases; from pathlib import Path; "
             "cases.LOCK_WAIT = 0.2\n"
             "try:\n    cases.case_lock(Path(sys.argv[2])).__enter__(); print('got it')\n"
             "except cases.Refused as e:\n    print('refused:', e)",
             str(REPO / "scripts"), str(folder)],
            stdout=subprocess.PIPE, text=True)
        out, _ = holder.communicate(timeout=30)
    assert out.startswith("refused:") and "held by another run" in out


def test_close_and_decide_refuse_a_missing_folder(tmp_path):
    code, out = close(tmp_path, "Silent")
    assert code == 1 and "no cases folder" in out
    assert not (tmp_path / "cases").exists()
