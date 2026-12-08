"""Build a runnable Kaggle script notebook from notebook/cells/*.py.

Concatenates the cells into notebook/<slug>.py and writes kernel-metadata.json
next to it. Ends the script with the unconditional inference-server call.
"""
from __future__ import annotations
import json, os, re, sys
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
CELLS = ROOT / "notebook" / "cells"
NB = ROOT / "notebook"
SLUG = os.environ.get("KERNEL_SLUG", "gga-generalist-v1")
TITLE = os.environ.get("KERNEL_TITLE", "GGA generalist v1")
USER = os.environ.get("KAGGLE_USERNAME", "johnlikescarrot")

TAIL = '''
# %% [last] Serve
# The inference server imports /kaggle/working/agent.py and constructs Agent()
# once, before game 1 (that construction is inside the 15 min startup budget).
# Off a competition rerun the server writes a placeholder submission.parquet so
# this version is submittable; the scored file comes from the rerun gateway.
from kaggle_evaluation.gga.gga_inference_server import GGAInferenceServer
with contextlib.suppress(Exception):
    chromium_job.wait(timeout=120)
print(f"serving at {time.time() - T0:.0f}s, model={MODEL_INFO}")
(WORK / "agent.py").write_text(
    "import sys\\n"
    "sys.path.insert(0, str(__import__('pathlib').Path('/kaggle/input').rglob('gga/protocol.py').__next__().parents[1]))\\n"
    "from __main__ import Agent\\n")
GGAInferenceServer().run()
'''


def main() -> int:
    parts = []
    for p in sorted(CELLS.glob("*.py")):
        if p.name.startswith("99"):
            continue
        parts.append(p.read_text())
    src = "\n\n".join(parts) + "\n" + TAIL
    (NB / f"{SLUG}.py").write_text(src)
    meta = {
        "id": f"{USER}/{SLUG}",
        "title": TITLE,
        "code_file": f"{SLUG}.py",
        "language": "python",
        "kernel_type": "script",
        "is_private": True,
        "enable_gpu": True,
        "enable_tpu": False,
        "enable_internet": False,
        "dataset_sources": json.loads(os.environ.get("DATASET_SOURCES", "[]")),
        "kernel_sources": json.loads(os.environ.get("KERNEL_SOURCES", "[]")),
        "competition_sources": ["generalist-gaming-agent"],
        "model_sources": json.loads(os.environ.get(
            "MODEL_SOURCES", '["qwen-lm/qwen-3-vl/Transformers/4b-instruct/1"]')),
    }
    (NB / "kernel-metadata.json").write_text(json.dumps(meta, indent=2) + "\n")
    # also emit a real .ipynb (one code cell per cell file) for the Kaggle UI
    cells = []
    for p in sorted(CELLS.glob("*.py")):
        if p.name.startswith("99"):
            continue
        cells.append({"cell_type": "code", "execution_count": None, "metadata": {},
                      "outputs": [], "source": p.read_text().splitlines(keepends=True)})
    tail_src = src.split("# %% [last] Serve")[1]
    cells.append({"cell_type": "code", "execution_count": None, "metadata": {}, "outputs": [],
                  "source": ("# %% [last] Serve" + tail_src).splitlines(keepends=True)})
    nb = {"cells": cells,
          "metadata": {"kernelspec": {"display_name": "Python 3", "language": "python", "name": "python3"},
                       "language_info": {"name": "python", "version": "3.13.16"},
                       "kaggle": {"accelerator": "nvidiaRtxPro6000",
                                  "dataSources": [{"sourceType": "competition", "sourceId": 165501}],
                                  "isInternetEnabled": False, "isGpuEnabled": True}},
          "nbformat": 4, "nbformat_minor": 4}
    (NB / f"{SLUG}.ipynb").write_text(json.dumps(nb))
    print(f"built {NB / (SLUG + '.py')} ({len(src)} chars, {src.count(chr(10))} lines)")
    print(json.dumps(meta, indent=1))
    return 0


if __name__ == "__main__":
    sys.exit(main())
