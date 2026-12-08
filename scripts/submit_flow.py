#!/usr/bin/env python3
"""push -> wait for the Kaggle notebook run -> submit that version.

Usage: python scripts/submit_flow.py <notebook_dir> <slug> <title> [--wait-min N] [--no-submit]
"""
from __future__ import annotations

import json
import os
import subprocess
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(Path(__file__).resolve().parent))
import gga_publish as pub  # noqa: E402


def main():
    args = [a for a in sys.argv[1:]]
    no_submit = "--no-submit" in args
    wait_min = "150"
    if "--wait-min" in args:
        wait_min = args[args.index("--wait-min") + 1]
    positional = [a for i, a in enumerate(args) if not a.startswith("--") and (i == 0 or not args[i - 1].startswith("--"))]
    nb_dir, slug, title = positional[0], positional[1], positional[2]
    user = os.environ.get("KAGGLE_OWNER") or pub.whoami()
    if not user:
        raise SystemExit("no Kaggle username")
    rec = pub.push(Path(nb_dir), title, slug, user)
    print("PUSH RESULT:", json.dumps({k: rec[k] for k in ("ref", "push_rc", "version")}))
    if rec["push_rc"] != 0 or not rec.get("version"):
        raise SystemExit(f"push failed rc={rec['push_rc']}")
    state = pub.wait(rec["ref"], rec["version"], float(wait_min))
    print("FINAL STATE:", state)
    if state != "complete":
        raise SystemExit(f"kernel run ended as {state}")
    if no_submit:
        print("skipping submit by request")
        return
    sub = pub.submit(rec["ref"], rec["version"], f"{title} v{rec['version']}")
    print("SUBMIT RESULT:", json.dumps(sub)[:1000])
    pub.status()


if __name__ == "__main__":
    main()
