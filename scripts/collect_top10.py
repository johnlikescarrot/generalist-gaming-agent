#!/usr/bin/env python3
"""Download the top-scoring public code entries of the Kaggle competition
`generalist-gaming-agent` and write a compact, git-committable snapshot.

The Arena sandbox cannot reach kaggle.com, so this runs inside GitHub Actions and
commits its output to the branch. Notebook outputs/images are stripped to keep the
snapshot small; kernel metadata (dataset/model/kernel sources) is preserved because
it is required to re-push an entry as a kernel.

Output layout:
  collection/INDEX.md            human readable summary
  collection/index.json          machine summary (scores, sources, stats)
  collection/NN_author_slug/
      notebook.ipynb             output-stripped notebook
      code.py                    concatenated code cells (easy to grep/diff)
      kernel-metadata.json       sources + settings from Kaggle (sanitized)
      logs.txt                   execution log if the API offers one
      files.json                 file list of the kernel
"""
import argparse
import json
import os
import re
import subprocess
import sys
import urllib.error
import urllib.request
from pathlib import Path

COMPETITION = "generalist-gaming-agent"
API = "https://www.kaggle.com/api/v1"
TOKEN = os.environ.get("KAGGLE_API_TOKEN", "").strip()
MAX_NOTEBOOK_BYTES = 700_000
MAX_CODE_BYTES = 700_000
MAX_LOG_BYTES = 400_000


def log(*a):
    print(*a, flush=True)


def run(cmd, timeout=900, cwd=None):
    log("+", " ".join(cmd))
    try:
        p = subprocess.run(cmd, capture_output=True, text=True, timeout=timeout, cwd=cwd,
                           errors="replace")
    except subprocess.TimeoutExpired:
        log("TIMEOUT", cmd)
        return 124, ""
    out = (p.stdout or "") + (p.stderr or "")
    log(out[-3000:])
    return p.returncode, out


def api_raw(path, timeout=90):
    req = urllib.request.Request(API + path, headers={"Accept": "application/json"})
    if TOKEN:
        req.add_header("Authorization", f"Bearer {TOKEN}")
    with urllib.request.urlopen(req, timeout=timeout) as r:
        return r.read()


def api_json(path, timeout=90):
    return json.loads(api_raw(path, timeout).decode("utf-8", "replace"))


def list_kernels(sort_by="scoreDescending", page_size=50):
    attempts = [
        f"/kernels/list?competition={COMPETITION}&sort_by={sort_by}&page=1&page_size={page_size}",
        f"/kernels/list?competitionId=165501&sort_by={sort_by}&page=1&page_size={page_size}",
        f"/kernels/list?competition={COMPETITION}&sortBy={sort_by}&pageSize={page_size}",
    ]
    for path in attempts:
        try:
            data = api_json(path)
        except Exception as e:
            log(f"list attempt failed {path}: {e}")
            continue
        items = data if isinstance(data, list) else (
            data.get("kernels") or data.get("items") or data.get("results") or [])
        if items:
            log(f"listed {len(items)} kernels via {path.split('?')[1][:40]}")
            return items
    return []


def csv_list_kernels():
    """Fallback: the CLI prints a fixed-width table; parse refs from it."""
    rc, out = run(["kaggle", "kernels", "list", "--competition", COMPETITION,
                   "--sort-by", "scoreDescending", "--page-size", "50", "--csv"])
    refs = []
    for line in out.splitlines():
        m = re.match(r"^([A-Za-z0-9_.-]+/[A-Za-z0-9_.-]+),", line)
        if m:
            refs.append(m.group(1))
    return refs


def kernel_ref(item):
    if item.get("ref"):
        return item["ref"]
    author = item.get("author") or item.get("userName") or "unknown"
    slug = item.get("slug") or re.sub(r"[^a-z0-9]+", "-", (item.get("title") or "kernel").lower()).strip("-")
    return f"{author}/{slug}"


def score_of(item):
    for k in ("publicScore", "score", "bestPublicScore"):
        v = item.get(k)
        if v not in (None, ""):
            try:
                return float(v)
            except (TypeError, ValueError):
                pass
    return None


def strip_notebook(nb):
    """Remove outputs/execution counts so the file stays small and diffable."""
    for cell in nb.get("cells", []):
        if cell.get("cell_type") == "code":
            cell["outputs"] = []
            cell["execution_count"] = None
            if "metadata" in cell:
                cell["metadata"] = {}
    nb["metadata"] = {k: v for k, v in (nb.get("metadata") or {}).items()
                      if k in ("kernelspec", "language_info")}
    return nb


def code_of(nb):
    parts = []
    for cell in nb.get("cells", []):
        src = cell.get("source")
        if isinstance(src, list):
            src = "".join(src)
        if cell.get("cell_type") == "markdown":
            parts.append("# %% [markdown]\n" + "\n".join("# " + l for l in (src or "").splitlines()))
        else:
            parts.append("# %% [code]\n" + (src or ""))
    return "\n\n".join(parts)


