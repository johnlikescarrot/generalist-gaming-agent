#!/usr/bin/env python3
"""Collect the top competition notebooks and their published run outputs.

Kaggle credentials are read only from the KAGGLE_API_TOKEN environment variable.
The script never prints environment variables or writes credentials to disk.
"""

from __future__ import annotations

import csv
import io
import json
import os
import re
import subprocess
import sys
from pathlib import Path

COMPETITION = "generalist-gaming-agent"
ROOT = Path("kaggle_collection")


def run_kaggle(args: list[str], log_path: Path, *, allow_failure: bool = False) -> subprocess.CompletedProcess[str]:
    """Run Kaggle CLI command, retaining stdout/stderr without echoing secrets."""
    log_path.parent.mkdir(parents=True, exist_ok=True)
    proc = subprocess.run(
        ["kaggle", *args],
        text=True,
        stdout=subprocess.PIPE,
        stderr=subprocess.STDOUT,
        check=False,
    )
    log_path.write_text(proc.stdout, encoding="utf-8", errors="replace")
    if proc.returncode and not allow_failure:
        # Kaggle CLI errors are useful diagnostic output; credentials are never
        # passed as arguments and the CLI masks credentials in its own output.
        raise RuntimeError(f"Kaggle command failed (exit {proc.returncode}); see {log_path}")
    return proc


def list_refs(limit: int) -> tuple[list[dict[str, str]], str]:
    log = ROOT / "logs" / "list-top-entries.log"
    proc = run_kaggle(
        ["kernels", "list", "--competition", COMPETITION,
         "--sort-by", "scoreDescending", "--page-size", str(limit), "--csv"],
        log,
    )
    rows = list(csv.DictReader(io.StringIO(proc.stdout)))
    # Ignore any CLI informational lines that are not CSV records.
    entries: list[dict[str, str]] = []
    for row in rows:
        ref = (row.get("ref") or "").strip()
        if re.fullmatch(r"[A-Za-z0-9_.-]+/[A-Za-z0-9_.-]+", ref):
            entries.append(row)
    if not entries:
        raise RuntimeError(f"No notebook references found; inspect {log}")
    return entries[:limit], proc.stdout


def source_refs(metadata_path: Path, field: str) -> list[str]:
    """Read source identifiers from Kaggle's pulled kernel metadata, if present."""
    try:
        metadata = json.loads(metadata_path.read_text(encoding="utf-8"))
    except (OSError, json.JSONDecodeError):
        return []
    raw_sources = metadata.get(field, [])
    if not isinstance(raw_sources, list):
        return []
    refs: list[str] = []
    for item in raw_sources:
        value = item if isinstance(item, str) else (item.get("ref") or item.get("source") if isinstance(item, dict) else "")
        value = str(value).strip()
        if value and value not in refs:
            refs.append(value)
    return refs


