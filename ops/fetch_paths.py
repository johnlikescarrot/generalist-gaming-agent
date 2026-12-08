#!/usr/bin/env python3
"""Download specific competition data paths (the data/list endpoint only shows
top-level prefixes, so we address files directly)."""
from __future__ import annotations
import sys, json
from pathlib import Path
sys.path.insert(0, str(Path(__file__).resolve().parent))
import kaggle_common as K

OUT = Path("competition_data/src")
WANT = sys.argv[1:] or [
    "gga/protocol.py", "gga/game.py", "gga/__init__.py", "gga/actions.py",
    "gga/perception.py", "kaggle_evaluation/gga/gga_inference_server.py",
    "kaggle_evaluation/gga/__init__.py", "README.md", "kit/README.md",
]
for name in WANT:
    dst = OUT / name
    if dst.exists() and dst.stat().st_size:
        print(f"have {name} {dst.stat().st_size}")
        continue
    try:
        raw = K.api_get(f"/competitions/data/download/{K.COMPETITION}/{name}", timeout=300)
    except Exception as e:
        print(f"FAIL {name}: {e}")
        continue
    dst.parent.mkdir(parents=True, exist_ok=True)
    dst.write_bytes(raw)
    print(f"OK {name} {len(raw)}B")
