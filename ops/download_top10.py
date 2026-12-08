#!/usr/bin/env python3
"""Download the top-N scoring public code entries for competition 165501.

Pulls, for every entry: the notebook source (.ipynb + metadata), produced
output files (bounded size), and execution logs. Also extracts a text-only view
of the competition data (harness/protocol/inventory) so the agent build can be
done offline in this repo.

Writes ``top10/index.json`` and ``top10/INDEX.md``.
"""
from __future__ import annotations

import argparse
import json
import shutil
import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent))

import kaggle_common as K  # noqa: E402


def collect_entry(item: dict, out: Path, do_output: bool, do_logs: bool) -> dict:
    ref = K.kernel_ref(item)
    entry = {
        "ref": ref,
        "title": item.get("title"),
        "author": item.get("author") or K.author_of(ref),
        "slug": item.get("slug") or K.slug_of(ref),
        "score": K.num(item.get("score") or item.get("bestScore") or item.get("publicScore")),
        "votes": item.get("votes") or item.get("totalVotes"),
        "last_run": item.get("lastRun") or item.get("lastRunTime"),
        "language": item.get("language"),
        "enable_gpu": item.get("enableGpu"),
        "enable_internet": item.get("enableInternet"),
        "dataset_sources": item.get("datasetSources") or item.get("datasets") or [],
        "model_sources": item.get("modelSources") or item.get("models") or [],
        "kernel_sources": item.get("kernelSources") or item.get("kernels") or [],
        "raw": {k: v for k, v in item.items() if k not in ("raw",)},
    }
    dest = out / "entries" / K.author_of(ref) / K.slug_of(ref)
    dest.mkdir(parents=True, exist_ok=True)
    print(f"\n=== [{entry['score']:.3f}] {ref} ===", flush=True)

    try:
        ipynbs = K.pull_kernel(ref, dest)
        entry["notebooks"] = [p.name for p in ipynbs]
        for p in ipynbs:
            (dest / (p.stem + ".txt")).write_text(K.notebook_to_text(p), encoding="utf-8")
        meta = dest / "kernel-metadata.json"
        if meta.exists():
            try:
                m = json.loads(meta.read_text())
                entry["metadata"] = {k: m.get(k) for k in
                                     ("id", "title", "code_file", "language", "kernel_type",
                                      "is_private", "enable_gpu", "enable_tpu", "enable_internet",
                                      "dataset_sources", "competition_sources", "kernel_sources",
                                      "model_sources")}
            except Exception as e:  # noqa: BLE001
                entry["metadata_error"] = str(e)
    except Exception as e:  # noqa: BLE001
        entry["pull_error"] = str(e)

    if do_output:
        try:
            entry["output"] = K.pull_output(ref, dest / "output")
        except Exception as e:  # noqa: BLE001
            entry["output_error"] = str(e)

    if do_logs:
        try:
            txt = K.pull_logs(ref, dest)
            entry["log_chars"] = len(txt)
        except Exception as e:  # noqa: BLE001
            entry["logs_error"] = str(e)

    return entry


