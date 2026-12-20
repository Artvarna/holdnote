"""The Claude directory plugin folder: scripts/build_plugin.py.

The release workflow pushes this folder to the `directory` branch, which the
Claude directory follows. These tests hold it to the directory's automated
rules (claude.com/docs/plugins/pre-submission-checklist), so a release that
the portal would block or hold fails here first.
"""

from __future__ import annotations

import json
import sys
from pathlib import Path

REPO = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(REPO / "scripts"))

import build_plugin  # noqa: E402
import build_zip  # noqa: E402


def test_the_folder_passes_the_directory_rules(tmp_path):
    out = build_plugin.build(tmp_path / "plugin", "3.0.0")
    assert build_plugin.check(out) == []


def test_the_manifest_carries_the_release_version(tmp_path):
    out = build_plugin.build(tmp_path / "plugin", "3.0.0")
    data = json.loads((out / ".claude-plugin" / "plugin.json").read_text(encoding="utf-8"))
    assert data["name"] == "holdnote"
    assert data["version"] == "3.0.0"
    assert data["displayName"] == "Holdnote"


def test_the_skill_ships_the_same_files_as_the_zip(tmp_path):
    out = build_plugin.build(tmp_path / "plugin", "3.0.0") / "skills" / "holdnote"
    shipped = {p.relative_to(out).as_posix() for p in out.rglob("*") if p.is_file()}
    expected = set(build_zip.FILES.values()) | set(build_zip.demo_files().values()) | {"BUILD"}
    assert shipped == expected


def test_a_missing_readme_or_license_is_caught(tmp_path):
    out = build_plugin.build(tmp_path / "plugin", "3.0.0")
    (out / "LICENSE").unlink()
    (out / "README.md").write_text("Too short.\n", encoding="utf-8")
    problems = build_plugin.check(out)
    assert "no LICENSE" in problems
    assert "README.md is under 40 words outside code blocks" in problems


def test_a_file_the_scanner_would_hold_is_caught(tmp_path):
    out = build_plugin.build(tmp_path / "plugin", "3.0.0")
    (out / "skills" / "holdnote" / "favicon.ico").write_bytes(b"\x00\x00\x01\x00")
    (out / ".DS_Store").write_bytes(b"\x00")
    problems = build_plugin.check(out)
    assert "not a text, image or font file: skills/holdnote/favicon.ico" in problems
    assert "system file: .DS_Store" in problems


def test_the_readme_names_what_it_fetches_and_sends():
    readme = (REPO / "plugin" / "README.md").read_text(encoding="utf-8")
    for heading in ("## What it runs", "## What it fetches", "## What it sends and stores"):
        assert heading in readme
    for host in ("sec.gov", "ishares.com", "vanguard.co.uk", "amundietf.de", "ssga.com",
                 "ecb.europa.eu", "Yahoo Finance", "justETF", "holdnote.app"):
        assert host in readme, host
