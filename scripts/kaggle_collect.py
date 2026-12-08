#!/usr/bin/env python3
"""Collect Kaggle competition material inside GitHub Actions (batch + backoff).

Kaggle's kernels endpoints rate-limit aggressively (HTTP 429), so each entry is
pulled with exponential backoff and processed in batches. Every pull is
resumable: entries whose source file already exists are skipped.

Usage inside a job:  GGA_BATCH_START=0 GGA_BATCH_END=6 python scripts/kaggle_collect.py

Artifacts (text only, committed):
  research/status.json                 per-entry pull status + score
  research/entries/<owner>__<slug>/    notebook source, kernel-metadata.json, log
  research/data/manifest.txt           competition data file listing
  research/data/code/                  gga/ + kaggle_evaluation/ sources
"""
from __future__ import annotations

import csv
import json
import os
import shutil
import subprocess
import sys
import time
from pathlib import Path

COMP = "generalist-gaming-agent"
ROOT = Path(os.environ.get("GGA_ROOT", ".")).resolve()
OUT = ROOT / "research"
TEXT_EXT = {".py", ".ipynb", ".md", ".txt", ".log", ".json", ".csv", ".yaml", ".yml", ".cfg", ".toml", ".sh", ".html"}
MAX_TEXT_BYTES = 4_000_000
RATE_LIMIT_SLEEPS = [30, 60, 120, 240, 300, 300]
BATCH_START = int(os.environ.get("GGA_BATCH_START", "0"))
BATCH_END = int(os.environ.get("GGA_BATCH_END", "100"))
DEFAULT_TOP_N = int(os.environ.get("GGA_TOP_N", "16"))


def log(msg: str) -> None:
    print(msg, flush=True)


def run(args: list[str], log_name: str, retries: int = 1) -> tuple[int, str]:
    """Run a command, retrying with backoff while Kaggle answers 429."""
    (OUT / "logs").mkdir(parents=True, exist_ok=True)
    attempt = 0
    while True:
        res = subprocess.run(args, text=True, capture_output=True, cwd=str(ROOT))
        blob = res.stdout + res.stderr
        limited = "429" in blob or "Too Many Requests" in blob or "rate limited" in blob.lower()
        ok = res.returncode == 0 and not limited
        (OUT / "logs" / f"{log_name}.log").write_text(
            "$ " + " ".join(args) + f"\n--- rc={res.returncode} attempt={attempt}\n"
            + res.stdout + "\n--- stderr\n" + res.stderr
        )
        log(f"[{'ok' if ok else 'fail'}] {log_name}")
        if ok or attempt >= retries:
            return (0 if ok else 1), blob
        sleep_s = RATE_LIMIT_SLEEPS[min(attempt, len(RATE_LIMIT_SLEEPS) - 1)]
        log(f"    rate limited, sleeping {sleep_s}s")
        time.sleep(sleep_s)
        attempt += 1


def prune_binary(tree: Path) -> list[str]:
    removed = []
    if not tree.exists():
        return removed
    for p in sorted(tree.rglob("*"), key=lambda x: -len(str(x))):
        if not p.is_file():
            continue
        if p.suffix.lower() not in TEXT_EXT or p.stat().st_size > MAX_TEXT_BYTES:
            try:
                removed.append(f"{p.relative_to(tree)} ({p.stat().st_size}B)")
                p.unlink()
            except OSError:
                pass
    return removed


def listing_refs() -> list[tuple[str, str]]:
    """Ranked (ref, score) list, best score first, from the public code listing."""
    path = OUT / "listing.csv"
    if not path.exists():
        return []
    rows = list(csv.DictReader(path.read_text().splitlines()))
    refs = []
    for row in rows:
        row = {str(k).strip().lower(): (v or "").strip() for k, v in row.items()}
        ref = row.get("ref") or row.get("kernelref") or row.get("kernel_ref") or ""
        if ref:
            refs.append((ref, row.get("score", "")))
    return refs


