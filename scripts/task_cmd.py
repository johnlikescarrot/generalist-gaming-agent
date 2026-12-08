#!/usr/bin/env python3
"""Task printer: reads pipeline/task.txt and prints the shell command to run.

Keeping the command in one place lets us change the task with a one-line commit.
"""
from __future__ import annotations

import pathlib
import shlex
import sys

ROOT = pathlib.Path(__file__).resolve().parent.parent


def main() -> int:
    p = ROOT / "pipeline" / "task.txt"
    task = p.read_text().strip() if p.exists() else ""
    if not task:
        print("python3 -c \"print('no task')\"")
        return 0
    parts = shlex.split(task)
    print("python3", "scripts/research.py", *parts)
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
