#!/usr/bin/env python3
"""Download the top-scoring Kaggle code entries for this competition.

The download is *static*: competitor notebooks are never imported or executed.
Only text sources, version metadata, execution logs and small tabular outputs
are written to ``collection/``.  Everything that lands there is committed by
the calling workflow so the material can be reviewed without downloading
Actions artifacts.

Layout produced::

    collection/
      listing.csv                  # raw `kaggle kernels list` CSV
      listing.json                 # normalized rows (score, ref, lastRun, ...)
      report.json                  # per-entry exit codes, sizes, best version
      entries/<owner>__<slug>/
        source/                    # notebook / script + kernel-metadata.json
        logs/execution.log         # stdout of `kaggle kernels logs`
        output/                    # only small, text-ish output files
        entry.json                 # provenance: ref, score, version pulls

Environment:
    KAGGLE_API_TOKEN   preferred credential (Kaggle API token)
    COLLECTION_DIR     override output directory (default: collection)
    GGA_TOP_N          number of entries to fetch (default: 10)
"""
from __future__ import annotations

import csv
import io
import json
import os
import re
import shutil
import subprocess
import sys
import time
from pathlib import Path

COMPETITION = "generalist-gaming-agent"
ROOT = Path(__file__).resolve().parents[1]
OUT = Path(os.environ.get("COLLECTION_DIR", "collection"))
TOP_N = int(os.environ.get("GGA_TOP_N", "10"))
# Keep committed text small: skip binaries/large blobs from `kernels output`.
MAX_OUTPUT_FILE_BYTES = 2 * 1024 * 1024
MAX_OUTPUT_TOTAL_BYTES = 40 * 1024 * 1024
TEXT_EXT = {
    ".csv", ".json", ".txt", ".log", ".md", ".py", ".ipynb", ".yaml", ".yml",
    ".jsonl", ".tsv", ".parquet.meta", ".html", ".toml", ".cfg",
}


def log(msg: str) -> None:
    print(msg, flush=True)


def run(args: list[str], *, logfile: Path | None = None, timeout: int = 1800,
        retries: int = 2) -> tuple[int, str]:
    """Run a command, capturing combined output; retry on transient failures."""
    attempt = 0
    out = ""
    while True:
        attempt += 1
        try:
            proc = subprocess.run(args, stdout=subprocess.PIPE, stderr=subprocess.STDOUT,
                                  text=True, errors="replace", timeout=timeout, check=False)
            out = proc.stdout or ""
            code = proc.returncode
        except subprocess.TimeoutExpired:
            out = f"TIMEOUT after {timeout}s: {' '.join(args)}\n"
            code = 124
        if logfile is not None:
            logfile.parent.mkdir(parents=True, exist_ok=True)
            with logfile.open("a", encoding="utf-8") as fh:
                fh.write(f"$ {' '.join(args)}\n{out}\n[exit {code}]\n")
        transient = any(s in out for s in ("502", "503", "504", "429", "Connection reset",
                                           "Read timed out", "EOF occurred"))
        if code == 0 or attempt > retries or not transient:
            return code, out
        time.sleep(5 * attempt)


def kaggle_json() -> dict:
    """Materialize Kaggle credentials from the environment for the CLI."""
    token = os.environ.get("KAGGLE_API_TOKEN", "").strip()
    username = os.environ.get("KAGGLE_USERNAME", "").strip()
    key = os.environ.get("KAGGLE_KEY", "").strip()
    if not token and not key:
        raise SystemExit("No Kaggle credential in the environment (KAGGLE_API_TOKEN).")
    cfg_dir = Path(os.environ.get("KAGGLE_CONFIG_DIR", Path.home() / ".kaggle"))
    cfg_dir.mkdir(parents=True, exist_ok=True)
    # New-style token: the CLI reads KAGGLE_API_TOKEN / ~/.kaggle/access_token.
    if token:
        (cfg_dir / "access_token").write_text(token + "\n", encoding="utf-8")
        (cfg_dir / "access_token").chmod(0o600)
    # Legacy basic-auth fallback (kept only if explicitly provided).
    if username and key:
        (cfg_dir / "kaggle.json").write_text(json.dumps({"username": username, "key": key}),
                                             encoding="utf-8")
        (cfg_dir / "kaggle.json").chmod(0o600)
    return {"token_present": bool(token), "legacy_key_present": bool(username and key)}


