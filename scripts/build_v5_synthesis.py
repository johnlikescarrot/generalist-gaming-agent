#!/usr/bin/env python3
"""Rebuild the v5-synthesis notebook from the checked-in v4 baseline.

The reviewed v5 change surface is one QwenAgent code cell. Its 22 exact line
patches are stored in ``submissions/v5-synthesis/agent-cell-patch.json`` and
pinned to hashes of both the source cell and full source notebook. This makes a
base refresh fail closed instead of silently producing a partial candidate.

Usage:
    python scripts/build_v5_synthesis.py
    python scripts/build_v5_synthesis.py --check
"""
from __future__ import annotations

import argparse
import hashlib
import json
from pathlib import Path
from typing import Any

ROOT = Path(__file__).resolve().parents[1]
BASE = ROOT / "submissions" / "v4-synthesis" / "gga-agent-v4-synthesis.ipynb"
OUTPUT = ROOT / "submissions" / "v5-synthesis" / "gga-agent-v5-synthesis.ipynb"
PATCH = ROOT / "submissions" / "v5-synthesis" / "agent-cell-patch.json"


def sha256(data: bytes | str) -> str:
    if isinstance(data, str):
        data = data.encode("utf-8")
    return hashlib.sha256(data).hexdigest()


def cell_source(cell: dict[str, Any]) -> str:
    source = cell.get("source", "")
    return "".join(source) if isinstance(source, list) else str(source)


def set_cell_source(cell: dict[str, Any], source: str) -> None:
    cell["source"] = source.splitlines(keepends=True)


def find_agent_cell(notebook: dict[str, Any]) -> tuple[int, dict[str, Any], str]:
    matches = [
        (index, cell, cell_source(cell))
        for index, cell in enumerate(notebook.get("cells", []))
        if cell.get("cell_type") == "code" and "class QwenAgent:" in cell_source(cell)
    ]
    if len(matches) != 1:
        raise ValueError(f"expected one QwenAgent code cell, found {len(matches)}")
    return matches[0]


def build_bytes() -> bytes:
    patch = json.loads(PATCH.read_text(encoding="utf-8"))
    base_bytes = BASE.read_bytes()
    if sha256(base_bytes) != patch.get("base_notebook_sha256"):
        raise ValueError("v4 baseline notebook hash changed; review and regenerate the v5 patch")

    notebook = json.loads(base_bytes)
    index, cell, source = find_agent_cell(notebook)
    if index != patch.get("base_agent_cell_index"):
        raise ValueError(f"QwenAgent cell moved from index {patch.get('base_agent_cell_index')} to {index}")
    if sha256(source) != patch.get("base_agent_cell_sha256"):
        raise ValueError("v4 QwenAgent cell hash changed; review and regenerate the v5 patch")

    lines = source.splitlines(keepends=True)
    patches = patch.get("patches")
    if not isinstance(patches, list) or not patches:
        raise ValueError("v5 patch file has no line patches")
    for operation in reversed(patches):
        start, end = operation.get("start"), operation.get("end")
        old, new = operation.get("old"), operation.get("new")
        if not isinstance(start, int) or not isinstance(end, int) or start < 0 or end < start:
            raise ValueError("v5 patch contains an invalid source range")
        if not isinstance(old, list) or not isinstance(new, list):
            raise ValueError("v5 patch line blocks must be arrays")
        if lines[start:end] != old:
            raise ValueError(f"v5 patch anchor mismatch at source lines {start}:{end}")
        lines[start:end] = new

    source = "".join(lines)
    if sha256(source) != patch.get("result_agent_cell_sha256"):
        raise ValueError("patched QwenAgent cell hash does not match the reviewed v5 source")
    set_cell_source(cell, source)

    result = (json.dumps(notebook, indent=1, ensure_ascii=False) + "\n").encode("utf-8")
    if sha256(result) != patch.get("result_notebook_sha256"):
        raise ValueError("rebuilt notebook hash does not match the reviewed v5 artifact")
    return result


def parse_args() -> argparse.Namespace:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--out", type=Path, default=OUTPUT, help="output notebook path (repository-relative by default)")
    parser.add_argument("--check", action="store_true", help="verify the checked-in notebook without writing")
    return parser.parse_args()


def main() -> int:
    args = parse_args()
    output = args.out if args.out.is_absolute() else ROOT / args.out
    output = output.resolve()
    if not output.is_relative_to(ROOT):
        raise SystemExit("output path must stay inside the repository")

    try:
        result = build_bytes()
    except (OSError, json.JSONDecodeError, KeyError, TypeError, ValueError) as exc:
        raise SystemExit(f"v5-synthesis build failed: {exc}") from exc

    if args.check:
        if not output.is_file() or output.read_bytes() != result:
            raise SystemExit(f"{output.relative_to(ROOT)} is stale; run scripts/build_v5_synthesis.py")
        print(f"v5-synthesis is reproducible and in sync: {output.relative_to(ROOT)}")
        return 0

    output.parent.mkdir(parents=True, exist_ok=True)
    output.write_bytes(result)
    print(f"built {output.relative_to(ROOT)} ({len(result)} bytes, sha256={sha256(result)[:12]})")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
