#!/usr/bin/env python3
"""Download the top-scoring public kernels for the Generalist Gaming Agent
competition (165501) via the Kaggle HTTP API.

Runs inside GitHub Actions — the Arena sandbox has no Kaggle access — and
commits the results back to the session branch, which is the only channel the
sandbox can read.

Ranking note: /api/v1/kernels/list ignores sortBy and is heavily rate limited
(429), so the authoritative ordering is the explicit list in
research/notebooks.json, transcribed from the score-sorted Code page.

Usage: python scripts/download_top10.py --out research/top10
"""
from __future__ import annotations

import argparse
import io
import json
import re
import sys
import time
import zipfile
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent))
from kaggle_client import api_json, api_raw, log, run, write_json  # noqa: E402

COMPETITION = "generalist-gaming-agent"
ROOT = Path(__file__).resolve().parents[1]
MAX_FILE_MB = 6.0
PULL_MAX_MB = 20.0


def retry(fn, tries: int = 5, base: float = 4.0, label: str = "call"):
    last = None
    for i in range(tries):
        try:
            return fn()
        except Exception as exc:  # noqa: BLE001
            last = exc
            msg = str(exc)
            wait = base * (2 ** i)
            log(f"  retry {label} ({i + 1}/{tries}) after {wait:.0f}s: {msg[:160]}")
            time.sleep(wait)
    raise RuntimeError(f"{label} failed after {tries} tries: {last}")


def load_entries() -> list[dict]:
    entries = json.loads((ROOT / "research/notebooks.json").read_text())
    return sorted(entries, key=lambda e: e["rank"])


def pull_kernel(ref: str, dest: Path) -> dict:
    dest.mkdir(parents=True, exist_ok=True)
    info: dict = {"ref": ref, "method": "http", "cli_rc": None}
    try:
        raw = retry(lambda: api_raw(f"/kernels/pull/{ref}", timeout=240), label=f"pull {ref}")
        if len(raw) > PULL_MAX_MB * 1e6:
            info["note"] = f"zip {len(raw) / 1e6:.1f}MB"
        with zipfile.ZipFile(io.BytesIO(raw)) as zf:
            for zi in zf.infolist():
                if zi.file_size > PULL_MAX_MB * 1e6:
                    info.setdefault("skipped", []).append(zi.filename)
                    continue
                zf.extract(zi, dest)
    except Exception as exc:  # noqa: BLE001
        log(f"http pull failed for {ref}: {exc}; trying CLI")
        info["method"] = "cli"
        info["error"] = str(exc)[:300]
        rc, _ = run(["kaggle", "kernels", "pull", ref, "-p", str(dest), "-m"], timeout=300)
        info["cli_rc"] = rc
    info["files"] = sorted(p.name for p in dest.rglob("*") if p.is_file())
    return info


def pull_output(ref: str, dest: Path) -> dict:
    info: dict = {"kept": [], "skipped_big": [], "errors": []}
    outdir = dest / "output"
    outdir.mkdir(parents=True, exist_ok=True)
    try:
        listing = retry(lambda: api_json(f"/kernels/output/{ref}", timeout=180), label=f"outlist {ref}")
    except Exception as exc:  # noqa: BLE001
        listing = None
        info["errors"].append(f"list: {exc}"[:300])
    write_json(outdir / "_listing.json", listing if listing is not None else {})

    files: list = []
    if isinstance(listing, dict):
        for key in ("files", "outputFiles", "kernelOutputFiles"):
            if isinstance(listing.get(key), list):
                files = listing[key]
                break
    elif isinstance(listing, list):
        files = listing
    info["listing_count"] = len(files)

    for item in files:
        if isinstance(item, str):
            name, size = item, 0
        else:
            name = item.get("name") or item.get("fileName") or item.get("path")
            size = item.get("totalBytes") or item.get("size") or item.get("bytes") or 0
        if not name:
            continue
        safe = name.lstrip("/").replace("..", "_")
        if size and size > MAX_FILE_MB * 1e6:
            info["skipped_big"].append({"name": name, "mb": round(size / 1e6, 2)})
            continue
        target = outdir / safe
        if target.exists():
            continue
        try:
            raw = retry(lambda: api_raw(f"/kernels/output/{ref}/{name}", timeout=180),
                        tries=3, label=f"out {name}")
        except Exception as exc:  # noqa: BLE001
            info["errors"].append(f"{name}: {str(exc)[:120]}")
            continue
        if len(raw) > MAX_FILE_MB * 1e6:
            info["skipped_big"].append({"name": name, "mb": round(len(raw) / 1e6, 2)})
            continue
        target.parent.mkdir(parents=True, exist_ok=True)
        target.write_bytes(raw)
        info["kept"].append({"name": name, "bytes": len(raw)})

    for lp in (f"/kernels/log/{ref}", f"/kernels/logs/{ref}"):
        try:
            raw = api_raw(lp, timeout=90)
            (dest / "execution.log").write_bytes(raw)
            info["log_endpoint"] = lp
            break
        except Exception:  # noqa: BLE001
            continue
    if not (dest / "execution.log").exists():
        rc, out = run(["kaggle", "kernels", "status", ref], timeout=120)
        (dest / "status.log").write_text(out, encoding="utf-8")
    return info


