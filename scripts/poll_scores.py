#!/usr/bin/env python3
"""Record this account's submission scores, best first (runs in Actions)."""
from __future__ import annotations

import json
import sys
from datetime import datetime, timezone
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT / "scripts"))
import kaggle_api as api  # noqa: E402

COMP = "generalist-gaming-agent"
OUT = ROOT / "submissions"


def main() -> int:
    OUT.mkdir(parents=True, exist_ok=True)
    try:
        subs = api.list_submissions(COMP)
    except Exception as exc:
        (OUT / "POLL.txt").write_text(f"{datetime.now(timezone.utc).isoformat()}\nERROR {exc!r}\n")
        return 1
    rows = [{
        "ref": s.get("ref") or s.get("kernelRef") or
               f"{s.get('submittedBy') or s.get('submittedByName') or s.get('kernelOwner') or '?'}/"
               f"{s.get('kernelSlug') or '?'}",
        "id": s.get("ref") if isinstance(s.get("ref"), int) else s.get("id"),
        "error": (s.get("errorDescription") or "")[:160],
        "version": s.get("kernelVersion"),
        "date": s.get("date"),
        "status": s.get("status"),
        "public": s.get("publicScore"),
        "private": s.get("privateScore"),
        "description": (s.get("description") or "").strip()[:120],
    } for s in subs]

    def key(r):
        try:
            return -float(r["public"])
        except (TypeError, ValueError):
            return 1e9

    rows.sort(key=key)
    (OUT / "submissions.json").write_text(json.dumps(rows, indent=2, ensure_ascii=False))
    lines = ["# Submission ledger (best public score first)", "",
             f"Updated {datetime.now(timezone.utc).strftime('%Y-%m-%d %H:%M UTC')} · `{COMP}`", "",
             "| # | public | private | status | notebook | version | submitted | note |",
             "|---:|---:|---:|---|---|---:|---|---|"]
    for i, r in enumerate(rows, 1):
        note = r["description"] or r["error"] or ""
        lines.append(f"| {i} | {r['public'] or '—'} | {r['private'] or '—'} | {r['status']} | `{r['ref']}` | "
                     f"{r['version']} | {r['date']} | {note} |")
    if not rows:
        lines.append("| – | – | – | – | no submissions yet | – | – | – |")
    (OUT / "SCORES.md").write_text("\n".join(lines) + "\n")
    (OUT / "POLL.txt").write_text(f"{datetime.now(timezone.utc).isoformat()} rows={len(rows)}\n")
    print("\n".join(lines[:14]))
    return 0


if __name__ == "__main__":
    sys.exit(main())