def safe(s: str) -> str:
    return re.sub(r"[^A-Za-z0-9_.-]+", "_", s).strip("._")[:110] or "entry"


def list_kernels() -> list[dict]:
    """Fetch the score-descending competition code listing."""
    logs = OUT / "logs"
    listing_csv = OUT / "listing.csv"
    OUT.mkdir(parents=True, exist_ok=True)
    code, out = run(["kaggle", "kernels", "list", "--competition", COMPETITION,
                     "--sort-by", "scoreDescending", "--page-size", "100", "--csv"],
                    logfile=logs / "listing.log")
    if code != 0:
        # Retry without --csv wording differences; keep the raw failure visible.
        log(f"listing failed (exit {code}):\n{out[:2000]}")
        return []
    listing_csv.write_text(out, encoding="utf-8")
    rows = list(csv.DictReader(io.StringIO(out)))
    norm = []
    for row in rows:
        low = {(k or "").strip().lower(): (v or "").strip() for k, v in row.items()}
        ref = low.get("ref") or low.get("kernelref") or low.get("kernel_ref") or ""
        if "/" not in ref:
            continue
        score = None
        for key in ("score", "bestscore", "publicscore"):
            if low.get(key):
                try:
                    score = float(low[key])
                    break
                except ValueError:
                    pass
        norm.append({**low, "ref": ref, "score_num": score})
    norm.sort(key=lambda r: (r["score_num"] is None, -(r["score_num"] or 0.0)))
    (OUT / "listing.json").write_text(json.dumps(norm, indent=2) + "\n", encoding="utf-8")
    return norm


def pick_entries(rows: list[dict]) -> list[dict]:
    """Top-N by displayed score, skipping clearly-pinned starter notebooks."""
    pinned = {"kaggle/gga-llm-starter", "kaggle/gga-decision-model-starter",
              "kaggle/generalist-gaming-agent-starter"}
    chosen, seen = [], set()
    for row in rows:
        ref = row["ref"]
        if ref in pinned or ref in seen:
            continue
        if "starter" in ref.lower() and (row["score_num"] or 0) == 0:
            continue
        seen.add(ref)
        chosen.append(row)
        if len(chosen) >= TOP_N:
            break
    return chosen


def copy_small_outputs(src: Path, dst: Path) -> tuple[list[dict], int]:
    """Copy only small text-ish output files; report everything else."""
    kept: list[dict] = []
    total = 0
    dst.mkdir(parents=True, exist_ok=True)
    for item in sorted(src.rglob("*")):
        if not item.is_file():
            continue
        size = item.stat().st_size
        rel = item.relative_to(src)
        keep = size <= MAX_OUTPUT_FILE_BYTES and total + size <= MAX_OUTPUT_TOTAL_BYTES
        if keep and (item.suffix.lower() in TEXT_EXT or size <= 512 * 1024):
            target = dst / rel
            target.parent.mkdir(parents=True, exist_ok=True)
            shutil.copy2(item, target)
            total += size
            kept.append({"path": rel.as_posix(), "bytes": size})
        else:
            kept.append({"path": rel.as_posix(), "bytes": size, "committed": False})
    return kept, total


