#!/usr/bin/env python3
"""Record the public code listing (score order) as research/listing_ranked.csv.

The Kaggle CLI listing does not carry scores, so the ranking comes from the public
code page (fetched by the agent) and is stored here for the collector's batch order.
Input rows are `rank,ref,score` lines on stdin.
"""
from __future__ import annotations

import csv
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
OUT = ROOT / "research" / "listing_ranked.csv"


def main() -> int:
    rows = []
    for line in sys.stdin.read().splitlines():
        line = line.strip()
        if not line or line.startswith("#"):
            continue
        parts = [p.strip() for p in line.split(",")]
        if len(parts) < 3 or "/" not in parts[1]:
            continue
        rows.append({"rank": parts[0], "ref": parts[1], "score": parts[2]})
    if not rows:
        print("no rows parsed", file=sys.stderr)
        return 1
    OUT.parent.mkdir(parents=True, exist_ok=True)
    with OUT.open("w", newline="") as fh:
        w = csv.DictWriter(fh, fieldnames=["rank", "ref", "score"])
        w.writeheader()
        w.writerows(rows)
    print(f"wrote {OUT.relative_to(ROOT)} with {len(rows)} rows")
    return 0


if __name__ == "__main__":
    sys.exit(main())
