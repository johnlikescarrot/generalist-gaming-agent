#!/usr/bin/env python3
"""Fetch and inventory the top Kaggle competition notebooks without executing them.

The Kaggle CLI is used only to list, pull source/metadata, and download published
kernel outputs/logs. Notebook code is untrusted input and is never run here.
"""
from __future__ import annotations

import argparse
import hashlib
import json
import os
import re
import shutil
import subprocess
import sys
from datetime import datetime, timezone
from pathlib import Path
from typing import Any, Iterable, Sequence

COMPETITION_SLUG = "generalist-gaming-agent"
TOP_N = 10
SORT_BY = "scoreDescending"
KERNEL_REF_RE = re.compile(r"[A-Za-z0-9_.-]+/[A-Za-z0-9_.-]+\Z")
PYTHON_IMPORT_RE = re.compile(r"^\s*(?:from|import)\s+([A-Za-z_][A-Za-z0-9_.]*)")
SOURCE_EXTENSIONS = {".ipynb", ".py", ".r", ".rmd", ".jl", ".sql"}


class KaggleCliError(RuntimeError):
    """An error returned by the Kaggle CLI, with credentials redacted."""


def _redact(text: str, secret: str | None) -> str:
    if secret:
        return text.replace(secret, "[REDACTED]")
    return text


def run_kaggle(args: Sequence[str]) -> str:
    """Run a Kaggle CLI command without putting the API token in argv or logs."""
    token = os.environ.get("KAGGLE_API_TOKEN", "").strip()
    if not token:
        raise KaggleCliError(
            "KAGGLE_API_TOKEN is not set. Add it as a repository Actions secret; "
            "do not put the token in workflow files or command arguments."
        )

    executable = shutil.which("kaggle")
    if not executable:
        raise KaggleCliError("The Kaggle CLI is not installed (expected the `kaggle` executable).")

    result = subprocess.run(
        [executable, *args],
        check=False,
        capture_output=True,
        text=True,
        encoding="utf-8",
        errors="replace",
    )
    if result.returncode != 0:
        detail = _redact((result.stderr or result.stdout).strip(), token)
        if len(detail) > 1600:
            detail = detail[:1600] + "…"
        command = "kaggle " + " ".join(args)
        raise KaggleCliError(f"{command} failed (exit {result.returncode}): {detail}")
    return result.stdout


def parse_listing_output(output: str) -> list[dict[str, Any]]:
    """Extract the JSON list from Kaggle CLI output, tolerating a paging notice."""
    decoder = json.JSONDecoder()
    for start, character in enumerate(output):
        if character != "[":
            continue
        try:
            parsed, _ = decoder.raw_decode(output[start:])
        except json.JSONDecodeError:
            continue
        if isinstance(parsed, list) and all(isinstance(item, dict) for item in parsed):
            return parsed
    raise ValueError("Could not find a JSON array in `kaggle kernels list` output.")


def validate_kernel_ref(ref: Any) -> tuple[str, str]:
    """Validate an API-provided notebook reference before using it in paths/argv."""
    if not isinstance(ref, str) or not KERNEL_REF_RE.fullmatch(ref):
        raise ValueError(f"Invalid Kaggle notebook reference returned by the API: {ref!r}")
    owner, slug = ref.split("/", 1)
    if owner in {".", ".."} or slug in {".", ".."} or owner.startswith("-") or slug.startswith("-"):
        raise ValueError(f"Unsafe Kaggle notebook reference returned by the API: {ref!r}")
    return owner, slug


def normalize_sources(value: Any) -> list[str]:
    """Normalize Kaggle metadata source fields to a sorted, de-duplicated list."""
    if value is None:
        return []
    values: Iterable[Any] = value if isinstance(value, (list, tuple, set)) else [value]
    normalized = {str(item).strip() for item in values if item is not None and str(item).strip()}
    return sorted(normalized)


def source_references(metadata: dict[str, Any]) -> dict[str, list[str]]:
    """Return dependency references without downloading potentially restricted data."""
    return {
        "competitions": normalize_sources(metadata.get("competition_sources")),
        "datasets": normalize_sources(metadata.get("dataset_sources")),
        "kernels": normalize_sources(metadata.get("kernel_sources")),
        "models": normalize_sources(metadata.get("model_sources")),
    }


def _read_notebook_code(path: Path) -> tuple[list[str], int]:
    """Read code-cell source from an ipynb file; never execute notebook contents."""
    try:
        with path.open("r", encoding="utf-8") as notebook_file:
            notebook = json.load(notebook_file)
    except (OSError, UnicodeError, json.JSONDecodeError):
        return [], 0

    code: list[str] = []
    code_cells = 0
    for cell in notebook.get("cells", []):
        if not isinstance(cell, dict) or cell.get("cell_type") != "code":
            continue
        source = cell.get("source", "")
        if isinstance(source, list):
            source = "".join(str(part) for part in source)
        elif not isinstance(source, str):
            source = str(source)
        code.append(source)
        code_cells += 1
    return code, code_cells


