#!/usr/bin/env python3
"""Push a variant notebook to Kaggle, wait for the run, submit it, then poll the
submission for its public score. Runs inside GitHub Actions.

Rate-limit aware: every Kaggle call goes through a backoff wrapper.

Usage:
  python scripts/push_submit.py --dir submissions/v1 --wait-min 180 --submit
"""
from __future__ import annotations

import argparse
import base64
import json
import os
import re
import subprocess
import sys
import time
import urllib.error
import urllib.request
from datetime import datetime, timezone
from pathlib import Path

COMPETITION = "generalist-gaming-agent"
API = "https://www.kaggle.com/api/v1"
TOKEN = os.environ.get("KAGGLE_API_TOKEN", "").strip()


def now() -> str:
    return datetime.now(timezone.utc).isoformat()


def api(path: str, params: dict | None = None, timeout: int = 90):
    import urllib.parse
    url = API + path
    if params:
        url += "?" + urllib.parse.urlencode(params)
    req = urllib.request.Request(url, headers={
        "Accept": "application/json",
        "Authorization": f"Bearer {TOKEN}",
        "User-Agent": "kaggle-api",
    })
    with urllib.request.urlopen(req, timeout=timeout) as r:
        return json.loads(r.read().decode("utf-8", "replace"))


def backoff(fn, tries: int = 12, base: float = 30.0, label: str = "call"):
    last = None
    for i in range(tries):
        try:
            return fn()
        except Exception as exc:  # noqa: BLE001
            last = exc
            code = getattr(exc, "code", None)
            wait = base if code == 429 else base * 0.5
            wait *= (1.6 ** min(i, 4))
            print(f"  {label}: {exc} -> retry in {wait:.0f}s ({i + 1}/{tries})", flush=True)
            time.sleep(wait)
    raise RuntimeError(f"{label} failed: {last}")


def run(cmd: list[str], timeout: int = 600) -> tuple[int, str]:
    print("+ " + " ".join(cmd), flush=True)
    try:
        p = subprocess.run(cmd, capture_output=True, text=True, timeout=timeout)
    except subprocess.TimeoutExpired as exc:
        print(f"TIMEOUT {exc}", flush=True)
        return 124, str(exc)
    out = (p.stdout or "") + (p.stderr or "")
    print(out[-5000:], flush=True)
    return p.returncode, out


def meta_of(directory: Path) -> dict:
    return json.loads((directory / "kernel-metadata.json").read_text())


def push(directory: Path) -> tuple[int, str]:
    rc, out = run(["kaggle", "kernels", "push", "-p", str(directory)], timeout=1800)
    if rc != 0 and "429" in out:
        time.sleep(120)
        rc, out = run(["kaggle", "kernels", "push", "-p", str(directory)], timeout=1800)
    return rc, out


def kernel_status(kid: str) -> str:
    try:
        data = backoff(lambda: api("/kernels/status", {"kernel": kid}), tries=6, base=20,
                       label="status")
        return json.dumps(data)
    except Exception as exc:  # noqa: BLE001
        print(f"status api failed ({exc}); falling back to CLI", flush=True)
        rc, out = run(["kaggle", "kernels", "status", kid], timeout=180)
        return out


def wait_done(kid: str, wait_min: int) -> tuple[bool, str]:
    deadline = time.time() + wait_min * 60
    last = ""
    while time.time() < deadline:
        last = kernel_status(kid)
        low = last.lower()
        if '"complete"' in low or "kernelworkerstatus.complete" in low:
            return True, last
        if any(w in low for w in ('"error"', '"failed"', '"cancelled"')):
            return False, last
        print(f"... running ({int((deadline - time.time()) / 60)} min left)", flush=True)
        time.sleep(90)
    return False, "timeout:\n" + last


def version_of(kid: str) -> int:
    user = kid.split("/")[0]
    try:
        items = backoff(lambda: api("/kernels/list", {"user": user, "pageSize": 100}),
                        tries=6, base=20, label="klist")
    except Exception as exc:  # noqa: BLE001
        print(f"version probe failed: {exc}", flush=True)
        return 0
    if isinstance(items, dict):
        items = items.get("kernels", [])
    for it in items or []:
        if (it.get("ref") or "").lower() == kid.lower():
            for k in ("currentVersionNumber", "versionNumber", "latestVersion"):
                if it.get(k):
                    return int(it[k])
    return 0


