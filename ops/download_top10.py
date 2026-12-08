#!/usr/bin/env python3
"""Download the top-N scoring public code entries for competition 165501 using
the Kaggle REST API only (no kaggle CLI, no local execution of others' code).

``/kernels/pull/<ref>`` answers with JSON:
  {"metadata": {...}, "blob": {"source": "<notebook json>", "sourceNullable": ...}}

For every entry we store under ``top10/a/<author>__<slug>/``:
  * ``notebook.ipynb.gz``  original notebook json, gzipped
  * ``notebook.txt``       flattened source (+ captured outputs) for analysis
  * ``files/…``            small produced output files
  * ``meta.json``          metadata: sources, versions, votes, score

Competition data (harness + sample games) is stored text-only under
``top10/competition/`` with a full inventory in ``top10/competition_files.json``.
"""
from __future__ import annotations

import argparse
import gzip
import io
import json
import sys
import time
import zipfile
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent))
import kaggle_common as K  # noqa: E402


def short_dir(ref: str) -> str:
    return ref.replace("/", "__")


def pull_notebook(ref: str, errs: list) -> dict | None:
    """Return {'metadata':..., 'notebook':...} for a kernel ref."""
    try:
        d = K.api_json(f"/kernels/pull/{ref}", timeout=300)
    except Exception as e:  # noqa: BLE001
        errs.append(f"pull: {e}")
        print(f"  pull failed {ref}: {e}", flush=True)
        return None
    if isinstance(d, dict) and "metadata" in d:
        meta = dict(d.get("metadata") or {})
        blob = d.get("blob") or {}
        src = blob.get("source") if isinstance(blob, dict) else None
        if src is None and isinstance(blob, dict):
            src = blob.get("sourceNullable")
        nb = None
        if isinstance(src, str) and src.strip():
            try:
                nb = json.loads(src)
            except Exception as e:  # noqa: BLE001
                errs.append(f"notebook json: {e}")
        return {"metadata": meta, "notebook": nb, "raw_blob_chars": len(src or "")}
    errs.append("pull: unexpected shape")
    return None


def collect_entry(item: dict, out: Path, do_output: bool, do_logs: bool) -> dict:
    ref = K.kernel_ref(item)
    dest = out / "a" / short_dir(ref)
    dest.mkdir(parents=True, exist_ok=True)
    print(f"\n=== {K.num(item.get('score')):.3f} {ref} ===", flush=True)
    errs: list[str] = []
    pulled = pull_notebook(ref, errs)
    meta = (pulled or {}).get("metadata") or {}
    entry = {
        "ref": ref,
        "title": meta.get("title") or item.get("title"),
        "author": item.get("author"),
        "list_score": K.num(item.get("score")),
        "votes": meta.get("totalVotes") or item.get("totalVotes"),
        "last_run": meta.get("lastRunTime") or item.get("lastRunTime"),
        "language": meta.get("language"),
        "kernel_type": meta.get("kernelType"),
        "enable_gpu": meta.get("enableGpu"),
        "enable_internet": meta.get("enableInternet"),
        "machine": meta.get("machineShape"),
        "docker": meta.get("dockerImage"),
        "version": meta.get("currentVersionNumber"),
        "competition_sources": meta.get("competitionDataSources") or [],
        "dataset_sources": meta.get("datasetDataSources") or [],
        "model_sources": meta.get("modelDataSources") or [],
        "kernel_sources": meta.get("kernelDataSources") or [],
        "errors": errs,
    }
    nb = (pulled or {}).get("notebook")
    if nb:
        raw = json.dumps(nb).encode()
        (dest / "notebook.ipynb.gz").write_bytes(gzip.compress(raw, 9))
        txt = K.nb_json_to_text(nb)
        (dest / "notebook.txt").write_text(txt, encoding="utf-8")
        entry["code_files"] = ["notebook.ipynb.gz", "notebook.txt"]
        entry["code_chars"] = len(txt)
    (dest / "meta.json").write_text(json.dumps({**entry, "raw_meta": meta}, indent=1))

    if do_output:
        entry["output"] = download_outputs(ref, dest)
    if do_logs:
        entry["logs"] = download_logs(ref, dest)
    return entry


