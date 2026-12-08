#!/usr/bin/env python3
"""Render the submission ledger from .gga/state.json (run by the ops workflow)."""
import json
from datetime import datetime, timezone
from pathlib import Path

state = Path(".gga/state.json")
out = Path("SUBMISSIONS.md")
rows = []
if state.exists():
    for run in json.loads(state.read_text()).get("runs", []):
        submit = run.get("submit") or {}
        rows.append(
            f"| {submit.get('rc') == 0 and 'submitted' or (run.get('final_status') or 'push-failed')} "
            f"| `{run.get('ref')}` "
            f"| v{run.get('version', '?')} "
            f"| {run.get('pushed_at', '')} "
            f"| {(run.get('message') or '')[:60]} |"
        )
rows = rows[-25:]
Path("research").mkdir(exist_ok=True)
Path("research/submission_rows.md").write_text(
    "| result | kernel | version | pushed (UTC) | message |\n|---|---|---|---|---|\n" + "\n".join(rows) + "\n"
)
print("wrote research/submission_rows.md with", len(rows), "rows")
