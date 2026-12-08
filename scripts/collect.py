#!/usr/bin/env python3
"""Collect the live top competition notebooks without executing their code."""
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
OUT = Path("collection")
TOP_N = 10


def run(args: list[str], target: Path, log_name: str) -> subprocess.CompletedProcess[str]:
    """Run a Kaggle CLI command and retain its stdout/stderr in the artifact."""
    target.mkdir(parents=True, exist_ok=True)
    proc = subprocess.run(args, stdout=subprocess.PIPE, stderr=subprocess.STDOUT,
                          text=True, errors="replace", check=False)
    (target / log_name).write_text("$ " + " ".join(args) + "\n" + proc.stdout,
                                  encoding="utf-8")
    return proc


def safe_name(value: str) -> str:
    return re.sub(r"[^A-Za-z0-9_.-]+", "_", value).strip("._")[:120] or "entry"


def files_under(path: Path) -> list[dict[str, Any]]:
    result = []
    for item in sorted(path.rglob("*")):
        if item.is_file():
            result.append({"path": item.relative_to(path).as_posix(), "bytes": item.stat().st_size})
    return result


def listing() -> tuple[str, list[dict[str, str]]]:
    log_dir = OUT / "logs"
    proc = run(["kaggle", "kernels", "list", "--competition", COMPETITION,
                "--sort-by", "scoreDescending", "--page-size", "100", "--csv"],
               log_dir, "listing.log")
    if proc.returncode:
        raise RuntimeError("Could not query the Kaggle competition code listing; see logs/listing.log")
    (OUT / "listing.csv").write_text(proc.stdout, encoding="utf-8")
    rows = [{str(k).strip().lower(): (v or "").strip()
             for k, v in row.items()} for row in csv.DictReader(proc.stdout.splitlines())]
    for row in rows:
        if not (row.get("ref") or row.get("kernelref") or row.get("kernel_ref")):
            raise RuntimeError("Kernel listing has no recognizable reference column")
    return proc.stdout, rows[:TOP_N]


def get_ref(row: dict[str, str]) -> str:
    ref = row.get("ref") or row.get("kernelref") or row.get("kernel_ref") or ""
    if not re.fullmatch(r"[A-Za-z0-9_.-]+/[A-Za-z0-9_.-]+(?:/[0-9]+)?", ref):
        raise ValueError(f"Unexpected kernel reference: {ref!r}")
    return ref


def attached_sources(source_dir: Path, key: str) -> list[str]:
    metadata = source_dir / "kernel-metadata.json"
    if not metadata.is_file():
        return []
    try:
        value = json.loads(metadata.read_text(encoding="utf-8"))
        sources = value.get(key, []) if isinstance(value, dict) else []
        if not isinstance(sources, list):
            return []
        if key == "dataset_sources":
            pattern = r"[A-Za-z0-9_.-]+/[A-Za-z0-9_.-]+"
        else:
            pattern = r"[A-Za-z0-9_.-]+"
        return sorted({x.strip() for x in sources
                       if isinstance(x, str) and re.fullmatch(pattern, x.strip())})
    except (OSError, json.JSONDecodeError):
        return []


def static_summary(path: Path) -> list[str]:
    """Summarize notebook/source structure and common strategy signals; never execute."""
    try:
        if path.suffix.lower() == ".ipynb":
            notebook = json.loads(path.read_text(encoding="utf-8"))
            cells = notebook.get("cells", [])
            code_cells = [cell for cell in cells if cell.get("cell_type") == "code"]
            markdown_cells = [cell for cell in cells if cell.get("cell_type") == "markdown"]
            code = "\n".join("".join(cell.get("source", [])) for cell in code_cells)
            markdown = "\n".join("".join(cell.get("source", [])) for cell in markdown_cells)
            result = [f"Notebook: {len(cells)} cells ({len(code_cells)} code, {len(markdown_cells)} markdown); {len(code.splitlines())} code lines"]
        elif path.suffix.lower() in {".py", ".r", ".jl", ".sql"}:
            code = path.read_text(encoding="utf-8", errors="replace")[:2_000_000]
            markdown = ""
            result = [f"Source: {len(code.splitlines())} lines; first 2,000,000 characters at most inspected"]
        else:
            return []
        imports = sorted({a or b for a, b in re.findall(
            r"(?m)^\s*(?:import\s+([\w.]+)|from\s+([\w.]+)\s+import)", code) if a or b})
        if imports:
            result.append("Imports: " + ", ".join(imports[:80]))
        for pattern, label in [
            (r"(?i)\b(?:reward|score|return)\b", "reward/score/return"),
            (r"(?i)\b(?:observation|action|environment|game)\b", "game interface"),
            (r"(?i)\b(?:train|learn|policy|model|agent|coach)\b", "agent/learning"),
            (r"(?i)\b(?:seed|random|numpy\.random)\b", "randomness/seeding"),
            (r"(?i)\b(?:actor|stateful|cache|timeout|latency)\b", "runtime/architecture"),
        ]:
            count = len(re.findall(pattern, code + "\n" + markdown))
            if count:
                result.append(f"{label} references: {count}")
        if path.suffix.lower() == ".ipynb" and any(cell.get("outputs") for cell in code_cells):
            result.append("Saved cell outputs are present; they were not executed or interpreted.")
        return result
    except Exception as exc:
        return [f"Static inspection error: {type(exc).__name__}: {exc}"]


