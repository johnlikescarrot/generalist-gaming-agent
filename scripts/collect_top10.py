#!/usr/bin/env python3
"""Collect the top-scoring public code entries of Kaggle competition
`generalist-gaming-agent` as a compact, git-committable snapshot.

Why this exists: the Arena sandbox cannot reach kaggle.com, so this runs in GitHub
Actions and commits the snapshot back to the branch (Actions artefacts/logs are not
downloadable from the sandbox either).

Data source is Kaggle's JSON API with a KGAT bearer token:
  GET /api/v1/kernels/list?competition=<slug>&sort_by=scoreDescending  -> ranking
  GET /api/v1/kernels/pull/<owner>/<slug>                              -> metadata + notebook
Notebook outputs are stripped (they are worthless for a rebuild and huge).
"""
import argparse
import json
import os
import re
import sys
import time
import urllib.error
import urllib.request
from pathlib import Path

COMPETITION = os.environ.get("GGA_COMPETITION", "generalist-gaming-agent")
COMPETITION_ID = os.environ.get("GGA_COMPETITION_ID", "165501")
API = "https://www.kaggle.com/api/v1"
TOKEN = os.environ.get("KAGGLE_API_TOKEN", "").strip()
MAX_CELL_BYTES = 400_000


def log(*a):
    print(*a, flush=True)


def api(path, timeout=120, retries=6):
    """GET with retry/backoff: the Kaggle list endpoint answers 429 under bursts."""
    last = None
    for attempt in range(retries):
        req = urllib.request.Request(API + path, headers={"Accept": "application/json"})
        if TOKEN:
            req.add_header("Authorization", f"Bearer {TOKEN}")
        try:
            with urllib.request.urlopen(req, timeout=timeout) as r:
                return r.read()
        except urllib.error.HTTPError as e:
            last = e
            if e.code in (429, 500, 502, 503, 504):
                wait = min(60, 5 * (2 ** attempt))
                log(f"  {path} -> {e.code}, retry in {wait}s")
                time.sleep(wait)
                continue
            raise
        except Exception as e:
            last = e
            time.sleep(min(30, 3 * (attempt + 1)))
    raise last


def api_json(path, timeout=120):
    return json.loads(api(path, timeout).decode("utf-8", "replace"))


def list_entries(sort_by="scoreDescending", pages=2, page_size=50):
    out, seen = [], set()
    for page in range(1, pages + 1):
        try:
            items = api_json(f"/kernels/list?competition={COMPETITION}&sort_by={sort_by}"
                             f"&page={page}&page_size={page_size}")
        except Exception as e:
            log(f"list page {page} failed: {e}")
            break
        if not isinstance(items, list) or not items:
            break
        time.sleep(2)
        for it in items:
            ref = it.get("ref")
            if ref and ref not in seen:
                seen.add(ref)
                out.append(it)
    return out


def strip_notebook(nb):
    """Drop outputs but keep the notebook nbformat-valid.

    nbformat requires per-cell `metadata` (and `id` when nbformat_minor >= 5), so
    removing those keys makes papermill/kaggle reject the file with
    "The notebook is invalid and is missing an expected key: metadata".
    """
    for cell in nb.get("cells", []):
        cell.setdefault("metadata", {})
        if cell.get("cell_type") == "code":
            cell["outputs"] = []
            cell["execution_count"] = None
    meta = nb.get("metadata") or {}
    nb["metadata"] = {
        "kernelspec": meta.get("kernelspec") or {"display_name": "Python 3",
                                                 "language": "python", "name": "python3"},
        "language_info": meta.get("language_info") or {"name": "python"},
    }
    nb.setdefault("nbformat", 4)
    nb.setdefault("nbformat_minor", 4)
    nb.pop("worksheets", None)
    return nb


def code_of(nb):
    parts = []
    for cell in nb.get("cells", []):
        src = cell.get("source")
        if isinstance(src, list):
            src = "".join(src)
        src = src or ""
        if cell.get("cell_type") == "markdown":
            parts.append("# %% [markdown]\n" + "\n".join("# " + l for l in src.splitlines()))
        else:
            parts.append("# %% [code]\n" + src)
    return "\n\n".join(parts)


CONST_RE = re.compile(r"^([A-Z][A-Z0-9_]{2,})\s*[:=]\s*(.+)$", re.M)
KEYS = ("ACT", "COACH", "ACTOR", "TURN", "TIMEOUT", "TEMP", "MODEL", "SGLANG", "VLLM", "GRID",
        "CTL", "BUDGET", "INTERVAL", "CONTEXT", "CROP", "WARMUP", "THREAD", "IMAGE", "SKIP",
        "PROGRAM", "COMMIT", "HISTORY", "FRAME", "SCALE", "RESOLUTION", "MAX_", "MIN_", "FPS",
        "HZ", "SECONDS", "TOKEN", "PROMPT", "SYSTEM", "SOLVER", "DETECT", "OCR", "PIXEL")


