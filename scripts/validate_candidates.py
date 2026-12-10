#!/usr/bin/env python3
"""Validate candidate notebooks before GitHub Actions pushes them to Kaggle."""
from __future__ import annotations

import hashlib
import json
import re
import sys
from pathlib import Path
from typing import Any

ROOT = Path(__file__).resolve().parents[1]
CANDIDATES = ROOT / "research" / "candidates.json"
TOKEN_RE = re.compile(r"KGAT_[A-Za-z0-9_-]{12,}")
REQUIRED_SOURCES = ("competition_sources", "dataset_sources", "model_sources", "kernel_sources")


def cell_source(cell: dict[str, Any]) -> str:
    value = cell.get("source", "")
    return "".join(value) if isinstance(value, list) else str(value)


def compile_notebook(path: Path) -> dict[str, Any]:
    notebook = json.loads(path.read_text(encoding="utf-8"))
    code_cells = 0
    writefile_cells = 0
    code_parts: list[str] = []
    for index, cell in enumerate(notebook.get("cells", [])):
        if cell.get("cell_type") != "code":
            continue
        code_cells += 1
        source = cell_source(cell)
        lines = source.splitlines(keepends=True)
        if lines and lines[0].startswith("%%writefile "):
            writefile_cells += 1
            source = "".join(lines[1:])
        elif lines and lines[0].startswith("%%"):
            source = "".join(lines[1:])
        try:
            compile(source, f"{path}:cell-{index}", "exec")
        except SyntaxError as exc:
            raise ValueError(f"code cell {index} does not compile: {exc}") from exc
        code_parts.append(source)
    code = "\n\n".join(code_parts)
    if "GGAInferenceServer" not in code or not re.search(r"GGAInferenceServer\(\)\.run\(\)", code):
        raise ValueError("missing GGAInferenceServer().run()")
    if "agent.py" not in code or writefile_cells < 1:
        raise ValueError("missing agent.py writer")
    if TOKEN_RE.search(path.read_text(encoding="utf-8")):
        raise ValueError("credential literal found in notebook")
    return {
        "cells": len(notebook.get("cells", [])),
        "code_cells": code_cells,
        "writefile_cells": writefile_cells,
        "code_lines": code.count("\n") + 1,
        "sha256": hashlib.sha256(path.read_bytes()).hexdigest(),
    }


def candidate_notebook(candidate: dict[str, Any], directory: Path) -> Path:
    """Resolve one notebook, allowing an explicit filename in multi-notebook dirs."""
    metadata: dict[str, Any] = {}
    try:
        metadata = json.loads((directory / "kernel-metadata.json").read_text(encoding="utf-8"))
    except (OSError, json.JSONDecodeError):
        pass
    selected = candidate.get("notebook_file") or candidate.get("notebook") or metadata.get("code_file")
    if selected:
        relative = Path(str(selected))
        notebook = (directory / relative).resolve()
        if relative.is_absolute() or not notebook.is_relative_to(directory):
            raise ValueError(f"candidate notebook escapes its directory: {selected}")
        if notebook.suffix.lower() != ".ipynb" or not notebook.is_file():
            raise ValueError(f"candidate notebook is missing or not an .ipynb file: {selected}")
        return notebook
    notebooks = sorted(directory.glob("*.ipynb"))
    if len(notebooks) != 1:
        raise ValueError(f"expected one notebook or an explicit code_file in {directory}, found {len(notebooks)}")
    return notebooks[0]


def validate_candidate(candidate: dict[str, Any]) -> dict[str, Any]:
    directory = (ROOT / candidate["dir"]).resolve()
    if not directory.is_relative_to(ROOT):
        raise ValueError(f"candidate directory escapes repository: {candidate['dir']}")
    notebook = candidate_notebook(candidate, directory)
    metadata_path = directory / "kernel-metadata.json"
    if not metadata_path.exists():
        raise ValueError(f"missing {metadata_path}")
    metadata = json.loads(metadata_path.read_text(encoding="utf-8"))
    if metadata.get("kernel_type") != "notebook":
        raise ValueError("kernel_type must be notebook")
    if metadata.get("enable_gpu") is not True:
        raise ValueError("enable_gpu must be true")
    if metadata.get("enable_internet") is not False:
        raise ValueError("enable_internet must be false")
    for key in REQUIRED_SOURCES:
        if not metadata.get(key):
            raise ValueError(f"missing metadata source list: {key}")
    if TOKEN_RE.search(metadata_path.read_text(encoding="utf-8")):
        raise ValueError("credential literal found in metadata")
    summary = compile_notebook(notebook)
    provenance_path = directory / "provenance.json"
    if provenance_path.exists():
        provenance = json.loads(provenance_path.read_text(encoding="utf-8"))
        expected = provenance.get("notebook_sha256")
        if expected and expected != summary["sha256"]:
            raise ValueError("notebook hash does not match provenance.json")
    return {"candidate": candidate["candidate"], "notebook": str(notebook.relative_to(ROOT)), **summary}


def main() -> int:
    candidates = json.loads(CANDIDATES.read_text(encoding="utf-8"))
    if not isinstance(candidates, list) or not candidates:
        raise SystemExit("research/candidates.json must contain at least one candidate")
    failures: list[str] = []
    for candidate in sorted(candidates, key=lambda row: int(row.get("priority", 999))):
        name = str(candidate.get("candidate", "unknown"))
        try:
            result = validate_candidate(candidate)
            print(
                f"[ok] {name}: {result['notebook']} ({result['code_lines']} code lines, "
                f"{result['writefile_cells']} writefile cells, sha256={result['sha256'][:12]})"
            )
        except Exception as exc:
            failures.append(f"{name}: {exc}")
            print(f"[error] {name}: {exc}", file=sys.stderr)
    if failures:
        print("Candidate validation failed:", file=sys.stderr)
        for failure in failures:
            print(f"  - {failure}", file=sys.stderr)
        return 1
    print(f"Validated {len(candidates)} candidate(s)")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