def download_outputs(ref: str, dest: Path, max_total_mb: float = 60.0,
                     max_file_mb: float = 25.0) -> dict:
    info: dict = {"files": [], "skipped": [], "error": None}
    try:
        listing = K.api_json(f"/kernels/output/{ref}", timeout=180)
    except Exception as e:  # noqa: BLE001
        info["error"] = str(e)
        return info
    files = listing.get("files") if isinstance(listing, dict) else listing
    if not isinstance(files, list):
        files = (listing.get("kernelFiles") if isinstance(listing, dict) else None) or []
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
    for path in (f"/kernels/logs/{ref}", f"/kernels/output/{ref}/execution.log"):
        try:
            raw = K.api_get(path, timeout=180)
        except Exception as e:  # noqa: BLE001
            out.setdefault("errors", []).append(f"{path}: {e}")
            continue
        dest.mkdir(parents=True, exist_ok=True)
        (dest / "execution.log").write_bytes(raw if isinstance(raw, bytes) else str(raw).encode())
        out["log_bytes"] = len(raw)
        out["log_path"] = path
        break
    return out


def competition_files(cache: Path | None = None) -> list[dict]:
    if cache is not None and cache.exists():
        try:
            got = json.loads(cache.read_text())
            if isinstance(got, list) and got:
                print(f"using cached competition file list ({len(got)})", flush=True)
                return got
        except Exception:  # noqa: BLE001
            pass
    for path in (f"/competitions/data/list/{K.COMPETITION}",
                 f"/competitions/data/list/{K.COMP_ID}"):
        try:
            d = K.api_json(path, timeout=180)
            files = d if isinstance(d, list) else (d.get("files") or [])
            if files:
                print(f"competition file list ok via {path}: {len(files)}", flush=True)
                if cache is not None:
                    cache.write_text(json.dumps(files, indent=1))
                return files
        except Exception as e:  # noqa: BLE001
            print(f"file list fail {path}: {e}", flush=True)
    return []


TEXT_EXT = {".py", ".md", ".txt", ".json", ".yaml", ".yml", ".toml", ".cfg", ".ini", ".html",
            ".js", ".css", ".csv", ".tsv", ".sh", ".ini"}


def download_competition(out: Path) -> dict:
    dest = out / "competition"
    dest.mkdir(parents=True, exist_ok=True)
    info: dict = {}
    files = competition_files(out / "competition_files.json")
    info["n_files"] = len(files)
    if not files:
        return info
    total = 0.0
    for f in files:
        name = f.get("name") or f.get("ref") or ""
        mb = K.num(f.get("totalBytes") or f.get("size") or 0) / 1e6
        if not name or mb > 120:
            info.setdefault("skipped", []).append({"name": name, "mb": round(mb, 2)})
            continue
        if total > 400:
            break
        try:
            raw = K.api_get(f"/competitions/data/download/{K.COMPETITION}/{name}", timeout=900)
        except Exception as e:  # noqa: BLE001
            info.setdefault("errors", []).append({"name": name, "error": str(e)})
            continue
        total += len(raw) / 1e6
        info.setdefault("downloaded", []).append({"name": name, "mb": round(len(raw) / 1e6, 2)})
        if name.endswith(".zip"):
            try:
                with zipfile.ZipFile(io.BytesIO(raw)) as z:
                    for n in z.namelist():
                        if n.endswith("/"):
                            continue
                        try:
                            if Path(n).suffix.lower() in TEXT_EXT and z.getinfo(n).file_size < 6_000_000:
                                q = dest / "unpacked" / n
                                q.parent.mkdir(parents=True, exist_ok=True)
                                q.write_bytes(z.read(n))
                        except Exception:  # noqa: BLE001
                            continue
            except Exception as e:  # noqa: BLE001
                info.setdefault("errors", []).append({"name": name, "unzip": str(e)})
        else:
            p = dest / name
            p.parent.mkdir(parents=True, exist_ok=True)
            p.write_bytes(raw)
    info["total_mb"] = round(total, 1)
    return info


