#!/usr/bin/env python3
"""Push a notebook to Kaggle, poll until it finishes, then submit it to the competition.

Configuration lives in `.gga/pipeline.json`:

    {
      "kernels": [
        {"dir": "notebooks/gga_apex", "poll_minutes": 90, "submit": true,
         "message": "APEX v1"}
      ]
    }

Polling is deliberately conservative because Kaggle rate-limits the API: one
`kernels status` call per kernel per `poll_seconds` (default 180s).
"""
from __future__ import annotations

import json
import os
import subprocess
import sys
import time
from datetime import datetime, timezone
from pathlib import Path

STATE = Path(".gga/state.json")
LOG = Path(".gga/logs")
CFG = Path(".gga/pipeline.json")


def write_kaggle_json():
    """kaggle 1.7 prefers ~/.kaggle/kaggle.json; write it from the env token (never committed)."""
    user = os.environ.get("KAGGLE_USERNAME", "").strip()
    key = os.environ.get("KAGGLE_KEY", "").strip()
    if not (user and key):
        return
    home = Path.home() / ".kaggle"
    home.mkdir(parents=True, exist_ok=True)
    path = home / "kaggle.json"
    path.write_text(json.dumps({"username": user, "key": key}))
    path.chmod(0o600)


def now() -> str:
    return datetime.now(timezone.utc).strftime("%Y-%m-%dT%H:%M:%SZ")


def run(args, check=False):
    r = subprocess.run(args, text=True, capture_output=True)
    out = ((r.stdout or "") + (r.stderr or "")).strip()
    print(f"$ {' '.join(args)}\n{out[-3000:]}", flush=True)
    if check and r.returncode:
        raise SystemExit(f"command failed ({r.returncode})")
    return r.returncode, out


def load_state():
    if STATE.exists():
        return json.loads(STATE.read_text())
    return {"runs": []}


def save_state(state):
    STATE.parent.mkdir(parents=True, exist_ok=True)
    STATE.write_text(json.dumps(state, indent=2) + "\n")


def creds_env():
    """kaggle 1.7 reads only KAGGLE_USERNAME/KAGGLE_KEY; the KGAT token doubles as the key."""
    env = dict(os.environ)
    token = os.environ.get("KAGGLE_API_TOKEN", "").strip()
    if token:
        env.setdefault("KAGGLE_KEY", token)
        env.setdefault("KAGGLE_USERNAME", os.environ.get("KAGGLE_USERNAME", "sonnguyen10"))
    return env


def kg(args, check=False):
    r = subprocess.run(args, text=True, capture_output=True, env=creds_env())
    out = ((r.stdout or "") + (r.stderr or "")).strip()
    print(f"$ {' '.join(args)}\n{out[-3000:]}", flush=True)
    if check and r.returncode:
        raise SystemExit(f"command failed ({r.returncode})")
    return r.returncode, out


def push(kernel):
    return kg(["kaggle", "kernels", "push", "-p", kernel["dir"]])


def status(ref):
    _, out = kg(["kaggle", "kernels", "status", ref])
    for token in ("complete", "running", "queued", "error", "cancel"):
        if token in out.lower():
            return token
    return "unknown"


def main() -> int:
    write_kaggle_json()
    cfg = json.loads(CFG.read_text())
    state = load_state()
    for kernel in cfg["kernels"]:
        meta = json.loads((Path(kernel["dir"]) / "kernel-metadata.json").read_text())
        ref = meta["id"]
        record = {"ref": ref, "dir": kernel["dir"], "pushed_at": now(),
                  "message": kernel.get("message", ""), "events": []}
        state["runs"].append(record)
        save_state(state)

        rc, out = push(kernel)
        record["events"].append({"t": now(), "event": "push", "rc": rc, "out": out[-1500:]})
        save_state(state)
        if rc:
            print("push failed; skipping", ref)
            continue

        deadline = time.time() + 60 * kernel.get("poll_minutes", 90)
        delay = kernel.get("poll_seconds", 180)
        final = None
        while time.time() < deadline:
            time.sleep(delay)
            st = status(ref)
            record["events"].append({"t": now(), "event": "status", "status": st})
            save_state(state)
            print(ref, st, flush=True)
            if st in ("complete", "error", "cancel"):
                final = st
                break
        record["final_status"] = final
        # kernel versions are 1-based and increment by one per push; use the API to be safe
        _, versions = kg(["kaggle", "kernels", "list", "--mine", "--page-size", "100", "--csv"])
        if kernel.get("submit"):
            rc, out = kg(["kaggle", "competitions", "submit", "-c", "generalist-gaming-agent",
                           "-k", ref, "-f", "submission.parquet",
                           "-m", kernel.get("message", "auto") + f" [{now()}]"])
            record["submit"] = {"rc": rc, "out": out[-1500:]}
            save_state(state)
    return 0


if __name__ == "__main__":
    sys.exit(main())
