#!/usr/bin/env python3
"""Download the top-N scoring public code entries for competition 165501 using
the raw Kaggle REST API only (no kaggle CLI dependency).

For every entry it stores, under ``top10/a/<author>/<slug>/``:
  * ``notebook.ipynb.gz``   notebook source, gzipped
  * ``notebook.txt``        flattened source + captured outputs (for analysis)
  * ``files/<name>``        small produced output files (bounded)
  * ``meta.json``           listing metadata (sources, versions, votes, score)

Competition data (harness + sample games) is stored as a text-only extract under
``top10/competition/`` plus a full inventory in ``top10/competition_inventory.json``.
"""
from __future__ import annotations

import argparse
import gzip
import io
import json
import re
import sys
import zipfile
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent))
import kaggle_common as K  # noqa: E402


def short_dir(ref: str) -> str:
    return ref.replace("/", "__")


def get_kernel_meta(ref: str, errs: list | None = None) -> dict | None:
    try:
        return K.api_json(f"/kernels/pull/{ref}", timeout=180)
    except Exception as e:  # noqa: BLE001
        print(f"  meta fail {ref}: {e}", flush=True)
    try:
        raw = K.api_get(f"/kernels/pull/{ref}", timeout=180)
        with zipfile.ZipFile(io.BytesIO(raw)) as z:
            names = z.namelist()
            mj = [n for n in names if n.endswith("kernel-metadata.json")]
            if mj:
                return json.loads(z.read(mj[0]))
    except Exception as e:  # noqa: BLE001
        print(f"  meta zip fail {ref}: {e}", flush=True)
    return None


def extract_code_files(meta: dict, dest: Path, max_bytes: int = 12_000_000, errs: list | None = None) -> list[Path]:
    """Pull the notebook+metadata bundle; extract code/metadata files."""
    got = []
    try:
        raw = K.api_get(f"/kernels/pull/{meta['ref']}", timeout=300)
    except Exception as e:  # noqa: BLE001
        print(f"  bundle fail {meta['ref']}: {e}", flush=True)
        if errs is not None:
            errs.append(f"bundle: {e}")
        return got
    dest.mkdir(parents=True, exist_ok=True)
    with zipfile.ZipFile(io.BytesIO(raw)) as z:
        for n in z.namelist():
            if n.endswith("/"):
                continue
            info = z.getinfo(n)
            base = Path(n).name
            ext = Path(base).suffix.lower()
            if ext not in {".ipynb", ".py", ".r", ".rmd", ".json", ".md", ".txt", ".yaml", ".yml"}:
                continue
            if info.file_size > max_bytes:
                continue
            data = z.read(n)
            if base.endswith(".ipynb"):
                (dest / "notebook.ipynb.gz").write_bytes(gzip.compress(data, 9))
                (dest / "notebook.txt").write_text(
                    K.notebook_to_text(_tmp_write(dest, data)), encoding="utf-8")
                got.append(dest / "notebook.ipynb.gz")
            else:
                (dest / base).write_bytes(data)
                got.append(dest / base)
    return got


def _tmp_write(dest: Path, data: bytes) -> Path:
    p = dest / "notebook.ipynb"
    p.write_bytes(data)
    return p


def download_outputs(ref: str, dest: Path, max_total_mb: float = 60.0, max_file_mb: float = 25.0) -> dict:
    info: dict = {"files": [], "skipped": [], "error": None}
    try:
        listing = K.api_json(f"/kernels/output/{ref}", timeout=180)
    except Exception as e:  # noqa: BLE001
        info["error"] = str(e)
        return info
    info["listing_keys"] = list(listing.keys()) if isinstance(listing, dict) else type(listing).__name__
    files = []
    if isinstance(listing, dict):
        files = listing.get("files") or listing.get("kernelFiles") or []
    elif isinstance(listing, list):
        files = listing
    outdir = dest / "files"
    total = 0.0
    for f in files:
        name = f.get("name") or f.get("fileName") or ""
        mb = K.num(f.get("totalBytes") or f.get("size") or 0) / 1e6
        if not name:
            continue
        if mb > max_file_mb or total + mb > max_total_mb:
            info["skipped"].append({"name": name, "mb": round(mb, 2)})
            continue
        try:
            raw = K.api_get(f"/kernels/output/{ref}/{name}", timeout=300)
        except Exception as e:  # noqa: BLE001
            info["skipped"].append({"name": name, "error": str(e)})
            continue
        p = outdir / name
        p.parent.mkdir(parents=True, exist_ok=True)
        p.write_bytes(raw)
        total += len(raw) / 1e6
        info["files"].append({"name": name, "mb": round(len(raw) / 1e6, 3)})
    return info


