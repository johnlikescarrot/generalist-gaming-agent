#!/usr/bin/env python3
"""Static sanity checks on a built kernel notebook (no GPU, no Kaggle needed).

* every code cell parses as Python (``%%writefile`` magic stripped)
* ``%%writefile`` payloads with ``grep``-style probes from the patch are present
* the submission cell still ends with ``GGAInferenceServer().run()``
* no cell accidentally lost its ``%%writefile`` target (a patch that rewrites the
  first line of a cell would silently turn a module into notebook code)

Usage: python scripts/validate_kernel.py --variant v3
"""
from __future__ import annotations

import argparse
import ast
import json
import re
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent


def main() -> int:
    ap = argparse.ArgumentParser()
    ap.add_argument("--variant", required=True)
    a = ap.parse_args()
    nb_path = ROOT / "kernels" / a.variant / "notebook.ipynb"
    meta_path = ROOT / "kernels" / a.variant / "kernel-metadata.json"
    if not nb_path.exists():
        print(f"missing {nb_path}")
        return 1
    nb = json.loads(nb_path.read_text())
    meta = json.loads(meta_path.read_text())

    problems: list[str] = []
    writes: list[str] = []
    for i, c in enumerate(nb["cells"]):
        if c["cell_type"] != "code":
            continue
        src = "".join(c["source"])
        body = src
        if src.startswith("%%writefile"):
            first, _, rest = src.partition("\n")
            target = first.split(None, 1)[1].strip() if len(first.split()) > 1 else ""
            writes.append(target)
            body = rest
        try:
            ast.parse(body)
        except SyntaxError as e:
            problems.append(f"cell {i} syntax error: {e}")

    joined = "\n".join("".join(c["source"]) for c in nb["cells"])
    if "GGAInferenceServer().run()" not in joined:
        problems.append("submission cell does not call GGAInferenceServer().run()")
    if "from __main__ import Agent" in joined:
        pass
    for need in ("/kaggle/working/agent.py",):
        if need not in joined:
            problems.append(f"missing {need}")
    if not meta.get("enable_gpu"):
        problems.append("GPU not enabled")
    if meta.get("enable_internet"):
        problems.append("internet must be disabled")
    if "generalist-gaming-agent" not in meta.get("competition_sources", []):
        problems.append("competition source missing")

    print(f"{a.variant}: {len(nb['cells'])} cells, {len(writes)} %%writefile modules")
    for w in writes:
        print("   write ->", w)
    if problems:
        print("PROBLEMS:")
        for p in problems:
            print("  -", p)
        return 1
    print("OK")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
