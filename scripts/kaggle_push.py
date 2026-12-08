#!/usr/bin/env python3
"""Push a kernel directory to Kaggle using the official CLI (multipart-correct).

  python3 scripts/kaggle_push.py <kernel_dir> [--wait MIN] [--submit] [--message M]
  python3 scripts/kaggle_push.py --submit-only <ref> <version> [--message M]
  python3 scripts/kaggle_push.py --status <ref>
"""
from __future__ import annotations

import json
import os
import pathlib
import re
import subprocess
import sys
import time


def setup() -> str:
    home = pathlib.Path.home()
    (home / ".kaggle").mkdir(parents=True, exist_ok=True)
    tok = os.environ.get("KAGGLE_API_TOKEN", "")
    kf = home / ".kaggle" / "kaggle.json"
    kf.write_text(json.dumps({"username": os.environ.get("KAGGLE_USERNAME_HINT", "sonnguyen10"),
                              "key": tok}))
    kf.chmod(0o600)
    os.environ.setdefault("KAGGLE_USERNAME", "sonnguyen10")
    os.environ.setdefault("KAGGLE_KEY", tok)
    return tok


def cli(args: list[str], timeout: int = 900) -> subprocess.CompletedProcess:
    r = subprocess.run([sys.executable, "-m", "kaggle", *args], capture_output=True,
                       text=True, timeout=timeout)
    out = (r.stdout or "") + (("\nSTDERR: " + r.stderr) if r.stderr else "")
    print(out[-3000:])
    return r


def push(kdir: pathlib.Path, retries: int = 8, delay: int = 120) -> int | None:
    """Push, retrying while the account's GPU batch-session slots are busy.

    Kaggle allows 2 concurrent batch GPU sessions per account; parallel agents
    share this account, so a push can be refused for a while.
    """
    for attempt in range(1, retries + 1):
        r = cli(["kernels", "push", "-p", str(kdir)])
        blob = (r.stdout or "") + (r.stderr or "")
        m = re.search(r"version (\d+)", blob)
        if m:
            return int(m.group(1))
        busy = re.search(r"Maximum batch GPU session count", blob)
        if busy and attempt < retries:
            print(f"  GPU slots busy (attempt {attempt}/{retries}); "
                  f"sleeping {delay}s", flush=True)
            time.sleep(delay)
            continue
        return None
    return None


def status(ref: str) -> str:
    r = cli(["kernels", "status", ref])
    return ((r.stdout or "") + (r.stderr or "")).strip()


def submit(ref: str, version: int, message: str) -> bool:
    r = cli(["competitions", "submit", "-c", "generalist-gaming-agent",
             "-k", f"{ref}/{version}", "-m", message])
    return r.returncode == 0


def main() -> int:
    setup()
    args = sys.argv[1:]
    if args and args[0] == "--submit-only":
        ref, ver = args[1], args[2]
        msg = args[4] if len(args) > 4 and args[3] == "--message" else "A65 Cognita"
        ok = submit(ref, int(ver), msg)
        print("SUBMIT OK" if ok else "SUBMIT FAILED")
        return 0 if ok else 1
    if args and args[0] == "--status":
        print(status(args[1]))
        return 0

    kdir = pathlib.Path(args[0] if args else "submissions/a65-cognita")
    wait_min = 0
    do_submit = "--submit" in args
    message = "A65 Cognita v1"
    for i, a in enumerate(args):
        if a == "--wait" and i + 1 < len(args):
            wait_min = int(args[i + 1])
        if a == "--message" and i + 1 < len(args):
            message = args[i + 1]

    ver = push(kdir)
    meta = json.loads((kdir / "kernel-metadata.json").read_text())
    ref = meta["id"]
    print(f"PUSHED {ref} version={ver}")
    if wait_min and ver:
        deadline = time.time() + wait_min * 60
        while time.time() < deadline:
            st = status(f"{ref}/{ver}")
            print(f"[{int(time.time()-(deadline-wait_min*60))}s] {st[:200]}")
            low = st.lower()
            if "complete" in low or "error" in low or "fail" in low:
                break
            time.sleep(45)
    if do_submit and ver:
        ok = submit(ref, ver, message)
        print("SUBMIT OK" if ok else "SUBMIT FAILED")
        return 0 if ok else 1
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
