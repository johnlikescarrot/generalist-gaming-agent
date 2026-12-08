#!/usr/bin/env python3
"""Fetch the account's competition submissions and rank them by score.

Writes ``reports/SCORES.md`` (a table ordered by public score, best first) and
``reports/submissions.json``. Reads the Kaggle CLI CSV, which is rate limited, so
it tolerates a failure and keeps the previous file.

Usage::
    python scripts/rank_submissions.py [--competition generalist-gaming-agent]
"""
from __future__ import annotations

import argparse
import csv
import io
import json
import subprocess
import time
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
REPORTS = ROOT / "reports"


def fetch(competition: str) -> tuple[list[dict], str]:
    cp = subprocess.run(["kaggle", "competitions", "submissions", competition, "--csv"],
                        capture_output=True, text=True)
    if cp.returncode != 0:
        return [], (cp.stderr or cp.stdout)[-2000:]
    text = cp.stdout
    # the CLI may print "Next Page Token = ..." before the CSV
    start = text.find("ref,") if "ref," in text else text.find("\n") + 1
    body = text[start:]
    rows = list(csv.DictReader(io.StringIO(body)))
    return rows, ""


def score_of(row: dict) -> float:
    for k in ("publicScore", "score", "public_score"):
        v = (row.get(k) or "").strip()
        if v:
            try:
                return float(v)
            except ValueError:
                pass
    return -1.0


def main() -> int:
    ap = argparse.ArgumentParser()
    ap.add_argument("--competition", default="generalist-gaming-agent")
    a = ap.parse_args()
    REPORTS.mkdir(exist_ok=True)

    rows, err = fetch(a.competition)
    prev = REPORTS / "submissions.json"
    if not rows:
        print("no rows:", err)
        (REPORTS / "scores_error.txt").write_text(err or "no rows")
        rows = json.loads(prev.read_text()) if prev.exists() else []
    else:
        prev.write_text(json.dumps(rows, indent=2))

    rows.sort(key=score_of, reverse=True)
    lines = ["# Submissions — ranked by score", "",
             f"_updated {time.strftime('%Y-%m-%d %H:%M UTC', time.gmtime())}_", "",
             "| # | score | file | kernel | version | submitted | description |",
             "|---|-------|------|--------|---------|-----------|-------------|"]
    for i, r in enumerate(rows, 1):
        s = score_of(r)
        lines.append("| {} | {} | `{}` | `{}` | {} | {} | {} |".format(
            i, "—" if s < 0 else f"{s:.3f}",
            (r.get("fileName") or "").strip(),
            r.get("ref") or r.get("kernelRef") or "",
            r.get("kernelVersion") or "",
            (r.get("date") or r.get("submissionDate") or "").strip()[:19],
            (r.get("description") or "").replace("|", "/").strip()[:80]))
    (REPORTS / "SCORES.md").write_text("\n".join(lines) + "\n")
    print("\n".join(lines[:40]))
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