def main() -> int:
    OUT.mkdir(parents=True, exist_ok=True)
    steps: list[str] = []

    # identity of the token's account (used as the notebook owner when pushing)
    rc, blob = run(
        ["python", "-c",
         "import os,requests,json;"
         "h={'Authorization':'Bearer '+os.environ['KAGGLE_API_TOKEN']};"
         "print(requests.get('https://www.kaggle.com/api/v1/kernels/list?user=' + os.environ.get('GGA_USER','') ,headers=h,timeout=30).status_code)"],
        "identity", retries=0,
    )

    refs = listing_refs()
    if len(refs) < DEFAULT_TOP_N:
        run(["kaggle", "kernels", "list", "--competition", COMP, "--sort-by", "scoreDescending",
             "--page-size", "100", "--csv"], "kernels_list", retries=2)
        raw = (OUT / "logs" / "kernels_list.log").read_text()
        body = raw.split("--- stderr")[0].split("\n", 1)[-1].split("\n", 1)[-1]
        body = body[body.find("ref,"):] if "ref," in body else body
        (OUT / "listing.csv").write_text(body)
        refs = listing_refs()
    steps.append(f"listing refs={len(refs)}")

    status_path = OUT / "status.json"
    status = json.loads(status_path.read_text()) if status_path.exists() else {}
    todo = refs[:DEFAULT_TOP_N][BATCH_START:BATCH_END]
    steps.append(f"batch={BATCH_START}:{BATCH_END} todo={len(todo)}")

    for rank, (ref, score) in enumerate(todo, start=BATCH_START + 1):
        owner, _, slug = ref.partition("/")
        dest = OUT / "entries" / f"{owner}__{slug}"
        dest.mkdir(parents=True, exist_ok=True)
        (dest / "SCORE.txt").write_text(score + "\n")
        entry = status.get(ref, {})
        entry.update({"rank": rank, "score": score, "ref": ref})

        has_source = any(dest.glob("*.ipynb")) or any(dest.glob("*.py")) or (dest / "PRUNED.txt").exists()
        if not has_source:
            rc, blob = run(["kaggle", "kernels", "pull", "-m", "-p", str(dest), ref],
                           f"pull_{owner}_{slug}", retries=3)
            entry["pull_ok"] = rc == 0
            if rc != 0:
                entry["pull_err"] = blob[-400:]
            time.sleep(10)
        else:
            entry.setdefault("pull_ok", True)

        log_dir = dest / "output"
        if not (log_dir.exists() and any(log_dir.glob("*.log"))):
            rc, blob = run(["kaggle", "kernels", "output", "-p", str(log_dir), ref],
                           f"output_{owner}_{slug}", retries=2)
            entry["output_ok"] = rc == 0
            time.sleep(10)
        else:
            entry.setdefault("output_ok", True)

        removed = prune_binary(dest)
        entry["pruned"] = len(removed)
        (dest / "PRUNED.txt").write_text("\n".join(removed))
        status[ref] = entry
        status_path.write_text(json.dumps(status, indent=2, ensure_ascii=False))
        steps.append(f"{rank}. {ref} score={score} pull={entry.get('pull_ok')} out={entry.get('output_ok')}")

    # competition data: only in batch 0, text/code artifacts kept
    if BATCH_START == 0:
        data_dir = OUT / "data"
        data_dir.mkdir(parents=True, exist_ok=True)
        if not (data_dir / "manifest.txt").exists():
            rc, _ = run(["kaggle", "competitions", "download", "-c", COMP, "-p", str(data_dir)], "data_download")
            for z in data_dir.glob("*.zip"):
                unpack = Path("/tmp/ggadata")
                if unpack.exists():
                    shutil.rmtree(unpack)
                unpack.mkdir(parents=True)
                subprocess.run(["unzip", "-q", "-o", str(z), "-d", str(unpack)], check=False)
                manifest = subprocess.run(
                    ["bash", "-c", f"cd {unpack} && find . -type f -printf '%10s  %p\\n' | sort -k2"],
                    text=True, capture_output=True).stdout
                (data_dir / "manifest.txt").write_text(manifest)
                for rel in ["gga", "kaggle_evaluation", "kit"]:
                    if (unpack / rel).exists():
                        shutil.copytree(unpack / rel, data_dir / "code" / rel, dirs_exist_ok=True)
                if (unpack / "README.md").exists():
                    shutil.copy(unpack / "README.md", data_dir / "README.md")
                prune_binary(data_dir / "code")
                z.unlink()
        # also drop any stray archive that landed in research/
        for stray in OUT.glob("*.zip"):
            stray.unlink()
        steps.append(f"data files={sum(1 for p in data_dir.rglob('*') if p.is_file())}")

    (OUT / "collect_steps.txt").write_text("\n".join(steps) + "\n")
    log("\n".join(steps))
    return 0


if __name__ == "__main__":
    sys.exit(main())