def inspect_source_tree(source_dir: Path) -> dict[str, Any]:
    """Collect basic structural signals and imports from source files statically."""
    code_file_count = 0
    notebook_count = 0
    code_cell_count = 0
    source_lines = 0
    imports: set[str] = set()
    file_errors: list[str] = []

    for path in sorted(source_dir.rglob("*")):
        if not path.is_file() or path.is_symlink() or path.suffix.lower() not in SOURCE_EXTENSIONS:
            continue
        code_file_count += 1
        if path.suffix.lower() == ".ipynb":
            notebook_count += 1
            parts, cells = _read_notebook_code(path)
            code_cell_count += cells
            source = "\n".join(parts)
            if not parts:
                file_errors.append(f"Could not parse notebook: {path.relative_to(source_dir).as_posix()}")
        else:
            try:
                source = path.read_text(encoding="utf-8", errors="replace")
            except OSError as exc:
                file_errors.append(f"Could not read source file {path.name}: {exc.__class__.__name__}")
                continue
        source_lines += len(source.splitlines())
        for line in source.splitlines():
            match = PYTHON_IMPORT_RE.match(line)
            if match:
                imports.add(match.group(1).split(".", 1)[0])

    return {
        "source_file_count": code_file_count,
        "notebook_count": notebook_count,
        "notebook_code_cell_count": code_cell_count,
        "source_line_count": source_lines,
        "python_import_roots": sorted(imports),
        "parse_notes": file_errors,
    }


def inventory_files(root: Path) -> list[dict[str, Any]]:
    """List downloaded files with sizes and hashes for integrity/reference."""
    inventory: list[dict[str, Any]] = []
    if not root.exists():
        return inventory
    for path in sorted(root.rglob("*")):
        if not path.is_file() or path.is_symlink():
            continue
        digest = hashlib.sha256()
        with path.open("rb") as file_handle:
            for chunk in iter(lambda: file_handle.read(1024 * 1024), b""):
                digest.update(chunk)
        inventory.append(
            {
                "path": path.relative_to(root).as_posix(),
                "size_bytes": path.stat().st_size,
                "sha256": digest.hexdigest(),
            }
        )
    return inventory


def _markdown_cell(value: Any) -> str:
    text = str(value if value is not None else "")
    return text.replace("|", "\\|").replace("\r", " ").replace("\n", " ")


def _load_metadata(source_dir: Path) -> dict[str, Any]:
    metadata_path = source_dir / "kernel-metadata.json"
    if not metadata_path.is_file():
        return {}
    try:
        value = json.loads(metadata_path.read_text(encoding="utf-8"))
    except (OSError, UnicodeError, json.JSONDecodeError):
        return {}
    return value if isinstance(value, dict) else {}


def build_analysis_report(entries: list[dict[str, Any]]) -> str:
    lines = [
        "# Kaggle top-entry static inventory",
        "",
        "This report describes files and dependency references only. Downloaded notebook code was **not executed**.",
        "The ordering is the Kaggle API's `scoreDescending` ordering. The current CLI list response does not expose exact score values.",
        "Raw competition/dataset inputs are not mirrored; their source references are recorded in each entry's metadata.",
        "",
        "| Rank | Notebook | Title | Notebooks | Source files | Output files | Logs | Input refs |",
        "|---:|---|---|---:|---:|---:|---:|---:|",
    ]
    for entry in entries:
        output_files = entry.get("output_files", [])
        log_count = sum(Path(file_info["path"]).suffix.lower() == ".log" for file_info in output_files)
        refs = entry.get("input_sources", {})
        input_ref_count = sum(len(values) for values in refs.values())
        source_stats = entry.get("static_analysis", {})
        lines.append(
            "| {rank} | `{ref}` | {title} | {notebooks} | {source_files} | {outputs} | {logs} | {inputs} |".format(
                rank=entry.get("rank", ""),
                ref=_markdown_cell(entry.get("ref", "")),
                title=_markdown_cell(entry.get("title", "")),
                notebooks=source_stats.get("notebook_count", 0),
                source_files=source_stats.get("source_file_count", 0),
                outputs=len(output_files),
                logs=log_count,
                inputs=input_ref_count,
            )
        )

    lines.extend(["", "## Per-entry static signals", ""])
    for entry in entries:
        stats = entry.get("static_analysis", {})
        refs = entry.get("input_sources", {})
        source_names = [f"{category}: {', '.join(values)}" for category, values in refs.items() if values]
        imports = stats.get("python_import_roots", [])
        lines.extend(
            [
                f"### Rank {entry.get('rank')}: `{_markdown_cell(entry.get('ref', ''))}`",
                "",
                f"- Retrieval: source `{entry.get('source_status', 'unknown')}`, outputs/logs `{entry.get('output_status', 'unknown')}`.",
                f"- Source lines: {stats.get('source_line_count', 0)}; notebook code cells: {stats.get('notebook_code_cell_count', 0)}.",
                f"- Python import roots (static text scan): {', '.join(imports) if imports else 'none detected'}.",
                f"- Input dependencies: {'; '.join(_markdown_cell(name) for name in source_names) if source_names else 'none listed in metadata'}.",
                "",
            ]
        )
    return "\n".join(lines)


