#!/usr/bin/env python3
"""Render SUBMISSIONS.md: every candidate and submission, ordered by score.

Sources
-------
* ``submissions/ledger.json``  - what this repository pushed/submitted (ref, version, exit)
* ``submissions/status.json``  - our submissions and the public leaderboard
* ``runs/<name>/``             - candidate directories (a notebook + metadata)

The table is ordered by public score descending; unscored entries come last,
newest first. Called by the autopilot workflow after every cycle so the file is
always current and reviewable in a PR.
"""
from __future__ import annotations

import json
import re
import time
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
SUB = ROOT / "submissions"


def load(path: Path, default):
    try:
        return json.loads(path.read_text(encoding="utf-8"))
    except Exception:
        return default


def our_submissions(status: dict) -> list[dict]:
    rows = []
    csv_text = status.get("submissions_csv") or ""
    for line in csv_text.splitlines():
        parts = [p.strip() for p in line.split(",")]
        if len(parts) < 5 or not parts[0].isdigit():
            continue
        rows.append({"ref": parts[0], "file": parts[1], "date": parts[2],
                     "description": parts[3], "status": parts[4],
                     "public": parts[5] if len(parts) > 5 else "",
                     "private": parts[6] if len(parts) > 6 else ""})
    return rows


def score_of(value: str) -> float | None:
    try:
        return float(value)
    except Exception:
        return None


def main() -> int:
    ledger = load(SUB / "ledger.json", {})
    status = load(SUB / "status.json", {})
    quota = load(SUB / "quota.json", {})
    subs = our_submissions(status)
    for row in subs:
        row["value"] = score_of(row.get("public"))
    subs.sort(key=lambda r: (r["value"] is None, -(r["value"] or 0), r.get("date") or ""), reverse=False)
    scored = [s for s in subs if s["value"] is not None]
    scored.sort(key=lambda r: -r["value"])

    lines = ["# Submissions (ordered by public score)", "",
             f"Rendered {time.strftime('%Y-%m-%d %H:%M UTC', time.gmtime())} by "
             "`scripts/render_ledger.py`.", ""]
    if scored:
        lines += ["| Public score | Submission | Created | Status | Description |", "|---:|---|---|---|---|"]
        for s in scored:
            lines.append(f"| **{s['value']:.3f}** | `{s['ref']}` | {s['date']} | {s['status']} | {s['description']} |")
    else:
        lines.append("_No scored submission yet._")
    pending = [s for s in subs if s["value"] is None]
    if pending:
        lines += ["", "## Awaiting a score", "", "| Submission | Created | Status | Description |",
                  "|---|---|---|---|"]
        for s in pending:
            lines.append(f"| `{s['ref']}` | {s['date']} | {s['status']} | {s['description']} |")

    lb = status.get("leaderboard_top") or []
    if lb:
        lines += ["", "## Public leaderboard (top 10)", "", "| # | Team | Score |", "|---:|---|---:|"]
        for i, row in enumerate(lb[:10], 1):
            lines.append(f"| {i} | {row.get('team')} | {row.get('score')} |")
        lines += ["", f"Leader: **{lb[0].get('score')}**. Target: **> 0.588**."]

    if quota:
        lines += ["", "## Quota", "",
                  f"- submissions today: {quota.get('today')} / {quota.get('limit_per_day')}",
                  f"- still being scored: {quota.get('pending')}"]

    pushed = []
    for ref, entry in (ledger or {}).items():
        if not isinstance(entry, dict):
            continue
        for push in entry.get("pushes", []):
            pushed.append((ref, push.get("version"), push.get("at"), push.get("exit")))
    if pushed:
        lines += ["", "## Pushes from this repository", "", "| Kernel | Version | At | Exit |", "|---|---:|---|---:|"]
        for ref, version, at, exit in pushed[-15:]:
            lines.append(f"| `{ref}` | {version} | {at} | {exit} |")

    lines += ["", "## Candidates in this repository", "", "| Order | Directory | Kernel |", "|---:|---|---|"]
    rows = []
    for d in sorted(SUB.iterdir()):
        if not d.is_dir():
            continue
        nbs = sorted(d.glob("*.ipynb"))
        meta = load(d / "kernel-metadata.json", {})
        try:
            pr = int((d / "PRIORITY").read_text().strip())
        except Exception:
            pr = 50
        if nbs:
            rows.append((pr, d.name, meta.get("id", "")))
    for pr, name, kid in sorted(rows):
        lines.append(f"| {pr} | `submissions/{name}/` | `{kid}` |")

    (ROOT / "SUBMISSIONS.md").write_text("\n".join(lines) + "\n", encoding="utf-8")
    print("wrote SUBMISSIONS.md", len(scored), "scored /", len(pending), "pending")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
