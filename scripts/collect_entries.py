#!/usr/bin/env python3
"""Download the top-N scored competition code entries: notebook source, kernel
metadata, outputs and logs. Untrusted content: never executed here.

Publishes everything under entries/ so the agent can read it via git.
"""
from __future__ import annotations

import json
import re
import subprocess
import sys
import time
from pathlib import Path

COMP = "generalist-gaming-agent"
ROOT = Path(__file__).resolve().parents[1]
ENTRIES = ROOT / "entries"
TOP_N = 10
MAX_MB = 12


def log(msg):
    print(msg, flush=True)


def run(cmd, timeout=900, retries=3):
    for attempt in range(1, retries + 1):
        p = subprocess.run(cmd, capture_output=True, text=True, timeout=timeout)
        out = (p.stdout or "") + (p.stderr or "")
        if p.returncode == 0:
            return 0, out
        if "429" in out or "rate limited" in out.lower():
            log(f"  rate limited (attempt {attempt}); sleeping {20 * attempt}s")
            time.sleep(20 * attempt)
            continue
        return p.returncode, out
    return p.returncode, out


def safe(ref):
    return re.sub(r"[^A-Za-z0-9_.-]+", "__", ref)


def main():
    ENTRIES.mkdir(parents=True, exist_ok=True)
    rc, out = run(["kaggle", "kernels", "list", "--competition", COMP,
                   "--sort-by", "scoreDescending", "--page-size", "100", "--csv"])
    listing = ENTRIES / "_listing.csv"
    listing.write_text(out, encoding="utf-8")
    import csv, io
    rows = [{k.strip().lower(): (v or "").strip() for k, v in r.items()} for r in csv.DictReader(io.StringIO(out))]
    rows = [r for r in rows if r.get("ref") or r.get("kernelref")]
    log(f"listing rows: {len(rows)}")
    index = []
    for rank, row in enumerate(rows[:TOP_N], start=1):
        ref = row.get("ref") or row.get("kernelref")
        d = ENTRIES / f"{rank:02d}_{safe(ref)}"
        d.mkdir(parents=True, exist_ok=True)
        info = {"rank": rank, "ref": ref, "listing": row}
        log(f"=== #{rank} {ref} ===")
        c, o = run(["kaggle", "kernels", "pull", ref, "-p", str(d)])
        info["pull_rc"] = c
        (d / "pull.log").write_text(o, encoding="utf-8")
        md = d / "_meta"
        md.mkdir(exist_ok=True)
        c2, o2 = run(["kaggle", "kernels", "pull", ref, "-p", str(md), "-m"])
        info["meta_rc"] = c2
        meta_files = list(md.glob("*metadata*.json"))
        if meta_files:
            try:
                info["metadata"] = json.loads(meta_files[0].read_text())
            except Exception:
                pass
            meta_files[0].rename(d / "kernel-metadata.json")
        for f in list(md.glob("*.ipynb")):
            target = d / f.name
            if not target.exists():
                f.rename(target)
        try:
            md.rmdir()
        except OSError:
            pass
        od = d / "output"
        c3, o3 = run(["kaggle", "kernels", "output", ref, "-p", str(od)])
        info["output_rc"] = c3
        kept, skipped = [], []
        if od.exists():
            for f in sorted(od.rglob("*")):
                if not f.is_file():
                    continue
                mb = f.stat().st_size / 1e6
                rel = str(f.relative_to(d))
                if mb > MAX_MB or f.suffix in {".pyc"} or "/__pycache__/" in rel:
                    skipped.append(rel)
                    f.unlink()
                else:
                    kept.append({"path": rel, "mb": round(mb, 3)})
            for sub in sorted(od.rglob("*"), reverse=True):
                if sub.is_dir():
                    try:
                        sub.rmdir()
                    except OSError:
                        pass
        info["output_kept"] = kept
        info["output_skipped"] = skipped
        nbs = sorted(d.glob("*.ipynb"))
        info["notebooks"] = [n.name for n in nbs]
        sources = sorted(d.glob("*.py"))
        info["scripts"] = [s.name for s in sources]
        index.append(info)
        (ENTRIES / "index.json").write_text(json.dumps(index, indent=2), encoding="utf-8")

    # compact human summary
    lines = ["# Top entries — source + outputs", ""]
    for info in index:
        lines.append(f"## #{info['rank']} `{info['ref']}`")
        m = info.get("metadata") or {}
        lines.append(f"- metadata: pull_rc={info.get('meta_rc')} sources: datasets={m.get('dataset_sources')} models={m.get('model_sources')} kernels={m.get('kernel_sources')}")
        lines.append(f"- notebooks: {info['notebooks']} scripts: {info['scripts']}")
        lines.append(f"- outputs kept: {[k['path'] for k in info['output_kept']][:30]}")
        lines.append(f"- outputs skipped (>{MAX_MB}MB): {info['output_skipped'][:20]}")
        lines.append("")
    (ENTRIES / "INDEX.md").write_text("\n".join(lines), encoding="utf-8")
    log("\n".join(lines))
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
