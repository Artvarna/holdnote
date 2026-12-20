"""Build the Claude directory plugin folder from the committed files (HEAD).

    python3 scripts/build_plugin.py [--version 3.0.2] [--out dist/plugin]

The directory lists a plugin folder: the one that holds
`.claude-plugin/plugin.json`, and people who install it get that folder and
nothing else. The release workflow builds this folder and pushes it to the
`directory` branch, which the directory follows.

It is the **directory edition**: instructions only. The directory accepts
scripts, programs and fonts only from Verified organizations, and allows a
community plugin Markdown, text, JSON, YAML and images, with at most 500 KiB
of files other than images (validation of v3.0.1, 2026-12-20). So it carries
the research routes, which are instructions, and points the features that
need scripts (portfolio X-ray, broker imports, Decision Mirror, Watchdog,
cards) to the full edition on GitHub:

    .claude-plugin/plugin.json   name, version, description, author, license
    .claude-plugin/icon.png      the listing icon, read once at first submission
    README.md                    plugin/README.md: the listing's description
    LICENSE
    skills/holdnote/             plugin/SKILL.md as SKILL.md, RULES.md, the
                                 research references, BUILD.txt

`check()` holds the folder to the directory's automated rules for a
community plugin (claude.com/docs/plugins/pre-submission-checklist and the
portal's own report), so a release that would be blocked fails here first.
"""

from __future__ import annotations

import argparse
import json
import re
import shutil
import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent))
from build_zip import REPO, build_stamp, committed  # noqa: E402

OUT = REPO / "dist" / "plugin"
SKILL_DIR = "skills/holdnote"

# repo path -> path inside skills/holdnote/
SKILL_FILES = {
    "plugin/SKILL.md": "SKILL.md",
    "RULES.md": "RULES.md",
    "DISCLAIMER.md": "DISCLAIMER.md",
    "templates/me/profile.md": "templates/me/profile.md",
    "templates/me/theses/README.md": "templates/me/theses/README.md",
    **{f"references/{name}.md": f"references/{name}.md" for name in (
        "etf-brief", "fund-documents", "stock-brief", "brief-layout",
        "buffett-scorecard", "buffett", "lenses", "checklist", "price-move",
        "earnings-recap", "head-to-head", "fund-finder", "market-context",
        "thesis-journal", "no-browser",
    )},
}

# Passages that tell Claude to run a script, rewritten for an edition that
# ships none: the portal refuses a community plugin whose text runs a file.
# Each one must match exactly once, so a reference edit that moves one fails
# the build instead of shipping a command.
LEDGER_FREE = ("**Measured from the documents.** This edition has no shared ledger: ")
EDITS = {
    "references/etf-brief.md": [(
        "**The ledger first.** `python3 scripts/ledger.py lookup <ISIN>` prints the\n"
        "figure where Holdnote's shared ledger already holds it (`ledger/README.md`),\n"
        "with its working, document and printed pages; it is printed as given and\n"
        "not fetched again unless flagged `stale`. Where",
        LEDGER_FREE + "the figure is\nread from the sub-fund's own annual report. Where",
    )],
    "references/fund-finder.md": [
        ("<<from>>**The ledger first.** `python3 scripts/ledger.py lookup<<to>>"
         "(`.github/ISSUE_TEMPLATE/ledger.yml`) as one link instead.",
         LEDGER_FREE + "every withholding and\ntracking cell is read from the issuer's own "
         "documents below, and the\narithmetic is done by hand — rate = withholding ÷ "
         "dividends to one\ndecimal, tracking = fund − index at the coarser precision — "
         "with both\naddends in `PROOF`."),
        ("/gb/en/annual%20report`", "/gb/en/<\"annual report\", URL-encoded>`"),
        ("`python3 scripts/ledger.py table` is the current list; this\nline is not.",
         "Each fund's own annual report is the source; this line is\nnot."),
        ("Ledger:            n rows from ledger/ (scripts/ledger.py), m fetched this run\n"
         "                   | none held",
         "Ledger:            none in the directory edition; m fetched this run"),
        ("- [ ] `scripts/ledger.py lookup` run first; ledger cells printed as given,\n"
         "      only the rest fetched, at most 8 share classes fetched",
         "- [ ] At most 8 share classes fetched"),
    ],
    "references/thesis-journal.md": [
        ("<<from>>To write a new thesis away from Claude, on a phone<<to>>"
         "write it later or elsewhere.\n\n", ""),
        ("<<from>>## Make it watchable<<to>>`me/watch.md`.\n\n",
         "## Make it watchable\n\nWatching a thesis for its conditions (the Thesis Watchdog) is part of the\n"
         "full edition. Right after a thesis is saved, say so once in one line;\n"
         "never attempt it by hand.\n\n"),
    ],
    # The directory's text check reads URL encoding as character codes and
    # `--name` as command options (scan of v3.0.3, 2026-12-20).
    "references/no-browser.md": [
        ("q=%22results%20of%20operations%22&",
         "q=<the phrase \"results of operations\" in quotes, URL-encoded>&"),
    ],
    "RULES.md": [
        ("all from the same draft (`render.py --tables`), never a fresh run.",
         "all from the same draft, never a fresh run."),
        ("\"show\nyour working\", `--proof` — **and on every halt.**",
         "\"show\nyour working\" — **and on every halt.**"),
    ],
}


