#!/usr/bin/env python3
"""Collect the current top-scoring public GGA notebooks and run artifacts.

The Kaggle CLI handles authenticated notebook source/metadata and run outputs.
We intentionally do not fetch competition datasets, model weights, or notebook
input data automatically: these can be many gigabytes and may have separate
licenses/access rules. Their references are retained in the downloaded metadata.
"""
from __future__ import annotations

import csv
import hashlib
import json
import os
import re
import subprocess
import sys
from datetime import datetime, timezone
from pathlib import Path
from typing import Any

COMPETITION = "generalist-gaming-agent"
OUT = Path(os.environ.get("GGA_ARTIFACT_DIR", "artifacts/top-entries"))
TOP_N = int(os.environ.get("GGA_TOP_N", "10"))


def run(args: list[str], *, cwd: Path | None = None) -> subprocess.CompletedProcess[str]:
    return subprocess.run(args, cwd=cwd, text=True, stdout=subprocess.PIPE,
                          stderr=subprocess.STDOUT, check=False)


def safe_name(ref: str) -> str:
    return re.sub(r"[^A-Za-z0-9._-]+", "_", ref.strip("/"))


def write_text(path: Path, text: str) -> None:
    path.parent.mkdir(parents=True, exist_ok=True)
    path.write_text(text, encoding="utf-8")


def file_inventory(root: Path) -> list[dict[str, Any]]:
    result = []
    for path in sorted(root.rglob("*")):
        if path.is_file():
            digest = hashlib.sha256()
            with path.open("rb") as stream:
                for block in iter(lambda: stream.read(1024 * 1024), b""):
                    digest.update(block)
            result.append({"path": str(path.relative_to(root)), "bytes": path.stat().st_size,
                           "sha256": digest.hexdigest()})
    return result


def main() -> int:
    if not os.environ.get("KAGGLE_API_TOKEN"):
        print("KAGGLE_API_TOKEN is not set. Add it as a GitHub Actions repository secret.", file=sys.stderr)
        return 2
    if TOP_N < 1 or TOP_N > 100:
        print("GGA_TOP_N must be between 1 and 100", file=sys.stderr)
        return 2

    OUT.mkdir(parents=True, exist_ok=True)
    listing = run(["kaggle", "kernels", "list", "--competition", COMPETITION,
                   "--kernel-type", "notebook", "--sort-by", "scoreDescending",
                   "--page-size", "100", "--csv"])
    write_text(OUT / "listing-command.log", listing.stdout)
    if listing.returncode:
        print(listing.stdout, file=sys.stderr)
        return listing.returncode

    rows = list(csv.DictReader(listing.stdout.splitlines()))
    # Kaggle CLI versions may vary in column naming, but public results include a ref.
    ref_field = next((key for key in ("ref", "kernelRef", "kernel_ref")
                      if rows and key in rows[0]), None)
    if not ref_field:
        print("Could not find a kernel reference in Kaggle's CSV response. See listing-command.log.",
              file=sys.stderr)
        return 3

    # The API applies scoreDescending on the server. Preserve its order; don't infer
    # ranks from vote counts or titles if a particular CLI version omits the score.
    rows = [row for row in rows if row.get(ref_field)]
    chosen = rows[:TOP_N]
    if len(chosen) < TOP_N:
        print(f"Kaggle returned {len(chosen)} entries; expected {TOP_N}.", file=sys.stderr)

    manifest: dict[str, Any] = {
        "competition": COMPETITION,
        "retrieved_at_utc": datetime.now(timezone.utc).isoformat(),
        "requested_top_n": TOP_N,
        "returned": len(chosen),
        "entries": [],
        "notes": [
            "Source notebooks, Kaggle kernel metadata, and latest downloadable run outputs are collected.",
            "Notebook input files and run logs are not fully exposed by the standard Kaggle CLI.",
            "Attached dataset/model/competition references are in kernel-metadata.json; the referenced data is not copied.",
            "Kaggle Pages and run outputs can become inaccessible or change after collection.",
        ],
    }

    for rank, row in enumerate(chosen, start=1):
        ref = row[ref_field].strip()
        entry_dir = OUT / f"{rank:02d}_{safe_name(ref)}"
        source_dir = entry_dir / "source"
        output_dir = entry_dir / "output"
        source_dir.mkdir(parents=True, exist_ok=True)
        output_dir.mkdir(parents=True, exist_ok=True)

        pull = run(["kaggle", "kernels", "pull", ref, "--path", str(source_dir), "--metadata"])
        write_text(entry_dir / "logs" / "pull.log", pull.stdout)
        output = run(["kaggle", "kernels", "output", ref, "--path", str(output_dir), "--force"])
        write_text(entry_dir / "logs" / "output.log", output.stdout)

        manifest["entries"].append({
            "rank": rank,
            "ref": ref,
            "title": row.get("title") or row.get("kernelTitle"),
            "score": row.get("publicScore") or row.get("score"),
            "row_from_kaggle_cli": row,
            "pull_exit_code": pull.returncode,
            "output_exit_code": output.returncode,
            "files": file_inventory(entry_dir),
        })
        print(f"[{rank}/{len(chosen)}] {ref}: source={pull.returncode}, output={output.returncode}")

    (OUT / "manifest.json").write_text(json.dumps(manifest, indent=2, ensure_ascii=False) + "\n",
                                         encoding="utf-8")
    failures = [entry for entry in manifest["entries"]
                if entry["pull_exit_code"] != 0 or entry["output_exit_code"] != 0]
    print(f"Collected {len(chosen)} entries; {len(failures)} had one or more download errors.")
    # Fail visibly while letting the workflow's always() steps preserve the bundle.
    if len(chosen) != TOP_N:
        return 4
    return 5 if failures else 0


if __name__ == "__main__":
    raise SystemExit(main())
