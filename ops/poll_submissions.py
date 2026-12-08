#!/usr/bin/env python3
"""Poll the competition submission list and append new states to
submissions/submissions.csv so scores are tracked in git."""
from __future__ import annotations
import csv, json, sys, time
from pathlib import Path
sys.path.insert(0, str(Path(__file__).resolve().parent))
import kaggle_common as K

ROOT = Path(__file__).resolve().parents[1]
CSV = ROOT / "submissions" / "submissions.csv"
FIELDS = ["ref", "submitted_at", "kernel", "status", "public_score", "private_score", "error", "url"]


def main() -> int:
    CSV.parent.mkdir(exist_ok=True)
    try:
        items = K.api_json(f"/competitions/submissions/list/{K.COMPETITION}", timeout=180)
    except Exception as e:  # noqa: BLE001
        print("list failed:", e)
        return 1
    rows = items if isinstance(items, list) else (items.get("submissions") or [])
    who = ""
    try:
        who = json.loads((ROOT / "intel" / "me.json").read_text()).get("userName", "")
    except Exception:  # noqa: BLE001
        pass
    new = []
    for s in rows:
        by = s.get("submittedBy") or s.get("submittedByRef") or ""
        if who and by != who:
            continue
        new.append({
            "ref": s.get("ref"),
            "submitted_at": s.get("date"),
            "kernel": s.get("url"),
            "status": s.get("status"),
            "public_score": s.get("publicScore"),
            "private_score": s.get("privateScore"),
            "error": s.get("errorDescription"),
            "url": s.get("url"),
        })
    new.sort(key=lambda r: str(r["submitted_at"]))
    with CSV.open("w", newline="") as f:
        w = csv.DictWriter(f, FIELDS)
        w.writeheader()
        w.writerows(new)
    print(f"{len(new)} submissions of {who or '?'}")
    for r in new:
        print(f"  {r['submitted_at']} {r['status']:12s} public={r['public_score']!r:8s} {r['url']}")
    (ROOT / "submissions" / "latest.json").write_text(json.dumps(new, indent=1))
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