def extract_competition_data(out: Path, data_dir: Path) -> dict:
    """Download competition data and keep only text-ish files + an inventory."""
    info: dict = {"dir": str(data_dir)}
    data_dir.mkdir(parents=True, exist_ok=True)
    rc, txt = K.run(["kaggle", "competitions", "download", "-c", K.COMPETITION,
                     "-p", str(data_dir)], timeout=3600)
    info["download_rc"] = rc
    info["download_tail"] = (txt or "")[-3000:]
    zips = sorted(data_dir.glob("*.zip")) + sorted(data_dir.glob("*.tgz"))
    for z in zips:
        rc, t = K.run(["unzip", "-q", "-o", str(z), "-d", str(data_dir / "raw")], timeout=1800)
        info.setdefault("unzip", []).append({"file": z.name, "rc": rc, "tail": (t or "")[-1500:]})
    raw = data_dir / "raw"
    text_exts = {".py", ".md", ".txt", ".json", ".yaml", ".yml", ".toml", ".cfg", ".ini",
                 ".html", ".js", ".css", ".csv", ".tsv", ".parquet", ".ini", ".sh"}
    keep = out / "competition_data"
    keep.mkdir(parents=True, exist_ok=True)
    inventory = []
    if raw.exists():
        for f in sorted(raw.rglob("*")):
            if not f.is_file():
                continue
            rel = f.relative_to(raw)
            mb = f.stat().st_size / 1e6
            inventory.append({"path": str(rel), "mb": round(mb, 3),
                              "ext": f.suffix.lower()})
            if f.suffix.lower() in text_exts and mb < 8:
                dst = keep / rel
                dst.parent.mkdir(parents=True, exist_ok=True)
                try:
                    shutil.copy2(f, dst)
                except Exception:  # noqa: BLE001
                    pass
    (out / "competition_inventory.json").write_text(json.dumps(inventory, indent=1))
    info["files"] = len(inventory)
    return info


def write_index(out: Path, entries: list[dict], extra: dict):
    (out / "index.json").write_text(json.dumps({"entries": entries, "extra": extra}, indent=2))
    lines = ["# Top public code entries — Generalist Gaming Agent (165501)", "",
             f"Collected: {__import__('datetime').datetime.utcnow().isoformat()}Z", "",
             "| Rank | Score | Notebook | Votes | GPU | Models | Datasets |",
             "|---:|---:|---|---:|---|---|---|"]
    for i, e in enumerate(entries, 1):
        models = ", ".join(e.get("model_sources") or []) or "-"
        datasets = ", ".join(e.get("dataset_sources") or []) or "-"
        if len(models) > 90:
            models = models[:87] + "..."
        if len(datasets) > 90:
            datasets = datasets[:87] + "..."
        lines.append(f"| {i} | {e['score']:.3f} | [{e['ref']}](https://www.kaggle.com/code/{e['ref']}) "
                     f"| {e.get('votes') or '-'} | {e.get('enable_gpu')} | {models} | {datasets} |")
    lines += ["", "## Extras", "", "```json", json.dumps(extra, indent=1)[:6000], "```", ""]
    (out / "INDEX.md").write_text("\n".join(lines))


def main() -> int:
    ap = argparse.ArgumentParser()
    ap.add_argument("--out", default="top10")
    ap.add_argument("--top-n", type=int, default=10)
    ap.add_argument("--skip-output", action="store_true")
    ap.add_argument("--skip-logs", action="store_true")
    ap.add_argument("--skip-competition-data", action="store_true")
    ap.add_argument("--skip-download", action="store_true")
    args = ap.parse_args()

    if not K.have_auth():
        print("No Kaggle credentials resolved", file=sys.stderr)
        return 2

    out = Path(args.out)
    out.mkdir(parents=True, exist_ok=True)
    extra: dict = {}

    items = K.list_kernels(page_size=max(50, args.top_n * 4))
    extra["listed"] = len(items)
    (out / "kernels_list.json").write_text(json.dumps(items, indent=1))

    picks = items[: args.top_n]
    entries = []
    if not args.skip_download:
        for idx, item in enumerate(picks, 1):
            try:
                entries.append(collect_entry(item, out, not args.skip_output, not args.skip_logs))
            except Exception as e:  # noqa: BLE001
                print(f"entry {idx} failed: {e}", file=sys.stderr)
                entries.append({"ref": K.kernel_ref(item), "error": str(e)})
            write_index(out, entries, extra)

    if not args.skip_competition_data:
        try:
            extra["competition_data"] = extract_competition_data(out, out / "_raw_data")
        except Exception as e:  # noqa: BLE001
            extra["competition_data_error"] = str(e)
        # raw downloads are large; drop them after extraction
        shutil.rmtree(out / "_raw_data", ignore_errors=True)

    write_index(out, entries, extra)
    print("\nWrote", out / "INDEX.md")
    for e in entries:
        print(f"  {e.get('score', 0):.3f}  {e['ref']}")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
