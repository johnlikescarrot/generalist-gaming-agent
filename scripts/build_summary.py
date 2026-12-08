#!/usr/bin/env python3
"""Assemble a compact committed summary from stage logs."""
import pathlib, os

reports = pathlib.Path("reports")
parts = []
head = reports / "summary.md"
if head.exists():
    parts.append(head.read_text(errors="replace").split("\n\n## ")[0])
for t in sorted(reports.glob("stage_*.log")):
    txt = t.read_text(errors="replace")
    parts.append(f"\n\n## {t.name} ({len(txt)}B)\n" + txt[-40000:])
out = "\n".join(parts)
reports.mkdir(exist_ok=True)
(reports / "summary.md").write_text(out)
print(f"summary bytes={len(out)}")
