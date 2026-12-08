#!/usr/bin/env python3
"""Push a notebook to Kaggle, poll it, then submit it to the competition.

Configuration lives in `.gga/pipeline.json`:

    {"kernels": [{"dir": "notebooks/gga_apex", "poll_minutes": 2, "poll_seconds": 30,
                  "submit": true, "message": "APEX v1"}]}

Design notes
- Kaggle's public API is rate limited from Actions; the CLI is pinned to 1.7.4.5 and
  every call backs off on HTTP 429.
- A push that comes back with "Maximum batch GPU session count" is retried after the
  queue drains (two other sessions on this account frequently hold the slots).
- When a version is ready, submit with an explicit `-v <version>`: `kaggle kernels push`
  prints the new version number, which `competitions submit` requires.
"""
from __future__ import annotations

import json
import os
import re
import subprocess
import sys
import time
from datetime import datetime, timezone
from pathlib import Path

STATE = Path(".gga/state.json")
CFG = Path(".gga/pipeline.json")
RETRY_MINUTES = int(os.environ.get("GGA_QUOTA_RETRY_MINUTES", "100"))


def now() -> str:
    return datetime.now(timezone.utc).strftime("%Y-%m-%dT%H:%M:%SZ")


def creds_env():
    env = dict(os.environ)
    token = os.environ.get("KAGGLE_API_TOKEN", "").strip()
    if token:
        env.setdefault("KAGGLE_KEY", token)
        env.setdefault("KAGGLE_USERNAME", os.environ.get("KAGGLE_USERNAME", "sonnguyen10"))
    return env


def write_kaggle_json():
    user = os.environ.get("KAGGLE_USERNAME", "").strip()
    key = os.environ.get("KAGGLE_KEY", "").strip()
    if not (user and key):
        return
    home = Path.home() / ".kaggle"
    home.mkdir(parents=True, exist_ok=True)
    path = home / "kaggle.json"
    path.write_text(json.dumps({"username": user, "key": key}))
    path.chmod(0o600)


def kg(args, retries=4):
    out, rc = "", 0
    for attempt in range(retries):
        r = subprocess.run(args, text=True, capture_output=True, env=creds_env())
        rc = r.returncode
        out = ((r.stdout or "") + (r.stderr or "")).strip()
        if rc == 0 or "Too Many Requests" not in out:
            break
        wait = 15 * (attempt + 1)
        print(f"rate limited; sleeping {wait}s", flush=True)
        time.sleep(wait)
    print(f"$ {' '.join(args)}\n{out[-2500:]}", flush=True)
    return rc, out


def load_state():
    return json.loads(STATE.read_text()) if STATE.exists() else {"runs": []}


def save_state(state):
    STATE.parent.mkdir(parents=True, exist_ok=True)
    STATE.write_text(json.dumps(state, indent=2) + "\n")


def kernel_status_map():
    _, out = kg(["kaggle", "kernels", "list", "--mine", "--page-size", "100", "--csv"])
    rows = {}
    for line in out.splitlines()[1:]:
        parts = line.split(",")
        if len(parts) >= 4 and "/" in parts[0]:
            rows[parts[0].strip()] = parts[3].strip()
    return rows


def version_of(push_output: str):
    m = re.search(r"[Vv]ersion\s+(\d+)", push_output)
    if m:
        return int(m.group(1))
    m = re.search(r"kaggle\.com/[^\s]*\?scriptVersionId=(\d+)", push_output)
    return int(m.group(1)) if m else None


def status(ref):
    _, out = kg(["kaggle", "kernels", "status", ref])
    low = out.lower()
    for token in ("complete", "running", "queued", "error", "cancel"):
        if token in low:
            return token
    return "unknown"


def push(kernel):
    return kg(["kaggle", "kernels", "push", "-p", kernel["dir"]])


def main() -> int:
    write_kaggle_json()
    print(kernel_status_map(), flush=True)
    cfg = json.loads(CFG.read_text())
    state = load_state()

    for kernel in cfg["kernels"]:
        meta = json.loads((Path(kernel["dir"]) / "kernel-metadata.json").read_text())
        ref = meta["id"]
        record = {"ref": ref, "dir": kernel["dir"], "pushed_at": now(),
                  "message": kernel.get("message", ""), "events": []}
        state["runs"].append(record)
        state["runs"] = state["runs"][-40:]
        save_state(state)

        deadline = time.time() + RETRY_MINUTES * 60
        version = None
        while True:
            rc, out = push(kernel)
            # the CLI prints "Kernel push error:" yet still exits 0 with the old version
            if "Kernel push error" in out:
                rc = 1
            record["events"].append({"t": now(), "event": "push", "rc": rc, "out": out[-800:]})
            save_state(state)
            if rc == 0:
                version = version_of(out)
                break
            if "Cannot exceed" in out or "submission limit" in out.lower():
                record["final_status"] = "submit-limit"
                save_state(state)
                print("daily submission limit reached; stopping", flush=True)
                return 0
            if "Quota Exceeded" in out or "Maximum batch GPU" in out:
                if time.time() > deadline:
                    record["final_status"] = "quota"
                    save_state(state)
                    print("quota still held; giving up this run", flush=True)
                    return 0
                print("quota held; retrying in 5 min", flush=True)
                time.sleep(5 * 60)
                continue
            record["final_status"] = "push-failed"
            save_state(state)
            print("push failed (not quota); skipping", flush=True)
            break
        if version is None:
            print("could not parse the pushed version; skipping", ref, flush=True)
            continue
        record["version"] = version
        print(f"pushed {ref} version {version}", flush=True)

        end = time.time() + 60 * kernel.get("poll_minutes", 2)
        final = None
        while time.time() < end:
            time.sleep(kernel.get("poll_seconds", 30))
            st = status(ref)
            record["events"].append({"t": now(), "event": "status", "status": st})
            save_state(state)
            if st in ("complete", "error", "cancel"):
                final = st
                break
        record["final_status"] = final or "still-running"
        save_state(state)
        if final != "complete":
            print("not submitting:", ref, "version", version, final, flush=True)
            continue
        if kernel.get("submit"):
            rc, out = kg(["kaggle", "competitions", "submit", "-c", "generalist-gaming-agent",
                          "-k", ref, "-v", str(version), "-f", "submission.parquet",
                          "-m", (kernel.get("message") or "APEX")[:200]])
            record["submit"] = {"rc": rc, "version": version, "out": out[-1200:]}
            save_state(state)
            print("SUBMITTED" if rc == 0 else "SUBMIT FAILED", ref, version, flush=True)
    render_ledger(state)
    return 0


def render_ledger(state):
    rows = []
    for run in state.get("runs", []):
        submit = run.get("submit") or {}
        result = "submitted" if submit.get("rc") == 0 else (run.get("final_status") or "push-failed")
        rows.append(f"| {result} | `{run.get('ref')}` | v{run.get('version') or '?'} | "
                    f"{run.get('pushed_at', '')} | {(run.get('message') or '')[:60]} |")
    text = ("| result | kernel | version | pushed (UTC) | message |\n|---|---|---|---|---|\n"
            + "\n".join(rows[-25:]) + "\n")
    Path("research").mkdir(parents=True, exist_ok=True)
    Path("research/submission_rows.md").write_text(text)
    print("ledger rows:", len(rows), flush=True)


if __name__ == "__main__":
    sys.exit(main())
