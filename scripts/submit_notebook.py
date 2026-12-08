#!/usr/bin/env python3
"""Push our notebook to Kaggle and submit it to the competition (runs in Actions).

Steps
  1. `kaggle kernels push` -> new notebook version (runs on Kaggle's GPU queue)
  2. wait for that version's status to leave 'running' (--watch)
  3. `kaggle competitions submit -k <owner/slug> -v <version> -m <message>`

Every action is appended to submissions/log.jsonl and submissions/state.json so a
later job can poll scores and decide what to submit next.
"""
from __future__ import annotations

import argparse
import json
import re
import subprocess
import sys
import time
from datetime import datetime, timezone
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
NB_DIR = ROOT / "notebook"
SUB_DIR = ROOT / "submissions"
COMP = "generalist-gaming-agent"
SLUG = "gga-generalist-agent"


def log(msg: str) -> None:
    print(f"[{datetime.now(timezone.utc).strftime('%H:%M:%S')}] {msg}", flush=True)


def sh(args: list[str], timeout: int = 900) -> tuple[int, str]:
    res = subprocess.run(args, text=True, capture_output=True, timeout=timeout)
    out = (res.stdout or "") + (res.stderr or "")
    log(f"$ {' '.join(args)} -> rc={res.returncode}")
    if out.strip():
        log(out.strip()[-1500:])
    return res.returncode, out


def username() -> str:
    p = ROOT / ".gga/username.txt"
    if p.exists():
        u = p.read_text().strip()
        if u:
            return u
    rc, out = sh(["python", "-c", (
        "import os\n"
        "from kagglesdk.kaggle_http_client import KaggleHttpClient as C\n"
        "from kagglesdk.models.types.api_get_model_request import ApiGetModelRequest\n"
        "with C() as c:\n"
        "    c._init_session()\n"
        "    r = c._prepare_request('api.v1.DiagnosticsService','Hello', ApiGetModelRequest())\n"
        "    print(c._session.send(r).json().get('userName',''))\n")])
    m = re.search(r"([A-Za-z0-9_.-]+)\s*$", out.strip().splitlines()[-1] if out.strip() else "")
    u = m.group(1) if m and not out.strip().endswith("rc=0") else ""
    if u:
        p.parent.mkdir(parents=True, exist_ok=True)
        p.write_text(u + "\n")
    return u


def notebook_status(ref: str) -> str:
    """Latest status string of a notebook's newest version."""
    rc, out = sh(["kaggle", "kernels", "status", ref])
    return out.strip().splitlines()[-1] if out.strip() else "unknown"


def main() -> int:
    ap = argparse.ArgumentParser()
    ap.add_argument("--owner", default=None)
    ap.add_argument("--message", default=None)
    ap.add_argument("--watch", type=int, default=3000,
                    help="seconds to wait for the pushed version to finish")
    ap.add_argument("--push-only", action="store_true")
    ap.add_argument("--submit-version", default=None,
                    help="submit an existing version instead of pushing a new one")
    args = ap.parse_args()

    SUB_DIR.mkdir(parents=True, exist_ok=True)
    state_path = SUB_DIR / "state.json"
    state = json.loads(state_path.read_text()) if state_path.exists() else {"submissions": []}

    owner = args.owner or username()
    if not owner:
        log("could not determine the Kaggle username")
        return 2
    ref = f"{owner}/{SLUG}"

    version = args.submit_version
    if not version:
        rc, out = sh(["kaggle", "kernels", "push", "-p", str(NB_DIR)])
        m = re.search(r"version\s+(\d+)", out)
        version = m.group(1) if m else None
        state.setdefault("pushes", []).append({
            "at": datetime.now(timezone.utc).isoformat(), "ref": ref,
            "version": version, "rc": rc, "out": out[-800:],
        })
        state_path.write_text(json.dumps(state, indent=2))
        if rc != 0:
            log("push failed")
            return 3
        if args.push_only:
            return 0
        deadline = time.time() + args.watch
        while time.time() < deadline:
            st = notebook_status(ref)
            log(f"status: {st}")
            if st and "running" not in st.lower() and "queued" not in st.lower():
                break
            time.sleep(120)

    msg = args.message or f"auto submit v{version} {datetime.now(timezone.utc).strftime('%Y-%m-%d %H:%M')} UTC"
    rc, out = sh(["kaggle", "competitions", "submit", "-c", COMP, "-k", ref, "-v", str(version), "-m", msg])
    rec = {
        "at": datetime.now(timezone.utc).isoformat(), "ref": ref, "version": version,
        "message": msg, "rc": rc, "out": out[-800:], "score": None, "status": "submitted" if rc == 0 else "failed",
    }
    state.setdefault("submissions", []).append(rec)
    state_path.write_text(json.dumps(state, indent=2))
    with (SUB_DIR / "log.jsonl").open("a") as fh:
        fh.write(json.dumps(rec) + "\n")
    return 0 if rc == 0 else 4


if __name__ == "__main__":
    sys.exit(main())
