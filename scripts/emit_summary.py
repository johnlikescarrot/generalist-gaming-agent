#!/usr/bin/env python3
"""Write a compact, committed summary of a pipeline run (the reliable read channel)."""
import os, sys, pathlib, json, datetime

out = pathlib.Path("reports/summary.md")
out.parent.mkdir(parents=True, exist_ok=True)
stage = sys.argv[1] if len(sys.argv) > 1 else "?"
tok = os.environ.get("KAGGLE_API_TOKEN", "")
lines = [f"# run {os.environ.get('GGA_RUN_ID','?')} stage={stage}",
         f"date={datetime.datetime.utcnow().isoformat()}Z",
         f"token_len={len(tok)} token_prefix={tok[:5]}"]
out.write_text("\n".join(lines) + "\n")
print("\n".join(lines))
