"""Rebuild instruments/instruments.tsv.gz: every listed stock and ETF Holdnote
recognises by ticker, ISIN or name (instruments/README.md).

    python3 scripts/build_instruments.py [--from <folder with etfs.bz2 and equities.bz2>]

Source: FinanceDatabase (github.com/JerBouma/FinanceDatabase, MIT). It says
what a ticker means and nothing else: no price, fee or figure is taken from
it. Repo only; the release zip carries the built file, not this script.
"""

from __future__ import annotations

import argparse
import bz2
import csv
import gzip
import io
import re
import sys
import urllib.request
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
OUT = ROOT / "instruments" / "instruments.tsv.gz"
URL = "https://raw.githubusercontent.com/JerBouma/FinanceDatabase/main/compression/{}.bz2"
CAPS = {"Mega Cap": 6, "Large Cap": 5, "Mid Cap": 4, "Small Cap": 3, "Micro Cap": 2, "Nano Cap": 1}
FEWEST = 70_000  # a smaller result means the source changed shape: refuse it


def read(name: str, folder: Path | None) -> list[dict[str, str]]:
    if folder:
        raw = (folder / f"{name}.bz2").read_bytes()
    else:
        with urllib.request.urlopen(URL.format(name), timeout=300) as r:
            raw = r.read()
    return list(csv.DictReader(io.StringIO(bz2.decompress(raw).decode("utf-8"), newline="")))


def clean(text: str) -> str:
    """Plain and short: these names reach the model, so no markup and no links."""
    text = re.sub(r"https?:\S+|www\.\S+|[<>{}`|\\\x00-\x1f\u200b-\u200f\u202a-\u202e]", " ", text or "")
    return re.sub(r"\s+", " ", text).strip()[:110].strip()


def rows(folder: Path | None) -> list[str]:
    """isin, kind (E or S), size 0-6, listed (1 or 0), name, symbols; one line each."""
    found: dict[tuple[str, str], list] = {}
    for name, kind in (("etfs", "E"), ("equities", "S")):
        for r in read(name, folder):
            symbol, title, isin = clean(r["symbol"]), clean(r["name"]), clean(r["isin"])
            if not symbol or not title or " " in symbol:
                continue
            live = "0" if r["delisted"] == "True" else "1"
            e = found.setdefault((isin or symbol, live), [isin, kind, 0, live, title, []])
            e[2] = max(e[2], CAPS.get(r.get("market_cap", ""), 0))
            e[5].append(symbol)
            if "." not in symbol or len(title) > len(e[4]) and "." not in e[5][0]:
                e[4] = title if "." not in symbol else e[4]
    return sorted("\t".join([i, k, str(c), v, t, " ".join(sorted(s))]) for i, k, c, v, t, s in found.values())


def main(argv: list[str] | None = None) -> int:
    ap = argparse.ArgumentParser(description=__doc__.splitlines()[0])
    ap.add_argument("--from", dest="folder", type=Path)
    args = ap.parse_args(argv)
    lines = rows(args.folder)
    if len(lines) < FEWEST:
        print(f"refused: only {len(lines)} instruments, at least {FEWEST} expected")
        return 1
    OUT.write_bytes(gzip.compress(("\n".join(lines) + "\n").encode("utf-8"), 9, mtime=0))
    print(f"{len(lines)} instruments, {OUT.stat().st_size / 1e6:.1f} MB")
    return 0


if __name__ == "__main__":
    sys.exit(main())
