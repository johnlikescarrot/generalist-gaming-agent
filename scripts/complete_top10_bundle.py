#!/usr/bin/env python3
"""Complete missing notebook sources in an archived top-10 Kaggle bundle.

The bundle produced by the first Actions run contains outputs for all ten
entries but only seven notebook sources because Kaggle returned HTTP 429 for
four pulls.  This script performs paced, resumable source-only pulls for the
missing entries, preserves existing outputs, and writes a machine-readable
completeness report.

Authentication is read from the environment by the official Kaggle SDK.  The
token is never printed or written to disk.
"""
from __future__ import annotations

import argparse
import json
import random
import re
import shutil
import sys
import time
from datetime import datetime, timezone
from pathlib import Path
from typing import Any, Callable

from kaggle_utils import make_api, read_json, safe_ref, write_json

ROOT = Path(__file__).resolve().parents[1]


def http_status(exc: Exception) -> int | None:
    response = getattr(exc, "response", None)
    value = getattr(response, "status_code", None)
    return int(value) if value is not None else None


def retry_after(exc: Exception) -> float | None:
    headers = getattr(getattr(exc, "response", None), "headers", None) or {}
    value = headers.get("Retry-After") or headers.get("retry-after")
    if value is None:
        return None
    try:
        return max(0.0, float(value))
    except (TypeError, ValueError):
        return None


def paced_pull(label: str, func: Callable[[], Any], *, attempts: int, base_delay: float) -> Any:
    last: Exception | None = None
    for attempt in range(1, attempts + 1):
        try:
            return func()
        except Exception as exc:
            last = exc
            status = http_status(exc)
            transient = status in {429, 500, 502, 503, 504} or status is None
            if attempt >= attempts or not transient:
                raise
            delay = min(base_delay * (2 ** (attempt - 1)), 300.0)
            delay += random.uniform(0, max(1.0, delay * 0.15))
            server_delay = retry_after(exc)
            if server_delay is not None:
                delay = max(delay, min(server_delay, 900.0))
            print(
                f"[retry] {label}: attempt {attempt}/{attempts} failed "
                f"({type(exc).__name__}: {exc}); sleeping {delay:.1f}s",
                flush=True,
            )
            time.sleep(delay)
    assert last is not None
    raise last


def summarize_notebook(path: Path) -> dict[str, Any]:
    notebook = read_json(path, {})
    cells = notebook.get("cells", [])
    code_cells = [cell for cell in cells if cell.get("cell_type") == "code"]
    code = "\n".join("".join(cell.get("source", [])) for cell in code_cells)
    return {
        "cells": len(cells),
        "code_cells": len(code_cells),
        "code_lines": code.count("\n") + 1,
        "code_chars": len(code),
        "has_agent_py": "agent.py" in code and ("%%writefile" in code or "write_text" in code),
        "has_server_run": "GGAInferenceServer" in code and ".run()" in code,
        "model_refs": sorted(
            set(
                re.findall(
                    r"[A-Za-z0-9_.-]+/[A-Za-z0-9_.-]*(?:qwen|gemma|llama|flash|drafter|autoround)[A-Za-z0-9_.-]*",
                    code,
                    re.I,
                )
            )
        )[:30],
    }


def source_paths(entry_dir: Path) -> tuple[list[Path], list[Path]]:
    notebooks = sorted(entry_dir.rglob("*.ipynb"))
    metadata = sorted(entry_dir.glob("*metadata*.json"))
    return notebooks, metadata


def resolve_entry_dir(root: Path, entry: dict[str, Any]) -> Path:
    relative = Path(str(entry["dir"]))
    if relative.parts and relative.parts[0] == root.name:
        relative = Path(*relative.parts[1:])
    return root / relative


def pull_missing_source(api: Any, entry: dict[str, Any], root: Path, *, attempts: int, base_delay: float) -> None:
    ref = safe_ref(str(entry["ref"]))
    entry_dir = resolve_entry_dir(root, entry)
    entry_dir.mkdir(parents=True, exist_ok=True)
    temporary = root / ".source-tmp" / f"{int(entry['rank']):02d}-{ref.replace('/', '-')}"
    if temporary.exists():
        shutil.rmtree(temporary)
    temporary.mkdir(parents=True)

    def pull() -> None:
        api.kernels_pull(ref, path=str(temporary), metadata=True, quiet=True)
        notebooks, metadata = source_paths(temporary)
        if not notebooks or not metadata:
            raise RuntimeError(
                f"Kaggle pull for {ref} produced no notebook/metadata "
                f"(notebooks={len(notebooks)}, metadata={len(metadata)})"
            )

    paced_pull(f"pull {ref}", pull, attempts=attempts, base_delay=base_delay)
    for source in sorted(path for path in temporary.rglob("*") if path.is_file()):
        target = entry_dir / source.relative_to(temporary)
        target.parent.mkdir(parents=True, exist_ok=True)
        shutil.copy2(source, target)
    shutil.rmtree(temporary, ignore_errors=True)

    notebooks, metadata_files = source_paths(entry_dir)
    entry["notebooks"] = [path.relative_to(root.parent).as_posix() for path in notebooks]
    if metadata_files:
        entry["metadata"] = read_json(metadata_files[0], {})
    if notebooks:
        entry["summary"] = summarize_notebook(notebooks[0])
    entry["source_completed_at"] = datetime.now(timezone.utc).isoformat()
    entry["source_completion_errors"] = []


