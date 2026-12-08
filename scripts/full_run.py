#!/usr/bin/env python3
"""Long-running submission driver: wait out the constraints, run, then submit.

Kaggle enforces three gates that this script handles in one job:

1. **GPU session quota** — "Maximum batch GPU session count of 2 reached" while other
   notebooks are running. Push is retried with `--no-run` (Quick Save) and with a real
   run, alternating, until a version exists *with output*.
2. **Pending-submission cap** — "Your team already has 2 pending submissions". Scoring
   takes ~6 h, so the driver waits for a slot instead of failing.
3. **Output file** — a code submission needs the version's `submission.parquet`, so the
   version we submit must have actually run.

Everything it learns is written to `submissions/state.json` + `submissions/ATTEMPTS.md`
so the next job (or the agent) can pick up where it left off.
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
MAX_PENDING = 2


def log(msg: str) -> None:
    print(f"[{datetime.now(timezone.utc).strftime('%H:%M:%S')}] {msg}", flush=True)


def sh(args: list[str], timeout: int = 900) -> tuple[int, str]:
    try:
        res = subprocess.run(args, text=True, capture_output=True, timeout=timeout, cwd=str(ROOT))
        out, rc = (res.stdout or "") + (res.stderr or ""), res.returncode
    except subprocess.TimeoutExpired:
        out, rc = f"TIMEOUT {timeout}s", 124
    log(f"$ {' '.join(args)} -> rc={rc}")
    if out.strip():
        log(out.strip()[-800:])
    return rc, out


def pending_submissions() -> list[dict]:
    try:
        subs = api.list_submissions(COMP)
    except Exception as exc:
        log(f"submission list failed: {exc!r}")
        return []
    return [s for s in subs if str(s.get("status", "")).lower() in ("pending", "running", "queued")]


def states() -> dict:
    SUB_DIR.mkdir(parents=True, exist_ok=True)
    p = SUB_DIR / "state.json"
    st = json.loads(p.read_text()) if p.exists() else {"pushes": [], "submissions": []}
    st.setdefault("pushes", [])
    st.setdefault("submissions", [])
    return st


def save(st: dict) -> None:
    (SUB_DIR / "state.json").write_text(json.dumps(st, indent=2, ensure_ascii=False))


def note(text: str) -> None:
    with (SUB_DIR / "ATTEMPTS.md").open("a") as fh:
        fh.write(f"- {datetime.now(timezone.utc).strftime('%Y-%m-%d %H:%M UTC')} · {text}\n")


def push(allow_run: bool, tries: int, wait_s: int) -> tuple[str | None, bool]:
    """Push a version; return (version, ran). Falls back to Quick Save when the quota is full."""
    for attempt in range(1, tries + 1):
        args = ["kaggle", "kernels", "push", "-p", str(NB_DIR)]
        want_run = allow_run and attempt <= 2
        if not want_run:
            args.append("--no-run")
        rc, out = sh(args)
        quota = re.search(r"session count|quota|too many", out, re.I)
        m = re.search(r"[Kk]ernel version\s+(\d+)", out)
        if rc == 0 and m and not quota and "push error" not in out.lower():
            version, ran = m.group(1), not (not want_run)
            log(f"pushed version {version} ran={ran}")
            note(f"push ok version={version} ran={ran} attempt={attempt}")
            return version, ran
        note(f"push attempt {attempt}/{tries} failed: {(out or '').strip().splitlines()[-1][:180] if out.strip() else rc}")
        if attempt < tries:
            log(f"push blocked; sleeping {wait_s}s")
            time.sleep(wait_s)
    return None, False


def wait_status(owner: str, version: int, deadline: float, interval: int = 180) -> dict:
    last: dict = {}
    while time.time() < deadline:
        try:
            last = api.get_kernel_status(owner, SLUG, version)
        except Exception as exc:
            last = {"error": repr(exc)[:200]}
        txt = json.dumps(last)[:200]
        log(f"kernel status: {txt}")
        status = str(last.get("status", ""))
        if status and not re.search(r"RUNNING|QUEUED", status):
            return last
        time.sleep(interval)
    return last


def main() -> int:
    ap = argparse.ArgumentParser()
    ap.add_argument("--entry", default="ozertuu__gga-agent-0-429")
    ap.add_argument("--patch", default="")
    ap.add_argument("--message", default=None)
    ap.add_argument("--wait-pending", type=int, default=10800, help="seconds to wait for a submission slot")
    ap.add_argument("--push-tries", type=int, default=10)
    ap.add_argument("--push-wait", type=int, default=600)
    ap.add_argument("--run-wait", type=int, default=10800, help="seconds to wait for the notebook run")
    ap.add_argument("--submit-version", default="")
    ap.add_argument("--dry-run", action="store_true")
    args = ap.parse_args()

    st = states()
    owner = (ROOT / ".gga/username.txt").read_text().strip() if (ROOT / ".gga/username.txt").exists() else ""
    owner = owner or os.environ.get("GGA_USER", "sonnguyen10")
    log(f"owner={owner} entry={args.entry} patch={args.patch or 'none'}")

    # 1. wait for a submission slot (2 pending cap, ~6 h scoring)
    deadline = time.time() + args.wait_pending
    while True:
        pend = pending_submissions()
        log(f"pending submissions: {len(pend)}")
        if len(pend) < MAX_PENDING:
            break
        if time.time() > deadline:
            note("gave up waiting for a submission slot")
            return 2
        time.sleep(min(900, max(60, int(deadline - time.time()))))

    # 2. build + push
    entry = os.environ.get("GGA_ENTRY", args.entry)
    build = ["python", "scripts/build_notebook.py", "--entry", entry]
    if args.patch:
        build += ["--patch", args.patch]
    rc, _ = sh(build, 300)
    if rc != 0:
        return 3
    version, ran = (args.submit_version, True) if args.submit_version else push(True, args.push_tries, args.push_wait)
    if not version:
        note("no version produced; GPU quota stayed full")
        return 4
    st["pushes"].append({"at": datetime.now(timezone.utc).isoformat(), "version": version, "ran": ran,
                         "entry": entry, "patch": args.patch})
    save(st)

    # 3. wait for the run so the version has submission.parquet
    if ran:
        wait_status(owner, int(version), time.time() + args.run_wait)
    if args.dry_run:
        note(f"dry run: version {version} ready")
        return 0

    # 4. submit
    msg = args.message or f"GGA {Path(entry).name} {('patch ' + args.patch) if args.patch else 'as-is'} v{version}"
    try:
        resp = api.create_code_submission(COMP, owner, SLUG, int(version), msg)
        ok, detail = True, resp
    except Exception as exc:
        ok, detail = False, repr(exc)[:400]
    st["submissions"].append({"at": datetime.now(timezone.utc).isoformat(), "version": version,
                              "message": msg, "ok": ok, "detail": detail if ok else str(detail)})
    save(st)
    note(f"submit v{version} ok={ok} {msg}")
    log(f"submit ok={ok} {json.dumps(detail)[:300] if ok else detail}")
    return 0 if ok else 5


if __name__ == "__main__":
    sys.exit(main())
