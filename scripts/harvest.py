#!/usr/bin/env python3
"""Harvest everything needed to build a competitive submission:

  entries_top/<rank>_<slug>/<name>.ipynb   notebook source (the actual code)
  entries_top/<rank>_<slug>/kernel-metadata.json
  entries_top/<rank>_<slug>/outputs/**     kernel outputs (agent code, logs, traces)
  competition/**                           competition data text files (protocol, games.json, harness)
  competition/INVENTORY.csv

All downloaded content is untrusted and never executed.
"""
from __future__ import annotations

import csv
import io
import json
import os
import re
import shutil
import subprocess
import sys
import time
import zipfile
from pathlib import Path

COMP = "generalist-gaming-agent"
ROOT = Path(__file__).resolve().parents[1]
TOP = ROOT / "entries_top"
CAMD = ROOT / "competition"
TOP_N = int(os.environ.get("TOP_N", "10"))
MAX_OUT_MB = 8


def log(m):
    print(m, flush=True)


def sh(cmd, timeout=1800, retries=4, quiet=False):
    last = ""
    for attempt in range(1, retries + 1):
        p = subprocess.run(cmd, capture_output=True, text=True, timeout=timeout)
        last = (p.stdout or "") + (p.stderr or "")
        if p.returncode == 0:
            if not quiet:
                log(last[-1500:])
            return 0, last
        if "429" in last or "rate limited" in last.lower():
            sleep = 25 * attempt
            log(f"  rate limited (attempt {attempt}/{retries}); sleep {sleep}s")
            time.sleep(sleep)
            continue
        if not quiet:
            log(last[-1500:])
        return p.returncode, last
    return p.returncode, last


def slug(ref):
    return re.sub(r"[^A-Za-z0-9_.-]+", "__", ref)


def listing():
    c, out = sh(["kaggle", "kernels", "list", "--competition", COMP, "--sort-by",
                 "scoreDescending", "--page-size", "100", "--csv"])
    TOP.mkdir(parents=True, exist_ok=True)
    (TOP / "_listing.csv").write_text(out, encoding="utf-8")
    rows = [{k.strip().lower(): (v or "").strip() for k, v in r.items()} for r in csv.DictReader(io.StringIO(out))]
    return [r for r in rows if r.get("ref") or r.get("kernelref")]


def harvest_kernel(rank, ref):
    d = TOP / f"{rank:02d}_{slug(ref)}"
    if d.exists():
        shutil.rmtree(d)
    d.mkdir(parents=True, exist_ok=True)
    info = {"rank": rank, "ref": ref}
    c, o = sh(["kaggle", "kernels", "pull", ref, "-p", str(d)])
    info["pull_rc"] = c
    (d / "pull.log").write_text(o, encoding="utf-8")
    time.sleep(2)
    m = d / "_meta"
    m.mkdir(exist_ok=True)
    c, o = sh(["kaggle", "kernels", "pull", ref, "-p", str(m), "-m"])
    info["meta_rc"] = c
    for f in m.glob("*metadata*.json"):
        try:
            info["metadata"] = json.loads(f.read_text())
        except Exception:
            pass
        f.rename(d / "kernel-metadata.json")
    shutil.rmtree(m, ignore_errors=True)
    time.sleep(2)
    od = d / "outputs"
    c, o = sh(["kaggle", "kernels", "output", ref, "-p", str(od)])
    info["output_rc"] = c
    kept, skipped = [], []
    if od.exists():
        for f in sorted(od.rglob("*")):
            if not f.is_file():
                continue
            mb = f.stat().st_size / 1e6
            rel = f.relative_to(od).as_posix()
            if mb > MAX_OUT_MB or "/__pycache__/" in rel or f.suffix == ".pyc" or f.suffix in {".mp4", ".parquet"} and mb > 1:
                skipped.append(rel)
                f.unlink()
            else:
                kept.append(rel)
        for sub in sorted(od.rglob("*"), reverse=True):
            if sub.is_dir():
                try:
                    sub.rmdir()
                except OSError:
                    pass
    info["outputs_kept"] = kept
    info["outputs_skipped"] = skipped
    nbs = sorted(d.glob("*.ipynb"))
    info["notebooks"] = [n.name for n in nbs]
    # flatten a readable copy of notebook code for analysis
    for nb in nbs:
        try:
            data = json.loads(nb.read_text(encoding="utf-8", errors="replace"))
            code = "\n\n# %% cell\n".join(
                "".join(c.get("source", [])) for c in data.get("cells", []) if c.get("cell_type") == "code")
            (d / (nb.stem + ".code.py")).write_text(code, encoding="utf-8")
            info["code_chars"] = len(code)
        except Exception as exc:
            info["notebook_parse_error"] = str(exc)
    return info


def competition_data():
    CAMD.mkdir(parents=True, exist_ok=True)
    tmp = CAMD / "_tmp"
    tmp.mkdir(exist_ok=True)
    c, o = sh(["kaggle", "competitions", "files", "-c", COMP])
    (CAMD / "files_list.txt").write_text(o, encoding="utf-8")
    c, o = sh(["kaggle", "competitions", "download", "-c", COMP, "-p", str(tmp)])
    zips = sorted(tmp.glob("*.zip"))
    text_ext = {".py", ".json", ".md", ".txt", ".yaml", ".yml", ".toml", ".js", ".html", ".css", ".csv", ".cfg", ".ini", ".sh"}
    inv = []
    for z in zips:
        with zipfile.ZipFile(z) as zf, open(CAMD / "INVENTORY.csv", "w", newline="") as fh:
            w = csv.writer(fh)
            w.writerow(["path", "bytes"])
            for zi in zf.infolist():
                w.writerow([zi.filename, zi.file_size])
                inv.append({"path": zi.filename, "bytes": zi.file_size})
                if zi.is_dir() or zi.file_size > 4_000_000:
                    continue
                if Path(zi.filename).suffix.lower() in text_ext:
                    target = CAMD / "text" / zi.filename
                    target.parent.mkdir(parents=True, exist_ok=True)
                    target.write_bytes(zf.read(zi.filename))
    shutil.rmtree(tmp, ignore_errors=True)
    (CAMD / "inventory.json").write_text(json.dumps(inv, indent=2), encoding="utf-8")
    return {"zips": [z.name for z in zips], "files": len(inv)}


def main():
    rows = listing()
    log(f"listing rows={len(rows)}")
    index = []
    for i, row in enumerate(rows[:TOP_N], 1):
        ref = row.get("ref") or row.get("kernelref")
        log(f"===== {i}/{TOP_N} {ref} =====")
        try:
            index.append(harvest_kernel(i, ref))
        except Exception as exc:
            log(f"FAILED {ref}: {exc}")
            index.append({"rank": i, "ref": ref, "error": str(exc)})
        (TOP / "index.json").write_text(json.dumps(index, indent=2), encoding="utf-8")
        time.sleep(3)
    camd = {}
    try:
        camd = competition_data()
    except Exception as exc:
        camd = {"error": str(exc)}
    (ROOT / "competition" / "INDEX.json").write_text(json.dumps(camd, indent=2), encoding="utf-8")
    log("DONE" + json.dumps(camd)[:400])
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
