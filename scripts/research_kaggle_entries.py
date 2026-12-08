#!/usr/bin/env python3
"""Fetch and statically inventory the current top Kaggle competition notebooks.

Downloaded competitor content is untrusted. This script never executes it.
"""
from __future__ import annotations

import csv
import json
import os
import re
import shutil
import subprocess
import sys
from pathlib import Path
from typing import Any

COMPETITION = "generalist-gaming-agent"
ROOT = Path("research")
TOP_N = 10


def run(args: list[str], *, log: Path, check: bool = True) -> subprocess.CompletedProcess[str]:
    """Run Kaggle CLI with output captured to a per-entry log."""
    result = subprocess.run(args, text=True, stdout=subprocess.PIPE, stderr=subprocess.STDOUT)
    log.parent.mkdir(parents=True, exist_ok=True)
    log.write_text("$ " + " ".join(args) + "\n" + result.stdout, encoding="utf-8")
    if check and result.returncode:
        raise RuntimeError(f"Command failed ({result.returncode}); see {log}")
    return result


def safe_name(value: str) -> str:
    value = re.sub(r"[^A-Za-z0-9_.-]+", "_", value).strip("._")
    return value[:120] or "entry"


def get_listing() -> list[dict[str, str]]:
    listing_path = ROOT / "listing.csv"
    result = run(
        ["kaggle", "kernels", "list", "--competition", COMPETITION,
         "--sort-by", "scoreDescending", "--page-size", "100", "--csv"],
        log=ROOT / "logs" / "listing.log",
    )
    listing_path.write_text(result.stdout, encoding="utf-8")
    rows = list(csv.DictReader(result.stdout.splitlines()))
    # Kaggle CLI versions may vary in header case; normalize without losing original columns.
    normalized = [{str(k).strip().lower(): (v or "").strip() for k, v in row.items()} for row in rows]
    for row in normalized:
        if not (row.get("ref") or row.get("kernelref") or row.get("kernel_ref")):
            raise RuntimeError("Kaggle kernel listing did not include a recognizable kernel ref column")
    return normalized[:TOP_N]


def kernel_ref(row: dict[str, str]) -> str:
    ref = row.get("ref") or row.get("kernelref") or row.get("kernel_ref")
    if ref and "/" in ref:
        return ref
    raise ValueError(f"Invalid kernel ref in listing row: {row}")


def inventory_files(path: Path) -> list[dict[str, Any]]:
    entries: list[dict[str, Any]] = []
    for item in sorted(path.rglob("*")):
        if item.is_file():
            try:
                size = item.stat().st_size
            except OSError:
                size = -1
            entries.append({"path": item.relative_to(path).as_posix(), "bytes": size})
    return entries


def static_source_summary(path: Path) -> list[str]:
    """Read source as text and report structure; never import or execute it."""
    try:
        text = path.read_text(encoding="utf-8", errors="replace")
        if len(text) > 2_000_000:
            text = text[:2_000_000]
            truncated = True
        else:
            truncated = False
        imports = sorted(set(re.findall(r"(?m)^\s*(?:import\s+([\w.]+)|from\s+([\w.]+)\s+import)", text)))
        names = sorted({a or b for a, b in imports if a or b})
        result = [f"Source lines: {len(text.splitlines())}; characters inspected: {len(text)}"]
        if names:
            result.append("Imports: " + ", ".join(names[:80]))
        for pattern, label in [
            (r"(?i)\b(?:reward|score|return)\b", "reward/score/return references"),
            (r"(?i)\b(?:observation|action|environment|game)\b", "game interface references"),
            (r"(?i)\b(?:train|learn|policy|model|agent)\b", "learning/agent references"),
            (r"(?i)\b(?:seed|random|numpy\.random)\b", "randomness/seed references"),
        ]:
            count = len(re.findall(pattern, text))
            if count:
                result.append(f"{label}: {count} matches")
        if truncated:
            result.append("Inspection truncated after 2,000,000 characters.")
        return result
    except Exception as exc:
        return [f"Could not inspect source: {type(exc).__name__}: {exc}"]


