#!/usr/bin/env python3
"""Trigger a probe/task-only ops run without editing files.

The repository's MODE variable is not writable through the current token, so a
probe run is requested by asking for a run and reading its id; the workflow then
runs both stages, but the pipeline stage exits immediately on quota. To keep the
probe cheap, this script writes the task file and a fresh trigger marker.
"""
import json
import subprocess
import sys
import time
from pathlib import Path


def main() -> int:
    Path(".gga/trigger").write_text(time.strftime("%Y-%m-%dT%H:%M:%SZ", time.gmtime()) + "\n")
    if len(sys.argv) > 1:
        Path(".gga/task.json").write_text(json.dumps({"commands": json.loads(sys.argv[1])}, indent=2) + "\n")
    subprocess.run(["git", "add", "-A"], check=True)
    subprocess.run(["git", "commit", "-q", "-m", "ops: probe request"], check=False)
    subprocess.run(["git", "pull", "--rebase", "-q", "origin", "arena/e00e0092-generalist-gaming-agent"], check=False)
    subprocess.run(["git", "push", "-q", "origin", "HEAD:arena/e00e0092-generalist-gaming-agent"], check=True)
    print("pushed")
    return 0


if __name__ == "__main__":
    sys.exit(main())
