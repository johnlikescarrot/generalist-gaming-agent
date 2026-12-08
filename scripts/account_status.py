#!/usr/bin/env python3
"""Report the account's kernels, running sessions and competition submissions;
optionally cancel/deactivate running kernels so a new GPU push fits.

Reads the Kaggle CLI output (the JSON API lacks a few of these endpoints) and
writes collection/account_status.md + .json for the agent to read from git.
"""
import argparse
import json
import os
import re
import subprocess
import sys
import time
import urllib.error
import urllib.request
from pathlib import Path

TOKEN = os.environ.get("KAGGLE_API_TOKEN", "").strip()
API = "https://www.kaggle.com/api/v1"
OUT = Path(os.environ.get("STATUS_DIR", "collection"))


def log(*a):
    print(*a, flush=True)


def cli(args, timeout=300):
    try:
        p = subprocess.run(["kaggle"] + args, capture_output=True, text=True, timeout=timeout,
                           errors="replace")
    except subprocess.TimeoutExpired:
        return 124, "timeout"
    return p.returncode, (p.stdout or "") + (p.stderr or "")


def api(path, tries=6, base=6):
    for i in range(tries):
        req = urllib.request.Request(API + path, headers={"Accept": "application/json"})
        if TOKEN:
            req.add_header("Authorization", f"Bearer {TOKEN}")
        try:
            with urllib.request.urlopen(req, timeout=90) as r:
                return r.status, json.loads(r.read().decode("utf-8", "replace"))
        except urllib.error.HTTPError as e:
            if e.code in (429, 500, 502, 503, 504):
                time.sleep(min(60, base * 2 ** i))
                continue
            return e.code, e.read()[:800].decode("utf-8", "replace")
        except Exception as e:
            return -1, repr(e)
    return 429, "retries exhausted"


def parse_table(out):
    lines = [l for l in out.splitlines() if l.strip()]
    if not lines:
        return []
    header = re.split(r"\s{2,}", lines[0].strip())
    rows = []
    for l in lines[1:]:
        if l.startswith("-"):
            continue
        # kaggle prints fixed-width columns separated by 2+ spaces
        parts = re.split(r"\s{2,}", l.strip())
        if len(parts) >= 2:
            rows.append(dict(zip(header, parts)))
    return rows


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--user", default="")
    ap.add_argument("--cancel", default="", help="comma separated kernel refs to cancel")
    ap.add_argument("--list-mine", action="store_true")
    args = ap.parse_args()
    OUT.mkdir(parents=True, exist_ok=True)

    rc, out = cli(["config", "view"])
    m = re.search(r"username:\s*(\S+)", out)
    user = args.user or (m.group(1) if m else "")
    log(f"user={user}")

    report = {"user": user, "generated": time.strftime("%Y-%m-%dT%H:%M:%SZ", time.gmtime())}

    rc, out = cli(["kernels", "list", "--user", user, "--page-size", "100", "--sort-by", "dateRun"])
    report["kernels_raw"] = out[-6000:]
    report["kernels"] = parse_table(out)

    rc, out = cli(["competitions", "submissions", "generalist-gaming-agent"])
    report["submissions_raw"] = out[-6000:]
    report["submissions"] = parse_table(out)

    s, board = api("/competitions/submissions/list/generalist-gaming-agent")
    report["submissions_api"] = board if isinstance(board, (list, dict)) else str(board)

    if args.cancel:
        cancelled = {}
        for ref in [r.strip() for r in args.cancel.split(",") if r.strip()]:
            rc, out = cli(["kernels", "delete", ref, "-y"])
            if rc != 0:
                rc, out = cli(["kernels", "status", ref])
            cancelled[ref] = {"rc": rc, "out": out[-600:]}
        report["cancelled"] = cancelled

    (OUT / "account_status.json").write_text(json.dumps(report, indent=1))

    md = [f"# Account status ({report['generated']})", "",
          f"user: `{user}`", "", "## Kernels", "```", (report["kernels_raw"] or "")[-4000:], "```", "",
          "## Submissions", "```", (report["submissions_raw"] or "")[-4000:], "```", ""]
    (OUT / "account_status.md").write_text("\n".join(md))
    log("\n".join(md)[:8000])
    return 0


if __name__ == "__main__":
    sys.exit(main())
