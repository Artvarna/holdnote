"""Build dist/holdnote.zip from the committed files (HEAD).

    python3 scripts/build_zip.py

The Claude app runs the zip, not the repo, so every change ships through
here. Built from HEAD, not the working tree, so an uncommitted edit never
ships. The previous zip is kept as dist/holdnote-<old short hash>.zip only
when you pass --keep.
"""

from __future__ import annotations

import subprocess
import sys
import zipfile
from pathlib import Path

REPO = Path(__file__).resolve().parent.parent
ZIP = REPO / "dist" / "holdnote.zip"

# repo path -> path inside the zip's holdnote/ folder
FILES = {
    "DISCLAIMER.md": "DISCLAIMER.md",
    "LICENSE": "LICENSE",
    "RULES.md": "RULES.md",
    "SKILL.md": "SKILL.md",
    "scripts/t212_holdings.py": "scripts/t212_holdings.py",
    "scripts/import_holdings.py": "scripts/import_holdings.py",
    "scripts/portfolio_page.py": "scripts/portfolio_page.py",
    "scripts/market_weights.py": "scripts/market_weights.py",
    "scripts/fund_holdings.py": "scripts/fund_holdings.py",
    "scripts/mirror.py": "scripts/mirror.py",
    "scripts/watchdog.py": "scripts/watchdog.py",
    "scripts/cases.py": "scripts/cases.py",
    "scripts/ledger.py": "scripts/ledger.py",
    "scripts/before.py": "scripts/before.py",
    "scripts/questions.py": "scripts/questions.py",
    "scripts/checks.py": "scripts/checks.py",
    "scripts/find.py": "scripts/find.py",
    "references/finding.md": "references/finding.md",
    "instruments/instruments.tsv.gz": "instruments/instruments.tsv.gz",
    "instruments/extra.csv": "instruments/extra.csv",
    "instruments/nicknames.csv": "instruments/nicknames.csv",
    "instruments/overlap.json": "instruments/overlap.json",
    "instruments/README.md": "instruments/README.md",
    "ledger/withholding.csv": "ledger/withholding.csv",
    "ledger/tracking.csv": "ledger/tracking.csv",
    "ledger/ter.csv": "ledger/ter.csv",
    "ledger/README.md": "ledger/README.md",
    "templates/me/profile.md": "templates/me/profile.md",
    "templates/me/portfolio.md": "templates/me/portfolio.md",
    "templates/me/pies.md": "templates/me/pies.md",
    "templates/me/ownership.md": "templates/me/ownership.md",
    "templates/me/funds.md": "templates/me/funds.md",
    "templates/me/transactions.csv": "templates/me/transactions.csv",
    "templates/me/watch.md": "templates/me/watch.md",
    "templates/me/cases/index.md": "templates/me/cases/index.md",
    "templates/fund-catalog.md": "templates/fund-catalog.md",
    "templates/stock-catalog.csv": "templates/stock-catalog.csv",
    "templates/me/theses/README.md": "templates/me/theses/README.md",
    "scripts/check_output.py": "scripts/check_output.py",
    "scripts/demo.py": "scripts/demo.py",
    "scripts/build_info.py": "scripts/build_info.py",
    "scripts/report_problem.py": "scripts/report_problem.py",
    "scripts/site_link.py": "scripts/site_link.py",
    "demo/holdings.csv": "demo/holdings.csv",
    "demo/funds.md": "demo/funds.md",
    "demo/mirror/transactions.csv": "demo/mirror/transactions.csv",
    "demo/mirror/nav.csv": "demo/mirror/nav.csv",
    "demo/mirror/prices.json": "demo/mirror/prices.json",
    "demo/mirror/watch.md": "demo/mirror/watch.md",
    "demo/mirror/values.json": "demo/mirror/values.json",
    "scripts/render.py": "scripts/render.py",
    "scripts/card.py": "scripts/card.py",
    "assets/fonts/InstrumentSans_400Regular.ttf": "assets/fonts/InstrumentSans_400Regular.ttf",
    "assets/fonts/InstrumentSans_500Medium.ttf": "assets/fonts/InstrumentSans_500Medium.ttf",
    "assets/fonts/InstrumentSans_600SemiBold.ttf": "assets/fonts/InstrumentSans_600SemiBold.ttf",
    "assets/fonts/IBMPlexMono_500Medium.ttf": "assets/fonts/IBMPlexMono_500Medium.ttf",
    "assets/fonts/OFL.txt": "assets/fonts/OFL.txt",
    "assets/card/holdnote-logo-paper.png": "assets/card/holdnote-logo-paper.png",
    "tests/contract.py": "scripts/contract.py",
    "references/buffett.md": "references/buffett.md",
    "references/buffett-scorecard.md": "references/buffett-scorecard.md",
    "references/case-files.md": "references/case-files.md",
    "references/before-you-buy.md": "references/before-you-buy.md",
    "references/checklist.md": "references/checklist.md",
    "references/demo.md": "references/demo.md",
    "references/any-broker.md": "references/any-broker.md",
    "references/etf-brief.md": "references/etf-brief.md",
    "references/fund-documents.md": "references/fund-documents.md",
    "references/fund-finder.md": "references/fund-finder.md",
    "references/lenses.md": "references/lenses.md",
    "references/market-context.md": "references/market-context.md",
    "references/no-browser.md": "references/no-browser.md",
    "references/portfolio-sync.md": "references/portfolio-sync.md",
    "references/portfolio-sync-spec.md": "references/portfolio-sync-spec.md",
    "references/price-move.md": "references/price-move.md",
    "references/earnings-recap.md": "references/earnings-recap.md",
    "references/head-to-head.md": "references/head-to-head.md",
    "references/run-journal.md": "references/run-journal.md",
    "references/setup.md": "references/setup.md",
    "references/welcome.md": "references/welcome.md",
    "references/stock-brief.md": "references/stock-brief.md",
    "references/thesis-journal.md": "references/thesis-journal.md",
    "references/decision-mirror.md": "references/decision-mirror.md",
    "references/thesis-watchdog.md": "references/thesis-watchdog.md",
    "references/report-problem.md": "references/report-problem.md",
    "references/portfolio-view.md": "references/portfolio-view.md",
    "references/brief-layout.md": "references/brief-layout.md",
    "references/cards.md": "references/cards.md",
    # Named by portfolio-sync.md, ownership.md and t212_holdings.py's messages
    "docs/t212-csv-schema.md": "docs/t212-csv-schema.md",
    "docs/fifo-attribution.md": "docs/fifo-attribution.md",
}