def pull(ref, dest: Path):
    info = {"ref": ref, "ok": False}
    dest.mkdir(parents=True, exist_ok=True)
    rc, out = run(["kaggle", "kernels", "pull", ref, "-p", str(dest), "-m"], timeout=600)
    ipynbs = sorted(dest.glob("*.ipynb"))
    if not ipynbs:
        log(f"pull failed for {ref} rc={rc}; trying API zip")
        try:
            raw = api_raw(f"/kernels/pull/{ref}", timeout=300)
            import io
            import zipfile
            with zipfile.ZipFile(io.BytesIO(raw)) as z:
                z.extractall(dest)
            ipynbs = sorted(dest.glob("*.ipynb"))
        except Exception as e:
            info["error"] = f"pull+api failed: {e}"
    if not ipynbs:
        return info
    nb_path = ipynbs[0]
    try:
        nb = json.loads(nb_path.read_text(errors="replace"))
    except Exception as e:
        info["error"] = f"bad json: {e}"
        return info
    stripped = strip_notebook(nb)
    text = json.dumps(stripped, ensure_ascii=False, indent=1)
    if len(text.encode()) > MAX_NOTEBOOK_BYTES:
        # keep only sources, drop cell metadata entirely
        minimal = {"cells": [{"cell_type": c.get("cell_type"), "source": c.get("source")}
                             for c in stripped.get("cells", [])],
                   "metadata": stripped.get("metadata", {}), "nbformat": 4, "nbformat_minor": 5}
        text = json.dumps(minimal, ensure_ascii=False, indent=1)
    (dest / "notebook.ipynb").write_text(text, encoding="utf-8")
    code = code_of(stripped)
    if len(code.encode()) > MAX_CODE_BYTES:
        code = code[: MAX_CODE_BYTES]
    (dest / "code.py").write_text(code, encoding="utf-8")
    info.update({"ok": True, "bytes": len(text.encode()), "code_bytes": len(code.encode()),
                 "cells": len(stripped.get("cells", []))})
    metas = sorted(dest.glob("*metadata*.json"))
    if metas:
        try:
            meta = json.loads(metas[0].read_text(errors="replace"))
            keep = {k: meta.get(k) for k in (
                "id", "title", "code_file", "language", "kernel_type", "is_private",
                "enable_gpu", "enable_tpu", "enable_internet", "dataset_sources",
                "kernel_sources", "competition_sources", "model_sources",
                "docker_image", "machine_shape")}
            (dest / "kernel-metadata.json").write_text(json.dumps(keep, indent=2))
            info["metadata"] = keep
        except Exception as e:
            info["metadata_error"] = str(e)
    # file inventory
    try:
        (dest / "files.json").write_text(json.dumps(api_json(f"/kernels/list/{ref}"), indent=2)[:100_000])
    except Exception:
        pass
    # execution log, if offered
    for lp in (f"/kernels/log/{ref}", f"/kernels/logs/{ref}", f"/kernels/output/{ref}/log"):
        try:
            raw = api_raw(lp, timeout=120)
            (dest / "logs.txt").write_bytes(raw[:MAX_LOG_BYTES])
            info["log_endpoint"] = lp
            break
        except Exception:
            continue
    # clean stray downloads
    for f in dest.iterdir():
        if f.is_file() and f.name not in ("notebook.ipynb", "code.py", "kernel-metadata.json",
                                          "files.json", "logs.txt"):
            f.unlink()
    return info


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

    items = list_kernels(args.sort_by)
    entries = []
    if items:
        for it in items:
            entries.append({"ref": kernel_ref(it), "title": it.get("title"),
                            "author": it.get("author") or kernel_ref(it).split("/")[0],
                            "score": score_of(it), "votes": it.get("totalVotes"),
                            "last_run": it.get("lastRunTime"), "raw": it})
    else:
        for ref in csv_list_kernels():
            entries.append({"ref": ref, "title": ref.split("/")[1], "author": ref.split("/")[0],
                            "score": None, "raw": {}})

    # de-dup, keep score order, drop pinned starters if they are among the very top only when unscored
    seen = set()
    picked = []
    for e in entries:
        if e["ref"] in seen:
            continue
        seen.add(e["ref"])
        picked.append(e)
        if len(picked) >= args.top_n:
            break
    log(f"picked {len(picked)} entries")

    index = []
    for rank, e in enumerate(picked, 1):
        author, slug = e["ref"].split("/", 1)
        dest = out / f"{rank:02d}_{author}_{slug}"
        log(f"\n=== #{rank} {e['ref']} score={e['score']} votes={e['votes']} ===")
        info = pull(e["ref"], dest)
        entry = {k: v for k, v in e.items() if k != "raw"}
        entry.update({"rank": rank, "dir": str(dest), "pull": info})
        if info.get("metadata"):
            entry["sources"] = {k: info["metadata"].get(k) for k in (
                "dataset_sources", "model_sources", "kernel_sources",
                "competition_sources", "docker_image", "machine_shape")}
        index.append(entry)
        (out / "index.json").write_text(json.dumps(index, indent=1)[:2_000_000])

    lines = ["# Top public code entries — Generalist Gaming Agent (165501)", "",
             "Snapshot produced by `scripts/collect_top10.py` inside GitHub Actions.",
             "Order = Kaggle score-descending listing at collection time. Notebook outputs are",
             "stripped; `code.py` holds the concatenated cells for fast grepping.", ""]
    for e in index:
        p = e.get("pull") or {}
        lines.append(f"## #{e['rank']} [{e['ref']}](https://www.kaggle.com/code/{e['ref']}) — score {e['score']}")
        lines.append(f"- title: {e.get('title')} | votes: {e.get('votes')} | last run: {e.get('last_run')}")
        lines.append(f"- pulled: {p.get('ok')} cells={p.get('cells')} code={p.get('code_bytes')}B log={bool(p.get('log_endpoint'))}")
        src = e.get("sources") or {}
        lines.append(f"- sources: datasets={src.get('dataset_sources')} models={src.get('model_sources')} kernels={src.get('kernel_sources')} docker={src.get('docker_image')}")
        lines.append("")
    (out / "INDEX.md").write_text("\n".join(lines))
    # top-level size report
    total = sum(f.stat().st_size for f in out.rglob("*") if f.is_file())
    log(f"collection size: {total/1e6:.2f} MB")
    log("DONE")


if __name__ == "__main__":
    sys.exit(main())
