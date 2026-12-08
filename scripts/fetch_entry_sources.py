#!/usr/bin/env python3
"""Pull the *source* (notebook.ipynb / script.py + metadata) of already
downloaded entries, plus the full run log, into ``entries/<folder>/source``.

This complements ``fetch_top_entries.py``: the kernel *output* bundle only
contains files the notebook explicitly wrote, while ``kernels pull`` returns
the notebook itself.

Usage::

    python scripts/fetch_entry_sources.py --entries entries
"""
from __future__ import annotations

import argparse
import json
import shutil
import subprocess
import time
from pathlib import Path


def sh(cmd: list[str]) -> subprocess.CompletedProcess:
    return subprocess.run(cmd, capture_output=True, text=True)


def main() -> int:
    ap = argparse.ArgumentParser()
    ap.add_argument("--entries", default="entries")
    args = ap.parse_args()

    root = Path(args.entries)
    index_path = root / "index.json"
    index = json.loads(index_path.read_text()) if index_path.exists() else []

    for row in index:
        folder = row.get("folder")
        if not folder:
            continue
        ref = row["ref"]
        dest = root / folder / "source"
        if (dest / "notebook.ipynb").exists() or (dest / "script.py").exists():
            print(f"skip {ref} (already have source)")
            continue
        dest.mkdir(parents=True, exist_ok=True)
        cp = None
        for attempt in range(4):
            cp = sh(["kaggle", "kernels", "pull", ref, "-p", str(dest), "-m"])
            if cp.returncode == 0:
                break
            if "429" in (cp.stderr or ""):
                wait = 30 * (attempt + 1)
                print(f"      rate limited, sleeping {wait}s")
                time.sleep(wait)
                continue
            break
        time.sleep(3)   # be gentle: the kernels endpoint rate limits fast
        if cp.returncode != 0:
            print(f"FAIL {ref}: {cp.stderr.strip()[:400]}")
            # last resort: metadata only, then fetch the notebook via the API
            sh(["kaggle", "kernels", "pull", ref, "-p", str(dest), "-m", "--metadata"])
            continue
        # kernel-metadata.json holds language + kernel type
        km = dest / "kernel-metadata.json"
        if km.exists():
            try:
                row["kernel_metadata"] = json.loads(km.read_text())
            except json.JSONDecodeError:
                pass
        for p in dest.iterdir():
            if p.name.startswith("kernel-metadata"):
                continue
        print(f"ok   {ref}: {[p.name for p in dest.iterdir()]}")

    index_path.write_text(json.dumps(index, indent=2))
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
