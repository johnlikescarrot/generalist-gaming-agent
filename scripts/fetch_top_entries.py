#!/usr/bin/env python3
"""Fetch the top-10 scoring code entries of the Kaggle competition.

Designed to run inside GitHub Actions (the local sandbox has no Kaggle access).
Produces:
  intel/                       competition pages, listings, CLI help, account info
  top_entries/rankXX_owner_slug/  notebook source, metadata, outputs, logs, input files
  top_entries/manifest.json    machine-readable manifest incl. scores
  top_entries/README.md        human-readable summary table
"""
from __future__ import annotations

import datetime as dt
import json
import os
import re
import subprocess
import sys
from pathlib import Path

COMP = "generalist-gaming-agent"
ROOT = Path(__file__).resolve().parents[1]
OUT = ROOT / "top_entries"
INTEL = ROOT / "intel"
TOP_N = 10
MAX_FILE = 15 * 1024 * 1024        # per-file cap for downloaded outputs
MAX_DIR = 40 * 1024 * 1024         # per-kernel output dir cap
MAX_COMP_DATA = 30 * 1024 * 1024   # only download competition data if smaller
MAX_DS_TOTAL = 40 * 1024 * 1024    # total budget for attached datasets


def run(args, timeout=1200, retries=3):
    """Run a command; retry with backoff on HTTP 429 (shared Kaggle rate limit)."""
    import time

    p = None
    for attempt in range(retries):
        print("+", " ".join(str(a) for a in args), flush=True)
        try:
            p = subprocess.run(
                [str(a) for a in args],
                capture_output=True,
                text=True,
                encoding="utf-8",
                errors="replace",
                timeout=timeout,
            )
        except subprocess.TimeoutExpired:
            print(f"TIMEOUT after {timeout}s: {args}", file=sys.stderr)
            return None
        blob = (p.stdout or "") + (p.stderr or "")
        if p.returncode == 0 or "429" not in blob or attempt == retries - 1:
            break
        wait = 30 * (attempt + 1)
        print(f"HTTP 429 detected; backing off {wait}s ({attempt + 1}/{retries})", flush=True)
        time.sleep(wait)
    if p.returncode != 0:
        print(f"rc={p.returncode}", file=sys.stderr)
        print((p.stdout or "")[-1500:], file=sys.stderr)
        print((p.stderr or "")[-1500:], file=sys.stderr)
    return p


def parse_json(text):
    if not text:
        return None
    dec = json.JSONDecoder()
    for m in re.finditer(r"[\[{]", text):
        try:
            obj, _ = dec.raw_decode(text[m.start():])
            return obj
        except Exception:
            continue
    return None


def save(path: Path, data):
    path.parent.mkdir(parents=True, exist_ok=True)
    if isinstance(data, (dict, list)):
        path.write_text(json.dumps(data, indent=2, ensure_ascii=False))
    elif data is None:
        path.write_text("")
    else:
        path.write_text(str(data))


def dir_size(p: Path) -> int:
    return sum(f.stat().st_size for f in p.rglob("*") if f.is_file())


def prune(p: Path, max_file=MAX_FILE, max_dir=MAX_DIR):
    """Delete oversized files until per-file and per-dir caps are respected."""
    removed = []
    if not p.exists():
        return removed
    files = sorted((f for f in p.rglob("*") if f.is_file()), key=lambda f: -f.stat().st_size)
    for f in files:
        if not f.exists():
            continue
        sz = f.stat().st_size
        if sz > max_file or dir_size(p) > max_dir:
            f.unlink()
            removed.append({"file": str(f.relative_to(p)), "bytes": sz})
    return removed


def slugify(ref: str) -> str:
    return re.sub(r"[^A-Za-z0-9._-]+", "_", ref)


def dump_help(name: str, args):
    p = run(args)
    if p is not None:
        save(INTEL / "cli_help" / f"{name}.txt", (p.stdout or "") + "\n" + (p.stderr or ""))


