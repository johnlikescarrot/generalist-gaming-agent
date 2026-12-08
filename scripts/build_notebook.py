#!/usr/bin/env python3
"""Assemble notebook/notebook.ipynb from notebook/src/cells/*.

Cell files are ordered by filename:
  *.md -> markdown cell, *.py -> code cell
"""
from __future__ import annotations

import json
import pathlib
import sys

CELLS_DIR = pathlib.Path("notebook/src/cells")
OUT = pathlib.Path("notebook/notebook.ipynb")


def build() -> pathlib.Path:
    if not CELLS_DIR.is_dir():
        sys.exit(f"ERROR: missing {CELLS_DIR}")
    cells = []
    for p in sorted(CELLS_DIR.iterdir()):
        if p.name.startswith(".") or p.suffix not in {".md", ".py"}:
            continue
        src = p.read_text()
        if not src.endswith("\n"):
            src += "\n"
        cell = {
            "cell_type": "markdown" if p.suffix == ".md" else "code",
            "metadata": {"source_file": p.name},
            "source": src.splitlines(keepends=True),
        }
        if cell["cell_type"] == "code":
            cell["execution_count"] = None
            cell["outputs"] = []
        cells.append(cell)
    if not cells:
        sys.exit("ERROR: no cell files found")
    nb = {
        "cells": cells,
        "metadata": {
            "kernelspec": {"display_name": "Python 3", "language": "python", "name": "python3"},
            "language_info": {"name": "python", "version": "3.11"},
            "gga_arena": {"built_from": "notebook/src/cells"},
        },
        "nbformat": 4,
        "nbformat_minor": 5,
    }
    OUT.parent.mkdir(parents=True, exist_ok=True)
    OUT.write_text(json.dumps(nb, indent=1, ensure_ascii=False) + "\n")
    print(f"wrote {OUT} with {len(cells)} cells")
    return OUT


if __name__ == "__main__":
    build()
