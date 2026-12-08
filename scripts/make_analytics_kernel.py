#!/usr/bin/env python3
"""Wrap scripts/gga_analytics.py into a pushable Kaggle kernel."""
import json, shlex, sys
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
src = (ROOT / "scripts/gga_analytics.py").read_text()
dest = ROOT / "kernels/analytics"
dest.mkdir(parents=True, exist_ok=True)
cells = [
    {"cell_type": "code", "metadata": {}, "execution_count": None, "outputs": [],
     "source": src.splitlines(keepends=True)},
]
nb = {"cells": cells,
      "metadata": {"kernelspec": {"display_name": "Python 3", "language": "python", "name": "python3"},
                   "language_info": {"name": "python", "version": "3.11.2"}},
      "nbformat": 4, "nbformat_minor": 5}
(dest / "notebook.ipynb").write_text(json.dumps(nb, indent=1))
meta = {
    "id": "sonnguyen10/gga-hpa-analytics",
    "title": "GGA HPA analytics",
    "code_file": "notebook.ipynb",
    "language": "python",
    "kernel_type": "notebook",
    "is_private": True,
    "enable_gpu": True,
    "enable_tpu": False,
    "enable_internet": False,
    "keywords": [],
    "dataset_sources": [],
    "kernel_sources": [],
    "competition_sources": ["generalist-gaming-agent"],
    "model_sources": [],
    "machine_shape": "NvidiaRtxPro6000",
}
(dest / "kernel-metadata.json").write_text(json.dumps(meta, indent=2))
print("wrote", dest)