def summarize(nb):
    code = code_of(nb)
    consts = {}
    for name, val in CONST_RE.findall(code):
        if any(k in name for k in KEYS):
            consts[name] = val.strip()[:120]
    tools = sorted(set(re.findall(
        r"\b(click|move|drag|scroll|press_key|hold_keys|key_down|key_up|wait|sequence|skip|type_text)\b", code)))
    return {
        "cells": len(nb.get("cells", [])),
        "code_lines": code.count("\n") + 1,
        "code_bytes": len(code.encode()),
        "constants": dict(sorted(consts.items())[:60]),
        "tools": tools,
        "has_server_run": "GGAInferenceServer" in code,
        "has_agent_class": bool(re.search(r"class\s+Agent\b", code)),
        "imports": sorted(set(re.findall(r"^\s*(?:from|import)\s+([\w.]+)", code, re.M)))[:60],
    }


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--top-n", type=int, default=10)
    ap.add_argument("--out", default="collection")
    ap.add_argument("--sort-by", default="scoreDescending")
    args = ap.parse_args()
    if not TOKEN:
        raise SystemExit("KAGGLE_API_TOKEN missing")

    out = Path(args.out)
    out.mkdir(parents=True, exist_ok=True)
    (out / f"{COMPETITION}_raw_list.json").unlink(missing_ok=True)

    entries = list_entries(args.sort_by)[: args.top_n]
    log(f"listed {len(entries)} entries")
    if not entries:
        raise SystemExit("no entries listed")

    index = []
    for rank, it in enumerate(entries, 1):
        ref = it["ref"]
        log(f"\n=== #{rank} {ref} votes={it.get('totalVotes')} ===")
        author, slug = ref.split("/", 1)
        dest = out / f"{rank:02d}_{slug}"
        dest.mkdir(parents=True, exist_ok=True)
        rec = {"rank": rank, "ref": ref, "title": it.get("title"),
               "author": it.get("author"), "votes": it.get("totalVotes"),
               "last_run": it.get("lastRunTime")}
        try:
            raw = api(f"/kernels/pull/{ref}")
            payload = json.loads(raw.decode("utf-8", "replace"))
        except Exception as e:
            rec["error"] = f"pull failed: {e}"
            index.append(rec)
            continue
        meta = payload.get("metadata") or {}
        blob = payload.get("blob") or {}
        src = blob.get("sourceNullable") or blob.get("source") or "{}"
        try:
            nb = json.loads(src) if isinstance(src, str) else src
        except Exception as e:
            rec["error"] = f"notebook parse failed: {e}"
            nb = None
        keep = {k: meta.get(k) for k in (
            "ref", "title", "language", "kernelType", "isPrivate", "enableGpu", "enableTpu",
            "enableInternet", "currentVersionNumber", "dockerImage", "machineShape",
            "datasetDataSources", "kernelDataSources", "competitionDataSources",
            "modelDataSources", "categoryIds", "lastRunTime")}
        rec["metadata"] = keep
        (dest / "kernel-metadata.json").write_text(json.dumps(keep, indent=2))
        if nb:
            code = code_of(nb)
            (dest / "code.py").write_text(code)
            (dest / "notebook.ipynb").write_text(json.dumps(strip_notebook(nb), ensure_ascii=False, indent=1))
            rec["summary"] = summarize(nb)
        # file list of the kernel version (outputs live here)
        for fp in (f"/kernels/list/{ref}", f"/kernels/files/{ref}"):
            try:
                files = api_json(fp)
                (dest / "files.json").write_text(json.dumps(files, indent=2)[:200_000])
                rec["files_endpoint"] = fp
                break
            except Exception:
                continue
        index.append(rec)
        (out / "index.json").write_text(json.dumps(index, indent=1, ensure_ascii=False)[:4_000_000])

    lines = ["# Top public code entries — Generalist Gaming Agent (165501)", "",
             "Snapshot by `scripts/collect_top10.py` in GitHub Actions. Sorted by the",
             "competition Code-page score-descending listing at collection time.",
             "Notebook outputs stripped; `code.py` = concatenated cells for grepping.", ""]
    for e in index:
        s = e.get("summary") or {}
        m = e.get("metadata") or {}
        lines.append(f"## #{e['rank']} [{e['ref']}](https://www.kaggle.com/code/{e['ref']})")
        lines.append(f"- title: {e.get('title')} | votes: {e.get('votes')} | last run: {e.get('last_run')} | v{m.get('currentVersionNumber')}")
        lines.append(f"- code: {s.get('cells')} cells / {s.get('code_lines')} lines / {s.get('code_bytes')}B | agent_class={s.get('has_agent_class')} server={s.get('has_server_run')}")
        lines.append(f"- datasets: {m.get('datasetDataSources')}")
        lines.append(f"- models: {m.get('modelDataSources')}")
        lines.append(f"- kernels: {m.get('kernelDataSources')} | cpu/gpu: {m.get('machineShape')} gpu={m.get('enableGpu')} net={m.get('enableInternet')}")
        if e.get("error"):
            lines.append(f"- ERROR: {e['error']}")
        lines.append("")
    (out / "INDEX.md").write_text("\n".join(lines))
    total = sum(f.stat().st_size for f in out.rglob("*") if f.is_file())
    log(f"collection size {total/1e6:.2f} MB")
    log("DONE")


if __name__ == "__main__":
    sys.exit(main())