def static_notebook_summary(path: Path) -> list[str]:
    """Summarize notebook text and code without executing any cell."""
    findings: list[str] = []
    try:
        notebook = json.loads(path.read_text(encoding="utf-8"))
        cells = notebook.get("cells", [])
        code_cells = [c for c in cells if c.get("cell_type") == "code"]
        md_cells = [c for c in cells if c.get("cell_type") == "markdown"]
        code = "\n".join("".join(c.get("source", [])) for c in code_cells)
        markdown = "\n".join("".join(c.get("source", [])) for c in md_cells)
        findings.extend([
            f"Notebook cells: {len(cells)} total; {len(code_cells)} code; {len(md_cells)} markdown",
            f"Code lines: {len(code.splitlines())}; markdown chars: {len(markdown)}",
        ])
        imports = sorted(set(re.findall(r"(?m)^\s*(?:import\s+([\w.]+)|from\s+([\w.]+)\s+import)", code)))
        flat_imports = sorted({a or b for a, b in imports if a or b})
        if flat_imports:
            findings.append("Top-level imports: " + ", ".join(flat_imports[:80]))
        for pattern, label in [
            (r"(?i)\b(?:reward|score|return)\b", "reward/score/return references"),
            (r"(?i)\b(?:observation|action|environment|game)\b", "game interface references"),
            (r"(?i)\b(?:train|learn|policy|model|agent)\b", "learning/agent references"),
            (r"(?i)\b(?:seed|random|numpy\.random)\b", "randomness/seed references"),
        ]:
            count = len(re.findall(pattern, code + "\n" + markdown))
            if count:
                findings.append(f"{label}: {count} matches")
        if any(c.get("outputs") for c in code_cells):
            findings.append("Contains saved cell outputs (not executed by this analysis).")
    except Exception as exc:  # malformed or non-notebook file
        findings.append(f"Could not parse notebook JSON: {type(exc).__name__}: {exc}")
    return findings


def metadata_dataset_sources(source_dir: Path) -> list[str]:
    """Extract explicit dataset attachments from Kaggle kernel metadata when present."""
    metadata = source_dir / "kernel-metadata.json"
    if not metadata.exists():
        return []
    try:
        value = json.loads(metadata.read_text(encoding="utf-8"))
        sources = value.get("dataset_sources", []) if isinstance(value, dict) else []
        if not isinstance(sources, list):
            return []
        return sorted({item.strip() for item in sources
                       if isinstance(item, str) and re.fullmatch(r"[A-Za-z0-9_.-]+/[A-Za-z0-9_.-]+", item.strip())})
    except Exception:
        return []


