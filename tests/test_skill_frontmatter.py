"""SKILL.md's description is what decides whether Claude opens Holdnote at
all. Claude reads at most 1024 characters of it, and a feature it does not
name is a feature a request may never reach: v2.0's Decision Mirror and
Thesis Watchdog were missing from it from 2026-11-19 to 2026-12-03."""
from __future__ import annotations

import re
from pathlib import Path

REPO = Path(__file__).resolve().parents[1]


def frontmatter() -> dict[str, str]:
    text = (REPO / "SKILL.md").read_text(encoding="utf-8")
    m = re.match(r"---\n(.*?)\n---\n", text, re.S)
    assert m, "SKILL.md must open with a --- frontmatter block"
    return dict(re.findall(r"^(\w+): (.*)$", m.group(1), re.M))


def test_name_is_holdnote() -> None:
    assert frontmatter()["name"] == "holdnote"


def test_description_fits_the_limit() -> None:
    assert len(frontmatter()["description"]) <= 1024


def test_description_names_every_main_route() -> None:
    d = frontmatter()["description"].lower()
    for words in ("etf", "stock", "index", "isin", "moved", "quarter", "vs",
                  "portfolio", "overlap", "lazy twin", "tripwire", "broker export",
                  "screenshot", "demo", "quick brief", "card", "problem", "track",
                  "where the market", "next week"):
        assert words in d, f"description no longer names: {words}"
