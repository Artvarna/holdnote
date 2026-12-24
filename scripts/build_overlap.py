"""Rebuild instruments/overlap.json from the website's fund facts.

    python3 scripts/build_overlap.py <funds.json of the site-data branch>

The website's data (scripts/site_data.py, built weekly from each issuer's own
full holdings file) already holds how much every pair of catalogue funds
overlaps. This keeps the part scripts/before.py needs: the pairs, each fund's
ten biggest companies, and the date of each fund's file. Repo only.
"""

from __future__ import annotations

import json
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
OUT = ROOT / "instruments" / "overlap.json"
KEEP = ("ticker", "isins", "tickers", "name", "as_of", "companies", "top10")


def problems(data: dict) -> list[str]:
    """Why this data can't be used, or nothing."""
    try:
        names = [f["ticker"] for f in data["funds"]]
        pairs = data["overlap"]
        out = []
        if len(names) < 20 or len(set(names)) != len(names):
            out.append(f"{len(names)} funds")
        for i, a in enumerate(sorted(names)):
            for b in sorted(names)[i + 1:]:
                pct, shared = pairs[f"{a}|{b}"]
                if not 0 <= pct <= 100 or shared < 0 or (pct > 0) and shared == 0:
                    out.append(f"{a}|{b}: {pct}, {shared}")
        for f in data["funds"]:
            weights = [w for _, w, _ in f["top10"]]
            if len(weights) != 10 or weights != sorted(weights, reverse=True) or not f["as_of"][:2] == "20":
                out.append(f"{f['ticker']}: top 10 or date")
        return out
    except (KeyError, TypeError, ValueError) as exc:
        return [f"shape: {type(exc).__name__} {exc}"]


def slim(data: dict) -> dict:
    return {"generated": data["generated"],
            "funds": [{k: f[k] for k in KEEP} for f in data["funds"]],
            "overlap": data["overlap"]}


def main(argv: list[str]) -> int:
    if len(argv) != 2:
        print(__doc__)
        return 2
    data = json.loads(Path(argv[1]).read_text(encoding="utf-8"))
    bad = problems(data)
    if bad:
        print("refused: " + "; ".join(bad[:5]))
        return 1
    text = json.dumps(slim(data), ensure_ascii=False, separators=(",", ":"), sort_keys=True)
    OUT.write_text(text + "\n", encoding="utf-8")
    print(f"{len(data['funds'])} funds, {len(data['overlap'])} pairs, {OUT.stat().st_size // 1024} KB, built {data['generated'][:10]}")
    return 0


if __name__ == "__main__":
    sys.exit(main(sys.argv))
