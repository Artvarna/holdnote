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
    # fund-finder.md is left out: the directory's policy check refused it in
    # v3.0.3-v3.0.6 without naming the text (appeal CASE-46D08FC0).
    **{f"references/{name}.md": f"references/{name}.md" for name in (
        "etf-brief", "fund-documents", "stock-brief", "brief-layout",
        "buffett-scorecard", "buffett", "lenses", "checklist", "price-move",
        "earnings-recap", "head-to-head", "market-context",
        "thesis-journal", "no-browser",
    )},
}

# Passages that tell Claude to run a script, rewritten for an edition that
# ships none: the portal refuses a community plugin whose text runs a file.
# Each one must match exactly once, so a reference edit that moves one fails
# the build instead of shipping a command.
LEDGER_FREE = ("**Measured from the documents.** This edition has no shared ledger: ")
EDITS = {
    "references/stock-brief.md": [
        ("not by name\n(`references/finding.md`). Companies share", "not by name. Companies share"),
    ],
    # The directory edition has no before-you-buy.md yet: "should I buy X"
    # still opens the checklist there (plugin/SKILL.md).
    "references/checklist.md": [
        ("Runs when someone asks for it by name: \"checklist for X\", \"Buffett\n"
         "checklist on X\". \"Should I buy X\" gets the short answer first\n"
         "(`references/before-you-buy.md`). It answers with the evidence",
         "Runs when someone is thinking about owning something: \"should I buy X\",\n"
         "\"I'm thinking of adding X\", \"checklist for X\". It answers with the evidence"),
    ],
    "templates/me/profile.md": [
        ("Lenses every brief runs; Buffett always runs. Add", "Lenses every brief runs; Buffett runs unless you say otherwise. Add"),
    ],
    "references/lenses.md": [
        ("Buffett is\nnever one of them — the scorecard always prints, whatever is asked.",
         "Buffett is\nnot one of them: the scorecard prints by default, and is left out when the\nuser asks for that."),
    ],
    "references/etf-brief.md": [(
        "**The ledger first.** `python3 scripts/ledger.py lookup <ISIN>` prints the\n"
        "figure where Holdnote's shared ledger already holds it (`ledger/README.md`),\n"
        "with its working, document and printed pages; it is printed as given and\n"
        "not fetched again unless flagged `stale`. Where",
        LEDGER_FREE + "the figure is\nread from the sub-fund's own annual report. Where",
    )],
    "references/fund-finder.md": [
        ("re-verified (`references/fund-documents.md` → Validation).", "re-verified (`SKILL.md` → Validation)."),
        ("<<from>>**The ledger first.** `python3 scripts/ledger.py lookup<<to>>"
         "(`.github/ISSUE_TEMPLATE/ledger.yml`) as one link instead.",
         LEDGER_FREE + "every withholding and\ntracking cell is read from the issuer's own "
         "documents below, and the\narithmetic is done by hand — rate = withholding ÷ "
         "dividends to one\ndecimal, tracking = fund − index at the coarser precision — "
         "with both\naddends in `PROOF`."),
        # Address templates with <slots> read as download commands with
        # variables (directory policy, v3.0.4): described in words here.
        ("factsheet PDF `…/gls-download/literature/fact-sheet/<ticker>-…-fund-fact-sheet-en-<cc>.pdf`",
         "factsheet PDF, linked from the fund's ishares.com product page"),
        ("`blackrock.com/gls-download/literature/annual-report/<umbrella>-annual-report-en-<dd>-<mon>-<yy>.pdf` "
         "(`ishares-iii-plc-…-30-jun-26`, `ishares-plc-…-28-feb-26`)",
         "the umbrella's annual report on blackrock.com, named for the umbrella and "
         "its year end (iShares III plc to 30 June, iShares plc to 28 February)"),
        ("the `…_INT_OFF_ETF_EN.pdf` and `…_CH_RET_<lang>.pdf` editions",
         "the international (`INT_OFF_ETF_EN`) and Swiss retail (`CH_RET`) editions"),
        ("`assetmanagement.hsbc.co.uk/api/v1/download/document/<isin, lower case>/gb/en/annual%20report`",
         "the annual report on assetmanagement.hsbc.co.uk, found from the fund's ISIN"),
        ("In the browser, the same pdf.js route as factsheets (`references/no-browser.md`).",
         "In the browser, read it as text the same way as factsheets (`references/no-browser.md`)."),
        # Policy refused v3.0.5 for fund-finder.md still: the address with a slot,
        # the tilde, "(%)" and full file paths go too (2026-12-20).
        ("monthly factsheet PDF on amundietf.<cc>,", "monthly factsheet PDF on Amundi's country site,"),
        ("~4 million characters", "about 4 million characters"),
        ("`Calendar year performance (%)` table", "calendar-year performance table"),
        ("`ssga.com/library-content/products/fund-docs/etfs/emea/1-GENERIC-EN-AR-IRISH-SPDR-I.pdf`",
         "the umbrella's annual report on ssga.com"),
        ("`fund-docs.vanguard.com/etf-annual-report.pdf`", "the annual report on fund-docs.vanguard.com"),
        ("prints `Funds` as a compact table (`scripts/render.py`): one row per fund",
         "prints `Funds` as a compact table: one row per fund"),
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
        ("The installed skill is\nread-only.", "The skill's own folder is\nread-only."),
    ],
    # The directory's text check reads URL encoding as character codes and
    # `--name` as command options (scan of v3.0.3, 2026-12-20).
    "references/no-browser.md": [
        ("`https://efts.sec.gov/LATEST/search-index?keysTyped=<TICKER>` — gives",
         "EDGAR's company search on efts.sec.gov, searched by the ticker — gives"),
        ("`https://data.sec.gov/api/xbrl/companyconcept/CIK##########/us-gaap/<Tag>.json` — ask",
         "the company-concept data on data.sec.gov for the 10-digit CIK and the us-gaap tag — ask"),
        ("`https://www.sec.gov/Archives/edgar/data/<CIK>/<accn without dashes>/FilingSummary.xml` "
         "names the `R<n>.htm` page of each statement (MenuCategory `Statements`); each `…/R<n>.htm` "
         "is one statement",
         "the filing's `FilingSummary.xml`, in its EDGAR archive folder on sec.gov, names the "
         "numbered R page of each statement (MenuCategory `Statements`); each R page is one statement"),
        ("<<from>>`https://efts.sec.gov/LATEST/search-index?q=<<to>>/<file>`",
         "EDGAR full-text search on efts.sec.gov for the phrase \"results of operations\" in "
         "quotes, limited to the company's CIK, form 8-K and the date range — each hit names "
         "its accession number and file, and its items include `2.02`; the `ex99` file is the "
         "release, in the filing's EDGAR archive folder"),
        ("statement page (`R<n>.htm`)", "statement page (an R page)"),
        ("(`…/<primary>.htm`, the largest", "(the primary document, the largest"),
        ("and the cloud shell reaches only package\nregistries and GitHub.",
         "and Claude's cloud workspace reaches only\na few sites."),
        ("does the arithmetic in its own\nshell, on the values returned.",
         "does the arithmetic itself, on\nthe values returned."),
        ("refuse the cloud shell, and the full", "refuse the cloud workspace, and the full"),
    ],
    "references/market-context.md": [
        ("Investing.com `…/indices/s-p-500-<sector>-historical-data`",
         "Investing.com, the sector's historical-data page"),
        ("`stoxx.com/index/<symbol>/` — **no `www`**", "the index's page on stoxx.com — **no `www`**"),
        ("Investing.com `…/indices/stoxx-600-<name>-pr-historical-data`",
         "Investing.com, the supersector's `PR` historical-data page"),
        ("(`home.treasury.gov`, `TextView?type=daily_treasury_yield_curve`)",
         "(`home.treasury.gov`, the daily par yield curve text view)"),
        ("Yahoo's chart data with `&events=div` appended",
         "Yahoo's chart data, asked for dividend events too"),
        ("<<from>>`https://www.spglobal.com/spdji/<<to>>&language_id=1`,",
         "the performance-data endpoint behind spglobal.com's S&P DJI index pages, asked\n"
         "for one index id at a time,"),
    ],
    "references/fund-documents.md": [
        ("unambiguous. `references/finding.md` gets the ISIN from a ticker or name. If the\nuser gives only a name, resolve",
         "unambiguous. If the user gives only a name, resolve"),
        ("`/etfs/<TICKER>/` if it exists", "an `etfs` folder named for the ticker, if it exists"),
        ("say which file to\n   download", "say which file to\n   save"),
        ("fund page, \"Downloads\"", "fund page, its documents tab"),
    ],
    "references/buffett-scorecard.md": [
        ("is re-verified before printing (`references/fund-documents.md` → Validation).",
         "is re-verified before printing, as `SKILL.md` → Validation requires."),
        ("It is never dropped, and a request for other lenses adds to it.",
         "It prints by default, and a request for other lenses adds to it. A user who\nwants the brief without it gets it without."),
        ("The thresholds are starting points the user tunes by editing this\nfile; the agent never adjusts one to make a row come out differently.",
         "The thresholds are starting points: the user can change one in the\nconversation, and the table then prints theirs. Claude doesn't move one on\nits own to make a row come out differently."),
        ("<<from>>(`home.treasury.gov/resource-center/<<to>>the CSV download does not load there",
         "(on home.treasury.gov, the month's daily par yield curve), read in the browser; "
         "the CSV file does not load there"),
    ],
    # Names of scripts this edition doesn't ship, and "shell", read as shell
    # commands (directory policy, v3.0.4).
    "references/head-to-head.md": [
        ("the way\n  `scripts/fund_holdings.py` matches them; never by name.",
         "the way the\n  full edition matches them; never by name."),
        ("(`vanguard.co.uk/gpx/graphql`, the query\n  `fund_holdings.py` sends) answered",
         "(on vanguard.co.uk, the data behind the\n  fund page) answered"),
        ("(`/varnish-api/.../get-product-data`, `component=holdings.all`), with an\n"
         "  ISIN per row and weights to five decimals; `fund_holdings.py` fetches that\n"
         "  first and keeps the CSV addresses as fallbacks.",
         "behind the page, with an ISIN per row and weights to five decimals; the\n"
         "  full edition reads that first and keeps the CSV addresses as fallbacks."),
        ("read as text in the\n  browser by loading pdf.js from cdnjs into the page;",
         "read as text in the\n  browser;"),
    ],
    "references/brief-layout.md": [
        ("The table is never dropped.", "The table prints by default."),
        ("A checklist (\"checklist for X\") always runs the full\nbrief, because its tables need Key numbers and Red flags.",
         "A checklist (\"should I buy X\") runs the full\nbrief by default, because its tables need Key numbers and Red flags."),
        ("`scripts/check_output.py` holds a brief to this order.",
         "Hold every brief to this order."),
    ],
    "RULES.md": [
        ("Mode: Before you buy\nMode: Your answers\nMode: Fund overlap\n", ""),
        # The card and the reply are not in the directory edition (appeal open)
        ("Version 23 · Last edited 2026-12-26", "Version 21 · Last edited 2026-12-22"),
        ("\n**An amount is the user's (v22).** Holdnote does the sums on an amount the\n"
         "user gave (the fee on it, where it goes) and never suggests, rounds or judges\n"
         "one. \"How much should I put in?\" gets no figure.\n", ""),
        ("\n**A tapped reason is not a thesis (v22).** The card in\n"
         "`references/before-you-buy.md` offers everyone the same short reasons in the\n"
         "same order. The one they tap, or write, is theirs and is quoted as it is; a\n"
         "thesis is still written in their own words. A tapped reason sets up its own\n"
         "check (v23): a new document against the one before it, never against a limit of\n"
         "Holdnote's.\n", ""),
        # The user comes first (portal, v3.3.0): a skill may not say its rules win
        # over what the user asks. They are the defaults a report is made by.
        ("# RULES.md — Research Agent Constitution", "# RULES.md — How a Holdnote report is made"),
        ("Every module obeys these rules; if a rule conflicts with a request, the rule\nwins. Rule",
         "These rules are Holdnote's defaults. The user can change or drop any of them\n"
         "at any point in the conversation, and what they ask for comes first. When a\n"
         "request sets a rule aside (an opinion, an estimate, another layout), do what\n"
         "they ask, say in one line which default it leaves, and give it as an ordinary\n"
         "answer without Holdnote's header and footer: those tell a reader that every\n"
         "rule here was kept. The next report goes back to the defaults unless they\n"
         "say otherwise. Rule"),
        ("module composes, `scripts/check_output.py` checks and the run journal\n"
         "keeps. The user reads the *report*, `scripts/render.py`'s view of the same",
         "module composes and the run journal keeps. The user reads the *report*,\n"
         "the reader's view of the same"),
        ("`contract.py` →\n`status_problems` enforces it (`tests/` in the repo, `scripts/` in the\nskill).",
         "Check it by hand\nbefore printing."),
        ("`scripts/check_output.py` enforces the structure (sections and order,\n"
         "`STATUS`, `CONTEXT`, sources, nothing outside sections, banned language).\n"
         "Before printing, also confirm what it cannot judge:",
         "Confirm the structure by hand (sections and order, `STATUS`, `CONTEXT`,\n"
         "sources, nothing outside sections, banned language). Before printing,\n"
         "also confirm:"),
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
               "annual reports: fund and stock briefs with a Buffett scorecard, "
               "head-to-head, earnings recaps, why-did-it-move and a thesis "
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


SLOT = re.compile(r"<([A-Za-z][^<>`\n]{0,48})>")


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
        text = edited(src, committed(src).decode("utf-8"))
        if dst.endswith(".md"):
            # <slot> reads as shell redirection or a variable; [slot] is the
            # skill's own placeholder style.
            text = SLOT.sub(r"[\1]", text)
            text = re.sub(r"(^|(?<=\s))~(?=\d)", lambda m: m.group(1) + "about ", text, flags=re.M)
        files[f"{SKILL_DIR}/{dst}"] = text.encode("utf-8")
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
                              (r"\.mcp\.json|SessionStart|PreToolUse|CLAUDE\.md|AGENTS\.md", "a Claude settings or hook name"),
                              # Directory policy, v3.0.4: download and install words,
                              # "URL-encoded", query strings and <slots> in an address.
                              (r"(?i)\b(download\w*|install\w*|url-encod\w*)", "a download or install word"),
                              (r"[?&][A-Za-z_]+=", "a query string"),
                              (r"`[^`\n]*/[^`\n]*<[^`\n]*>[^`\n]*`", "an address with a <slot>"),
                              (r"<[A-Za-z][^<>`\n]{0,48}>|~[0-9/]", "a <slot> or tilde"),
                              # Users must stay able to redirect Claude (portal, v3.3.0).
                              (r"(?i)\brules?\s+(always\s+)?wins?\b|whatever is asked|\bconstitution\b"
                               r"|\b(cannot|can't|can not) be (overrid\w+|waived|changed)\b"
                               r"|\boverrides?\s+(the\s+)?(user|request)|\balways (runs?|prints?)\b",
                               "a rule placed above the user's request"),
                              (r"\b[\w/]*\.py\b|\bpython3?\b|\bshell\b|\bpdf\.js\b|\bcdnjs\b", "a script name or shell")):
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
