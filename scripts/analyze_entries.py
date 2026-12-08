#!/usr/bin/env python3
"""Analyse the downloaded entries and write REPORT_ENTRIES.md.

Extracts, per entry: score/rank, cell count, the prompt strings, the tunable
constants, the tools/models it depends on, and the code cells themselves
(dumped to ``entries/<folder>/cells/`` for diffing).

Usage::

    python scripts/analyze_entries.py --entries entries
"""
from __future__ import annotations

import argparse
import json
import re
from pathlib import Path

KEYWORDS = [
    "coach", "actor", "orchestrator", "picker", "sglang", "vllm", "llama.cpp",
    "Qwen", "Gemma", "Transformers", "grid", "turn", "hud", "ocr", "crop",
    "motion", "trial", "lead", "settle", "cache", "awq", "autoround", "w4a16",
]

CONST_RE = re.compile(r"^([A-Z][A-Z0-9_]{2,})\s*[:=]\s*(.{1,60})$", re.M)


def cells_from_notebook(path: Path) -> list[tuple[str, str]]:
    try:
        nb = json.loads(path.read_text())
    except Exception:
        return []
    out = []
    for c in nb.get("cells", []):
        src = c.get("source") or []
        if isinstance(src, list):
            src = "".join(src)
        out.append((c.get("cell_type", "?"), src))
    return out


def cells_from_script(path: Path) -> list[tuple[str, str]]:
    return [("code", path.read_text(errors="replace"))]


def dump_cells(folder: Path, cells: list[tuple[str, str]]) -> None:
    out = folder / "cells"
    out.mkdir(exist_ok=True)
    n = 0
    for kind, src in cells:
        if kind != "code":
            continue
        n += 1
        (out / f"cell_{n:02d}.py").write_text(src)


def main() -> int:
    ap = argparse.ArgumentParser()
    ap.add_argument("--entries", default="entries")
    args = ap.parse_args()
    root = Path(args.entries)
    index = json.loads((root / "index.json").read_text())

    lines = ["# Top public code entries — analysis", ""]
    lines.append("| # | entry | score | cells | lines | deps/keywords |")
    lines.append("|---|-------|-------|-------|-------|---------------|")

    details: list[str] = []
    for row in index:
        folder = root / row["folder"]
        src = folder / "source"
        cells: list[tuple[str, str]] = []
        nb = src / "notebook.ipynb"
        py = src / "script.py"
        if nb.exists():
            cells = cells_from_notebook(nb)
        elif py.exists():
            cells = cells_from_script(py)
        code = "\n".join(s for k, s in cells if k == "code")
        nlines = code.count("\n") + 1 if code else 0
        if code:
            dump_cells(folder, cells)
        found = sorted({k for k in KEYWORDS if k.lower() in code.lower()})
        lines.append(
            f"| {row.get('rank')} | `{row['ref']}` | {row.get('score', '?')} | "
            f"{sum(1 for k, _ in cells if k == 'code')} | {nlines} | {', '.join(found)} |"
        )

        consts = CONST_RE.findall(code)
        prompts = re.findall(r'(?:"""|\'\'\')(.{40,400}?)(?:"""|\'\'\')', code, re.S)
        details.append(f"\n## {row.get('rank')}. {row['ref']} — score {row.get('score', '?')}\n")
        details.append(f"- folder: `{row['folder']}`")
        if row.get("kernel_metadata"):
            km = row["kernel_metadata"]
            details.append(
                f"- kernel: lang={km.get('language')} type={km.get('kernel_type')} "
                f"gpu={km.get('enable_gpu')} internet={km.get('enable_internet')}"
            )
            deps = km.get("dataset_sources") or []
            models = km.get("model_sources") or []
            kernels = km.get("kernel_sources") or []
            if deps:
                details.append(f"- datasets: {', '.join(f'`{d}`' for d in deps)}")
            if models:
                details.append(f"- models: {', '.join(f'`{m}`' for m in models)}")
            if kernels:
                details.append(f"- kernel sources: {', '.join(f'`{k}`' for k in kernels)}")
        if consts:
            details.append(f"- {len(consts)} tunable constants:")
            details.append("\n```")
            for k, v in consts[:40]:
                details.append(f"{k} = {v.strip()}")
            details.append("```")
        if prompts:
            details.append(f"- {len(prompts)} long prompt/doc strings (first 3):")
            for p in prompts[:3]:
                details.append("\n> " + p.strip().replace("\n", "\n> ")[:600] + "\n")

    (root.parent / "REPORT_ENTRIES.md").write_text("\n".join(lines) + "\n" + "\n".join(details))
    print("\n".join(lines))
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