def main() -> int:
    OUT.mkdir(parents=True, exist_ok=True)
    INTEL.mkdir(parents=True, exist_ok=True)
    now = dt.datetime.now(dt.timezone.utc).isoformat()

    # record auth status (never print the token itself)
    tok = os.environ.get("KAGGLE_API_TOKEN", "").strip()
    save(
        INTEL / "auth_status.txt",
        f"time={now}\ntoken_present={'yes' if tok else 'no'}\n"
        f"token_prefix={'KGAT_' if tok.startswith('KGAT_') else (tok[:4] + '...' if tok else 'none')}\n",
    )
    if not tok:
        print("WARNING: KAGGLE_API_TOKEN is not set in the environment", file=sys.stderr)

    # ------------------------------------------------------------------ intel
    dump_help("episodes", ["kaggle", "competitions", "episodes", "-h"])
    dump_help("logs", ["kaggle", "competitions", "logs", "-h"])
    dump_help("replay", ["kaggle", "competitions", "replay", "-h"])
    dump_help("team_submissions", ["kaggle", "competitions", "team-submissions", "-h"])
    dump_help("submission_limits", ["kaggle", "competitions", "submission-limits", "-h"])

    p = run(["kaggle", "competitions", "files", COMP, "--format", "json", "--page-size", "200"])
    comp_files = parse_json(p.stdout if p else None)
    save(INTEL / "competition_files.json", comp_files if comp_files is not None else (p.stdout if p else "failed"))

    p = run(["kaggle", "competitions", "pages", COMP, "--format", "json", "list"])
    pages = parse_json(p.stdout if p else None)
    save(INTEL / "competition_pages.json", pages if pages is not None else (p.stdout if p else "failed"))
    names = []
    if isinstance(pages, list):
        for pg in pages:
            if isinstance(pg, dict):
                n = pg.get("slug") or pg.get("name") or pg.get("title")
                if n:
                    names.append(n)
    for n in (names or ["description", "evaluation", "rules"]):
        p2 = run(["kaggle", "competitions", "pages", COMP, "--page-name", n, "--content", "--format", "json", "list"])
        save(INTEL / "pages" / f"{n}.txt", ((p2.stdout if p2 else "") or "") + "\n" + ((p2.stderr if p2 else "") or ""))

    p = run(["kaggle", "competitions", "leaderboard", COMP, "--format", "json", "--page-size", "50"])
    lb = parse_json(p.stdout if p else None)
    if lb is None:
        p = run(["kaggle", "competitions", "leaderboard", COMP, "-s", "--format", "json"])
        lb = parse_json(p.stdout if p else None)
    save(INTEL / "leaderboard.json", lb if lb is not None else "failed")

    p = run(["kaggle", "competitions", "submissions", COMP, "--format", "json", "--page-size", "50"])
    save(INTEL / "my_submissions.json", parse_json(p.stdout if p else None) if p else "failed")

    p = run(["kaggle", "competitions", "submission-limits", COMP, "--json"])
    save(INTEL / "submission_limits.txt", ((p.stdout if p else "") or "") + "\n" + ((p.stderr if p else "") or ""))

    # account discovery (username is needed by the submit workflow)
    me = {}
    p = run(["kaggle", "kernels", "list", "--mine", "--format", "json", "--page-size", "10"])
    myk = parse_json(p.stdout if p else None)
    save(INTEL / "my_kernels.json", myk if myk is not None else [])
    if isinstance(myk, list):
        for k in myk:
            ref = k.get("ref") or k.get("kernelRef") or ""
            if "/" in str(ref):
                me["username"] = str(ref).split("/")[0]
                break
            if k.get("author"):
                me["username"] = str(k["author"])
                break
    if "username" not in me:
        p = run(["kaggle", "datasets", "list", "--mine", "--format", "json", "--page-size", "5"])
        myd = parse_json(p.stdout if p else None)
        if isinstance(myd, list):
            for d in myd:
                ref = d.get("ref") or d.get("datasetRef") or ""
                if "/" in str(ref):
                    me["username"] = str(ref).split("/")[0]
                    break
    p = run(["kaggle", "config", "view"])
    save(INTEL / "config.txt", ((p.stdout if p else "") or "") + ((p.stderr if p else "") or ""))
    if "username" not in me:
        m = re.search(r"(?i)username\*?[:=]\s*([A-Za-z0-9_-]+)", (p.stdout if p else "") or "")
        if m:
            me["username"] = m.group(1)
    me["fetched_at"] = now
    save(INTEL / "me.json", me)
    print("discovered account:", me)

    # ------------------------------------------------------- competition data
    if isinstance(comp_files, list) and comp_files:
        total = 0
        for f in comp_files:
            if not isinstance(f, dict):
                continue
            for key in ("totalBytes", "size", "bytes"):
                if isinstance(f.get(key), (int, float)):
                    total += int(f[key])
                    break
        print(f"competition data total bytes: {total}")
        if 0 < total <= MAX_COMP_DATA:
            run(["kaggle", "competitions", "download", COMP, "-p", str(INTEL / "competition_data"), "-q"], timeout=1800)
            prune(INTEL / "competition_data", max_file=MAX_COMP_DATA, max_dir=MAX_COMP_DATA)

    # ------------------------------------------------------------- top entries
    p = run([
        "kaggle", "kernels", "list",
        "--competition", COMP,
        "--sort-by", "scoreDescending",
        "--page-size", str(TOP_N),
        "--format", "json",
    ])
    entries = parse_json(p.stdout if p else None)
    if not isinstance(entries, list) or not entries:
        save(OUT / "raw_list.json", (p.stdout if p else "") + "\n" + (p.stderr if p else ""))
        err = "could not list competition kernels (auth missing, rate limited, or API error)"
        print(f"ERROR: {err}", file=sys.stderr)
        save(
            OUT / "manifest.json",
            {"competition": COMP, "fetched_at": now, "top_score": None, "entries": [], "error": err},
        )
        save(
            OUT / "README.md",
            f"# Top-10 code entries — {COMP}\n\nFetch FAILED at {now}: {err}\n"
            "See intel/auth_status.txt and top_entries/raw_list.json.\n",
        )
        return 0
    save(OUT / "raw_list.json", entries)

    ds_budget = MAX_DS_TOTAL
    manifest = {"competition": COMP, "fetched_at": now, "top_score": None, "entries": []}
    for i, e in enumerate(entries[:TOP_N], 1):
        ref = e.get("ref") or e.get("kernelRef")
        if not ref and e.get("owner") and e.get("slug"):
            ref = f"{e['owner']}/{e['slug']}"
        if not ref:
            print(f"entry {i} has no ref: {e}", file=sys.stderr)
            continue
        rank_dir = OUT / f"rank{i:02d}_{slugify(str(ref))}"
        rank_dir.mkdir(parents=True, exist_ok=True)
        info = {"rank": i, "ref": ref, "raw": e, "dir": str(rank_dir.relative_to(ROOT))}
        print(f"\n=== rank {i}: {ref} ===")

        run(["kaggle", "kernels", "pull", str(ref), "-p", str(rank_dir), "-m"])

        out_dir = rank_dir / "output"
        p_out = run(["kaggle", "kernels", "output", str(ref), "-p", str(out_dir), "-o", "-q"], timeout=1800)
        if p_out is not None:
            info["pruned_outputs"] = prune(out_dir)

        p_logs = run(["kaggle", "kernels", "logs", str(ref)], timeout=300)
        if p_logs is not None and p_logs.returncode == 0:
            save(rank_dir / "logs.txt", p_logs.stdout)

        p_st = run(["kaggle", "kernels", "status", str(ref)], timeout=300)
        if p_st is not None:
            save(rank_dir / "status.txt", (p_st.stdout or "") + (p_st.stderr or ""))

        p_files = run(["kaggle", "kernels", "files", str(ref), "--format", "json"], timeout=300)
        if p_files is not None:
            kf = parse_json(p_files.stdout)
            save(rank_dir / "input_files.json", kf if kf is not None else p_files.stdout)

        # attached datasets referenced by the kernel metadata
        meta_path = None
        for cand in rank_dir.glob("*.json"):
            if cand.name in ("kernel-metadata.json", "meta.json"):
                meta_path = cand
                break
        if meta_path is None:
            cands = list(rank_dir.glob("*metadata*.json"))
            meta_path = cands[0] if cands else None
        if meta_path:
            try:
                meta = json.loads(meta_path.read_text())
                info["kernel_metadata"] = meta
                for ds in meta.get("dataset_sources") or []:
                    if ds_budget <= 0:
                        break
                    ds_dir = INTEL / "datasets" / slugify(str(ds))
                    if ds_dir.exists():
                        continue
                    p_df = run(["kaggle", "datasets", "files", str(ds), "--format", "json"], timeout=300)
                    ds_files = parse_json(p_df.stdout if p_df else None)
                    ds_total = 0
                    if isinstance(ds_files, list):
                        for f in ds_files:
                            if isinstance(f, dict):
                                for key in ("totalBytes", "size", "bytes"):
                                    if isinstance(f.get(key), (int, float)):
                                        ds_total += int(f[key])
                                        break
                    if 0 < ds_total <= ds_budget:
                        p_dl = run(["kaggle", "datasets", "download", str(ds), "-p", str(ds_dir), "-q"], timeout=1200)
                        if p_dl is not None and p_dl.returncode == 0:
                            prune(ds_dir, max_file=20 * 1024 * 1024, max_dir=20 * 1024 * 1024)
                            ds_budget -= ds_total
                            info.setdefault("datasets_downloaded", []).append(ds)
            except Exception as exc:  # noqa: BLE001
                print(f"metadata parse failed for {ref}: {exc}", file=sys.stderr)

        manifest["entries"].append(info)

    if manifest["entries"]:
        first = manifest["entries"][0].get("raw", {})
        for key in ("score", "publicScore", "privateScore", "competitionScore"):
            if first.get(key) not in (None, ""):
                manifest["top_score"] = first.get(key)
                break

    save(OUT / "manifest.json", manifest)

    lines = [
        "# Top-10 code entries — generalist-gaming-agent",
        "",
        f"Fetched: {now}",
        "",
        "| rank | ref | title | score | votes | last run |",
        "|---|---|---|---|---|---|",
    ]
    for info in manifest["entries"]:
        r = info.get("raw", {})
        score = next((r.get(k) for k in ("score", "publicScore", "competitionScore") if r.get(k) not in (None, "")), "")
        lines.append(
            f"| {info['rank']} | {info['ref']} | {r.get('title', '')} | {score} "
            f"| {r.get('totalVotes', r.get('voteCount', ''))} | {r.get('lastRunTime', '')} |"
        )
    save(OUT / "README.md", "\n".join(lines) + "\n")
    print("\n".join(lines))
    print(f"\nDone. top_score={manifest['top_score']}")
    return 0


if __name__ == "__main__":
    sys.exit(main())