def j(v) -> str:
    if not v:
        return "-"
    if isinstance(v, str):
        v = [v]
    return (", ".join(str(x) for x in v) or "-")[:80]


def write_index(out: Path, entries: list[dict], extra: dict):
    (out / "index.json").write_text(json.dumps({"entries": entries, "extra": extra}, indent=2))
    lines = ["# Top public code entries — Generalist Gaming Agent (165501)", "",
             "| Rank | Votes | Notebook | Version | Model sources | Dataset sources | Kernels |",
             "|---:|---:|---|---:|---|---|---|"]
    for i, e in enumerate(entries, 1):
        lines.append(f"| {i} | {e.get('votes') or '-'} | "
                     f"[{e['ref']}](https://www.kaggle.com/code/{e['ref']}) | "
                     f"{e.get('version') or '-'} | {j(e.get('model_sources'))} | "
                     f"{j(e.get('dataset_sources'))} | {j(e.get('kernel_sources'))} |")
    if extra.get("competition"):
        lines += ["", "## Competition data", "```json",
                  json.dumps(extra["competition"], indent=1)[:3000], "```"]
    (out / "INDEX.md").write_text("\n".join(lines))


def main() -> int:
    ap = argparse.ArgumentParser()
    ap.add_argument("--out", default="top10")
    ap.add_argument("--top-n", type=int, default=10)
    ap.add_argument("--skip-output", action="store_true")
    ap.add_argument("--skip-logs", action="store_true")
    ap.add_argument("--skip-competition", action="store_true")
    ap.add_argument("--skip-entries", action="store_true")
    ap.add_argument("--only", default="")
    ap.add_argument("--refresh", action="store_true")
    args = ap.parse_args()

    if not K.have_auth():
        print("no kaggle credentials", file=sys.stderr)
        return 2

    out = Path(args.out)
    out.mkdir(parents=True, exist_ok=True)
    extra: dict = {}
    started = time.time()

    items = K.list_kernels(page_size=max(30, args.top_n * 3), cache=out / "kernels_list.json")
    extra["listed"] = len(items)
    picks = items[: args.top_n]
    if args.only:
        want = {r.strip() for r in args.only.split(",") if r.strip()}
        picks = [i for i in items if K.kernel_ref(i) in want]

    prev = {}
    if (out / "index.json").exists():
        try:
            prev = {e["ref"]: e for e in json.loads((out / "index.json").read_text())["entries"]}
        except Exception:  # noqa: BLE001
            prev = {}

    entries: list[dict] = []
    if not args.skip_entries:
        for item in picks:
            ref = K.kernel_ref(item)
            have = out / "a" / short_dir(ref) / "notebook.txt"
            if have.exists() and not args.refresh and ref in prev:
                print(f"have  {ref}", flush=True)
                entries.append(prev[ref])
                continue
            try:
                entries.append(collect_entry(item, out, not args.skip_output, not args.skip_logs))
            except Exception as exc:  # noqa: BLE001
                print(f"entry failed {ref}: {exc}", flush=True)
                entries.append({"ref": ref, "list_score": K.num(item.get("score")),
                                "errors": [str(exc)]})
            write_index(out, entries, extra)
    if args.skip_entries:
        entries = [prev.get(K.kernel_ref(i), {"ref": K.kernel_ref(i)}) for i in picks]

    if not args.skip_competition:
        try:
            extra["competition"] = download_competition(out)
        except Exception as e:  # noqa: BLE001
            extra["competition_error"] = str(e)

    write_index(out, entries, extra)
    print(f"\n=== done in {time.time() - started:.0f}s ===")
    for e in entries:
        print(f"  v{e.get('version')} {e['ref']} chars={e.get('code_chars')} "
              f"nb={'yes' if (out / 'a' / short_dir(e['ref']) / 'notebook.txt').exists() else 'NO'} "
              f"err={e.get('errors')}")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
