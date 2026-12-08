#!/usr/bin/env python3
"""Create a non-executing static inventory of the collected Kaggle notebooks."""
from __future__ import annotations

import argparse
import ast
import json
import re
from collections import Counter
from datetime import datetime, timezone
from pathlib import Path
from typing import Any

CODE_SUFFIXES = {".py", ".r", ".rmd", ".jl", ".sql"}
TERMS = {
    "vision": ("image", "frame", "pixel", "opencv", "cv2", "pillow", "screenshot", "vision"),
    "control": ("keyboard", "keypress", "key", "mouse", "click", "button", "action", "duration_ms", "sequence"),
    "state": ("state", "memory", "history", "previous", "last_action", "persistent", "observation"),
    "timing": ("time", "timeout", "latency", "sleep", "deadline", "clock", "fps", "frame_rate"),
    "language": ("brief", "instruction", "goal", "prompt", "control scheme", "rules"),
}


def notebook_code(path: Path) -> str:
    try:
        notebook = json.loads(path.read_text(encoding="utf-8"))
    except (OSError, json.JSONDecodeError):
        return ""
    chunks: list[str] = []
    for cell in notebook.get("cells", []):
        if not isinstance(cell, dict) or cell.get("cell_type") != "code":
            continue
        source = cell.get("source", "")
        chunks.append("".join(source) if isinstance(source, list) else str(source))
    return "\n\n".join(chunks)


def source_files(entry_dir: Path) -> list[Path]:
    source_dir = entry_dir / "source"
    return sorted(
        path for path in source_dir.rglob("*")
        if path.is_file() and (path.suffix.lower() == ".ipynb" or path.suffix.lower() in CODE_SUFFIXES)
    )


def imports_in(code: str, suffix: str) -> tuple[list[str], bool]:
    imports: set[str] = set()
    syntax_error = False
    if suffix.lower() not in {".py", ".ipynb"}:
        # R/Julia/SQL files are inventoried but not interpreted.
        return [], False
    try:
        tree = ast.parse(code)
    except SyntaxError:
        return [], True
    for node in ast.walk(tree):
        if isinstance(node, ast.Import):
            imports.update(alias.name.split(".")[0] for alias in node.names)
        elif isinstance(node, ast.ImportFrom) and node.module:
            imports.add(node.module.split(".")[0])
    return sorted(imports), syntax_error


def analyze_entry(root: Path, entry: dict[str, Any]) -> dict[str, Any]:
    entry_dir = root / entry["directory"]
    file_rows = []
    all_imports: Counter[str] = Counter()
    all_code: list[str] = []
    syntax_errors = 0
    for path in source_files(entry_dir):
        code = notebook_code(path) if path.suffix.lower() == ".ipynb" else path.read_text(encoding="utf-8", errors="replace")
        imports, syntax_error = imports_in(code, path.suffix)
        all_imports.update(imports)
        syntax_errors += int(syntax_error)
        all_code.append(code)
        file_rows.append({
            "path": str(path.relative_to(entry_dir)),
            "extension": path.suffix.lower(),
            "bytes": path.stat().st_size,
            "lines": code.count("\n") + (1 if code else 0),
            "imports": imports,
            "python_syntax_error": syntax_error,
        })
    merged_code = "\n".join(all_code).lower()
    category_counts = {
        category: sum(merged_code.count(term) for term in terms)
        for category, terms in TERMS.items()
    }
    return {
        "rank": entry.get("rank"),
        "ref": entry.get("ref"),
        "title": entry.get("title"),
        "author": entry.get("author"),
        "numeric_score": entry.get("numeric_score"),
        "source_download_ok": entry.get("source_download", {}).get("ok"),
        "output_download_ok": entry.get("output_download", {}).get("ok"),
        "logs_download_ok": entry.get("logs_download", {}).get("ok"),
        "files": file_rows,
        "imports": dict(sorted(all_imports.items())),
        "static_term_counts": category_counts,
        "syntax_error_count": syntax_errors,
        "metadata": load_metadata(entry_dir),
    }


