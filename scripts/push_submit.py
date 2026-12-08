#!/usr/bin/env python3
"""Push a variant notebook to Kaggle, wait for the run, then submit that version
to the competition. Runs inside GitHub Actions only.

Usage:
  python scripts/push_submit.py --dir submissions/v1 --wait-min 60 [--submit]
  python scripts/push_submit.py --dir submissions/v1 --status-only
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

COMPETITION = "generalist-gaming-agent"


def run(cmd: list[str], timeout: int = 600) -> tuple[int, str]:
    print("+ " + " ".join(cmd), flush=True)
    try:
        p = subprocess.run(cmd, capture_output=True, text=True, timeout=timeout)
    except subprocess.TimeoutExpired as exc:
        print(f"TIMEOUT: {exc}", flush=True)
        return 124, str(exc)
    out = (p.stdout or "") + (p.stderr or "")
    print(out[-6000:], flush=True)
    return p.returncode, out


def kernel_id(directory: Path) -> tuple[str, str]:
    meta = json.loads((directory / "kernel-metadata.json").read_text())
    return meta["id"], meta["code_file"]


def push(directory: Path) -> tuple[int, str]:
    return run(["kaggle", "kernels", "push", "-p", str(directory)], timeout=900)


def current_versions(kid: str) -> int:
    rc, out = run(["kaggle", "kernels", "list", "--mine", "--page-size", "100", "--csv"], timeout=300)
    for line in out.splitlines():
        parts = line.split(",")
        if parts and parts[0].strip() == kid:
            print("listing row:", line)
    # Fall back to status output parsing
    return 0


def wait_done(kid: str, wait_min: int) -> tuple[bool, str]:
    deadline = time.time() + wait_min * 60
    last = ""
    while time.time() < deadline:
        rc, out = run(["kaggle", "kernels", "status", kid], timeout=180)
        last = out
        low = out.lower()
        # "has status KERNEL_WORKER_STATUS.COMPLETE"
        if re.search(r"kernelworkerstatus\.complete\b", low):
            return True, out
        if re.search(r"kernelworkerstatus\.(error|failed|cancelled|queued|running)", low):
            if "error" in low or "failed" in low or "cancelled" in low:
                return False, out
        if re.search(r'"status"\s*:\s*"(complete)"', low):
            return True, out
        print("... not complete yet, sleeping 60s", flush=True)
        time.sleep(60)
    return False, "timeout waiting for kernel run:\n" + last


def version_of(kid: str) -> int:
    """kaggle kernels list --mine --csv includes totalVotes/lastRunTime but not version;
    use the status output which prints 'has status ... version N' in newer CLIs, else
    count runs by pushing (each push increments). We query the API for the version."""
    import urllib.request

    token = __import__("os").environ.get("KAGGLE_API_TOKEN", "").strip()
    url = f"https://www.kaggle.com/api/v1/kernels/list?user={kid.split('/')[0]}&pageSize=100&page=1"
    req = urllib.request.Request(url, headers={"Accept": "application/json",
                                               "Authorization": f"Bearer {token}"})
    try:
        with urllib.request.urlopen(req, timeout=60) as r:
            data = json.loads(r.read().decode("utf-8", "replace"))
        for it in data if isinstance(data, list) else data.get("kernels", []):
            if (it.get("ref") or "").lower() == kid.lower():
                for k in ("currentVersionNumber", "versionNumber", "latestVersion"):
                    if it.get(k):
                        return int(it[k])
    except Exception as exc:  # noqa: BLE001
        print(f"version probe failed: {exc}", flush=True)
    return 0


def submit(kid: str, version: int, message: str) -> tuple[bool, str]:
    base = ["kaggle", "competitions", "submit", "-c", COMPETITION, "-k", kid]
    forms = []
    if version:
        forms.append(base + ["-v", str(version), "-f", "submission.parquet", "-m", message])
    forms.append(base + ["-f", "submission.parquet", "-m", message])
    last = ""
    for cmd in forms:
        rc, out = run(cmd, timeout=600)
        last = out
        low = out.lower()
        if rc == 0 and "error" not in low[:1500] and "failed" not in low[:1500]:
            return True, out
    return False, last


def my_submissions() -> str:
    rc, out = run(["kaggle", "competitions", "submissions", COMPETITION, "--csv"], timeout=300)
    return out


def main() -> int:
    ap = argparse.ArgumentParser()
    ap.add_argument("--dir", required=True)
    ap.add_argument("--wait-min", type=int, default=90)
    ap.add_argument("--submit", action="store_true")
    ap.add_argument("--message", default="GGA variant")
    ap.add_argument("--status-only", action="store_true")
    ap.add_argument("--skip-push", action="store_true")
    args = ap.parse_args()

    directory = Path(args.dir)
    kid, code_file = kernel_id(directory)
    print(f"kernel: {kid}  code_file: {code_file}")

    if not (directory / code_file).exists():
        raise SystemExit(f"missing notebook {directory / code_file}")

    result = {
        "kernel": kid,
        "dir": str(directory),
        "started_utc": datetime.now(timezone.utc).isoformat(),
        "pushed": False,
        "completed": False,
        "submitted": False,
        "version": None,
    }

    if not args.skip_push and not args.status_only:
        rc, out = push(directory)
        result["push_rc"] = rc
        result["pushed"] = rc == 0
        result["push_tail"] = out[-3000:]
        if rc != 0:
            (directory / "push_submit_result.json").write_text(json.dumps(result, indent=2) + "\n")
            print("PUSH FAILED")
            print(json.dumps(result, indent=2)[:3000])
            return 1

    ok, status = wait_done(kid, args.wait_min)
    result["completed"] = ok
    result["status_tail"] = status[-3000:]
    version = version_of(kid)
    result["version"] = version
    print(f"done={ok} version={version}", flush=True)

    if ok and args.submit:
        good, sub_out = submit(kid, version, args.message)
        result["submitted"] = good
        result["submit_tail"] = sub_out[-3000:]

    result["finished_utc"] = datetime.now(timezone.utc).isoformat()
    result["my_submissions_csv"] = my_submissions()[-8000:]
    (directory / "push_submit_result.json").write_text(json.dumps(result, indent=2) + "\n")
    print(json.dumps({k: result[k] for k in ("kernel", "pushed", "completed", "submitted", "version")},
                     indent=2))
    return 0 if (result["completed"] and (result["submitted"] or not args.submit)) else 1


if __name__ == "__main__":
    sys.exit(main())
