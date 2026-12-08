#!/usr/bin/env python3
"""Pick the notebook an autopilot cycle should run and submit.

Ordering policy (best first)
----------------------------
1. A notebook that already has a measured score is never resubmitted unless
   ``RESUBMIT_SCORED=1``: public scores move by 0.001-0.01 between reruns, so the
   quota is spent on *new* variants instead.
2. ``submissions/<name>/PRIORITY`` (an integer, lower first) lets the operator
   order candidates explicitly.
3. A variant is only eligible if its directory holds exactly one ``.ipynb``, a
   ``kernel-metadata.json`` and a ``kernel-metadata.json`` id under the account.

The chosen notebook/slug is written to ``$GITHUB_OUTPUT`` when present, so the
workflow can feed it to the publisher.
"""
from __future__ import annotations

import json
import os
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
SUB = ROOT / "submissions"


def scored_ids() -> set[str]:
    try:
        data = json.loads((SUB / "ledger.json").read_text(encoding="utf-8"))
    except Exception:
        return set()
    scored = set()
    for ref, entry in (data or {}).items():
        if isinstance(entry, dict) and entry.get("scored"):
            scored.add(ref)
    return scored


def candidates() -> list[dict]:
    rows = []
    for directory in sorted(SUB.iterdir()):
        if not directory.is_dir():
            continue
        notebooks = sorted(directory.glob("*.ipynb"))
        meta_path = directory / "kernel-metadata.json"
        if len(notebooks) != 1 or not meta_path.exists():
            continue
        try:
            meta = json.loads(meta_path.read_text(encoding="utf-8"))
        except Exception:
            continue
        priority_file = directory / "PRIORITY"
        try:
            priority = int(priority_file.read_text().strip())
        except Exception:
            priority = 50
        rows.append({"dir": directory.name, "notebook": str(notebooks[0].relative_to(ROOT)),
                     "id": meta.get("id", ""), "priority": priority})
    rows.sort(key=lambda r: (r["priority"], r["dir"]))
    return rows


def main() -> int:
    resubmit = os.environ.get("RESUBMIT_SCORED") == "1"
    done = scored_ids()
    rows = candidates()
    chosen = next((r for r in rows if resubmit or r["id"] not in done), None)
    print(json.dumps({"candidates": rows, "chosen": chosen, "scored": sorted(done)}, indent=2))
    if chosen is None:
        print("no eligible candidate")
        return 0
    out = os.environ.get("GITHUB_OUTPUT")
    if out:
        with open(out, "a", encoding="utf-8") as fh:
            fh.write(f"notebook={chosen['notebook']}\n")
            fh.write(f"kernel_slug={chosen['id'].split('/')[-1]}\n")
            fh.write(f"found=true\n")
    return 0


if __name__ == "__main__":
    sys.exit(main())
