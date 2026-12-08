#!/usr/bin/env python3
"""Probe Kaggle API endpoints for listing competition kernels and reading scores."""
import json
import os
import subprocess
import urllib.request
from pathlib import Path

TOKEN = os.environ.get("KAGGLE_API_TOKEN", "").strip()
API = "https://www.kaggle.com/api/v1"
OUT = Path("collection")


def get(path):
    req = urllib.request.Request(API + path, headers={"Accept": "application/json"})
    req.add_header("Authorization", f"Bearer {TOKEN}")
    try:
        with urllib.request.urlopen(req, timeout=60) as r:
            return r.status, r.read()[:4000].decode("utf-8", "replace")
    except urllib.error.HTTPError as e:
        return e.code, e.read()[:1500].decode("utf-8", "replace")
    except Exception as e:
        return -1, repr(e)


def cli(args, timeout=180):
    try:
        p = subprocess.run(["kaggle"] + args, capture_output=True, text=True, timeout=timeout)
        return p.returncode, ((p.stdout or "") + (p.stderr or ""))[:6000]
    except Exception as e:
        return -1, repr(e)


paths = [
    "/kernels/list?competition=generalist-gaming-agent&sort_by=scoreDescending&page=1&page_size=5",
    "/kernels/list?competition=generalist-gaming-agent&sortBy=scoreDescending&pageSize=5",
    "/kernels/list?competitionId=165501&sortBy=scoreDescending&pageSize=5",
    "/competitions/list",
    "/kernel/list?competition=generalist-gaming-agent",
    "/kernels/output/ozertuu/gga-agent-0-429",
    "/kernels/pull/ozertuu/gga-agent-0-429",
]
lines = []
for p in paths:
    status, body = get(p)
    lines.append(f"### GET {p}\nstatus={status}\n{body}\n")

for args in (
    ["kernels", "list", "--competition", "generalist-gaming-agent", "--sort-by", "scoreDescending", "--page-size", "10"],
    ["kernels", "list", "--competition", "generalist-gaming-agent", "--sort-by", "scoreDescending", "--page-size", "10", "--csv"],
    ["kernels", "list", "--competition", "generalist-gaming-agent", "--page-size", "10", "-v"],
    ["kernels", "files", "ozertuu/gga-agent-0-429"],
    ["kernels", "status", "ozertuu/gga-agent-0-429"],
):
    rc, out = cli(args)
    lines.append(f"### CLI {' '.join(args)}\nrc={rc}\n{out}\n")

OUT.mkdir(exist_ok=True)
(OUT / "probe.txt").write_text("\n".join(lines))
print("wrote", OUT / "probe.txt")
