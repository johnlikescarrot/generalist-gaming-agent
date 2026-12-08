#!/usr/bin/env python3
"""Stage dispatcher for the GGA pipeline.

Reads a stage name from argv[1] and runs the matching script in scripts/.
All output goes to stdout, which the workflow tees into reports/.
"""
import os
import subprocess
import sys
import pathlib

ROOT = pathlib.Path(__file__).resolve().parent.parent
TOKEN = os.environ.get("KAGGLE_API_TOKEN", "")

STAGES = {
    "recon": "kaggle_client.py recon",
    "list": "kaggle_client.py list",
    "harvest": "harvest.py",
    "analyze": "analyze_entries.py",
    "probe_submit": "kaggle_client.py probe_submit",
    "push_kernel": "kaggle_client.py push_kernel",
    "submit": "kaggle_client.py submit",
    "status": "kaggle_client.py status",
}


def main() -> int:
    stage = sys.argv[1] if len(sys.argv) > 1 else "none"
    stage = stage.strip() or "none"
    if stage == "none":
        print("no stage requested (pipeline/task.txt empty or missing)")
        return 0
    cmd = STAGES.get(stage)
    if cmd is None:
        print(f"unknown stage: {stage!r}; known: {sorted(STAGES)}")
        return 2
    script, *args = cmd.split()
    full = [sys.executable, str(ROOT / "scripts" / script), *args]
    print("RUN:", " ".join(full), flush=True)
    proc = subprocess.run(full, cwd=ROOT, env=os.environ.copy())
    return proc.returncode


if __name__ == "__main__":
    sys.exit(main())
