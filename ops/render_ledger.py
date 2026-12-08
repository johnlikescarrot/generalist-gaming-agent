#!/usr/bin/env python3
"""Regenerate submissions/SUBMISSIONS.md from submissions/latest.json."""
from __future__ import annotations
import json
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
SRC = ROOT / "submissions" / "latest.json"
OUT = ROOT / "submissions" / "SUBMISSIONS.md"


def main() -> int:
    try:
        rows = json.loads(SRC.read_text())
    except Exception:
        rows = []
    rows = sorted(rows, key=lambda s: (not s.get("public_score"),
                                       -float(s.get("public_score") or 0)))
    lines = ["# Submission ledger", "",
             "Ordered by public score (unscored last). Raw states live in",
             "`submissions/submissions.csv` and `submissions/latest.json`.", "",
             "| ref | submitted | kernel | status | public |", "|---:|---|---|---|---:|"]
    for s in rows:
        lines.append(f"| {s.get('ref')} | {s.get('submitted_at')} | `{s.get('url')}` | "
                     f"{s.get('status')} | {s.get('public_score') or '—'} |")
    lines += ["", "Best public notebook on the Code tab is 0.429; the public leaderboard",
              "leader is 0.588 (`submissions/leaderboard.md`)."]
    OUT.write_text("\n".join(lines) + "\n")
    print(f"{len(rows)} rows -> {OUT}")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