def load_metadata(entry_dir: Path) -> dict[str, Any] | None:
    path = entry_dir / "source" / "kernel-metadata.json"
    try:
        data = json.loads(path.read_text(encoding="utf-8"))
        if not isinstance(data, dict):
            return None
        return {key: data.get(key) for key in (
            "language", "kernel_type", "enable_gpu", "enable_tpu", "enable_internet",
            "machine_shape", "competition_sources", "dataset_sources", "kernel_sources", "model_sources",
        ) if key in data}
    except (OSError, json.JSONDecodeError):
        return None


def markdown_report(root: Path, report: dict[str, Any]) -> str:
    ranking = report["ranking"]
    lines = [
        "# Generalist Gaming Agent: top-entry static inventory",
        "",
        f"Collected: {ranking.get('collected_at_utc', 'unknown')}  ",
        f"Requested entries: {ranking.get('requested_entries', 0)}; returned: {ranking.get('entries_returned', 0)}  ",
        "Rank order: Kaggle kernel-list API `scoreDescending`; public numeric score/version is best-effort page metadata and may be unavailable.",
        "",
        "> Safety: notebooks and scripts are inspected as text/AST only; none of the downloaded code is executed.",
        "",
        "## Ranked entries",
        "",
        "| Rank | Public score | Entry | Author | Source | Outputs | Logs | Imports |",
        "|---:|---:|---|---|:---:|:---:|:---:|---|",
    ]
    for entry in report["entries"]:
        title = str(entry.get("title") or entry.get("ref") or "(untitled)").replace("|", "\\|")
        ref = str(entry.get("ref") or "")
        url = f"https://www.kaggle.com/code/{ref}" if ref else ""
        source = "ok" if entry.get("source_download_ok") else "missing"
        output = "ok" if entry.get("output_download_ok") else "unavailable"
        logs = "ok" if entry.get("logs_download_ok") else "unavailable"
        imports = ", ".join(entry.get("imports", {}).keys()) or "—"
        score = entry.get("numeric_score")
        score_text = f"{score:.3f}" if isinstance(score, (int, float)) else "—"
        lines.append(f"| {entry.get('rank', '')} | {score_text} | [{title}]({url}) | {entry.get('author') or '—'} | {source} | {output} | {logs} | {imports} |")
    lines += ["", "## Aggregate static signals", ""]
    aggregate = Counter()
    for entry in report["entries"]:
        aggregate.update(entry.get("imports", {}))
    lines.append("Most common Python imports: " + (", ".join(f"`{name}` ({count})" for name, count in aggregate.most_common(20)) or "none detected") + ".")
    lines += ["", "The per-entry JSON includes each notebook/script path, line count, import list, static keyword counts, source dependencies, and download status. These counts help triage the notebooks; they are not a substitute for reading the strategies, validating them against the official harness, or running controlled ablations.", ""]
    issues = ranking.get("issues") or []
    if issues:
        lines += ["## Collection issues", ""]
        lines.extend(f"- {issue}" for issue in issues)
        lines.append("")
    return "\n".join(lines)


def main() -> int:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--root", type=Path, required=True)
    args = parser.parse_args()
    root = args.root
    ranking_path = root / "ranking.json"
    ranking = json.loads(ranking_path.read_text(encoding="utf-8"))
    entries = [analyze_entry(root, entry) for entry in ranking.get("entries", [])]
    report = {
        "created_at_utc": datetime.now(timezone.utc).isoformat(timespec="seconds"),
        "ranking": ranking,
        "entries": entries,
    }
    (root / "static-analysis.json").write_text(json.dumps(report, indent=2, ensure_ascii=False), encoding="utf-8")
    (root / "static-analysis.md").write_text(markdown_report(root, report), encoding="utf-8")
    print(f"Wrote static-analysis.md for {len(entries)} entries; no notebook code was executed.")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
