#!/usr/bin/env python3
"""Small Kaggle helper for GitHub Actions tasks (auth via KAGGLE_API_TOKEN)."""
from __future__ import annotations

import json
import os
import subprocess
import sys
from pathlib import Path

COMP = "generalist-gaming-agent"


def token() -> str:
    tok = os.environ.get("KAGGLE_API_TOKEN", "").strip()
    if not tok:
        raise SystemExit("KAGGLE_API_TOKEN not set")
    return tok


def api():
    from kaggle.api.kaggle_api_extended import KaggleApi

    a = KaggleApi()
    a.authenticate()
    return a


def run(args, check=False, capture=True):
    r = subprocess.run(args, text=True, capture_output=capture)
    out = (r.stdout or "") + (r.stderr or "")
    if check and r.returncode:
        raise SystemExit(f"FAILED {args}\n{out}")
    return r.returncode, out


def whoami() -> str:
    k = api()
    for key in ("username",):
        v = k.get_config_value(key)
        if v:
            return v
    return ""


def main():
    cmd = sys.argv[1] if len(sys.argv) > 1 else "whoami"
    args = sys.argv[2:]
    if cmd == "whoami":
        print("username:", whoami())
        print("token_len:", len(token()))
        k = api()
        limits = k.competition_get_submission_limits(COMP)
        print("submissions today:", limits.num_today, "remaining:", limits.num_allowed_now,
              "total:", limits.num_total, "limited_by_total:", limits.limited_by_total)
    elif cmd == "push":
        folder = args[0]
        rc, out = run(["kaggle", "kernels", "push", "-p", folder, "--accelerator", "NvidiaRtxPro6000"])
        print(out)
        raise SystemExit(rc)
    elif cmd == "status":
        rc, out = run(["kaggle", "kernels", "status", args[0]])
        print(out)
    elif cmd == "logs":
        rc, out = run(["kaggle", "kernels", "logs", args[0]])
        print(out[-20000:])
    elif cmd == "output":
        rc, out = run(["kaggle", "kernels", "output", args[0], "-p", args[1]])
        print(out)
    elif cmd == "submit":
        ref, version, msg = args[0], args[1], (args[2] if len(args) > 2 else "auto")
        rc, out = run(["kaggle", "competitions", "submit", "-c", COMP, "-k", ref, "-v", version,
                       "-f", "submission.parquet", "-m", msg])
        print(out)
        raise SystemExit(rc)
    elif cmd == "submissions":
        rc, out = run(["kaggle", "competitions", "submissions", "-c", COMP, "--csv"])
        print(out)
    elif cmd == "listmine":
        rc, out = run(["kaggle", "kernels", "list", "--mine", "--page-size", "100", "--csv"])
        print(out)
    else:
        raise SystemExit(f"unknown command {cmd}")


if __name__ == "__main__":
    main()
