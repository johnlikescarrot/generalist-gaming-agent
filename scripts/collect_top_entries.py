#!/usr/bin/env python3
"""Collect the top-scoring Kaggle competition code entries (source/output/logs) plus inputs.

Downloaded competitor content is untrusted and is never executed.
"""
from __future__ import annotations

import json
import os
import re
import subprocess
import sys
from pathlib import Path

COMP = "generalist-gaming-agent"
ROOT = Path("research")
TOP_N = int(os.environ.get("TOP_N", "10"))
KERNELS = ROOT / "kernels"


def sh(args, log=None, check=False, timeout=1800):
    p = subprocess.run(args, text=True, stdout=subprocess.PIPE, stderr=subprocess.STDOUT,
                       timeout=timeout, check=False)
    out = p.stdout or ""
    if log:
        log.parent.mkdir(parents=True, exist_ok=True)
        log.write_text("$ " + " ".join(args) + "\n" + out, encoding="utf-8")
    print(out[:4000], flush=True)
    return p.returncode, out


def safe(v):
    return (re.sub(r"[^A-Za-z0-9_.-]+", "_", v).strip("._") or "x")[:120]


def main():
    if not os.environ.get("KAGGLE_API_TOKEN"):
        print("KAGGLE_API_TOKEN missing", file=sys.stderr)
        return 2
    KERNELS.mkdir(parents=True, exist_ok=True)
    logs = ROOT / "logs"

    rc, listing = sh(["kaggle", "kernels", "list", "--competition", COMP, "--sort-by", "scoreDescending",
                      "--page-size", "100", "--csv"], log=logs / "listing.log")
    (ROOT / "listing.csv").write_text(listing, encoding="utf-8")
    import csv, io
    rows = list(csv.DictReader(io.StringIO(listing)))
    rows = [{str(k).strip().lower(): (v or "").strip() for k, v in r.items()} for r in rows]
    (ROOT / "top.json").write_text(json.dumps(rows[:TOP_N], indent=2), encoding="utf-8")
    print(f"listing rows={len(rows)}", flush=True)

    # competition data
    comp_dir = ROOT / "inputs" / "competition"
    comp_dir.mkdir(parents=True, exist_ok=True)
    sh(["kaggle", "competitions", "files", "-c", COMP], log=logs / "competition-files.log")
    sh(["kaggle", "competitions", "download", "-c", COMP, "--path", str(comp_dir)], log=logs / "competition-download.log")

    report = [f"# Top {TOP_N} code entries for `{COMP}`", ""]
    for i, row in enumerate(rows[:TOP_N], 1):
        ref = row.get("ref") or row.get("kernelref") or row.get("kernel_ref") or ""
        print(f"=== {i}: {ref} ===", flush=True)
        d = KERNELS / f"{i:02d}_{safe(ref.replace('/', '__'))}"
        (d / "source").mkdir(parents=True, exist_ok=True)
        (d / "output").mkdir(parents=True, exist_ok=True)
        (d / "listing_row.json").write_text(json.dumps(row, indent=2), encoding="utf-8")
        if "/" not in ref:
            report.append(f"## {i}. (invalid ref {row})")
            continue
        rcs = {}
        rcs["pull"], _ = sh(["kaggle", "kernels", "pull", ref, "--path", str(d / "source"), "-m"],
                            log=d / "pull.log")
        rcs["output"], _ = sh(["kaggle", "kernels", "output", ref, "--path", str(d / "output")],
                              log=d / "output.log")
        rcs["logs"], out = sh(["kaggle", "kernels", "logs", ref], log=d / "execution.log")
        rcs["status"], st = sh(["kaggle", "kernels", "status", ref], log=d / "status.log")
        (d / "summary.json").write_text(json.dumps({"ref": ref, "listing": row, "rc": rcs}, indent=2), encoding="utf-8")
        report.append(f"## {i}. `{ref}`")
        report.append(f"- score: {row.get('score')}  votes: {row.get('totalvotes')}  lastRun: {row.get('lastruntime')}")
        report.append(f"- rc: {rcs}")
        report.append("")

    (ROOT / "REPORT.md").write_text("\n".join(report) + "\n", encoding="utf-8")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
