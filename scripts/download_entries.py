#!/usr/bin/env python3
"""Stage 2: download each discovered entry in full.

For every entry we pull, from the Kaggle API:
  * notebook source + metadata        -> source/  (kernels pull -m)
  * every session output file + log   -> output/  (kernels output)
  * input dependency listing          -> meta/    (kernels files + metadata)
Each artifact directory also gets a MANIFEST.json with sizes and status.

Usage: python scripts/download_entries.py [--only ref1,ref2] [--limit N]
"""
from __future__ import annotations

import argparse
import json
import os
import shutil
import sys
import traceback

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
sys.path.insert(0, ROOT)
from scripts.kaggle_common import api, log, rest, write_json  # noqa: E402

DATA = os.path.join(ROOT, "research", "entries")


def du(path: str) -> int:
    total = 0
    for base, _dirs, files in os.walk(path):
        for f in files:
            try:
                total += os.path.getsize(os.path.join(base, f))
            except OSError:
                pass
    return total


def input_files(k, ref: str) -> list[dict]:
    try:
        resp = k.kernels_list_files(kernel=ref, page_size=100)
        files = []
        for f in getattr(resp, "files", []) or []:
            files.append(
                {
                    "name": getattr(f, "name", ""),
                    "size": getattr(f, "total_bytes", None),
                    "type": getattr(f, "type", ""),
                }
            )
        return files
    except Exception as e:  # pragma: no cover
        return [{"error": str(e)[:300]}]


def main() -> None:
    ap = argparse.ArgumentParser()
    ap.add_argument("--only", default="")
    ap.add_argument("--limit", type=int, default=0)
    ap.add_argument("--missing", action="store_true", help="only entries whose source/output failed before")
    args = ap.parse_args()

    with open(os.path.join(ROOT, "research", "top_entries.json"), encoding="utf-8") as f:
        entries = json.load(f)
    if args.only:
        wanted = {x.strip() for x in args.only.split(",") if x.strip()}
        entries = [e for e in entries if e["ref"] in wanted]
    if args.missing:
        keep = []
        for e in entries:
            mf = os.path.join(DATA, e["ref"].replace("/", "__"), "MANIFEST.json")
            try:
                m = json.load(open(mf, encoding="utf-8"))
                if m.get("source_ok") and m.get("output_ok"):
                    continue
            except Exception:
                pass
            keep.append(e)
        entries = keep
    if args.limit:
        entries = entries[: args.limit]

    k = api()
    os.makedirs(DATA, exist_ok=True)
    index = []

    for e in entries:
        ref = e["ref"]
        safe = ref.replace("/", "__")
        base = os.path.join(DATA, safe)
        src_dir = os.path.join(base, "source")
        out_dir = os.path.join(base, "output")
        meta_dir = os.path.join(base, "meta")
        for d in (src_dir, out_dir, meta_dir):
            os.makedirs(d, exist_ok=True)

        record = dict(e, ok=False)
        log(f"\n=== [{e['rank']}] {ref} — {e['title']}")

        # 1. notebook source + metadata
        try:
            k.kernels_pull(kernel=ref, path=src_dir, metadata=True, quiet=True)
            record["source_ok"] = True
        except Exception as ex:
            record["source_ok"] = False
            record["source_error"] = str(ex)[:400]
            log(f"    source FAILED: {ex}")

        # 2. session outputs (all files + log)
        try:
            files, _tok = k.kernels_output(kernel=ref, path=out_dir, force=True, quiet=True)
            record["output_ok"] = True
            record["output_files"] = [os.path.relpath(p, out_dir) for p in files]
        except Exception as ex:
            record["output_ok"] = False
            record["output_error"] = str(ex)[:400]
            log(f"    output FAILED: {ex}")

        # 3. input / dependency metadata
        record["inputs"] = input_files(k, ref)
        write_json(os.path.join(meta_dir, "kernel_metadata.json"), e)

        # 4. a single text bundle per entry, so the whole thing is greppable
        bundle = os.path.join(base, "BUNDLE.md")
        with open(bundle, "w", encoding="utf-8") as out:
            out.write(f"# {ref}\n\n{e['title']}\n\n- url: {e['url']}\n")
            out.write(f"- author: {e['author']}  votes: {e['votes']}\n\n")
            out.write("## Inputs\n\n")
            for f in record["inputs"]:
                out.write(f"- {f.get('type','')}: {f.get('name','')} ({f.get('size','')})\n")
            for base_dir, label in ((src_dir, "Source"), (out_dir, "Output"), (meta_dir, "Meta")):
                for root, _d, fs in os.walk(base_dir):
                    for fn in sorted(fs):
                        p = os.path.join(root, fn)
                        rel = os.path.relpath(p, base_dir)
                        size = os.path.getsize(p)
                        out.write(f"\n\n## [{label}] {rel}  ({size} bytes)\n\n")
                        if size > 400_000 or fn.endswith((".gz", ".zip", ".png", ".jpg", ".parquet", ".pak", ".bin")):
                            out.write("_(binary or large file, not inlined)_\n")
                            continue
                        try:
                            with open(p, encoding="utf-8", errors="replace") as fh:
                                out.write("```\n" + fh.read() + "\n```\n")
                        except Exception as ex:
                            out.write(f"_(unreadable: {ex})_\n")

        record["bytes"] = du(base)
        record["ok"] = bool(record.get("source_ok") or record.get("output_ok"))
        index.append(record)
        write_json(os.path.join(base, "MANIFEST.json"), record)
        log(f"    done: {record['bytes']/1e6:.2f} MB  source={record.get('source_ok')} output={record.get('output_ok')}")

    write_json(os.path.join(DATA, "index.json"), index)
    ok = sum(1 for r in index if r["ok"])
    log(f"\nfinalized {ok}/{len(index)} entries; total {du(DATA)/1e6:.1f} MB")


if __name__ == "__main__":
    try:
        main()
    except Exception:
        traceback.print_exc()
        raise