def download_inputs(refs: list[str], kind: str, downloaded: dict[tuple[str, str], int]) -> None:
    for ref in refs:
        key = (kind, ref)
        if key in downloaded:
            continue
        folder = OUT / "inputs" / kind / safe_name(ref.replace("/", "__"))
        folder.mkdir(parents=True, exist_ok=True)
        if kind == "datasets":
            args = ["kaggle", "datasets", "download", ref, "--path", str(folder), "--force"]
        else:
            args = ["kaggle", "competitions", "download", "-c", ref, "--path", str(folder), "--force"]
        result = run(args, OUT / "logs", f"{kind}-{safe_name(ref.replace('/', '__'))}.log")
        downloaded[key] = result.returncode


def main() -> int:
    if not os.environ.get("KAGGLE_API_TOKEN"):
        print("KAGGLE_API_TOKEN is required as an Actions secret.", file=sys.stderr)
        return 2
    if OUT.is_symlink():
        raise RuntimeError("Refusing to replace a symlink at collection/")
    if OUT.exists():
        shutil.rmtree(OUT)
    OUT.mkdir(parents=True)
    _, rows = listing()
    if not rows:
        raise RuntimeError("Kaggle returned no competition code entries")

    report: list[str] = [
        "# Live top-entry collection and static review", "",
        f"Competition: `{COMPETITION}`", f"Entries requested: {TOP_N}",
        f"Entries found: {len(rows)}", "",
        "> Downloaded notebooks, scripts, metadata, outputs, and logs are untrusted. None of their code was executed.", "",
    ]
    input_results: dict[tuple[str, str], int] = {}
    competition_input_dir = OUT / "inputs" / "competition"
    competition_input_dir.mkdir(parents=True, exist_ok=True)
    competition_result = run(
        ["kaggle", "competitions", "download", "-c", COMPETITION,
         "--path", str(competition_input_dir), "--force"],
        OUT / "logs", "competition-inputs.log")
    report.extend(["## Shared competition inputs", "",
                   f"- Download: {'ok' if competition_result.returncode == 0 else 'failed/unavailable (see logs/competition-inputs.log)'}"])
    for file in files_under(OUT / "inputs" / "competition"):
        report.append(f"- `{file['path']}` ({file['bytes']} bytes)")
    report.append("")

    entry_manifest = []
    for rank, row in enumerate(rows, 1):
        ref = get_ref(row)
        entry_dir = OUT / "entries" / f"{rank:02d}_{safe_name(ref.replace('/', '__'))}"
        source_dir, output_dir = entry_dir / "source", entry_dir / "output"
        pull = run(["kaggle", "kernels", "pull", ref, "--path", str(source_dir), "--metadata"],
                   entry_dir, "pull.log")
        dataset_refs = attached_sources(source_dir, "dataset_sources")
        competition_refs = attached_sources(source_dir, "competition_sources")
        download_inputs(dataset_refs, "datasets", input_results)
        download_inputs(competition_refs, "competitions", input_results)
        output = run(["kaggle", "kernels", "output", ref, "--path", str(output_dir), "--force"],
                     entry_dir, "output.log")
        logs = run(["kaggle", "kernels", "logs", ref], entry_dir, "execution.log")
        report.extend([f"## {rank}. `{ref}`", ""])
        for key in ("title", "author", "score", "lastruntime", "language", "kerneltype", "totalvotes"):
            if row.get(key):
                report.append(f"- {key}: {row[key]}")
        report.extend([
            f"- Source/metadata: {'ok' if pull.returncode == 0 else 'failed (pull.log)'}",
            f"- Outputs: {'ok' if output.returncode == 0 else 'failed/unavailable (output.log)'}",
            f"- Execution logs: {'ok' if logs.returncode == 0 else 'failed/unavailable (execution.log)'}",
            "- Attached inputs:",
        ])
        attached = [("datasets", ref) for ref in dataset_refs] + [("competitions", ref) for ref in competition_refs]
        if not attached:
            report.append("  - No attached sources listed in metadata.")
        for kind, source_ref in attached:
            result_code = input_results[(kind, source_ref)]
            report.append(f"  - `{kind}/{source_ref}`: {'downloaded' if result_code == 0 else 'failed/unavailable (see logs)'}")
        report.append("- Source files and static inspection:")
        source_files = files_under(source_dir)
        for item in source_files:
            file_path = source_dir / item["path"]
            report.append(f"  - `{item['path']}` ({item['bytes']} bytes)")
            report.extend("    - " + line for line in static_summary(file_path))
        report.append("- Runtime output and collection logs:")
        runtime_files = [item for item in files_under(entry_dir)
                         if not item["path"].startswith("source/")]
        if runtime_files:
            for item in runtime_files:
                report.append(f"  - `{item['path']}` ({item['bytes']} bytes)")
        else:
            report.append("  - No runtime output or logs were returned.")
        report.append("")
        entry_manifest.append({"rank": rank, "ref": ref, "listing": row,
                               "exit_codes": {"source": pull.returncode,
                                              "output": output.returncode,
                                              "execution_logs": logs.returncode},
                               "dataset_sources": dataset_refs,
                               "competition_sources": competition_refs})
        print(f"[{rank}/{len(rows)}] {ref}: source={pull.returncode}, output={output.returncode}, logs={logs.returncode}", flush=True)

    (OUT / "REPORT.md").write_text("\n".join(report) + "\n", encoding="utf-8")
    (OUT / "manifest.json").write_text(json.dumps({
        "competition": COMPETITION, "requested_top_n": TOP_N,
        "entries": entry_manifest,
        "input_download_exit_codes": {f"{kind}:{ref}": code for (kind, ref), code in input_results.items()},
        "executed_downloaded_code": False,
        "files": files_under(OUT),
    }, indent=2) + "\n", encoding="utf-8")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