def main() -> int:
    if not os.environ.get("KAGGLE_API_TOKEN"):
        print("KAGGLE_API_TOKEN is required as an environment secret.", file=sys.stderr)
        return 2
    if ROOT.exists():
        shutil.rmtree(ROOT)
    ROOT.mkdir(parents=True)

    rows = get_listing()
    if not rows:
        raise RuntimeError("Kaggle returned no competition code entries.")

    report: list[str] = [
        "# Kaggle competition code: top entries (static inspection only)", "",
        f"Competition: `{COMPETITION}`", f"Entries requested: {TOP_N}",
        f"Entries returned: {len(rows)}", "",
        "> Downloaded notebooks and scripts are untrusted. No downloaded code was executed.", "",
        "## Shared competition inputs", "",
    ]
    competition_inputs = ROOT / "inputs" / "competition"
    competition_inputs.mkdir(parents=True, exist_ok=True)
    competition_download = run(
        ["kaggle", "competitions", "download", "-c", COMPETITION,
         "--path", str(competition_inputs), "--force"],
        log=ROOT / "logs" / "competition-inputs.log", check=False,
    )
    report.append("- Competition input download: " + ("ok" if competition_download.returncode == 0 else "failed/unavailable (see logs/competition-inputs.log)"))
    for item in inventory_files(competition_inputs):
        report.append(f"- `{item['path']}` ({item['bytes']} bytes)")
    report.append("")

    downloaded_datasets: dict[str, int] = {}
    dataset_inputs = ROOT / "inputs" / "datasets"
    for rank, row in enumerate(rows, 1):
        ref = kernel_ref(row)
        slug = safe_name(ref.replace("/", "__"))
        entry_dir = ROOT / "entries" / f"{rank:02d}_{slug}"
        source_dir = entry_dir / "source"
        output_dir = entry_dir / "outputs"
        source_dir.mkdir(parents=True)
        output_dir.mkdir(parents=True)
        (entry_dir / "listing_row.json").write_text(json.dumps(row, indent=2), encoding="utf-8")
        pull = run(["kaggle", "kernels", "pull", ref, "--path", str(source_dir), "--metadata"],
                   log=entry_dir / "pull.log", check=False)
        dataset_refs = metadata_dataset_sources(source_dir)
        entry_input_status: list[tuple[str, int]] = []
        for dataset_ref in dataset_refs:
            if dataset_ref not in downloaded_datasets:
                dataset_dir = dataset_inputs / safe_name(dataset_ref.replace("/", "__"))
                dataset_dir.mkdir(parents=True, exist_ok=True)
                dataset_result = run(
                    ["kaggle", "datasets", "download", dataset_ref, "--path", str(dataset_dir), "--force"],
                    log=ROOT / "logs" / f"dataset-{safe_name(dataset_ref.replace('/', '__'))}.log",
                    check=False,
                )
                downloaded_datasets[dataset_ref] = dataset_result.returncode
            entry_input_status.append((dataset_ref, downloaded_datasets[dataset_ref]))
        output = run(["kaggle", "kernels", "output", ref, "--path", str(output_dir), "--force"],
                     log=entry_dir / "output.log", check=False)
        status = run(["kaggle", "kernels", "status", ref], log=entry_dir / "status.log", check=False)
        report.extend([f"## {rank}. `{ref}`", ""])
        for key in ("title", "author", "score", "lastRunTime", "language", "kernelType", "totalVotes"):
            if row.get(key.lower()):
                report.append(f"- {key}: {row[key.lower()]}")
        report.extend([
            f"- Source pull: {'ok' if pull.returncode == 0 else 'failed (see pull.log)'}",
            f"- Output download: {'ok' if output.returncode == 0 else 'failed/unavailable (see output.log)'}",
            f"- Status query: {'ok' if status.returncode == 0 else 'failed (see status.log)'}",
            "- Attached datasets:",
        ])
        if entry_input_status:
            for dataset_ref, return_code in entry_input_status:
                report.append(f"  - `{dataset_ref}`: {'downloaded' if return_code == 0 else 'failed/unavailable (see logs)'}")
        else:
            report.append("  - No dataset attachments identified in kernel metadata.")
        report.append("- Files:")
        files = inventory_files(entry_dir)
        if not files:
            report.append("  - (none)")
        for item in files:
            if item["path"].endswith(".log") or item["path"] == "listing_row.json":
                continue
            report.append(f"  - `{item['path']}` ({item['bytes']} bytes)")
            file_path = entry_dir / item["path"]
            if file_path.suffix.lower() == ".ipynb":
                report.extend("  - " + line for line in static_notebook_summary(file_path))
            elif file_path.suffix.lower() in {".py", ".r", ".jl", ".sql"}:
                report.extend("  - " + line for line in static_source_summary(file_path))
        report.append("")

    (ROOT / "REPORT.md").write_text("\n".join(report) + "\n", encoding="utf-8")
    # Manifest provides a machine-readable inventory while keeping large files out of Git.
    (ROOT / "manifest.json").write_text(json.dumps({
        "competition": COMPETITION,
        "requested_top_n": TOP_N,
        "entries": [{"rank": i + 1, "ref": kernel_ref(row), "listing": row}
                    for i, row in enumerate(rows)],
        "files": inventory_files(ROOT),
        "executed_downloaded_code": False,
    }, indent=2), encoding="utf-8")
    print(f"Static research complete: {len(rows)} entries; see {ROOT / 'REPORT.md'}")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
