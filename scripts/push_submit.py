#!/usr/bin/env python3
"""Push a variant notebook to Kaggle, wait for the run, submit that version, then
poll for the public score. GitHub Actions only.

Hard-won operational facts baked in here (each one cost a failed run):
  * The account allows at most 2 concurrent batch GPU kernels -> `Maximum batch
    GPU session count of 2 reached`. A push that hits this must be retried, not
    treated as a build error.
  * Code-competition submissions require BOTH `-f submission.parquet` and
    `-v <version>`: "Code competition submissions require both the output file
    name and the version label".
  * `kaggle kernels status <ref>` 404s until the kernel exists; the HTTP
    `/kernels/status` endpoint is the reliable version-agnostic probe.
  * This token is rate limited (429) very aggressively. Every network call goes
    through backoff, and the username is passed in, never guessed.
"""
from __future__ import annotations

import argparse
import json
import os
import re
import subprocess
import sys
import time
import urllib.error
import urllib.parse
import urllib.request
from datetime import datetime, timezone
from pathlib import Path

COMPETITION = "generalist-gaming-agent"
API = "https://www.kaggle.com/api/v1"
TOKEN = os.environ.get("KAGGLE_API_TOKEN", "").strip()
GPU_LIMIT = "Maximum batch GPU session count"


def now() -> str:
    return datetime.now(timezone.utc).isoformat()


def api(path: str, params: dict | None = None, timeout: int = 90):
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


def backoff(fn, tries: int = 10, base: float = 25.0, label: str = "call"):
    last = None
    for i in range(tries):
        try:
            return fn()
        except Exception as exc:  # noqa: BLE001
            last = exc
            code = getattr(exc, "code", None)
            wait = (base if code == 429 else base * 0.4) * (1.6 ** min(i, 4))
            print(f"  {label}: {exc} -> retry in {wait:.0f}s ({i + 1}/{tries})", flush=True)
            time.sleep(wait)
    raise RuntimeError(f"{label} failed: {last}")


def run(cmd: list[str], timeout: int = 900) -> tuple[int, str]:
    print("+ " + " ".join(cmd), flush=True)
    try:
        p = subprocess.run(cmd, capture_output=True, text=True, timeout=timeout)
    except subprocess.TimeoutExpired as exc:
        return 124, str(exc)
    out = (p.stdout or "") + (p.stderr or "")
    print(out[-4000:], flush=True)
    return p.returncode, out


def push_with_retry(directory: Path, max_wait_min: float = 150) -> tuple[bool, str, list]:
    """Push, retrying while the GPU session cap blocks us."""
    deadline = time.time() + max_wait_min * 60
    events = []
    attempt = 0
    while time.time() < deadline:
        attempt += 1
        rc, out = run(["kaggle", "kernels", "push", "-p", str(directory)], timeout=1800)
        events.append({"t": now(), "attempt": attempt, "rc": rc, "tail": out[-1200:]})
        if rc == 0 and GPU_LIMIT not in out:
            return True, out, events
        if GPU_LIMIT in out:
            print(f"  GPU session cap reached; waiting 5 min (attempt {attempt})", flush=True)
            time.sleep(300)
            continue
        if "429" in out or "Too Many Requests" in out:
            print("  rate limited on push; waiting 3 min", flush=True)
            time.sleep(180)
            continue
        return False, out, events
    return False, "timeout waiting for a free GPU session", events


def version_from_push(out: str) -> int:
    """`kaggle kernels push` prints 'Kernel version N successfully pushed.' -- the
    only reliable version source; the list API needs a param this token 429s on."""
    m = re.search(r"Kernel version (\d+) successfully pushed", out)
    return int(m.group(1)) if m else 0


