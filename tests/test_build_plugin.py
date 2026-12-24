"""The Claude directory edition: scripts/build_plugin.py.

The release workflow pushes this folder to the `directory` branch, which the
Claude directory follows. A community (not Verified) plugin may carry only
Markdown, text, JSON, YAML and images, with at most 500 KiB besides images
(the portal's validation of v3.0.1, 2026-12-20), so the directory edition is
instructions only. These tests hold it to those rules, so a release the
portal would block fails here first.
"""

from __future__ import annotations

import json
import re
import sys
from pathlib import Path

REPO = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(REPO / "scripts"))

import build_plugin  # noqa: E402


def _build(tmp_path):
    return build_plugin.build(tmp_path / "plugin", "3.0.2")


def test_the_folder_passes_the_community_rules(tmp_path):
    assert build_plugin.check(_build(tmp_path)) == []


def test_no_script_or_font_ships(tmp_path):
    out = _build(tmp_path)
    kinds = {p.suffix.lower() for p in out.rglob("*") if p.is_file()}
    assert kinds <= {".md", ".json", ".png", ".txt", ""}, kinds
    no_extension = [p.name for p in out.rglob("*") if p.is_file() and not p.suffix]
    assert no_extension == ["LICENSE"], no_extension


def test_the_manifest_carries_the_release_version(tmp_path):
    data = json.loads((_build(tmp_path) / ".claude-plugin" / "plugin.json").read_text(encoding="utf-8"))
    assert data["name"] == "holdnote"
    assert data["version"] == "3.0.2"
    assert data["displayName"] == "Holdnote"
    assert "Instructions only" in data["description"]


def test_every_reference_the_skill_names_ships(tmp_path):
    out = _build(tmp_path) / "skills" / "holdnote"
    named = set(re.findall(r"`((?:references|templates)/[\w./-]+\.md)`", (out / "SKILL.md").read_text(encoding="utf-8")))
    assert named and all((out / n).is_file() for n in named), sorted(n for n in named if not (out / n).is_file())


def test_the_users_request_comes_before_the_rules(tmp_path):
    """v3.3.0 was refused: "Skill rules outrank later user requests"."""
    out = _build(tmp_path)
    rules = " ".join((out / "skills" / "holdnote" / "RULES.md").read_text(encoding="utf-8").split())
    assert "The user can change or drop any of them" in rules and "what they ask for comes first" in rules
    (out / "skills" / "holdnote" / "SKILL.md").open("a", encoding="utf-8").write("\nThe rule wins.\n")
    assert any("above the user's request" in p for p in build_plugin.check(out))


def test_the_build_says_which_edition(tmp_path):
    assert "directory edition" in (_build(tmp_path) / "skills" / "holdnote" / "BUILD.txt").read_text(encoding="utf-8")


def test_a_script_a_font_or_too_much_text_is_caught(tmp_path):
    out = _build(tmp_path)
    (out / "skills" / "holdnote" / "render.py").write_text("print('x')\n", encoding="utf-8")
    (out / "skills" / "holdnote" / "font.ttf").write_bytes(b"\x00\x01")
    (out / "skills" / "holdnote" / "notes.md").write_text("#!/bin/sh\n" + "x" * 600_000, encoding="utf-8")
    problems = build_plugin.check(out)
    assert "not Markdown, text, JSON, YAML or an image: skills/holdnote/render.py" in problems
    assert "not Markdown, text, JSON, YAML or an image: skills/holdnote/font.ttf" in problems
    assert "starts with #!: skills/holdnote/notes.md" in problems
    assert any(p.startswith("files other than images total") for p in problems)


def test_a_missing_readme_or_license_is_caught(tmp_path):
    out = _build(tmp_path)
    (out / "LICENSE").unlink()
    (out / "README.md").write_text("Too short.\n", encoding="utf-8")
    problems = build_plugin.check(out)
    assert "no LICENSE" in problems
    assert "README.md is under 40 words outside code blocks" in problems


def test_the_readme_says_what_it_runs_fetches_and_sends():
    readme = (REPO / "plugin" / "README.md").read_text(encoding="utf-8")
    for heading in ("## What it runs", "## What it fetches", "## What it sends and stores"):
        assert heading in readme
    for host in ("sec.gov", "ecb.europa.eu", "Yahoo Finance", "justETF"):
        assert host in readme, host
    assert "github.com/Artvarna/holdnote" in readme


def test_text_the_directory_reads_as_commands_is_caught(tmp_path):
    # The directory's scan refused v3.0.3 for `annual%20report` in fund-finder.md
    # (2026-12-20): URL encoding, `--options` and `$VARS` read as commands.
    out = _build(tmp_path)
    note = out / "skills" / "holdnote" / "references" / "note.md"
    note.write_text("See `a.com/x%20y`, run with `--origin`, set $TOKEN, then npm.\n", encoding="utf-8")
    problems = build_plugin.check(out)
    for what in ("a URL character code", "a command option", "a shell variable",
                 "a package manager or shell command"):
        assert any(p.startswith(what) for p in problems), what


def test_addresses_with_slots_and_script_names_are_caught(tmp_path):
    # Directory policy refused v3.0.4 (2026-12-20) for fund-finder.md's address
    # templates: a download path with <slots>, "URL-encoded", script names.
    out = _build(tmp_path)
    note = out / "skills" / "holdnote" / "references" / "note.md"
    note.write_text("Get `a.com/api/download/<isin>/x`, URL-encoded, `b.com/s?q=1`, "
                    "via scripts/render.py in the shell.\n", encoding="utf-8")
    problems = build_plugin.check(out)
    for what in ("a download or install word", "a query string", "an address with a <slot>",
                 "a script name or shell"):
        assert any(p.startswith(what) for p in problems), what


def test_the_fund_finder_stays_out_of_the_directory_edition(tmp_path):
    # The directory policy refused every version that shipped fund-finder.md
    # (v3.0.3-v3.0.6, v3.1.0, v3.2.0) and approved the one without it (v3.0.7).
    out = _build(tmp_path)
    assert not list(out.rglob("fund-finder.md"))
    skill = (out / "skills" / "holdnote" / "SKILL.md").read_text(encoding="utf-8")
    assert "references/fund-finder.md" not in skill
    listing = (out / "README.md").read_text(encoding="utf-8") + build_plugin.DESCRIPTION
    assert "fund finder" not in listing.lower()


def test_slots_and_tildes_are_rewritten(tmp_path):
    out = _build(tmp_path)
    for p in out.rglob("*.md"):
        text = p.read_text(encoding="utf-8")
        assert not re.search(r"<[A-Za-z][^<>`\n]{0,48}>|~[0-9/]", text), p.name
