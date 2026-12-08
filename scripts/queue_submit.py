#!/usr/bin/env python3
"""Push + wait + submit, retrying while Kaggle GPU session slots are full.

Usage: queue_submit.py <nb_dir> <slug> <title> [--max-hours 4] [--no-submit]
"""
from __future__ import annotations

import json
import os
import sys
import time
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(Path(__file__).resolve().parent))
import gga_publish as pub  # noqa: E402


def main():
    args = sys.argv[1:]
    no_submit = "--no-submit" in args
    max_hours = 4.0
    if "--max-hours" in args:
        max_hours = float(args[args.index("--max-hours") + 1])
    pos = [a for i, a in enumerate(args) if not a.startswith("--") and (i == 0 or not args[i - 1].startswith("--"))]
    nb_dir, slug, title = pos[0], pos[1], pos[2]
    user = pub.cached_owner() or pub.whoami()
    deadline = time.time() + max_hours * 3600
    attempt = 0
    rec = None
    while time.time() < deadline:
        attempt += 1
        print(f"=== push attempt {attempt} for {slug} ===", flush=True)
        rec = pub.push(Path(nb_dir), title, slug, user)
        if rec.get("version"):
            break
        if "GPU session count" in (rec.get("output_tail") or ""):
            wait = 240
            print(f"GPU slots full; sleeping {wait}s", flush=True)
            time.sleep(wait)
            continue
        print("push failed for another reason; stopping", flush=True)
        break
    if not rec or not rec.get("version"):
        raise SystemExit("could not push (no free GPU slot before deadline)")
    print("PUSHED", json.dumps({k: rec[k] for k in ("ref", "version")}), flush=True)
    state = pub.wait(rec["ref"], rec["version"], max(30.0, (deadline - time.time()) / 60))
    print("KERNEL STATE", state, flush=True)
    if state != "complete":
        raise SystemExit(f"kernel run {state}")
    if no_submit:
        print("no-submit requested")
        return
    res = pub.submit(rec["ref"], rec["version"], f"{title} (v{rec['version']})")
    print("SUBMIT", json.dumps(res)[:1500], flush=True)
    pub.status()


if __name__ == "__main__":
    main()