# The demo's frozen snapshot (scripts/demo_snapshot.py): every committed file
# under it ships, whatever date its holdings files carry.
DEMO_DATA = "demo/data"


def demo_files() -> dict[str, str]:
    names = subprocess.run(
        ["git", "ls-tree", "-r", "--name-only", "HEAD", DEMO_DATA + "/"], cwd=REPO,
        capture_output=True, text=True, check=True,
    ).stdout.split()
    return {n: n for n in names}


def committed(path: str) -> bytes:
    return subprocess.run(
        ["git", "show", f"HEAD:{path}"], cwd=REPO, capture_output=True, check=True
    ).stdout


def build_stamp() -> str:
    """Short commit hash and commit date of HEAD, e.g. `6138ce0 2026-10-03`."""
    return subprocess.run(
        ["git", "log", "-1", "--format=%h %cs"], cwd=REPO,
        capture_output=True, text=True, check=True,
    ).stdout.strip()


def build(target: Path = ZIP) -> Path:
    target.parent.mkdir(exist_ok=True)
    with zipfile.ZipFile(target, "w", zipfile.ZIP_DEFLATED) as z:
        for src, dst in {**FILES, **demo_files()}.items():
            z.writestr("holdnote/" + dst, committed(src))
        z.writestr("holdnote/BUILD", build_stamp() + "\n")
    with zipfile.ZipFile(target) as z:
        bad = z.testzip()
        if bad:
            raise SystemExit(f"corrupt entry in zip: {bad}")
    return target


if __name__ == "__main__":
    if "--keep" in sys.argv and ZIP.exists():
        head = subprocess.run(["git", "rev-parse", "--short", "HEAD~1"], cwd=REPO,
                              capture_output=True, text=True).stdout.strip()
        ZIP.replace(ZIP.with_name(f"holdnote-{head}.zip"))
    print(f"built {build()} with {len(FILES) + len(demo_files())} files")
