#!/usr/bin/env python3
"""Create a Git-visible compact snapshot from a downloaded top-10 corpus.

Raw outputs can be large and are retained in the Actions artifact.  This script
copies only source, metadata, manifests, inventories, audit files, and bounded
log excerpts so the research remains reviewable through normal Git/PR flows.
"""
from __future__ import annotations

import argparse
import re
import shutil
from pathlib import Path


def log_excerpt(source: Path, destination: Path) -> None:
    try:
        text = source.read_text(encoding="utf-8", errors="replace")
    except Exception as exc:
        destination.write_text(f"Could not read log: {type(exc).__name__}: {exc}\n", encoding="utf-8")
        return
    lines = text.splitlines()
    selected: list[tuple[int, str]] = []
    selected.extend((i + 1, line) for i, line in enumerate(lines[:400]))
    if len(lines) > 800:
        selected.append((0, "\n... middle omitted ...\n"))
        selected.extend((i + 1, line) for i, line in enumerate(lines[-400:], start=len(lines) - 400))
    pattern = re.compile(r"traceback|error|exception|score|complete|failed|timeout|refused", re.IGNORECASE)
    matches = [(i + 1, line) for i, line in enumerate(lines) if pattern.search(line)]
    if matches:
        selected.append((0, "\n... matching log lines ...\n"))
        selected.extend(matches[:300])
    destination.write_text("\n".join(f"{number}: {line}" for number, line in selected) + "\n", encoding="utf-8")


def main() -> int:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--entries", type=Path, required=True)
    parser.add_argument("--analysis", type=Path, required=True)
    parser.add_argument("--out", type=Path, required=True)
    parser.add_argument("--run-id", default="local")
    args = parser.parse_args()

    if args.out.exists():
        shutil.rmtree(args.out)
    args.out.mkdir(parents=True)

    for entry in sorted(args.entries.iterdir()):
        if not entry.is_dir():
            continue
        target = args.out / entry.name
        target.mkdir(parents=True)
        for name in ("source", "inputs"):
            source = entry / name
            if source.exists():
                shutil.copytree(source, target / name)
        for name in ("kernel.json", "errors.json", "status.json", "output_inventory.json"):
            source = entry / name
            if source.exists():
                shutil.copy2(source, target / name)
        logs = sorted((entry / "output").glob("*.log"))
        if logs:
            log_excerpt(logs[0], target / "log_excerpt.txt")

    if args.analysis.exists():
        shutil.copytree(args.analysis, args.out / "analysis")

    (args.out / "README.md").write_text(
        "# Compact top-10 research snapshot\n\n"
        f"GitHub Actions run: `{args.run_id}`.\n\n"
        "This directory contains notebook sources, metadata, input manifests, "
        "output inventories, bounded log excerpts, and the static audit. Raw "
        "outputs and complete logs remain in the `gga-top10-complete` Actions "
        "artifact.\n",
        encoding="utf-8",
    )
    print(f"Wrote compact snapshot to {args.out}")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
