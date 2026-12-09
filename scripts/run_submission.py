#!/usr/bin/env python3
"""One bounded pipeline step: build the notebook, push it, poll, submit, record.

Designed to finish inside a few minutes of Actions time:

  build   -> notebook/gga_generalist_agent.ipynb + kernel-metadata.json
  push    -> new Kaggle notebook version (kaggle CLI, bounded timeout)
  wait    -> poll kernel status with the direct REST client (fast, no CLI retries)
  submit  -> create_code_submission REST call
  record  -> submissions/state.json, submissions/log.jsonl, submissions/SCORES.md

Modes
  --push-only            stop after the push
  --submit <version>     submit an existing version (no push)
  --wait <seconds>       how long to wait for the pushed version (default 5400)
"""
from __future__ import annotations

import argparse
import json
import os
import re
import subprocess
import sys
import time
from datetime import datetime, timezone
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT / "scripts"))
import kaggle_api as api  # noqa: E402

NB_DIR = ROOT / "notebook"
SUB_DIR = ROOT / "submissions"
COMP = "generalist-gaming-agent"
SLUG = "gga-generalist-agent"


def log(msg: str) -> None:
    print(f"[{datetime.now(timezone.utc).strftime('%H:%M:%S')}] {msg}", flush=True)


def sh(args: list[str], timeout: int) -> tuple[int, str]:
    try:
        res = subprocess.run(args, text=True, capture_output=True, timeout=timeout, cwd=str(ROOT))
        out = (res.stdout or "") + (res.stderr or "")
        rc = res.returncode
    except subprocess.TimeoutExpired:
        out, rc = f"TIMEOUT after {timeout}s", 124
    log(f"$ {' '.join(args)} -> rc={rc}")
    if out.strip():
        log(out.strip()[-1200:])
    return rc, out


def state() -> dict:
    SUB_DIR.mkdir(parents=True, exist_ok=True)
    p = SUB_DIR / "state.json"
    return json.loads(p.read_text()) if p.exists() else {"pushes": [], "submissions": []}


def save_state(st: dict) -> None:
    (SUB_DIR / "state.json").write_text(json.dumps(st, indent=2, ensure_ascii=False))


def append_log(rec: dict) -> None:
    with (SUB_DIR / "log.jsonl").open("a") as fh:
        fh.write(json.dumps(rec) + "\n")


def username() -> str:
    p = ROOT / ".gga/username.txt"
    if p.exists() and p.read_text().strip():
        return p.read_text().strip()
    rc, out = sh(["python", "scripts/whoami.py"], 120)
    lines = [ln.strip() for ln in out.splitlines() if ln.strip() and not ln.startswith("#")]
    u = lines[-1] if rc == 0 and lines else ""
    if u:
        p.parent.mkdir(parents=True, exist_ok=True)
        p.write_text(u + "\n")
    return u


def version_status(owner: str, version: int | None) -> dict:
    try:
        return api.get_kernel_status(owner, SLUG, version)
    except Exception as exc:  # surface, never crash the step
        return {"error": repr(exc)}


def main() -> int:
    ap = argparse.ArgumentParser()
    ap.add_argument("--push-only", action="store_true")
    ap.add_argument("--submit", default=None, help="existing version number to submit")
    ap.add_argument("--wait", type=int, default=5400)
    ap.add_argument("--message", default=None)
    ap.add_argument("--push-tries", type=int, default=1)
    ap.add_argument("--push-wait", type=int, default=300)
    ap.add_argument("--no-run", action="store_true", help="quick save (do not execute the notebook now)")
    args = ap.parse_args()

    st = state()
    owner = username()
    if not owner:
        log("no Kaggle username could be resolved; aborting")
        return 2
    log(f"owner={owner}")

    entry = os.environ.get("GGA_ENTRY", "").strip()
    patch = os.environ.get("GGA_PATCH", "").strip()
    args_build = (["--entry", entry] if entry else []) + (["--patch", patch] if patch else [])
    rc, out = sh(["python", "scripts/build_notebook.py"] + args_build, 300)
    if rc != 0:
        log("build failed")
        return 3

    version = args.submit
    if not version:
        # Kaggle caps concurrent batched GPU sessions organisation-wide ("Maximum batch
        # GPU session count of 2 reached"), so a push can be refused for a while: retry
        # with backoff instead of burning the job.
        rc, out, tries = 1, "", 1
        for attempt in range(1, args.push_tries + 1):
            push_args = ["kaggle", "kernels", "push", "-p", str(NB_DIR)]
            if attempt > 1 or args.no_run:
                push_args.append("--no-run")   # Quick Save: the competition rerun executes it
            rc, out = sh(push_args, 900)
            tries = attempt
            quota = re.search(r"session count|quota|too many", out, re.I)
            if rc == 0 and not quota and "push error" not in out.lower():
                break
            if quota:
                log(f"GPU session quota busy; attempt {attempt}/{args.push_tries}, waiting {args.push_wait}s")
                time.sleep(args.push_wait)
                continue
            break
        m = re.search(r"[Kk]ernel version\s+(\d+)", out)
        version = m.group(1) if m else None
        st.setdefault("pushes", []).append({
            "at": datetime.now(timezone.utc).isoformat(), "ref": f"{owner}/{SLUG}",
            "version": version, "rc": rc, "out": out[-1200:], "tries": tries,
        })
        save_state(st)
        if rc != 0 or not version:
            log("push failed or version unknown")
            return 4
        if args.push_only:
            log(f"pushed version {version}")
            return 0

    deadline = 0 if args.no_run else time.time() + args.wait
    last = {}
    while time.time() < deadline:
        last = version_status(owner, int(version))
        txt = json.dumps(last)[:300]
        log(f"status: {txt}")
        if "error" not in last:
            if last.get("status") not in ("RUNNING", "RUNNING_QUEUED", 1, 2, None) and last.get("hasError") in (False, None):
                break
        time.sleep(120)

    msg = args.message or f"auto v{version} {datetime.now(timezone.utc).strftime('%Y-%m-%d %H:%M')} UTC"
    try:
        resp = api.create_code_submission(COMP, owner, SLUG, int(version), msg)
        ok = True
    except Exception as exc:
        resp, ok = {"error": repr(exc)}, False
    rec = {
        "at": datetime.now(timezone.utc).isoformat(), "ref": f"{owner}/{SLUG}", "version": version,
        "message": msg, "ok": ok, "response": resp, "kernel_status": last,
    }
    st.setdefault("submissions", []).append(rec)
    save_state(st)
    append_log(rec)
    log(f"submit ok={ok} response={json.dumps(resp)[:600]}")
    return 0 if ok else 5


if __name__ == "__main__":
    sys.exit(main())
