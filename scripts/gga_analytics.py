#!/usr/bin/env python3
"""A minimal GGA kernel that answers questions about the competition harness.

Pushed as ``sonnguyen10/gga-hpa-analytics``; its run log is fetched back into
``reports/``. Each question is a small block below; run it by writing
``requests/analytics.json``.

Questions answered (all local, no score needed):

1. **Repeatability.** ``submission.parquet`` written by the non-rerun run holds
   the placeholder the docs mention. Its schema tells us what the scored file
   looks like, and whether a submission can be produced without the gateway.
2. **Sample games.** ``games.json`` in the competition data: names, genres,
   time limits, and which of the 32 games the four sample ones are.
3. **Harness API.** ``gga/protocol.py``: the exact Observation/Action fields, the
   `sequence` schema, key names, and the refusal reasons.
4. **Local run.** One sample game for 60 s with the plain baseline agent, to
   confirm the harness runs headless in the kernel image and to see the per-step
   timing the gateway enforces.
"""
from __future__ import annotations

import io
import json
import os
import subprocess
import sys
import time
import traceback
from pathlib import Path

OUT = Path("/kaggle/working/analytics")
OUT.mkdir(parents=True, exist_ok=True)


def dump(name: str, obj) -> None:
    text = obj if isinstance(obj, str) else json.dumps(obj, indent=1, default=str)
    (OUT / name).write_text(text)
    print(f"\n===== {name} =====\n{text[:20000]}", flush=True)


def gpu_report() -> dict:
    """What the kernel was actually given: the allocation, not the settings."""
    import subprocess
    out = {}
    for cmd in (["nvidia-smi"], ["nvidia-smi", "-L"], ["printenv"], ["python", "-c",
                "import torch;print(torch.__version__, torch.cuda.is_available(), torch.cuda.device_count())"]):
        try:
            cp = subprocess.run(cmd, capture_output=True, text=True, timeout=60)
            out[" ".join(cmd[:2])] = (cp.stdout or cp.stderr)[:4000]
        except Exception as e:
            out[" ".join(cmd[:2])] = f"error {e!r}"
    return out


def main() -> None:
    dump("gpu_report", gpu_report())
    root = Path("/kaggle/input")
    print("input tree (2 levels):", flush=True)
    for p in sorted(root.glob("*/*"))[:60]:
        print("  ", p)

    # ---- 1. harness sources -------------------------------------------------
    proto = next(root.rglob("gga/protocol.py"), None)
    games = next(root.rglob("gga/../games.json"), None) or next(root.rglob("games.json"), None)
    if proto:
        dump("protocol.py", proto.read_text())
        dump("harness_files", [str(p) for p in sorted(proto.parent.rglob("*")) if p.is_file()][:200])
    if games:
        dump("games.json", games.read_text()[:60000])

    server = next(root.rglob("gga_inference_server.py"), None)
    if server:
        dump("gga_inference_server.py", server.read_text())

    # ---- 2. assets / sample games ------------------------------------------
    assets = next(root.rglob("assets.sha256"), None)
    if assets:
        dump("assets.sha256", assets.read_text()[:20000])
    for g in sorted(root.glob("*/assets/*"))[:40]:
        print("asset:", g, flush=True)

    # ---- 3. run one sample game locally ------------------------------------
    if proto:
        harness = proto.parent.parent
        sys.path.insert(0, str(harness))
        agent = Path("/kaggle/working/local_agent.py")
        agent.write_text(
            "from gga.protocol import Action\n"
            "class Agent:\n"
            "    def __init__(self):\n"
            "        self.n = 0\n"
            "    def step(self, obs, tools):\n"
            "        self.n += 1\n"
            "        if self.n % 25 == 1:\n"
            "            print('step', self.n, 'elapsed', getattr(obs, 'elapsed_s', None),\n"
            "                  'frames', len(getattr(obs, 'frames', []) or []), flush=True)\n"
            "        return Action(tool='skip', params={})\n"
        )
        env = dict(os.environ, GGA_HEADLESS="1", PYTHONPATH=str(harness))
        cmd = [sys.executable, "-m", "gga.game", "--game", "off_line", "--agent", str(agent), "--minutes", "1"]
        cp = subprocess.run(cmd, capture_output=True, text=True, env=env, cwd=str(harness), timeout=600)
        dump("local_run", {"cmd": cmd, "rc": cp.returncode, "out": cp.stdout[-20000:], "err": cp.stderr[-8000:]})

    # ---- 4. what does the placeholder submission.parquet contain ------------
    try:
        import pandas as pd
        df = pd.read_parquet("/kaggle/working/submission.parquet")
        dump("placeholder_parquet", {"columns": list(df.columns), "dtypes": str(df.dtypes),
                                    "rows": len(df), "head": df.head(5).to_dict("records")})
    except Exception:
        dump("placeholder_parquet_error", traceback.format_exc())

    print("DONE analytics", flush=True)


if __name__ == "__main__":
    try:
        main()
    except Exception:
        traceback.print_exc()