def completeness(entry: dict[str, Any], root: Path) -> dict[str, Any]:
    entry_dir = resolve_entry_dir(root, entry)
    notebooks, metadata = source_paths(entry_dir)
    output_dir = entry_dir / "output"
    outputs = sorted(path for path in output_dir.rglob("*") if path.is_file()) if output_dir.exists() else []
    logs = [path for path in outputs if path.suffix.lower() in {".log", ".txt"}]
    return {
        "rank": entry.get("rank"),
        "ref": entry.get("ref"),
        "public_score": entry.get("public_score"),
        "notebook_count": len(notebooks),
        "metadata_count": len(metadata),
        "output_count": len(outputs),
        "log_count": len(logs),
        "source_complete": bool(notebooks and metadata),
        "notebooks": [path.relative_to(root.parent).as_posix() for path in notebooks],
        "metadata": [path.relative_to(root.parent).as_posix() for path in metadata],
        "errors": entry.get("source_completion_errors", entry.get("pull_errors", [])),
    }


def write_reports(root: Path, index: dict[str, Any], rows: list[dict[str, Any]]) -> None:
    generated = datetime.now(timezone.utc).isoformat()
    complete = sum(bool(row["source_complete"]) for row in rows)
    report = {
        "generated_at": generated,
        "competition": "generalist-gaming-agent",
        "requested": len(rows),
        "source_complete": complete,
        "all_sources_complete": complete == len(rows),
        "entries": rows,
    }
    write_json(root / "COMPLETENESS.json", report)
    lines = [
        "# Top-10 bundle completeness",
        "",
        f"Generated: `{generated}`",
        "",
        f"Notebook + metadata coverage: **{complete}/{len(rows)}**.",
        "",
        "| Rank | Kernel | Score | Notebooks | Metadata | Outputs | Logs | Source complete |",
        "|---:|---|---:|---:|---:|---:|---:|---|",
    ]
    for row in rows:
        lines.append(
            f"| {row['rank']} | `{row['ref']}` | {row.get('public_score')} | "
            f"{row['notebook_count']} | {row['metadata_count']} | {row['output_count']} | "
            f"{row['log_count']} | {'yes' if row['source_complete'] else 'NO'} |"
        )
    lines += [
        "",
        "Outputs and logs are best-effort public artifacts. A zero means Kaggle exposed no",
        "downloadable output for that entry; it is not treated as a source-collection failure.",
        "",
    ]
    (root / "COMPLETENESS.md").write_text("\n".join(lines), encoding="utf-8")
    index["completeness"] = {
        "generated_at": generated,
        "source_complete": complete,
        "requested": len(rows),
        "all_sources_complete": complete == len(rows),
    }
    write_json(root / "index.json", index)


def main() -> int:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--root", type=Path, default=ROOT / "top10")
    parser.add_argument("--attempts", type=int, default=8)
    parser.add_argument("--base-delay", type=float, default=20.0)
    parser.add_argument("--sleep-between", type=float, default=15.0)
    args = parser.parse_args()

    root = args.root.resolve()
    index_path = root / "index.json"
    if not index_path.exists():
        raise SystemExit(f"Missing bundle index: {index_path}")
    index = read_json(index_path, {})
    entries = index.get("kernels", [])
    if len(entries) != 10:
        raise SystemExit(f"Expected 10 ranked entries in {index_path}, found {len(entries)}")

    missing = [entry for entry in entries if not all(completeness(entry, root)[key] for key in ("notebook_count", "metadata_count"))]
    print(f"Bundle contains {len(entries) - len(missing)}/10 complete sources; pulling {len(missing)} missing sources", flush=True)
    api = make_api() if missing else None
    for position, entry in enumerate(missing, start=1):
        ref = safe_ref(str(entry["ref"]))
        print(f"[{position}/{len(missing)}] completing {ref}", flush=True)
        try:
            assert api is not None
            pull_missing_source(
                api,
                entry,
                root,
                attempts=args.attempts,
                base_delay=args.base_delay,
            )
        except Exception as exc:
            entry["source_completion_errors"] = [
                *(entry.get("source_completion_errors") or []),
                f"{type(exc).__name__}: {exc}",
            ]
            print(f"[error] {ref}: {type(exc).__name__}: {exc}", file=sys.stderr, flush=True)
        rows = [completeness(item, root) for item in entries]
        write_reports(root, index, rows)
        if position < len(missing):
            time.sleep(args.sleep_between)

    rows = [completeness(entry, root) for entry in entries]
    write_reports(root, index, rows)
    complete = sum(bool(row["source_complete"]) for row in rows)
    print(f"Source coverage: {complete}/{len(rows)}", flush=True)
    return 0 if complete == len(rows) else 2


if __name__ == "__main__":
    raise SystemExit(main())
