#!/usr/bin/env python3
"""Download the top-scoring public code entries for a Kaggle competition.

Runs inside GitHub Actions (needs internet + KAGGLE_API_TOKEN). For every
entry it pulls:

  * the notebook source   (``kernels output`` -> .ipynb / .py / log)
  * the score + metadata  (kernels list)

Layout::

    entries/<rank>_<slug>/
        metadata.json
        notebook.ipynb        (if published as ipynb)
        notebook.py           (if published as script)
        log.txt               (run log, if available)
        output/               (kernel output files, if available)

Usage::

    python scripts/fetch_top_entries.py --competition generalist-gaming-agent \
        --top 10 --out entries
"""
from __future__ import annotations

import argparse
import json
import os
import shutil
import subprocess
import sys
from pathlib import Path


def sh(cmd: list[str], cwd: Path | None = None) -> subprocess.CompletedProcess:
    return subprocess.run(cmd, cwd=cwd, capture_output=True, text=True)


def kaggle_list(competition: str, limit: int) -> list[dict]:
    """Return kernel metadata rows sorted by public score (desc)."""
    rows: list[dict] = []
    page = 1
    while len(rows) < limit * 3:
        cp = sh(
            [
                "kaggle", "kernels", "list",
                "--competition", competition,
                "--sort-by", "scoreDescending",
                "--page-size", "100",
                "--page", str(page),
                "--csv",
            ]
        )
        if cp.returncode != 0:
            print(cp.stderr, file=sys.stderr)
            break
        lines = [ln for ln in cp.stdout.splitlines() if ln.strip()]
        if len(lines) <= 1:
            break
        header = lines[0].split(",")
        got = 0
        for ln in lines[1:]:
            # naive CSV split is fine: titles without commas are the norm
            parts = ln.split(",")
            if len(parts) < len(header):
                continue
            rows.append(dict(zip(header, parts)))
            got += 1
        if got == 0:
            break
        page += 1
    return rows


def dedupe(rows: list[dict]) -> list[dict]:
    """Keep the best-scoring version of every distinct kernel ref."""
    best: dict[str, dict] = {}
    for r in rows:
        ref = r.get("ref") or ""
        if not ref:
            continue
        try:
            score = float(r.get("score") or 0)
        except ValueError:
            score = 0.0
        r["_score"] = score
        if ref not in best or score > best[ref]["_score"]:
            best[ref] = r
    return sorted(best.values(), key=lambda r: -r["_score"])


def fetch_one(row: dict, out_dir: Path) -> dict:
    ref = row["ref"]
    slug = ref.replace("/", "__")
    dest = out_dir / slug
    dest.mkdir(parents=True, exist_ok=True)

    meta = dict(row)
    meta.pop("_score", None)
    (dest / "metadata.json").write_text(json.dumps(meta, indent=2))

    # Full kernel output bundle: source + log + output files.
    cp = sh(["kaggle", "kernels", "output", ref, "-p", str(dest / "bundle")])
    if cp.returncode != 0:
        # Fall back to just the source.
        sh(["kaggle", "kernels", "pull", ref, "-p", str(dest / "bundle")])
        meta["output_error"] = cp.stderr.strip()[-800:]

    bundle = dest / "bundle"
    if bundle.exists():
        # Flatten the interesting bits to the entry root.
        for p in bundle.iterdir():
            if p.is_dir() and p.name.startswith("output"):
                target = dest / "output"
                if target.exists():
                    shutil.rmtree(target)
                shutil.move(str(p), str(target))
        for name in ("notebook.ipynb", "notebook.py", "log.txt", "kernel-metadata.json"):
            cand = bundle / name
            if cand.exists():
                shutil.move(str(cand), str(dest / name))
        # anything left stays inside bundle/
    meta["has_notebook"] = (dest / "notebook.ipynb").exists() or (dest / "notebook.py").exists()
    (dest / "metadata.json").write_text(json.dumps(meta, indent=2))
    return meta


def main() -> int:
    ap = argparse.ArgumentParser()
    ap.add_argument("--competition", default="generalist-gaming-agent")
    ap.add_argument("--top", type=int, default=10)
    ap.add_argument("--out", default="entries")
    args = ap.parse_args()

    out_dir = Path(args.out)
    out_dir.mkdir(parents=True, exist_ok=True)

    rows = dedupe(kaggle_list(args.competition, args.top))
    print(f"found {len(rows)} distinct entries; keeping top {args.top}")
    if not rows:
        print("ERROR: no entries listed", file=sys.stderr)
        return 1

    index = []
    for rank, row in enumerate(rows[: args.top], start=1):
        folder = f"{rank:02d}_{row['ref'].replace('/', '__')}"
        tmp = out_dir / ("." + folder)
        if tmp.exists():
            shutil.rmtree(tmp)
        print(f"[{rank:02d}] {row['ref']}  score={row.get('score')}", flush=True)
        meta = fetch_one(row, out_dir)
        tmp = out_dir / row["ref"].replace("/", "__")
        target = out_dir / folder
        if target.exists():
            shutil.rmtree(target)
        if tmp.exists():
            tmp.rename(target)
        meta["rank"] = rank
        meta["folder"] = folder
        index.append(meta)
        (out_dir / "index.json").write_text(json.dumps(index, indent=2))

    print(json.dumps(index, indent=2))
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