def download_logs(ref: str, dest: Path) -> dict:
    out = {}
    try:
        raw = K.api_get(f"/kernels/logs/{ref}", timeout=180)
        (dest / "execution.log").write_bytes(raw)
        out["log_bytes"] = len(raw)
    except Exception as e:  # noqa: BLE001
        out["log_error"] = str(e)
    return out


def collect_entry(item: dict, out: Path, do_output=True, do_logs=True) -> dict:
    ref = K.kernel_ref(item)
    dest = out / "a" / short_dir(ref)
    dest.mkdir(parents=True, exist_ok=True)
    print(f"\n=== {K.num(item.get('score')):.3f} {ref} ===", flush=True)
    errs: list[str] = []
    meta = get_kernel_meta(ref, errs) or {}
    entry = {
        "ref": ref,
        "title": meta.get("title") or item.get("title"),
        "author": item.get("author"),
        "score": K.num(item.get("score")),
        "votes": item.get("totalVotes"),
        "last_run": item.get("lastRunTime"),
        "language": meta.get("language"),
        "kernel_type": meta.get("kernelType"),
        "enable_gpu": meta.get("enableGpu"),
        "enable_internet": meta.get("enableInternet"),
        "dataset_sources": meta.get("datasetDataSources") or [],
        "model_sources": meta.get("modelDataSources") or [],
        "kernel_sources": meta.get("kernelDataSources") or [],
        "competition_sources": meta.get("competitionDataSources") or [],
        "docker": meta.get("dockerImage"),
    }
    (dest / "meta.json").write_text(json.dumps({**entry, "raw_meta": meta}, indent=1))

    m2 = {"ref": ref, **meta}
    if not meta:
        errs.append("no kernel metadata")
    files = extract_code_files(m2, dest, errs=errs)
    entry["code_files"] = [p.name for p in files]
    entry["errors"] = errs
    if do_output:
        entry["output"] = download_outputs(ref, dest)
    if do_logs:
        entry["logs"] = download_logs(ref, dest)
    return entry


def competition_files(cache: Path | None = None) -> list[dict]:
    try:
        data = K.api_json("/competitions/list", {"search": K.COMPETITION, "page": 1})
    except Exception:  # noqa: BLE001
        data = []
    cid = K.COMP_ID
    for c in data or []:
        if c.get("ref", "").endswith(K.COMPETITION):
            cid = c.get("id") or cid
    if cache is not None and cache.exists():
        try:
            got = json.loads(cache.read_text())
            if isinstance(got, list) and got:
                print(f"using cached competition file list ({len(got)})", flush=True)
                return got
        except Exception:  # noqa: BLE001
            pass
    out = []
    for path, params in [
        (f"/competitions/data/list/{K.COMPETITION}", None),
        (f"/competitions/data/list/{cid}", None),
        ("/competitions/data/list", {"competitionId": cid}),
    ]:
        try:
            d = K.api_json(path, params, timeout=180)
            files = d if isinstance(d, list) else d.get("files") or []
            if files:
                print(f"file list ok via {path}: {len(files)}", flush=True)
                if cache is not None:
                    cache.write_text(json.dumps(files, indent=1))
                return files
        except Exception as e:  # noqa: BLE001
            print(f"file list fail {path}: {e}", flush=True)
    return out


TEXT_EXT = {".py", ".md", ".txt", ".json", ".yaml", ".yml", ".toml", ".cfg", ".ini", ".html",
            ".js", ".css", ".csv", ".tsv", ".sh"}


def download_competition(out: Path) -> dict:
    dest = out / "competition"
    dest.mkdir(parents=True, exist_ok=True)
    info: dict = {}
    files = competition_files(out / "competition_files.json")
    info["n_files"] = len(files)
    (out / "competition_files.json").write_text(json.dumps(files, indent=1))
    if not files:
        return info
    total = 0.0
    for f in files:
        name = f.get("name") or f.get("ref") or ""
        mb = K.num(f.get("totalBytes") or f.get("size") or 0) / 1e6
        if not name or mb > 60:
            info.setdefault("skipped", []).append({"name": name, "mb": round(mb, 2)})
            continue
        if total > 300:
            break
        try:
            raw = K.api_get(f"/competitions/data/download/{K.COMPETITION}/{name}", timeout=600)
        except Exception as e:  # noqa: BLE001
            info.setdefault("errors", []).append({"name": name, "error": str(e)})
            continue
        total += len(raw) / 1e6
        p = dest / name
        p.parent.mkdir(parents=True, exist_ok=True)
        p.write_bytes(raw)
        info.setdefault("downloaded", []).append({"name": name, "mb": round(len(raw) / 1e6, 2)})
        # unpack text files out of archives
        if name.endswith(".zip"):
            try:
                with zipfile.ZipFile(io.BytesIO(raw)) as z:
                    for n in z.namelist():
                        if n.endswith("/"):
                            continue
                        if Path(n).suffix.lower() in TEXT_EXT and z.getinfo(n).file_size < 6_000_000:
                            q = dest / "unpacked" / n
                            q.parent.mkdir(parents=True, exist_ok=True)
                            q.write_bytes(z.read(n))
            except Exception as e:  # noqa: BLE001
                info.setdefault("errors", []).append({"name": name, "unzip": str(e)})
            p.unlink(missing_ok=True)
    info["total_mb"] = round(total, 1)
    return info