def version_from_history(kid: str) -> int:
    """The public API masks currentVersionNumber for every kernel (version=None),
    so the CLI's own version history is the only reliable source."""
    for cmd in (["kaggle", "kernels", "history", kid, "--csv"],
                ["kaggle", "kernels", "history", kid]):
        rc, out = run(cmd, timeout=240)
        if rc != 0 or not out.strip():
            continue
        nums = [int(n) for n in re.findall(r"\bversion\s*[:=#]?\s*(\d+)", out, re.I)]
        nums += [int(n) for n in re.findall(r"^\s*(\d+)\s*,", out, re.M)]
        nums += [int(n) for n in re.findall(r"\bv(\d+)\b", out)]
        if nums:
            return max(nums)
    return 0


def version_of(kid: str, user: str) -> int:
    hist = version_from_history(kid)
    if hist:
        return hist
    slug = kid.split("/", 1)[-1]
    probes = [
        ("/kernels/status", {"username": user, "kernelslug": slug}),
        ("/kernels/list", {"user": user, "pageSize": 100}),
    ]
    for path, params in probes:
        try:
            data = backoff(lambda: api(path, params), tries=5, base=20, label=f"version {path}")
        except Exception as exc:  # noqa: BLE001
            print(f"  {path} failed: {exc}", flush=True)
            continue
        if isinstance(data, dict):
            for k in ("versionNumber", "currentVersionNumber", "latestVersion", "version"):
                if data.get(k):
                    return int(data[k])
            for k in ("versions",):
                if isinstance(data.get(k), list) and data[k]:
                    return int(data[k][0].get("versionNumber") or len(data[k]))
        if isinstance(data, list):
            for it in data:
                if (it.get("ref") or "").lower() == kid.lower():
                    for k in ("currentVersionNumber", "versionNumber", "latestVersion"):
                        if it.get(k):
                            return int(it[k])
    return 0


def status_of(kid: str, user: str) -> str:
    slug = kid.split("/", 1)[-1]
    try:
        data = backoff(lambda: api("/kernels/status", {"username": user, "kernelslug": slug}),
                       tries=4, base=15, label="status")
        return json.dumps(data)
    except Exception as exc:  # noqa: BLE001
        rc, out = run(["kaggle", "kernels", "status", kid], timeout=180)
        return out or str(exc)


def wait_complete(kid: str, user: str, wait_min: int) -> tuple[bool, str]:
    """A GGA run takes ~40-60 min: 32 games x 10 min of game time, plus startup."""
    deadline = time.time() + wait_min * 60
    last = ""
    while time.time() < deadline:
        last = status_of(kid, user)
        low = last.lower()
        if "complete" in low and "incomplete" not in low:
            return True, last
        if re.search(r'"(error|failed|cancelled)"', low) or "kernelworkerstatus.error" in low:
            return False, last
        print(f"... running, {int((deadline - time.time()) / 60)} min left", flush=True)
        time.sleep(240)  # a 40+ min run does not need 90 s polling
    return False, "timeout:\n" + last


PENDING_BLOCK = "pending submissions"


def submit_version(kid: str, version: int, message: str,
                   wait_min: float = 0.0) -> tuple[bool, str]:
    """Submit a kernel version, waiting out the team's pending-submission cap.

    Learned the hard way:
      * `-f submission.parquet` is mandatory or the CLI says "No file specified";
      * `-v` is mandatory for a code competition;
      * the server answers 400 with
        "Your team already has 2 pending submissions; please wait for one to
        finish scoring." -- a team may have at most 2 in flight, and a pending
        submission can sit for hours. That is a *quota* condition, not an error,
        so we poll for a free slot instead of failing.
    """
    if not version:
        return False, "no version number resolved; code competitions require -v"
    deadline = time.time() + wait_min * 60
    log_all: list[str] = []
    attempt = 0
    while True:
        attempt += 1
        cmd = ["kaggle", "competitions", "submit", "-c", COMPETITION, "-k", kid,
               "-v", str(version), "-f", "submission.parquet", "-m", message]
        rc, out = run(cmd, timeout=900)
        log_all.append(f"[attempt {attempt}] rc={rc} :: {out[-900:]}")
        low = out.lower()
        if rc == 0 and not re.search(r"\b(error|failed)\b", low[:800]):
            return True, out
        if PENDING_BLOCK in low:
            if time.time() >= deadline:
                return False, "waited out the deadline with 2 submissions still pending:\n" + \
                    "\n---\n".join(log_all[-3:])
            print("  2 pending submissions in flight; sleeping 10 min for a free slot", flush=True)
            time.sleep(600)
            continue
        if "429" in out or "rate limit" in low:
            if time.time() >= deadline:
                return False, "rate limited:\n" + "\n---\n".join(log_all[-3:])
            time.sleep(180)
            continue
        if "already" in low and "submit" in low:
            return True, out
        if "no file specified" in low:
            return False, "CLI requires -f (should not happen):\n" + out[-800:]
        if time.time() >= deadline:
            return False, "\n---\n".join(log_all[-4:])
        time.sleep(120)