def edited(src: str, text: str) -> str:
    for old, new in EDITS.get(src, []):
        if old.startswith("<<from>>"):
            start, end = old[len("<<from>>"):].split("<<to>>")
            i = text.find(start)
            j = text.find(end, i)
            if i < 0 or j < 0 or text.count(start) != 1:
                raise SystemExit(f"{src}: passage to rewrite not found: {start[:50]!r}")
            text = text[:i] + new + text[j + len(end):]
        else:
            if text.count(old) != 1:
                raise SystemExit(f"{src}: passage to rewrite not found: {old[:50]!r}")
            text = text.replace(old, new)
    return text


DESCRIPTION = ("Research ETFs, stocks and indexes from SEC filings, factsheets, KIDs and "
               "annual reports: fund and stock briefs with a Buffett scorecard, fund "
               "finder, head-to-head, earnings recaps, why-did-it-move and a thesis "
               "journal. Instructions only. Not financial advice.")

NAME = re.compile(r"^[a-z0-9](?:[a-z0-9-]{0,62}[a-z0-9])?$")
IMAGES = {".png", ".jpg", ".jpeg", ".gif", ".webp", ".ico"}
TEXT = {".md", ".txt", ".json", ".yaml", ".yml"}
# A file with no extension is refused, except the license (portal, v3.0.2):
# the version stamp is BUILD.txt here, not BUILD as in the release zip.
TEXT_NAMES = {"LICENSE"}
RESERVED = {"claude.md", "claude.local.md", "agents.md"}
MAX_NON_IMAGE = 500 * 1024
MAX_ANY = 5 * 1024 * 1024


def manifest(version: str | None) -> dict:
    data = json.loads(committed(".claude-plugin/plugin.json"))
    data["displayName"] = "Holdnote"
    data["description"] = DESCRIPTION
    if version:
        data["version"] = version
    return data


def build(out: Path = OUT, version: str | None = None) -> Path:
    if out.exists():
        shutil.rmtree(out)
    files = {
        ".claude-plugin/plugin.json": (json.dumps(manifest(version), indent=2) + "\n").encode(),
        ".claude-plugin/icon.png": committed(".claude-plugin/icon.png"),
        "README.md": committed("plugin/README.md"),
        "LICENSE": committed("LICENSE"),
        f"{SKILL_DIR}/BUILD.txt": f"{build_stamp()} · directory edition\n".encode(),
    }
    for src, dst in SKILL_FILES.items():
        files[f"{SKILL_DIR}/{dst}"] = edited(src, committed(src).decode("utf-8")).encode("utf-8")
    for rel, data in files.items():
        path = out / rel
        path.parent.mkdir(parents=True, exist_ok=True)
        path.write_bytes(data)
    return out