def write_index(out: Path, entries: list[dict], extra: dict):
    (out / "index.json").write_text(json.dumps({"entries": entries, "extra": extra}, indent=2))
    lines = ["# Top public code entries — Generalist Gaming Agent (165501)", "",
             "| Rank | Score | Notebook | Votes | GPU | Datasets | Models | Kernels |",
             "|---:|---:|---|---:|---|---|---|---|"]
    for i, e in enumerate(entries, 1):
        j = lambda v: (", ".join(v) or "-").__str__()[:80]  # noqa: E731
        lines.append(f"| {i} | {e.get('score', 0):.3f} | "
                     f"[{e['ref']}](https://www.kaggle.com/code/{e['ref']}) | {e.get('votes') or '-'} | "
                     f"{e.get('enable_gpu')} | {j(e.get('dataset_sources'))} | "
                     f"{j(e.get('model_sources'))} | {j(e.get('kernel_sources'))} |")
    lines += ["", "## Competition data", "```json", json.dumps(extra.get("competition", {}), indent=1)[:4000], "```"]
    (out / "INDEX.md").write_text("\n".join(lines))


def main() -> int:
    ap = argparse.ArgumentParser()
    ap.add_argument("--out", default="top10")
    ap.add_argument("--top-n", type=int, default=10)
    ap.add_argument("--skip-output", action="store_true")
    ap.add_argument("--skip-logs", action="store_true")
    ap.add_argument("--skip-competition", action="store_true")
    ap.add_argument("--skip-entries", action="store_true")
    ap.add_argument("--only", default="", help="comma separated refs to refresh")
    ap.add_argument("--refresh", action="store_true", help="re-download entries already stored")
    args = ap.parse_args()

    if not K.have_auth():
        print("no kaggle credentials", file=sys.stderr)
        return 2

    out = Path(args.out)
    out.mkdir(parents=True, exist_ok=True)
    extra: dict = {}
    items = K.list_kernels(page_size=max(30, args.top_n * 3), cache=out / "kernels_list.json")
    (out / "kernels_list.json").write_text(json.dumps(items, indent=1))
    extra["listed"] = len(items)
    picks = items[: args.top_n]
    if args.only:
        want = {r.strip() for r in args.only.split(",") if r.strip()}
        picks = [i for i in items if K.kernel_ref(i) in want]

    entries = []
    prev = out / "index.json"
    if prev.exists():
        try:
            entries = json.loads(prev.read_text()).get("entries", [])
        except Exception:  # noqa: BLE001
            entries = []
    by_ref = {e.get("ref"): e for e in entries}

    if not args.skip_entries:
        for item in picks:
            ref = K.kernel_ref(item)
            existing = out / "a" / short_dir(ref) / "notebook.txt"
            if existing.exists() and not args.refresh:
                print(f"skip (already have) {ref}", flush=True)
                by_ref.setdefault(ref, {"ref": ref, "score": K.num(item.get("score"))})
                continue
            e = dict(item)
            e.setdefault("score", 0)
            try:
                got = collect_entry(e, out, not args.skip_output, not args.skip_logs)
            except Exception as exc:  # noqa: BLE001
                print(f"entry failed {ref}: {exc}", flush=True)
                got = {"ref": ref, "score": K.num(e.get("score")), "error": str(exc)}
            by_ref[ref] = got
            write_index(out, [by_ref.get(K.kernel_ref(i), {"ref": K.kernel_ref(i), "score": K.num(i.get("score"))})
                              for i in picks], extra)

    if not args.skip_competition:
        try:
            extra["competition"] = download_competition(out)
        except Exception as e:  # noqa: BLE001
            extra["competition_error"] = str(e)

    final = [by_ref.get(K.kernel_ref(i), {"ref": K.kernel_ref(i), "score": K.num(i.get("score"))})
             for i in picks]
    write_index(out, final, extra)
    print("\n=== done ===")
    for e in final:
        print(f"  {e.get('score', 0):.3f} {e['ref']} files={e.get('code_files')}")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
