#!/usr/bin/env python3
"""Flatten a notebook's cells into a readable text file (static inspection only)."""
import json, sys, pathlib
src, out = pathlib.Path(sys.argv[1]), pathlib.Path(sys.argv[2])
nb = json.loads(src.read_text())
parts = []
for i, c in enumerate(nb["cells"]):
    body = "".join(c["source"])
    parts.append(f"\n{'='*20} CELL {i} [{c['cell_type']}] {'='*20}\n{body}")
out.write_text("".join(parts))
print(f"{out} {out.stat().st_size} bytes, {len(nb['cells'])} cells")