def my_submissions() -> list[dict]:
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
    ap.add_argument("--user", required=True)
    ap.add_argument("--wait-min", type=int, default=110)
    ap.add_argument("--submit", action="store_true")
    ap.add_argument("--message", default="GGA variant")
    ap.add_argument("--skip-push", action="store_true")
    ap.add_argument("--score-wait-min", type=int, default=0)
    ap.add_argument("--push-wait-min", type=float, default=150)
    ap.add_argument("--submit-wait-min", type=float, default=0,
                    help="minutes to wait for a free pending-submission slot")
    ap.add_argument("--version", type=int, default=0,
                    help="force the kernel version to submit (skips resolution)")
    args = ap.parse_args()

    directory = Path(args.dir)
    meta = json.loads((directory / "kernel-metadata.json").read_text())
    kid, code_file = meta["id"], meta["code_file"]
    user = args.user
    print(f"kernel={kid} user={user} code_file={code_file}", flush=True)

    result = {"kernel": kid, "title": meta.get("title"), "dir": str(directory), "user": user,
              "started_utc": now(), "pushed": False, "completed": False,
              "submitted": False, "version": None, "events": []}

    if not args.skip_push:
        ok, out, events = push_with_retry(directory, args.push_wait_min)
        result["events"] = events
        result["pushed"] = ok
        result["push_tail"] = out[-3000:]
        (directory / "run_result.json").write_text(json.dumps(result, indent=2) + "\n")
        if not ok:
            print("PUSH FAILED", flush=True)
            return 1

    time.sleep(20)
    ok_run, status = wait_complete(kid, user, args.wait_min)
    result["completed"] = ok_run
    result["status_tail"] = status[-2000:]
    version = args.version or version_from_push(result.get("push_tail") or "")
    if not version and (directory / "version.txt").exists():
        version = int((directory / "version.txt").read_text().strip() or 0)
    if not version:
        version = version_of(kid, user)
    if version:
        (directory / "version.txt").write_text(str(version) + "\n")
    result["version"] = version
    print(f"completed={ok_run} version={version}", flush=True)

    if ok_run and args.submit:
        good, sub_out = submit_version(kid, version, args.message, args.submit_wait_min)
        result["submitted"] = good
        result["submit_tail"] = sub_out[-2500:]

    if args.score_wait_min:
        deadline = time.time() + args.score_wait_min * 60
        while time.time() < deadline:
            subs = my_submissions()
            mine = [s for s in subs if kid.split("/")[-1] in json.dumps(s)]
            if mine:
                result["submissions_seen"] = mine[:5]
                scored = [s for s in mine if str(s.get("publicScore") or s.get("score") or "").strip()
                          not in ("", "None")]
                if scored:
                    result["public_scores"] = scored[:5]
                    print("SCORES:", json.dumps(scored[:5]), flush=True)
                    break
            print("... waiting for a public score", flush=True)
            time.sleep(300)

    result["all_submissions"] = my_submissions()[:20]
    result["finished_utc"] = now()
    (directory / "run_result.json").write_text(json.dumps(result, indent=2, default=str) + "\n")
    print(json.dumps({k: result.get(k) for k in
                      ("kernel", "pushed", "completed", "submitted", "version")}, indent=2))
    return 0 if result["completed"] else 1


if __name__ == "__main__":
    sys.exit(main())
