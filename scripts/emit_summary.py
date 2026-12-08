#!/usr/bin/env python3
"""Write the header of a pipeline run summary (reliable committed read channel)."""
import os, sys, pathlib, datetime, subprocess

stage = sys.argv[1] if len(sys.argv) > 1 else "?"
tok = os.environ.get("KAGGLE_API_TOKEN", "")
lines = [
    f"# run {os.environ.get('GGA_RUN_ID','?')} stage={stage}",
    f"date={datetime.datetime.now(datetime.timezone.utc).isoformat()}",
    f"token_len={len(tok)} prefix={tok[:5]}",
]
pathlib.Path("reports").mkdir(exist_ok=True)
pathlib.Path("reports/summary.md").write_text("\n".join(lines) + "\n")
print("\n".join(lines))
