#!/usr/bin/env python3
"""Download the top-N public kernels for the Generalist Gaming Agent competition.

Runs inside GitHub Actions (the Arena sandbox has no Kaggle access). Everything
downloaded is written under --out and then committed back to the session branch
so the sandbox can analyse it. Large binaries are skipped by design.

Usage: python scripts/download_top10.py --top-n 10 --out research/top10
"""
from __future__ import annotations

import argparse
import csv
import io
import json
import os
import re
import sys
import zipfile
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent))
from kaggle_client import api_json, api_raw, log, run, write_json  # noqa: E402

COMPETITION = "generalist-gaming-agent"
MAX_FILE_MB = 8.0
TEXT_EXTS = {
    ".py", ".md", ".txt", ".json", ".yaml", ".yml", ".toml", ".cfg", ".ini",
    ".html", ".htm", ".js", ".css", ".csv", ".tsv", ".log", ".sh", ".ipynb",
}
# Competition data is often large archives; keep only small text assets.


def list_kernels(page_size: int = 100) -> list[dict]:
    items: list[dict] = []
    for page in range(1, 4):
        try:
            chunk = api_json("/kernels/list", {
                "competition": COMPETITION,
                "sortBy": "scoreDescending",
                "page": page,
                "pageSize": page_size,
            })
        except Exception as exc:  # noqa: BLE001
            log(f"kernels/list page {page} failed: {exc}")
            break
        if not isinstance(chunk, list) or not chunk:
            break
        items.extend(chunk)
        if len(chunk) < page_size:
            break
    return items


def slug_from_ref(ref: str) -> str:
    return ref.split("/", 1)[-1]


def pull_kernel(ref: str, dest: Path) -> dict:
    """Fetch the notebook + metadata. Tries HTTP zip first, then the CLI."""
    dest.mkdir(parents=True, exist_ok=True)
    info: dict = {"ref": ref, "method": None}
    try:
        raw = api_raw(f"/kernels/pull/{ref}", timeout=180)
        with zipfile.ZipFile(io.BytesIO(raw)) as zf:
            zf.extractall(dest)
        info["method"] = "http"
    except Exception as exc:  # noqa: BLE001
        log(f"http pull failed for {ref}: {exc}; falling back to CLI")
        rc, _ = run(["kaggle", "kernels", "pull", ref, "-p", str(dest), "-m"], timeout=300)
        info["cli_rc"] = rc
        info["method"] = "cli"
    info["files"] = sorted(p.name for p in dest.rglob("*") if p.is_file())
    return info


def pull_output(ref: str, dest: Path) -> dict:
    """List outputs; download small text-ish files so we can read logs/metrics."""
    info: dict = {"kept": [], "skipped_big": [], "errors": []}
    outdir = dest / "output"
    outdir.mkdir(parents=True, exist_ok=True)
    try:
        listing = api_json(f"/kernels/output/{ref}", timeout=120)
    except Exception as exc:  # noqa: BLE001
        listing = None
        info["errors"].append(f"list: {exc}")
    files = []
    if isinstance(listing, dict):
        for key in ("files", "outputFiles", "kernelOutputFiles"):
            if isinstance(listing.get(key), list):
                files = listing[key]
                break
    elif isinstance(listing, list):
        files = listing
    info["listing_count"] = len(files)
    write_json(outdir / "_listing.json", listing if listing is not None else {})

    for item in files:
        if isinstance(item, str):
            entry = {"name": item, "size": None}
        else:
            entry = {
                "name": item.get("name") or item.get("fileName") or item.get("path"),
                "size": item.get("totalBytes") or item.get("size") or item.get("bytes"),
            }
        name = entry.get("name")
        if not name:
            continue
        size = entry.get("size") or 0
        if size and size > MAX_FILE_MB * 1e6:
            info["skipped_big"].append({"name": name, "mb": round(size / 1e6, 2)})
            continue
        target = outdir / name
        if target.exists():
            continue
        try:
            raw = api_raw(f"/kernels/output/{ref}/{name}", timeout=180)
        except Exception as exc:  # noqa: BLE001
            info["errors"].append(f"{name}: {exc}")
            continue
        if len(raw) > MAX_FILE_MB * 1e6:
            info["skipped_big"].append({"name": name, "mb": round(len(raw) / 1e6, 2)})
            continue
        target.parent.mkdir(parents=True, exist_ok=True)
        target.write_bytes(raw)
        info["kept"].append({"name": name, "bytes": len(raw)})

    # Logs: not part of the public API surface, try the documented CLI + guesses.
    for lp in (f"/kernels/log/{ref}", f"/kernels/logs/{ref}"):
        try:
            raw = api_raw(lp, timeout=60)
            (dest / "execution.log").write_bytes(raw)
            info["log_endpoint"] = lp
            break
        except Exception:  # noqa: BLE001
            continue
    if not (dest / "execution.log").exists():
        rc, out = run(["kaggle", "kernels", "status", ref], timeout=120)
        (dest / "status.log").write_text(out, encoding="utf-8")
    return info


