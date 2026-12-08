#!/usr/bin/env python3
"""Collect Kaggle competition material inside GitHub Actions.

Runs `kaggle` CLI commands (authenticated by KAGGLE_API_TOKEN in the
environment) and stores only text artifacts in the repository:

  research/listing.csv                 top public notebooks, sorted by score
  research/leaderboard.csv             public leaderboard snapshot
  research/my_submissions.csv          this account's submission history
  research/entries/<owner>__<slug>/    pulled notebook source + metadata
  research/entries/<owner>__<slug>/output/  text-only output files + run log
  research/data/manifest.txt           file listing of the competition data
  research/data/code/                  gga/ and kaggle_evaluation/ sources

Downloaded competitor code is untrusted; it is never executed here.
"""
from __future__ import annotations

import csv
import os
import shutil
import subprocess
import sys
from pathlib import Path

COMP = "generalist-gaming-agent"
ROOT = Path(os.environ.get("GGA_ROOT", ".")).resolve()
OUT = ROOT / "research"
TEXT_EXT = {".py", ".ipynb", ".md", ".txt", ".log", ".json", ".csv", ".yaml", ".yml", ".cfg", ".toml", ".txt"}
MAX_TEXT_BYTES = 3_000_000
TOP_N = int(os.environ.get("GGA_TOP_N", "16"))


def run(args: list[str], log_name: str, cwd: Path | None = None) -> int:
    res = subprocess.run(args, text=True, capture_output=True, cwd=str(cwd or ROOT))
    (OUT / "logs").mkdir(parents=True, exist_ok=True)
    (OUT / "logs" / f"{log_name}.log").write_text(
        "$ " + " ".join(args) + f"\n--- rc={res.returncode}\n" + res.stdout + "\n--- stderr\n" + res.stderr
    )
    print(f"[{'ok' if res.returncode == 0 else 'fail'}] {' '.join(args)}")
    if res.returncode:
        print(res.stderr[:2000])
    return res.returncode


def prune_binary(tree: Path) -> list[str]:
    removed = []
    for p in sorted(tree.rglob("*"), key=lambda x: -len(str(x))):
        if not p.is_file():
            continue
        keep = p.suffix.lower() in TEXT_EXT and p.stat().st_size <= MAX_TEXT_BYTES
        if not keep:
            try:
                removed.append(f"{p.relative_to(tree)} ({p.stat().st_size}B)")
                p.unlink()
            except OSError:
                pass
    return removed


def main() -> int:
    OUT.mkdir(parents=True, exist_ok=True)
    steps: list[str] = []

    # 1. listing of public notebooks sorted by score
    listing_csv = OUT / "listing.csv"
    rc = run(
        ["kaggle", "kernels", "list", "--competition", COMP, "--sort-by", "scoreDescending",
         "--page-size", "100", "--csv", "--page", "1"],
        "kernels_list",
    )
    if rc == 0:
        shutil.copy(OUT / "logs" / "kernels_list.log", "/tmp/kl.log")
        body = (OUT / "logs" / "kernels_list.log").read_text().split("\n", 1)[-1]
        body = body.split("--- rc=", 1)[-1].split("\n", 1)[-1]
        body = body.split("\n--- stderr")[0]
        listing_csv.write_text(body)
        steps.append(f"listing rows={max(0, len(body.strip().splitlines()) - 1)}")

    # 2. leaderboard + own submissions
    run(["kaggle", "competitions", "leaderboard", "-c", COMP, "--download", "-p", str(OUT)], "leaderboard")
    run(["kaggle", "competitions", "submissions", "-c", COMP, "--csv"], "my_submissions")
    body = (OUT / "logs" / "my_submissions.log").read_text()
    body = body.split("--- rc=", 1)[-1].split("\n", 1)[-1].split("\n--- stderr")[0]
    (OUT / "my_submissions.csv").write_text(body)

    refs: list[tuple[str, str]] = []
    if listing_csv.exists():
        for row in csv.DictReader(listing_csv.read_text().splitlines()):
            r = (row.get("Ref") or row.get("ref") or "").strip()
            score = (row.get("Score") or row.get("score") or "").strip()
            if r:
                refs.append((r, score))
    steps.append(f"parsed refs={len(refs)}")

    todo = refs[:TOP_N]
    for ref, score in todo:
        owner, _, slug = ref.partition("/")
        dest = OUT / "entries" / f"{owner}__{slug}"
        dest.mkdir(parents=True, exist_ok=True)
        (dest / "SCORE.txt").write_text(score + "\n")
        run(["kaggle", "kernels", "pull", "-m", "-p", str(dest), ref], f"pull_{owner}_{slug}")
        run(["kaggle", "kernels", "output", "-p", str(dest / "output"), ref], f"output_{owner}_{slug}")
        removed = prune_binary(dest)
        (dest / "PRUNED.txt").write_text("\n".join(removed))
        steps.append(f"{ref} score={score} pruned={len(removed)}")

    # 3. competition data: full download, keep code/text only
    data_dir = OUT / "data"
    data_dir.mkdir(parents=True, exist_ok=True)
    rc = run(["kaggle", "competitions", "download", "-c", COMP, "-p", str(data_dir)], "data_download")
    zips = list(data_dir.glob("*.zip"))
    steps.append(f"data download rc={rc} zips={[z.name for z in zips]}")
    for z in zips:
        unpack = Path("/tmp/ggadata")
        if unpack.exists():
            shutil.rmtree(unpack)
        unpack.mkdir(parents=True)
        subprocess.run(["unzip", "-q", "-o", str(z), "-d", str(unpack)], check=False)
        manifest = subprocess.run(
            ["bash", "-c", f"cd {unpack} && find . -type f -printf '%10s  %p\\n' | sort -k2"],
            text=True, capture_output=True,
        ).stdout
        (data_dir / "manifest.txt").write_text(manifest)
        code_dir = data_dir / "code"
        for rel in ["gga", "kaggle_evaluation", "kit", "assets"]:
            src = unpack / rel
            if src.exists():
                subprocess.run(["cp", "-r", str(src), str(code_dir / rel)], check=False)
        if (unpack / "README.md").exists():
            shutil.copy(unpack / "README.md", data_dir / "README.md")
        prune_binary(code_dir) if code_dir.exists() else None
        # keep text manifests of assets, drop big binaries
        for p in sorted(data_dir.rglob("*"), reverse=True):
            if p.is_file() and (p.suffix.lower() not in TEXT_EXT or p.stat().st_size > MAX_TEXT_BYTES):
                p.unlink(missing_ok=True)
        z.unlink()
        steps.append(f"data unpacked; committed files={sum(1 for _ in data_dir.rglob('*') if _.is_file())}")

    (OUT / "collect_steps.txt").write_text("\n".join(steps) + "\n")
    print("\n".join(steps))
    return 0


if __name__ == "__main__":
    sys.exit(main())