def fetch_entry(row: dict) -> dict:
    ref = row["ref"]
    owner, slug = ref.split("/", 1)
    dest = OUT / "entries" / f"{safe(owner)}__{safe(slug)}"
    dest.mkdir(parents=True, exist_ok=True)
    logs = dest / "logs"
    record: dict = {"ref": ref, "displayed_score": row.get("score_num"),
                    "listing": row, "exit_codes": {}}

    # 1. Source + kernel metadata (also yields the version id we pulled).
    logs.mkdir(parents=True, exist_ok=True)
    code, out = run(["kaggle", "kernels", "pull", ref, "-p", str(dest / "source"), "-m"],
                    logfile=logs / "pull.log")
    record["exit_codes"]["pull"] = code
    meta_path = dest / "source" / "kernel-metadata.json"
    if meta_path.exists():
        try:
            record["kernel_metadata"] = json.loads(meta_path.read_text(encoding="utf-8"))
        except Exception as exc:  # noqa: BLE001
            record["kernel_metadata_error"] = repr(exc)
    record["pull_output_tail"] = out[-1500:]

    # 2. Logs of the latest scored run (best-effort).
    code, out = run(["kaggle", "kernels", "logs", ref], logfile=logs / "logs.log")
    record["exit_codes"]["logs"] = code
    (logs / "execution.log").write_text(out, encoding="utf-8")

    # 3. Outputs (large binaries are dropped from the commit but still listed).
    out_dir = dest / "output_raw"
    code, out = run(["kaggle", "kernels", "output", ref, "-p", str(out_dir)],
                    logfile=logs / "output.log")
    record["exit_codes"]["output"] = code
    if out_dir.exists():
        kept, total = copy_small_outputs(out_dir, dest / "output")
        record["output_files"] = kept
        record["output_committed_bytes"] = total
        shutil.rmtree(out_dir, ignore_errors=True)

    # 4. Static inventory (no execution).
    src_dir = dest / "source"
    files = []
    for item in sorted(src_dir.rglob("*")):
        if item.is_file():
            files.append({"path": item.relative_to(src_dir).as_posix(),
                          "bytes": item.stat().st_size})
    record["source_files"] = files
    record["source_bytes"] = sum(f["bytes"] for f in files)
    record["fetched_at"] = time.strftime("%Y-%m-%dT%H:%M:%SZ", time.gmtime())
    (dest / "entry.json").write_text(json.dumps(record, indent=2) + "\n", encoding="utf-8")
    log(f"{ref}: pull={record['exit_codes']['pull']} logs={record['exit_codes']['logs']} "
        f"output={record['exit_codes']['output']} src={len(files)} files")
    return record


def main() -> int:
    OUT.mkdir(parents=True, exist_ok=True)
    cred = kaggle_json()
    report: dict = {"competition": COMPETITION, "credentials": cred,
                    "started_at": time.strftime("%Y-%m-%dT%H:%M:%SZ", time.gmtime())}
    code, ver = run(["kaggle", "--version"])
    report["kaggle_version"] = ver.strip()
    # Auth probe: cheap and its message tells us whether the token works.
    code, out = run(["kaggle", "competitions", "list", "--page-size", "1", "--csv"],
                    logfile=OUT / "logs" / "auth.log")
    report["auth_probe"] = {"exit": code, "output_tail": out[-1200:]}
    log(f"auth probe exit={code}")

    rows = list_kernels()
    report["listing_rows"] = len(rows)
    entries = pick_entries(rows)
    report["selected"] = [e["ref"] for e in entries]
    if not entries:
        report["error"] = "empty listing; see logs/listing.log"
    results = []
    for row in entries:
        try:
            results.append(fetch_entry(row))
        except Exception as exc:  # noqa: BLE001 - keep going, record failure
            results.append({"ref": row["ref"], "fatal": repr(exc)})
            log(f"{row['ref']} FATAL {exc!r}")
    report["entries"] = results
    report["finished_at"] = time.strftime("%Y-%m-%dT%H:%M:%SZ", time.gmtime())
    (OUT / "report.json").write_text(json.dumps(report, indent=2) + "\n", encoding="utf-8")
    # Non-zero only if nothing at all was fetched, so the commit step still runs.
    ok = sum(1 for r in results if r.get("exit_codes", {}).get("pull") == 0)
    log(f"fetched {ok}/{len(results)} entries")
    return 0 if ok else 1


if __name__ == "__main__":
    sys.exit(main())