def _save_error(directory: Path, message: str) -> None:
    directory.mkdir(parents=True, exist_ok=True)
    (directory / "download-error.txt").write_text(message[:2000] + "\n", encoding="utf-8")


def download_top_entries(output_dir: Path) -> dict[str, Any]:
    if output_dir.exists() and any(output_dir.iterdir()):
        raise ValueError(f"Refusing to overwrite non-empty output directory: {output_dir}")
    output_dir.mkdir(parents=True, exist_ok=True)

    print(f"Listing {TOP_N} kernels for {COMPETITION_SLUG} by {SORT_BY} …", flush=True)
    listing_text = run_kaggle(
        [
            "kernels",
            "list",
            "--competition",
            COMPETITION_SLUG,
            "--sort-by",
            SORT_BY,
            "--page",
            "1",
            "--page-size",
            str(TOP_N),
            "--format",
            "json",
        ]
    )
    listing = parse_listing_output(listing_text)
    if len(listing) < TOP_N:
        raise RuntimeError(f"Kaggle returned only {len(listing)} entries; expected {TOP_N}.")

    entries_dir = output_dir / "entries"
    entries_dir.mkdir()
    records: list[dict[str, Any]] = []
    seen_refs: set[str] = set()

    for rank, row in enumerate(listing[:TOP_N], start=1):
        ref = row.get("ref")
        owner, slug = validate_kernel_ref(ref)
        if ref in seen_refs:
            raise RuntimeError(f"Kaggle returned a duplicate notebook reference: {ref}")
        seen_refs.add(ref)

        entry_dir = entries_dir / f"{rank:02d}-{owner}-{slug}"
        source_dir = entry_dir / "source"
        output_subdir = entry_dir / "outputs"
        source_dir.mkdir(parents=True)
        output_subdir.mkdir()
        record: dict[str, Any] = {
            "rank": rank,
            "ref": ref,
            "title": row.get("title", ""),
            "author": row.get("author", ""),
            "score": row.get("score"),
            "listing_metadata": row,
            "source_status": "pending",
            "output_status": "pending",
        }
        print(f"[{rank}/{TOP_N}] Pulling {ref}", flush=True)
        try:
            run_kaggle(["kernels", "pull", ref, "--path", str(source_dir), "--metadata"])
            record["source_status"] = "downloaded"
        except KaggleCliError as exc:
            record["source_status"] = "failed"
            _save_error(source_dir, str(exc))
            print(f"Warning: source retrieval failed for {ref}: {exc}", file=sys.stderr, flush=True)

        if record["source_status"] == "downloaded":
            print(f"[{rank}/{TOP_N}] Fetching published outputs/logs for {ref}", flush=True)
            try:
                run_kaggle(["kernels", "output", ref, "--path", str(output_subdir), "--force"])
                record["output_status"] = "downloaded"
            except KaggleCliError as exc:
                record["output_status"] = "failed"
                _save_error(output_subdir, str(exc))
                print(f"Warning: output retrieval failed for {ref}: {exc}", file=sys.stderr, flush=True)
        else:
            record["output_status"] = "skipped (source unavailable)"

        metadata = _load_metadata(source_dir)
        record["input_sources"] = source_references(metadata)
        record["static_analysis"] = inspect_source_tree(source_dir)
        record["source_files"] = inventory_files(source_dir)
        record["output_files"] = inventory_files(output_subdir)
        records.append(record)

    manifest = {
        "competition": COMPETITION_SLUG,
        "retrieved_at_utc": datetime.now(timezone.utc).isoformat(),
        "query": {
            "sort_by": SORT_BY,
            "requested_count": TOP_N,
            "browser_filter_reproduced": False,
            "browser_filter_note": "The Kaggle CLI listing does not expose the browser's excludeNonAccessedDatasources parameter.",
        },
        "execution_policy": "Downloaded notebook code was never executed.",
        "input_data_policy": "Raw competition/dataset archives were not downloaded; dependency references were recorded.",
        "entries": records,
    }
    (output_dir / "manifest.json").write_text(json.dumps(manifest, indent=2, ensure_ascii=False) + "\n", encoding="utf-8")
    (output_dir / "analysis.md").write_text(build_analysis_report(records), encoding="utf-8")
    print(f"Research bundle written to {output_dir}", flush=True)
    return manifest


def main(argv: Sequence[str] | None = None) -> int:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument(
        "--output-dir",
        type=Path,
        default=Path("artifacts/kaggle-top-10"),
        help="Directory for downloaded notebook sources, output files, logs, and inventory.",
    )
    args = parser.parse_args(argv)
    try:
        download_top_entries(args.output_dir)
    except (KaggleCliError, ValueError, RuntimeError) as exc:
        print(f"Error: {exc}", file=sys.stderr)
        return 1
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