CONST_RE = re.compile(r"^([A-Z][A-Z0-9_]{2,})\s*(?::[^=\n]+)?=\s*(.+)$", re.M)


def summarise(ipynb: Path) -> dict:
    try:
        nb = json.loads(ipynb.read_text(errors="replace"))
    except Exception as exc:  # noqa: BLE001
        return {"error": str(exc)[:300]}
    cells = nb.get("cells", [])
    code_cells = [c for c in cells if c.get("cell_type") == "code"]
    md_cells = [c for c in cells if c.get("cell_type") == "markdown"]
    code = "\n".join("".join(c.get("source", [])) for c in code_cells)
    md = "\n".join("".join(c.get("source", [])) for c in md_cells)
    consts = {}
    for name, val in CONST_RE.findall(code):
        consts[name] = val.strip()[:200]
    return {
        "cells": len(cells),
        "code_cells": len(code_cells),
        "markdown_cells": len(md_cells),
        "code_lines": code.count("\n") + 1,
        "code_chars": len(code),
        "markdown_chars": len(md),
        "constants": dict(list(consts.items())[:150]),
        "model_refs": sorted({
            m for m in re.findall(r"[A-Za-z0-9_.-]+/[A-Za-z0-9_.-]*", code)
            if re.search(r"qwen|gemma|llama|phi|mistral|drex", m, re.I)
        })[:20],
        "imports": sorted(set(re.findall(r"^\s*(?:import|from)\s+([\w.]+)", code, re.M)))[:80],
        "mentions": sorted({
            kw for kw in (
                "SGLang", "vLLM", "GGAInferenceServer", "%%writefile", "coach", "actor",
                "turn_mode", "TURN_SETTLE", "submission.parquet", "frames", "grid",
                "crop", "solver", "transformers", "llama.cpp", "torch",
            ) if kw.lower() in code.lower()
        }),
    }


def main() -> int:
    ap = argparse.ArgumentParser()
    ap.add_argument("--out", default="research/top10")
    ap.add_argument("--only", default="", help="comma-separated ranks to fetch")
    ap.add_argument("--skip-outputs", action="store_true")
    args = ap.parse_args()

    root = Path(args.out)
    root.mkdir(parents=True, exist_ok=True)
    want = {int(x) for x in args.only.split(",") if x.strip()} if args.only else None
    entries = load_entries()

    index = []
    for entry in entries:
        if want and entry["rank"] not in want:
            continue
        ref = entry["ref"]
        author, _, slug = ref.partition("/")
        safe_slug = re.sub(r"[^A-Za-z0-9_.-]+", "-", slug)[:80]
        dest = root / f"{entry['rank']:02d}_{author}__{safe_slug}"
        log(f"\n=== #{entry['rank']} {ref} (score {entry.get('score')}) ===")
        rec = {**entry, "dir": str(dest), "author": author, "slug": slug}
        rec["pull"] = pull_kernel(ref, dest)
        metas = sorted(dest.glob("*metadata*.json"))
        if metas:
            try:
                rec["metadata"] = json.loads(metas[0].read_text(errors="replace"))
            except Exception as exc:  # noqa: BLE001
                rec["metadata_error"] = str(exc)[:200]
        nbs = sorted(dest.glob("*.ipynb"))
        rec["notebooks"] = [p.name for p in nbs]
        if nbs:
            rec["summary"] = summarise(nbs[0])
        if not args.skip_outputs:
            rec["output"] = pull_output(ref, dest)
        index.append(rec)
        write_json(root / "index.json", {"competition": COMPETITION, "kernels": index})
        time.sleep(6)  # be polite; /kernels/list 429s aggressively

    write_json(root / "index.json", {"competition": COMPETITION, "kernels": index})
    for rec in index:
        s = rec.get("summary") or {}
        log(f"#{rec['rank']} {rec['ref']} score={rec.get('score')} lines={s.get('code_lines')} "
            f"models={s.get('model_refs')} mentions={s.get('mentions')}")
    print("DONE", flush=True)
    return 0


if __name__ == "__main__":
    sys.exit(main())
