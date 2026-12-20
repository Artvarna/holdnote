"""Build the Claude directory plugin folder from the committed files (HEAD).

    python3 scripts/build_plugin.py [--version 3.0.0] [--out dist/plugin]

The directory lists a plugin folder: the one that holds
`.claude-plugin/plugin.json`, and people who install it get that folder and
nothing else. The repo root would hand them the website, the tests and the
demo logs, so the release workflow builds this folder instead and pushes it
to the `directory` branch, which the directory follows:

    .claude-plugin/plugin.json   name, version, description, author, license
    README.md                    plugin/README.md: the listing's description
    LICENSE
    .claude-plugin/icon.png      the listing icon, read once at first submission
    skills/holdnote/             the same files as the release zip, with BUILD

`check()` holds the folder to the directory's automated rules
(claude.com/docs/plugins/pre-submission-checklist) so a release that would
be blocked or held fails here instead.
"""

from __future__ import annotations

import argparse
import json
import re
import shutil
import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent))
from build_zip import FILES, REPO, build_stamp, committed, demo_files  # noqa: E402

OUT = REPO / "dist" / "plugin"
SKILL_DIR = "skills/holdnote"

NAME = re.compile(r"^[a-z0-9](?:[a-z0-9-]{0,62}[a-z0-9])?$")
IMAGE_OR_FONT = {".png", ".jpg", ".jpeg", ".gif", ".webp", ".svg", ".ttf", ".otf", ".woff", ".woff2"}
TEXT = {".md", ".py", ".json", ".csv", ".txt", ".yml", ".yaml", ".log", ".html", ".css", ".js", ".toml"}
TEXT_NAMES = {"LICENSE", "BUILD"}
SYSTEM_FILES = {".DS_Store", "Thumbs.db", "desktop.ini", "__MACOSX"}
MAX_TEXT = 256 * 1024
MAX_FILES = 512
MAX_ANY = 5 * 1024 * 1024


def manifest(version: str | None) -> dict:
    data = json.loads(committed(".claude-plugin/plugin.json"))
    data["displayName"] = "Holdnote"
    if version:
        data["version"] = version
    return data


def build(out: Path = OUT, version: str | None = None) -> Path:
    if out.exists():
        shutil.rmtree(out)
    files = {
        ".claude-plugin/plugin.json": (json.dumps(manifest(version), indent=2) + "\n").encode(),
        "README.md": committed("plugin/README.md"),
        "LICENSE": committed("LICENSE"),
        ".claude-plugin/icon.png": committed(".claude-plugin/icon.png"),
        f"{SKILL_DIR}/BUILD": (build_stamp() + "\n").encode(),
    }
    for src, dst in {**FILES, **demo_files()}.items():
        files[f"{SKILL_DIR}/{dst}"] = committed(src)
    for rel, data in files.items():
        path = out / rel
        path.parent.mkdir(parents=True, exist_ok=True)
        path.write_bytes(data)
    return out


def _words_outside_code(text: str) -> int:
    return len(re.sub(r"```.*?```", " ", text, flags=re.S).split())


def check(out: Path = OUT) -> list[str]:
    """The directory's automated rules, as problems; empty when it passes."""
    problems = []
    plugin = out / ".claude-plugin" / "plugin.json"
    if not plugin.is_file():
        return ["no .claude-plugin/plugin.json"]
    data = json.loads(plugin.read_text(encoding="utf-8"))
    name = data.get("name", "")
    if not NAME.match(name):
        problems.append(f"plugin name {name!r} is not lowercase letters, digits and hyphens")
    for key in ("description", "author", "version", "license"):
        if not data.get(key):
            problems.append(f"plugin.json has no {key}")
    for key in ("displayName",):
        if not str(data.get(key, "")).isascii():
            problems.append(f"plugin.json {key} is not plain ASCII")
    icon = out / ".claude-plugin" / "icon.png"
    if not icon.is_file():
        problems.append("no .claude-plugin/icon.png (the listing icon, read once at first submission)")
    else:
        head = icon.read_bytes()[:24]
        w, h = int.from_bytes(head[16:20], "big"), int.from_bytes(head[20:24], "big")
        if head[:8] != b"\x89PNG\r\n\x1a\n" or w != h or not 512 <= w <= 2048 \
                or icon.stat().st_size >= 2 * 1024 * 1024:
            problems.append(f"icon.png must be a square PNG, 512-2048 px, under 2 MB ({w}x{h})")
    readme = out / "README.md"
    if not readme.is_file():
        problems.append("no README.md")
    elif _words_outside_code(readme.read_text(encoding="utf-8")) < 40:
        problems.append("README.md is under 40 words outside code blocks")
    if not (out / "LICENSE").is_file():
        problems.append("no LICENSE")
    skill = out / SKILL_DIR / "SKILL.md"
    if not skill.is_file() or not skill.read_text(encoding="utf-8").startswith("---\n"):
        problems.append(f"no {SKILL_DIR}/SKILL.md with front matter")

    paths = [p for p in out.rglob("*")]
    files = [p for p in paths if p.is_file()]
    if len(files) > MAX_FILES:
        problems.append(f"{len(files)} files, over the {MAX_FILES} a reviewer must read")
    lower = {}
    for p in paths:
        rel = p.relative_to(out).as_posix()
        if p.name in SYSTEM_FILES:
            problems.append(f"system file: {rel}")
        if p.is_symlink():
            problems.append(f"symbolic link: {rel}")
        if re.search(r'[:*?"<>|]|[. ]$', p.name) or p.stem.lower() in {"con", "prn", "aux", "nul"}:
            problems.append(f"name not valid on Windows: {rel}")
        if rel.lower() in lower:
            problems.append(f"names differ only by case: {rel} and {lower[rel.lower()]}")
        lower[rel.lower()] = rel
    for p in files:
        rel = p.relative_to(out).as_posix()
        size = p.stat().st_size
        ext = p.suffix.lower()
        if size >= MAX_ANY:
            problems.append(f"over 5 MiB: {rel}")
        if ext in IMAGE_OR_FONT:
            continue
        if ext not in TEXT and p.name not in TEXT_NAMES:
            problems.append(f"not a text, image or font file: {rel}")
        elif size >= MAX_TEXT:
            problems.append(f"text file over 256 KiB: {rel} ({size} bytes)")
        else:
            try:
                p.read_text(encoding="utf-8")
            except UnicodeDecodeError:
                problems.append(f"not UTF-8 text: {rel}")
    return problems


if __name__ == "__main__":
    ap = argparse.ArgumentParser(description=__doc__.splitlines()[0])
    ap.add_argument("--version", help="plugin version, e.g. 3.0.0 (no leading v)")
    ap.add_argument("--out", type=Path, default=OUT)
    args = ap.parse_args()
    folder = build(args.out, args.version.lstrip("v") if args.version else None)
    found = check(folder)
    if found:
        print("\n".join(found))
        raise SystemExit(1)
    print(f"built {folder} with {sum(1 for p in folder.rglob('*') if p.is_file())} files")
