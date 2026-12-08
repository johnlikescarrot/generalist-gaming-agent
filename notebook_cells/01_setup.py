# 1. Setup
import os
import sys
import time
from pathlib import Path

import numpy as np
from PIL import Image

root = Path("/kaggle/input")
harness = next(root.rglob("gga/protocol.py")).parents[1]
sys.path[:0] = [str(harness)]
os.environ.setdefault("GGA_ROOT", str(harness))
os.environ.setdefault("GGA_SEED", "0")

from gga.protocol import Action, Observation, ToolSpec  # noqa: E402,F401

print("harness:", harness)
print("kaggle_evaluation present:", (harness / "kaggle_evaluation").exists())
print("kit present:", (harness / "kit").exists())
print("assets:", sorted(p.name for p in (harness / "assets").iterdir()) if (harness / "assets").exists() else "n/a")
print("setup done at", time.strftime("%H:%M:%S"))