def submit(kid: str, version: int, message: str) -> tuple[bool, str]:
    base_cmd = ["kaggle", "competitions", "submit", "-c", COMPETITION, "-k", kid]
    forms = []
    if version:
        forms.append(base_cmd + ["-v", str(version), "-f", "submission.parquet", "-m", message])
    forms.append(base_cmd + ["-f", "submission.parquet", "-m", message])
    last = ""
    for cmd in forms:
        for attempt in range(4):
            rc, out = run(cmd, timeout=900)
            last = out
            if rc == 0 and not re.search(r"\b(error|failed|429)\b", out[:1200], re.I):
                return True, out
            if "429" in out or "rate limit" in out.lower():
                time.sleep(120)
                continue
            break
    return False, last


def submissions() -> list[dict]:
    try:
        data = backoff(lambda: api(f"/competitions/submissions/list/{COMPETITION}"),
                       tries=6, base=25, label="mysubs")
    except Exception as exc:  # noqa: BLE001
        print(f"submissions list failed: {exc}", flush=True)
        return []
    if isinstance(data, dict):
        data = data.get("submissions") or data.get("items") or []
    return data or []


def main() -> int:
    ap = argparse.ArgumentParser()
    ap.add_argument("--dir", required=True)
    ap.add_argument("--wait-min", type=int, default=180)
    ap.add_argument("--submit", action="store_true")
    ap.add_argument("--message", default="GGA variant")
    ap.add_argument("--skip-push", action="store_true")
    ap.add_argument("--score-wait-min", type=int, default=0)
    args = ap.parse_args()

    directory = Path(args.dir)
    meta = meta_of(directory)
    kid, code_file = meta["id"], meta["code_file"]
    print(f"kernel={kid} code_file={code_file}")

    result = {"kernel": kid, "title": meta.get("title"), "dir": str(directory),
              "started_utc": now(), "pushed": False, "completed": False,
              "submitted": False, "version": None}

    if not args.skip_push:
        rc, out = push(directory)
        result["push_rc"] = rc
        result["pushed"] = rc == 0
        result["push_tail"] = out[-4000:]
        if rc != 0:
            (directory / "run_result.json").write_text(json.dumps(result, indent=2) + "\n")
            print("PUSH FAILED", flush=True)
            return 1

    ok, status = wait_done(kid, args.wait_min)
    result["completed"] = ok
    result["status_tail"] = status[-2000:]
    version = version_of(kid) or 1
    result["version"] = version
    print(f"completed={ok} version={version}", flush=True)

    if ok and args.submit:
        for attempt in range(3):
            good, sub_out = submit(kid, version, args.message)
            result["submitted"] = good
            result["submit_tail"] = sub_out[-3000:]
            if good:
                break
            time.sleep(90)

    if args.score_wait_min:
        deadline = time.time() + args.score_wait_min * 60
        while time.time() < deadline:
            subs = submissions()
            mine = [s for s in subs if (s.get("kernelRef") or s.get("ref") or "") == kid]
            if mine:
                result["submissions_seen"] = mine[:5]
                scored = [s for s in mine if s.get("publicScore") or s.get("score")]
                if scored:
                    result["public_scores"] = [
                        {"version": s.get("kernelVersion"), "score": s.get("publicScore") or s.get("score"),
                         "date": s.get("date"), "status": s.get("status")}
                        for s in mine
                    ]
                    print("scores:", result["public_scores"], flush=True)
                    break
            print("... waiting for a public score", flush=True)
            time.sleep(300)

    result["all_submissions"] = submissions()[:20]
    result["finished_utc"] = now()
    (directory / "run_result.json").write_text(json.dumps(result, indent=2, default=str) + "\n")
    print(json.dumps({k: result.get(k) for k in
                      ("kernel", "pushed", "completed", "submitted", "version",
                       "public_scores")}, indent=2, default=str))
    return 0 if result["completed"] else 1


if __name__ == "__main__":
    sys.exit(main())