CONST_RE = re.compile(r"^([A-Z][A-Z0-9_]{2,})\s*(?::[^=]+)?=\s*(.+)$", re.M)


def summarise(ipynb: Path) -> dict:
    try:
        nb = json.loads(ipynb.read_text(errors="replace"))
    except Exception as exc:  # noqa: BLE001
        return {"error": str(exc)}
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
        "constants": dict(list(consts.items())[:200]),
        "model_refs": sorted(set(re.findall(r"[\w.-]+/[\w.-]*(?:qwen|gemma|llama|phi|mistral)[\w.-]*", code, re.I)))[:20],
        "imports": sorted(set(re.findall(r"^\s*(?:import|from)\s+([\w.]+)", code, re.M)))[:80],
        "mentions": sorted({
            kw for kw in (
                "SGLang", "vLLM", "GGAInferenceServer", "agent.py", "%%writefile",
                "coach", "actor", "turn_mode", "TURN_SETTLE", "submission.parquet",
                "notebook", "frames", "grid", "crop", "solver",
            ) if kw.lower() in code.lower()
        }),
    }


def competition_files() -> dict:
    """Inventory of the competition's own files (metadata only, no big downloads)."""
    result: dict = {}
    for path in ("/competitions/files", "/competitions/list"):
        try:
            if path == "/competitions/files":
                data = api_json(path, {"competitionName": COMPETITION})
            else:
                continue
            result["files"] = data
            break
        except Exception as exc:  # noqa: BLE001
            result["files_error"] = str(exc)
    try:
        result["competition"] = api_json(f"/competitions/view/{COMPETITION}")
    except Exception as exc:  # noqa: BLE001
        result["competition_error"] = str(exc)
    rc, out = run(["kaggle", "competitions", "files", COMPETITION, "--csv"], timeout=180)
    result["cli_files_csv"] = out[:20000]
    return result


def main() -> int:
    ap = argparse.ArgumentParser()
    ap.add_argument("--top-n", type=int, default=10)
    ap.add_argument("--out", default="research/top10")
    ap.add_argument("--skip-outputs", action="store_true")
    ap.add_argument("--skip-competition", action="store_true")
    args = ap.parse_args()

    root = Path(args.out)
    root.mkdir(parents=True, exist_ok=True)
    items = list_kernels()
    write_json(root / "_kernels_list_raw.json", items[:300])

    index = []
    used = set()
    rank = 0
    for it in items:
        ref = (it.get("ref") or "").strip()
        if not ref or ref in used:
            continue
        used.add(ref)
        rank += 1
        if rank > args.top_n:
            break
        author, _, slug = ref.partition("/")
        safe_slug = re.sub(r"[^A-Za-z0-9_.-]+", "-", slug)[:80]
        dest = root / f"{rank:02d}_{author}__{safe_slug}"
        log(f"\n=== #{rank} {ref} ===")
        entry = {
            "rank": rank,
            "ref": ref,
            "author": author,
            "slug": slug,
            "title": it.get("title"),
            "votes": it.get("totalVotes"),
            "last_run": it.get("lastRunTime"),
            "list_item": it,
            "dir": str(dest),
        }
        entry["pull"] = pull_kernel(ref, dest)
        metas = sorted(dest.glob("*metadata*.json"))
        if metas:
            try:
                entry["metadata"] = json.loads(metas[0].read_text(errors="replace"))
            except Exception as exc:  # noqa: BLE001
                entry["metadata_error"] = str(exc)
        nbs = sorted(dest.glob("*.ipynb"))
        entry["notebooks"] = [p.name for p in nbs]
        if nbs:
            entry["summary"] = summarise(nbs[0])
        if not args.skip_outputs:
            entry["output"] = pull_output(ref, dest)
        index.append(entry)
        write_json(root / "index.json", {"competition": COMPETITION, "kernels": index})

    comp = {} if args.skip_competition else competition_files()
    write_json(root / "competition.json", comp)

    print("\nDONE")
    return 0


if __name__ == "__main__":
    sys.exit(main())
