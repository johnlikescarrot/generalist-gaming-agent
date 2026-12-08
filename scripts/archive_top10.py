#!/usr/bin/env python3
"""Download the top-scoring GGA code entries, their outputs, and logs.

Ranking comes from Kaggle's official ``scoreDescending`` kernel-list endpoint.
For each entry we archive both the best-scoring version (when discoverable) and
the current version.  Raw material is written to an ignored artifacts folder;
only a small, redacted manifest should ever be committed.
"""
from __future__ import annotations

import argparse
import csv
import shutil
import sys
from pathlib import Path

from kaggle_session import manual_api
from kaggle_utils import (
    CODE_URL,
    COMPETITION,
    data_sources,
    fetch_public_score,
    file_inventory,
    read_json,
    require_token,
    safe_ref,
    source_list,
    retry_call,
    utc_now,
    write_json,
)

ROOT = Path(__file__).resolve().parents[1]


def parse_args() -> argparse.Namespace:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--output", type=Path, default=ROOT / "artifacts" / "top10")
    parser.add_argument("--count", type=int, default=10)
    parser.add_argument("--page-size", type=int, default=100)
    parser.add_argument("--max-output-mib", type=int, default=2048)
    parser.add_argument("--skip-output", action="store_true")
    return parser.parse_args()


def list_ranked(api, count: int, page_size: int):
    """Fetch enough pages to obtain ``count`` ranked entries."""
    count = max(1, count)
    page_size = min(100, max(1, page_size))
    collected = []
    seen = set()
    for page in range(1, 11):
        kernels = retry_call(
            api.kernels_list,
            competition=COMPETITION,
            sort_by="scoreDescending",
            page=page,
            page_size=page_size,
        )
        if not kernels:
            break
        for kernel in kernels:
            ref = getattr(kernel, "ref", None)
            if not ref or ref in seen:
                continue
            seen.add(ref)
            collected.append(kernel)
        if len(collected) >= count:
            break
    if len(collected) < count:
        raise RuntimeError(f"Kaggle returned only {len(collected)} entries; expected {count}")
    return collected[:count]


def archive_entry(
    api,
    rank: int,
    kernel,
    output_root: Path,
    max_output_bytes: int,
    skip_output: bool,
    session,
) -> dict:
    ref = safe_ref(kernel.ref)
    public = fetch_public_score(ref, session=session)
    best_version = public.get("best_version")
    if not best_version:
        best_version = getattr(kernel, "current_version_number", None)
    best_ref = f"{ref}/{best_version}" if best_version else ref
    folder = output_root / f"{rank:02d}-{ref.replace('/', '-')}"
    folder.mkdir(parents=True, exist_ok=True)

    record = {
        "rank": rank,
        "ref": ref,
        "title": getattr(kernel, "title", ""),
        "author": getattr(kernel, "author", ""),
        "language": getattr(kernel, "language", None),
        "kernel_type": getattr(kernel, "kernel_type", None),
        "current_version": getattr(kernel, "current_version_number", None),
        "best_version": best_version,
        "best_ref": best_ref,
        "public_score": public.get("score"),
        "script_version_id": public.get("script_version_id"),
        "public_metadata_error": public.get("error"),
        "input_sources": data_sources(kernel),
        "archived_at": utc_now(),
        "downloads": {},
    }

    for label, target_ref in (("best", best_ref), ("latest", ref)):
        destination = folder / f"source_{label}"
        if destination.exists():
            shutil.rmtree(destination)
        try:
            api.kernels_pull(target_ref, str(destination), metadata=True)
            record["downloads"][f"source_{label}"] = {"ok": True, "ref": target_ref}
        except Exception as exc:
            record["downloads"][f"source_{label}"] = {"ok": False, "ref": target_ref, "error": str(exc)}

    if not skip_output:
        for label, target_ref in (("best", best_ref), ("latest", ref)):
            destination = folder / f"output_{label}"
            if destination.exists():
                shutil.rmtree(destination)
            try:
                files = source_list(api, target_ref)
                total_bytes = sum(item["bytes"] for item in files)
                record["downloads"][f"output_{label}"] = {
                    "ok": True,
                    "ref": target_ref,
                    "listed_files": files,
                    "listed_bytes": total_bytes,
                }
                if max_output_bytes > 0 and total_bytes > max_output_bytes:
                    record["downloads"][f"output_{label}"].update(
                        {"ok": False, "skipped": "output exceeds --max-output-mib safety limit"}
                    )
                    continue
                api.kernels_output(target_ref, str(destination), force=True, page_size=200)
            except Exception as exc:
                record["downloads"][f"output_{label}"] = {"ok": False, "ref": target_ref, "error": str(exc)}

    record["inventory"] = file_inventory(folder)
    record["source_ok"] = bool(record["downloads"].get("source_best", {}).get("ok"))
    write_json(folder / "entry.json", record)
    return record


def write_manifest(output_root: Path, records: list[dict]) -> None:
    manifest = {
        "competition": COMPETITION,
        "code_listing": CODE_URL,
        "ranking": "Kaggle API scoreDescending; numeric scores enriched from public notebook pages",
        "created_at": utc_now(),
        "count": len(records),
        "entries": records,
        "notice": (
            "Raw competition-derived material is intentionally ignored by Git and "
            "must not be redistributed publicly. See competition rules."
        ),
    }
    write_json(output_root / "manifest.json", manifest)
    with (output_root / "manifest.csv").open("w", newline="", encoding="utf-8") as handle:
        writer = csv.writer(handle)
        writer.writerow(["rank", "ref", "title", "public_score", "best_version", "source_ok"])
        for row in records:
            writer.writerow(
                [row["rank"], row["ref"], row["title"], row["public_score"], row["best_version"], row["source_ok"]]
            )


def main() -> int:
    args = parse_args()
    require_token()
    output_root: Path = args.output.resolve()
    output_root.mkdir(parents=True, exist_ok=True)
    api, _ = manual_api()
    import requests

    records = []
    with requests.Session() as session:
        for rank, kernel in enumerate(list_ranked(api, args.count, args.page_size), start=1):
            print(f"[{rank:02d}] Archiving {kernel.ref}: {kernel.title}", flush=True)
            try:
                record = archive_entry(
                    api,
                    rank,
                    kernel,
                    output_root,
                    args.max_output_mib * 1024 * 1024,
                    args.skip_output,
                    session,
                )
            except Exception as exc:
                record = {
                    "rank": rank,
                    "ref": str(getattr(kernel, "ref", "")),
                    "title": str(getattr(kernel, "title", "")),
                    "source_ok": False,
                    "fatal_error": str(exc),
                }
            records.append(record)
            write_manifest(output_root, records)
            print(
                f"      score={record.get('public_score')} best=V{record.get('best_version')} "
                f"source_ok={record['source_ok']}",
                flush=True,
            )

    successes = sum(bool(row.get("source_ok")) for row in records)
    print(f"Archived {successes}/{len(records)} notebook sources under {output_root}")
    if successes != len(records):
        print("One or more sources failed; inspect manifest.json", file=sys.stderr)
        return 2
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