def _words_outside_code(text: str) -> int:
    return len(re.sub(r"```.*?```", " ", text, flags=re.S).split())


def check(out: Path = OUT) -> list[str]:
    """The directory's automated rules for a community plugin, as problems."""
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
    if not str(data.get("displayName", "")).isascii():
        problems.append("plugin.json displayName is not plain ASCII")
    for extra in (out / ".claude-plugin").iterdir():
        if extra.name not in ("plugin.json", "icon.png"):
            problems.append(f"only plugin.json and the icon may be in .claude-plugin: {extra.name}")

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

    paths = list(out.rglob("*"))
    non_image = 0
    lower: dict[str, str] = {}
    for p in paths:
        rel = p.relative_to(out).as_posix()
        if p.is_symlink():
            problems.append(f"symbolic link: {rel}")
        if p.name.lower() in RESERVED:
            problems.append(f"a name the directory reserves: {rel}")
        if re.search(r'[:*?"<>|]|[. ]$', p.name) or p.stem.lower() in {"con", "prn", "aux", "nul"}:
            problems.append(f"name not valid on Windows: {rel}")
        if rel.lower() in lower:
            problems.append(f"names differ only by case: {rel} and {lower[rel.lower()]}")
        lower[rel.lower()] = rel
        if not p.is_file():
            continue
        size = p.stat().st_size
        ext = p.suffix.lower()
        if size >= MAX_ANY:
            problems.append(f"over 5 MiB: {rel}")
        if ext in IMAGES:
            continue
        non_image += size
        if ext not in TEXT and p.name not in TEXT_NAMES:
            problems.append(f"not Markdown, text, JSON, YAML or an image: {rel}")
            continue
        raw = p.read_bytes()
        if raw.startswith(b"#!"):
            problems.append(f"starts with #!: {rel}")
        if b"\x00" in raw:
            problems.append(f"has NUL bytes: {rel}")
        try:
            text = raw.decode("utf-8")
        except UnicodeDecodeError:
            problems.append(f"not UTF-8 text: {rel}")
            continue
        for pattern, what in ((r"%[0-9A-Fa-f]{2}", "a URL character code"),
                              (r"&#?[A-Za-z0-9]+;", "an HTML character code"),
                              (r"\$\{?[A-Za-z_][A-Za-z0-9_]*", "a shell variable"),
                              (r"(?<![\w-])--[a-z][a-z-]+", "a command option"),
                              (r"\b(npm|npx|pnpm|yarn|pip|pipx|uvx|brew|apt-get|sudo|chmod)\b", "a package manager or shell command"),
                              (r"\.mcp\.json|SessionStart|PreToolUse|CLAUDE\.md|AGENTS\.md", "a Claude settings or hook name")):
            for hit in re.finditer(pattern, text):
                problems.append(f"{what}: {rel}: {hit.group(0)}")
        for m in re.finditer(r"(?m)^.*\b(python3?|bash|sh|node|npx|uvx|pip|curl|wget) [^\n]*$", text):
            line = m.group(0)
            if re.search(r"\b(python3?|bash|node|npx|uvx|pip|curl|wget) \S", line):
                problems.append(f"a command that runs something: {rel}: {line.strip()[:80]}")
    if non_image > MAX_NON_IMAGE:
        problems.append(f"files other than images total {non_image // 1024} KiB, over 500 KiB")
    return problems


if __name__ == "__main__":
    ap = argparse.ArgumentParser(description=__doc__.splitlines()[0])
    ap.add_argument("--version", help="plugin version, e.g. 3.0.2 (no leading v)")
    ap.add_argument("--out", type=Path, default=OUT)
    args = ap.parse_args()
    folder = build(args.out, args.version.lstrip("v") if args.version else None)
    found = check(folder)
    if found:
        print("\n".join(found))
        raise SystemExit(1)
    files = [p for p in folder.rglob("*") if p.is_file()]
    kib = sum(p.stat().st_size for p in files if p.suffix.lower() not in IMAGES) // 1024
    print(f"built {folder} with {len(files)} files, {kib} KiB besides images")