def main() -> int:
    token = os.environ.get("KAGGLE_API_TOKEN", "")
    if not token:
        print("Missing KAGGLE_API_TOKEN. Add it as a GitHub Actions repository secret.", file=sys.stderr)
        return 2
    try:
        limit = int(os.environ.get("TOP_N", "10"))
    except ValueError:
        print("TOP_N must be an integer from 1 to 10.", file=sys.stderr)
        return 2
    if not 1 <= limit <= 10:
        print("TOP_N must be an integer from 1 to 10.", file=sys.stderr)
        return 2

    ROOT.mkdir(parents=True, exist_ok=True)
    entries, _ = list_refs(limit)
    manifest: dict[str, object] = {
        "competition": COMPETITION,
        "requested_count": limit,
        "sort": "scoreDescending (Kaggle API)",
        "entries": [],
        "notes": [
            "Kaggle's list endpoint determines ranking; this manifest records the returned order.",
            "Published kernel outputs are fetched when available. Kaggle may restrict individual files or inputs.",
            "Notebook metadata is retained to identify declared competition and dataset sources.",
        ],
    }
    results: list[dict[str, object]] = []
    failures = 0
    downloaded_sources: dict[tuple[str, str], str] = {}
    for rank, row in enumerate(entries, start=1):
        ref = row["ref"].strip()
        owner, slug = ref.split("/", 1)
        safe_ref = re.sub(r"[^A-Za-z0-9_.-]", "_", f"{owner}__{slug}")
        entry_dir = ROOT / f"{rank:02d}_{safe_ref}"
        entry_dir.mkdir(parents=True, exist_ok=True)
        record: dict[str, object] = {
            "rank": rank,
            "ref": ref,
            "title": row.get("title", ""),
            "author": row.get("author", ""),
            "lastRunTime": row.get("lastRunTime", ""),
            "totalVotes": row.get("totalVotes", ""),
            "files": {},
        }
        try:
            run_kaggle(
                ["kernels", "pull", ref, "--path", str(entry_dir), "--metadata"],
                entry_dir / "pull.log",
            )
            record["files"]["notebook_and_metadata"] = "pulled"
        except Exception as exc:  # continue collecting other ranked entries
            failures += 1
            record["files"]["notebook_and_metadata"] = f"failed: {exc}"

        # Fetch the exact declared data sources too, when the API exposes them.
        # Downloads are deduplicated across entries and are retained as archives.
        metadata_files = list(entry_dir.glob("kernel-metadata.json"))
        source_manifest: list[dict[str, str]] = []
        if metadata_files:
            for source_type, metadata_field in (("dataset", "dataset_sources"), ("competition", "competition_sources")):
                for source_ref in source_refs(metadata_files[0], metadata_field):
                    cache_key = (source_type, source_ref)
                    if cache_key in downloaded_sources:
                        source_manifest.append({"type": source_type, "ref": source_ref, "status": "already downloaded"})
                        continue
                    if not re.fullmatch(r"[A-Za-z0-9_.-]+(?:/[A-Za-z0-9_.-]+)?", source_ref):
                        source_manifest.append({"type": source_type, "ref": source_ref, "status": "skipped: invalid source reference"})
                        continue
                    source_dir = ROOT / "declared-inputs" / source_type / re.sub(r"[^A-Za-z0-9_.-]", "_", source_ref)
                    source_dir.mkdir(parents=True, exist_ok=True)
                    if source_type == "dataset":
                        cmd = ["datasets", "download", source_ref, "--path", str(source_dir)]
                    else:
                        cmd = ["competitions", "download", source_ref, "--path", str(source_dir)]
                    log_name = re.sub(r"[^A-Za-z0-9_.-]", "_", source_ref)
                    proc = run_kaggle(cmd, entry_dir / f"input-{source_type}-{log_name}.log", allow_failure=True)
                    status = "downloaded" if proc.returncode == 0 else f"failed (exit {proc.returncode})"
                    if proc.returncode == 0:
                        downloaded_sources[cache_key] = str(source_dir)
                    else:
                        failures += 1
                    source_manifest.append({"type": source_type, "ref": source_ref, "status": status})
        record["declared_inputs"] = source_manifest

        output_dir = entry_dir / "output"
        try:
            run_kaggle(
                ["kernels", "output", ref, "--path", str(output_dir), "--force"],
                entry_dir / "output.log",
                allow_failure=True,
            )
            files = sorted(str(p.relative_to(entry_dir)) for p in output_dir.rglob("*") if p.is_file()) if output_dir.exists() else []
            record["files"]["published_outputs"] = files
        except Exception as exc:
            failures += 1
            record["files"]["published_outputs"] = f"failed: {exc}"

        results.append(record)
        # Write progress continuously so the artifact still has a useful index
        # if one of the later entries fails or the job is interrupted.
        manifest["entries"] = results
        (ROOT / "manifest.json").write_text(json.dumps(manifest, indent=2), encoding="utf-8")

    # Competition input data is shared among entries. Download once and retain
    # the CLI log; not all inputs are necessarily accessible to every account.
    competition_dir = ROOT / "competition-inputs"
    competition_dir.mkdir(parents=True, exist_ok=True)
    input_result = run_kaggle(
        ["competitions", "download", "--competition", COMPETITION, "--path", str(competition_dir)],
        ROOT / "logs" / "competition-download.log",
        allow_failure=True,
    )
    manifest["competition_input_download"] = "success" if input_result.returncode == 0 else f"failed (exit {input_result.returncode}); see logs/competition-download.log"
    manifest["entries"] = results
    (ROOT / "manifest.json").write_text(json.dumps(manifest, indent=2), encoding="utf-8")

    print(f"Collected {len(results)} ranked entries; {failures} notebook/output operation(s) failed.")
    print(f"Review artifact contents and manifest at {ROOT}/manifest.json")
    return 0 if results else 1


if __name__ == "__main__":
    raise SystemExit(main())
