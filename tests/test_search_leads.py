"""RULES.md rule 4 v21: a search result is a lead, never a source.

The rule is judgement the checker cannot make, so what is held here is that
every run reads it: in the rule, in the self-check, and in no example.
"""

from __future__ import annotations

import csv
import re
from pathlib import Path

REPO = Path(__file__).resolve().parent.parent
RULES = " ".join((REPO / "RULES.md").read_text(encoding="utf-8").split())


def test_rule_4_covers_every_mode():
    rule = RULES.split("### 4. Source hierarchy")[1].split("### 5.")[0]
    assert "A search result is a lead, never a source." in rule
    assert "is not named as wrong, outdated or in conflict" in rule


def test_the_self_check_asks_whether_the_page_was_opened():
    check = RULES.split("### Pre-output self-check")[1]
    assert "every site named in a conflict was opened this session" in check


def test_the_head_to_head_example_shows_the_fee_in_the_ledger():
    lines = [line for line in (REPO / "ledger" / "ter.csv").read_text(encoding="utf-8").splitlines()
             if not line.startswith("#")]
    ter = {row["isin"]: row["ter"] for row in csv.DictReader(lines)}
    text = (REPO / "references" / "head-to-head.md").read_text(encoding="utf-8")
    vwce, iwda = re.search(r"\| TER \| ([\d.]+)% \| ([\d.]+)% \|", text).groups()
    assert (vwce, iwda) == (ter["IE00BK5BQT80"], ter["IE00B4L5Y983"])
