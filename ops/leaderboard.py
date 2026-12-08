#!/usr/bin/env python3
"""Snapshot the public leaderboard (proves the bar we must beat, and gives the
sandbox a readable copy since kaggle.com is unreachable from it)."""
from __future__ import annotations

import json
import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent))
import submit_public as SP  # noqa: E402

ROOT = Path(__file__).resolve().parents[1]


def main() -> int:
    status, body = SP.call("competitions.CompetitionApiService", "GetLeaderboard",
                           {"competitionName": "generalist-gaming-agent", "limit": 50})
    print("status", status)
    if status != 200:
        print(body[:800])
        return 1
    d = json.loads(body)
    entries = d.get("submissions") or d.get("entries") or []
    (ROOT / "submissions").mkdir(exist_ok=True)
    (ROOT / "submissions" / "leaderboard.json").write_text(json.dumps(d, indent=1)[:400000])
    lines = ["# Public leaderboard snapshot", "",
             f"source: GetLeaderboard, {len(entries)} entries", "",
             "| rank | score | team | last submission |", "|---:|---:|---|---|"]
    for i, e in enumerate(entries[:40], 1):
        lines.append(f"| {i} | {e.get('score') or e.get('publicScore')} | "
                     f"{e.get('teamName') or e.get('displayName') or ''} | "
                     f"{e.get('submissionDate') or ''} |")
    (ROOT / "submissions" / "leaderboard.md").write_text("\n".join(lines) + "\n")
    print("\n".join(lines[:15]))
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
