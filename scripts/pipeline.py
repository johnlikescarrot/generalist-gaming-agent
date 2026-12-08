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


def kg(args, check=False, retries=4):
    """Run the kaggle CLI, backing off on HTTP 429 (the account is rate limited)."""
    out, rc = "", 0
    for attempt in range(retries):
        r = subprocess.run(args, text=True, capture_output=True, env=creds_env())
        rc = r.returncode
        out = ((r.stdout or "") + (r.stderr or "")).strip()
        if rc == 0 or "Too Many Requests" not in out:
            break
        wait = 20 * (attempt + 1)
        print(f"rate limited; sleeping {wait}s", flush=True)
        time.sleep(wait)
    print(f"$ {' '.join(args)}\n{out[-3000:]}", flush=True)
    if check and rc:
        raise SystemExit(f"command failed ({rc})")
    return rc, out


def push(kernel):
    return kg(["kaggle", "kernels", "push", "-p", kernel["dir"]])


def status(ref):
    _, out = kg(["kaggle", "kernels", "status", ref])
    for token in ("complete", "running", "queued", "error", "cancel"):
        if token in out.lower():
            return token
    return "unknown"


QUOTA_SIGNS = ("session count", "Maximum batch GPU", "limit reached", "quota")


def quota_exhausted(out: str) -> bool:
    return any(sign.lower() in out.lower() for sign in QUOTA_SIGNS)


def kernel_status_map():
    """ref -> status, from one listing call (the status endpoint 404s for unknown kernels)."""
    rc, out = kg(["kaggle", "kernels", "list", "--mine", "--page-size", "100", "--csv"])
    rows = {}
    for line in out.splitlines()[1:]:
        parts = line.split(",")
        if len(parts) >= 4 and "/" in parts[0]:
            rows[parts[0].strip()] = parts[3].strip()
    return rows


def mine_kernels():
    """ref -> last run time, from one listing call."""
    rc, out = kg(["kaggle", "kernels", "list", "--mine", "--page-size", "100", "--csv"])
    rows = {}
    for line in out.splitlines()[1:]:
        parts = line.split(",")
        if len(parts) >= 4 and "/" in parts[0]:
            rows[parts[0].strip()] = parts[3].strip()
    return rows


def print_my_kernels():
    rc, out = kg(["kaggle", "kernels", "list", "--mine", "--page-size", "100", "--csv"])
    print("--- my kernels ---", flush=True)
    print(out, flush=True)
    return out


def main() -> int:
    write_kaggle_json()
    cfg = json.loads(CFG.read_text())
    state = load_state()
    print_my_kernels()
    for kernel in cfg["kernels"]:
        meta = json.loads((Path(kernel["dir"]) / "kernel-metadata.json").read_text())
        ref = meta["id"]
        record = {"ref": ref, "dir": kernel["dir"], "pushed_at": now(),
                  "message": kernel.get("message", ""), "events": []}
        state["runs"].append(record)
        save_state(state)

        listing = kernel_status_map()
        my_kernels = {k: v for k, v in listing.items() if k.startswith(os.environ.get("KAGGLE_USERNAME", "sonnguyen10") + "/")}
        record["pre_kernels"] = my_kernels
        save_state(state)
        print("existing kernels:", my_kernels, flush=True)
        if ref not in my_kernels and len(my_kernels) >= 2:
            print(f"GPU session quota ({len(my_kernels)} sessions held) not released yet; stopping", flush=True)
            record["final_status"] = "quota-held"
            break
        rc, out = push(kernel)
        record["events"].append({"t": now(), "event": "push", "rc": rc, "out": out[-1500:]})
        save_state(state)
        if rc and quota_exhausted(out):
            print("GPU session quota reached; stopping this run", flush=True)
            record["final_status"] = "quota"
            break
        if rc:
            print("push failed; skipping", ref)
            continue

        deadline = time.time() + 60 * kernel.get("poll_minutes", 90)
        delay = kernel.get("poll_seconds", 240)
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
        if final != "complete":
            print("not submitting: kernel did not complete", ref, final)
            continue
        # a pushed version gets its version number from the push output; fall back to latest
        if kernel.get("submit"):
            rc, out = kg(["kaggle", "competitions", "submit", "-c", "generalist-gaming-agent",
                          "-k", ref, "-v", str(record.get("version", 1)),
                          "-f", "submission.parquet",
                          "-m", (kernel.get("message", "auto"))[:200]])
            record["submit"] = {"rc": rc, "out": out[-1500:], "version": record.get("version", 1)}
            save_state(state)
            if rc and "Too Many Requests" in out:
                print("rate limited at submission; will retry next ops run")
    return 0


if __name__ == "__main__":
    sys.exit(main())
