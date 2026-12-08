#!/usr/bin/env python3
"""Resolve a GGA job request from the workflow event and emit GITHUB_ENV lines."""
import json
import os
import subprocess
import sys
from pathlib import Path

env = {}


def emit():
    with open(os.environ["GITHUB_ENV"], "a", encoding="utf-8") as fh:
        for k, v in env.items():
            fh.write(f"{k}={v}\n")


if os.environ.get("GITHUB_EVENT_NAME") == "workflow_dispatch":
    inp = json.loads(os.environ.get("INPUTS_JSON") or "{}")
    env = {
        "MODE": inp.get("mode") or "collect",
        "ARGS": inp.get("args") or "",
        "SCRIPT": inp.get("script") or "",
        "SHELL_CMD": inp.get("shell_cmd") or "",
        "REQ_ID": "dispatch-" + os.environ.get("GITHUB_RUN_ID", "0"),
        "REQ_FILE": "",
    }
    emit()
    sys.exit(0)

sha = os.environ["GITHUB_SHA"]
out = subprocess.run(["git", "show", "--name-only", "--pretty=format:", sha, "--", "jobs/pending"],
                     capture_output=True, text=True).stdout
files = [f.strip() for f in out.splitlines() if f.strip().endswith(".json")]
env = {"REQ_ID": "", "REQ_FILE": ""}
if files:
    req = files[-1]
    print("request file:", req)
    try:
        data = json.loads(Path(req).read_text())
    except Exception as exc:
        print("bad request file:", exc)
        data = {}
    env.update({
        "MODE": str(data.get("mode") or "collect"),
        "ARGS": str(data.get("args") or ""),
        "SCRIPT": str(data.get("script") or ""),
        "SHELL_CMD": str(data.get("shell_cmd") or ""),
        "REQ_ID": str(data.get("id") or Path(req).stem),
        "REQ_FILE": req,
    })
else:
    print("no request file in push")
emit()
