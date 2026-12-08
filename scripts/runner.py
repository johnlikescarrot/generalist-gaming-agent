#!/usr/bin/env python3
"""Stage runner: executes the command in pipeline/task.txt (whitelisted commands)."""
from __future__ import annotations

import pathlib
import shlex
import subprocess
import sys

ROOT = pathlib.Path(__file__).resolve().parent.parent


def main() -> int:
    argv = sys.argv[1:]
    task = " ".join(argv).strip()
    if not task or task == "none":
        p = ROOT / "pipeline" / "task.txt"
        task = p.read_text().strip() if p.exists() else ""
    if not task:
        print("no task")
        return 0
    parts = shlex.split(task)
    cmd = [sys.executable, str(ROOT / "scripts" / "research.py"), *parts]
    print("RUN:", " ".join(cmd), flush=True)
    return subprocess.run(cmd, cwd=ROOT).returncode


if __name__ == "__main__":
    raise SystemExit(main())
