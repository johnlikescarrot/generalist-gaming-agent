#!/usr/bin/env python3
"""Build a candidate notebook from a downloaded entry + a declarative patch set.

A candidate is described by kernels/<name>/candidate.json:

    {
      "base": "ozertuu__gga-agent-0-429",        # folder under research/entries
      "id": "johnlikescarrot/gga-6d9c-c02-...",
      "title": "...",
      "notes": "why this should score higher",
      "knobs": {"TURN_SETTLE_S": "0.7", ...},     # replace top-level constant values
      "append_markdown": "...",                   # optional extra first cell
      "cells": {"13": {"replace": [["old","new"]]}}   # optional literal cell patches
    }

The script copies the base notebook, rewrites the knobs inside the big agent
cell, writes kernel-metadata.json and a NOTES.md, and validates that every knob
it was asked to set actually exists in the notebook.
"""
from __future__ import annotations

import argparse
import json
import os
import re
import shutil
import sys

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
ENTRIES = os.path.join(ROOT, "research", "entries")
KERNELS = os.path.join(ROOT, "kernels")


def find_notebook(base: str) -> str:
    src = os.path.join(ENTRIES, base, "source")
    nbs = [f for f in os.listdir(src) if f.endswith(".ipynb")]
    if not nbs:
        raise SystemExit(f"no notebook in {src}")
    return os.path.join(src, nbs[0])


def knob_re(name: str) -> re.Pattern:
    return re.compile(rf"^({re.escape(name)}\s*=\s*)([^#\n]*?)(\s*(?:#.*)?)$", re.M)


def patch_source(src: str, knobs: dict[str, str]) -> tuple[str, list[str]]:
    missing = []
    for name, value in knobs.items():
        rx = knob_re(name)
        if not rx.search(src):
            missing.append(name)
            continue
        src = rx.sub(lambda m: f"{m.group(1)}{value}{m.group(3)}", src, count=1)
    return src, missing


def main() -> None:
    ap = argparse.ArgumentParser()
    ap.add_argument("name", help="candidate folder name under kernels/")
    args = ap.parse_args()

    folder = os.path.join(KERNELS, args.name)
    cfg_path = os.path.join(folder, "candidate.json")
    with open(cfg_path, encoding="utf-8") as f:
        cfg = json.load(f)

    nb_path = find_notebook(cfg["base"])
    with open(nb_path, encoding="utf-8") as f:
        nb = json.load(f)

    knobs = cfg.get("knobs") or {}
    applied, missing_all = {}, []
    for cell in nb["cells"]:
        if cell["cell_type"] != "code":
            continue
        src = "".join(cell["source"])
        for name in knobs:
            if knob_re(name).search(src):
                applied[name] = True
        new, _missing = patch_source(src, knobs)
        if new != src:
            cell["source"] = new.splitlines(keepends=True)
    missing_all = [n for n in knobs if n not in applied]

    for patch in cfg.get("cells", {}).values():
        for old, new in patch.get("replace", []):
            done = False
            for cell in nb["cells"]:
                src = "".join(cell["source"])
                if old in src:
                    cell["source"] = src.replace(old, new, 1).splitlines(keepends=True)
                    done = True
                    break
            if not done:
                missing_all.append(f"literal> {old[:60]}")

    note = cfg.get("append_markdown")
    if note:
        nb["cells"].insert(0, {"cell_type": "markdown", "metadata": {}, "source": note.splitlines(keepends=True)})

    code_file = f"{args.name}.ipynb"
    with open(os.path.join(folder, code_file), "w", encoding="utf-8") as f:
        json.dump(nb, f, ensure_ascii=False)

    with open(os.path.join(ENTRIES, cfg["base"], "source", "kernel-metadata.json"), encoding="utf-8") as f:
        meta = json.load(f)
    meta.pop("id_no", None)
    meta.update({"id": cfg["id"], "title": cfg["title"], "code_file": code_file, "is_private": True})
    meta.update(cfg.get("metadata") or {})
    with open(os.path.join(folder, "kernel-metadata.json"), "w", encoding="utf-8") as f:
        json.dump(meta, f, indent=2)

    with open(os.path.join(folder, "NOTES.md"), "w", encoding="utf-8") as f:
        f.write(f"# {args.name}\n\n{cfg.get('notes','')}\n\n")
        f.write(f"Base: `{cfg['base']}`\n\n## Knobs changed\n\n")
        for k, v in knobs.items():
            f.write(f"- `{k}` = `{v}`\n")
        if missing_all:
            f.write("\n## WARNING: not found\n\n")
            for m in missing_all:
                f.write(f"- {m}\n")

    print(f"built {folder}/{code_file}; knobs set: {len(applied)}/{len(knobs)}; missing: {missing_all}")


if __name__ == "__main__":
    main()
