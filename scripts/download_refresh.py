#!/usr/bin/env python3
"""Download the top-10 public code entries for the Generalist Gaming Agent
competition: notebook source, outputs, execution logs; plus the two official
starter notebooks, small harness source files from the competition data, and a
set of probes (submission limits, file inventory, model search, raw API dumps).

Everything lands under downloads/ so a workflow can commit it via PR.
"""
from __future__ import annotations

import argparse
import json
import pathlib
import re
import sys

sys.path.insert(0, str(pathlib.Path(__file__).resolve().parent))

from kaggle_common import (  # noqa: E402
    COMPETITION,
    COMPETITION_ID,
    api,
    install_token_file,
    now_iso,
    resolve_token,
    whoami,
)

TOP_N = 10
MAX_FILE = 6 * 1024 * 1024          # per-file cap for anything committed to git
MAX_ENTRY = 40 * 1024 * 1024        # per-entry output budget
MAX_TOTAL = 260 * 1024 * 1024       # total downloads budget
KEEP_OUTPUT = re.compile(
    r"(?i)\.(json|jsonl|csv|tsv|txt|log|md|py|ipynb|yaml|yml|toml|parquet|png|jpg|jpeg|gif)$"
)
CODE_EXT = {".py", ".md", ".txt", ".json", ".yaml", ".yml", ".toml", ".cfg", ".ini", ".sh", ".html", ".css", ".js"}
STARTERS = [
    "martynaplomecka/gga-starter-drex-max-decision-model",
    "martynaplomecka/gga-starter-gemma-4-31b-on-transformers",
]


def dir_size(p: pathlib.Path) -> int:
    return sum(f.stat().st_size for f in p.rglob("*") if f.is_file())


def prune(entry_dir: pathlib.Path, entry: dict) -> None:
    """Delete oversized/irrelevant files, recording what was skipped."""
    skipped = entry.setdefault("skipped", [])
    for f in sorted(entry_dir.rglob("*"), key=lambda x: -x.stat().st_size if x.is_file() else 0):
        if not f.is_file():
            continue
        if f.name == "kernel-metadata.json" or f.suffix == ".ipynb":
            continue
        if f.stat().st_size > MAX_FILE:
            skipped.append({"file": str(f.relative_to(entry_dir)), "bytes": f.stat().st_size, "reason": ">6MB"})
            f.unlink()
    # per-entry budget: drop biggest non-source files first
    while dir_size(entry_dir) > MAX_ENTRY:
        cands = [
            f
            for f in entry_dir.rglob("*")
            if f.is_file()
            and f.name != "kernel-metadata.json"
            and f.suffix != ".ipynb"
            and "output" in f.parts
        ]
        if not cands:
            break
        biggest = max(cands, key=lambda f: f.stat().st_size)
        skipped.append({"file": str(biggest.relative_to(entry_dir)), "bytes": biggest.stat().st_size, "reason": "entry-budget"})
        biggest.unlink()


def download_entry(a, ref: str, dest: pathlib.Path, meta: dict) -> dict:
    entry = {"ref": ref, "errors": []}
    entry.update({k: meta.get(k) for k in ("title", "score", "rank", "last_run_time", "version", "kind") if meta.get(k) is not None})
    dest.mkdir(parents=True, exist_ok=True)
    try:
        a.kernels_pull(ref, str(dest), metadata=True, quiet=True)
        entry["source"] = True
    except Exception as e:  # noqa: BLE001
        entry["errors"].append(f"pull: {e}")
    try:
        files, status = a.kernels_output(ref, str(dest / "output"), quiet=True, page_size=100)
        entry["output_files"] = list(files or [])
        entry["output_status"] = status
    except Exception as e:  # noqa: BLE001
        entry["errors"].append(f"output: {e}")
    try:
        log = a.kernels_logs(ref)
        if log:
            (dest / "logs.txt").write_text(log[:3_000_000])
            entry["logs"] = True
    except Exception as e:  # noqa: BLE001
        entry["errors"].append(f"logs: {e}")
    prune(dest, entry)
    entry["bytes"] = dir_size(dest)
    return entry


def scrape_code_page_scores() -> list[dict]:
    """Best-effort: fetch the public code page HTML and pull (title, score) pairs."""
    try:
        import requests

        url = (
            "https://www.kaggle.com/competitions/generalist-gaming-agent/code"
            "?competitionId=165501&sortBy=scoreDescending&excludeNonAccessedDatasources=true"
        )
        r = requests.get(url, timeout=45, headers={"User-Agent": "Mozilla/5.0"})
        out = pathlib.Path("downloads/dumps")
        out.mkdir(parents=True, exist_ok=True)
        (out / "code_page.html").write_text(r.text, errors="replace")
        pairs = re.findall(r"Score:\s*([0-9.]+)", r.text)
        return [{"score": s} for s in pairs[:30]]
    except Exception as e:  # noqa: BLE001
        return [{"error": str(e)}]


def raw_list_kernels_dump() -> None:
    """Best-effort raw POST to the internal ListKernels endpoint (may contain score fields)."""
    try:
        import requests

        tok = resolve_token(required=False)
        if not tok:
            return
        body = {
            "competition": COMPETITION,
            "groupBy": "everyone",
            "sortBy": 6,  # scoreDescending
            "pageSize": 20,
            "page": 1,
        }
        r = requests.post(
            "https://www.kaggle.com/api/i/kernels.KernelsApiService/ListKernels",
            headers={"Authorization": f"Bearer {tok}", "Content-Type": "application/json"},
            json=body,
            timeout=45,
        )
        out = pathlib.Path("downloads/dumps")
        out.mkdir(parents=True, exist_ok=True)
        (out / "list_kernels_raw.json").write_text(r.text, errors="replace")
    except Exception as e:  # noqa: BLE001
        pathlib.Path("downloads/dumps").mkdir(parents=True, exist_ok=True)
        (pathlib.Path("downloads/dumps") / "list_kernels_raw.ERROR.txt").write_text(str(e))


def try_accept_rules() -> dict:
    """Best-effort rules acceptance (required before data download/submission)."""
    result = {}
    try:
        import requests

        tok = resolve_token(required=False)
        if not tok:
            return {"error": "no token"}
        h = {"Authorization": f"Bearer {tok}", "Content-Type": "application/json"}
        attempts = [
            ("POST", f"https://www.kaggle.com/api/v1/competitions/{COMPETITION}/accept-rules", {}),
            ("POST", "https://www.kaggle.com/api/i/competitions.CompetitionApiService/AcceptRules", {"competitionId": COMPETITION_ID}),
            ("POST", f"https://www.kaggle.com/competitions/{COMPETITION}/accept", {}),
        ]
        for method, url, body in attempts:
            try:
                r = requests.request(method, url, headers=h, json=body, timeout=30)
                result[url] = r.status_code
                if r.ok:
                    result["accepted"] = True
                    break
            except Exception as e:  # noqa: BLE001
                result[url] = str(e)
    except Exception as e:  # noqa: BLE001
        result["error"] = str(e)
    return result


def probe_models(a) -> dict:
    out = {}
    for term in ("drex", "qwen", "gemma"):
        try:
            models = a.model_list(search=term, page_size=8) or []
            out[term] = [
                {
                    "ref": getattr(m, "ref", None) or getattr(m, "slug", None),
                    "title": getattr(m, "title", None),
                    "owner": getattr(m, "owner", None) or getattr(m, "author", None),
                }
                for m in models
                if m is not None
            ]
        except Exception as e:  # noqa: BLE001
            out[term] = {"error": str(e)}
    return out


def probe_competition_files(a) -> tuple[list[dict], list[dict]]:
    """Full file inventory; also download small source files (harness code)."""
    files: list[dict] = []
    token = None
    try:
        resp = a.competition_list_files(COMPETITION, page_size=200)
        page_files = list(getattr(resp, "files", []) or [])
        token = getattr(resp, "next_page_token", None)
        for f in page_files:
            files.append({"name": f.name, "bytes": getattr(f, "total_bytes", None)})
        # paginate a couple more pages if supported
        for _ in range(4):
            if not token:
                break
            resp = a.competition_list_files(COMPETITION, page_size=200, page_token=token)
            batch = list(getattr(resp, "files", []) or [])
            for f in batch:
                files.append({"name": f.name, "bytes": getattr(f, "total_bytes", None)})
            new_token = getattr(resp, "next_page_token", None)
            if not new_token or new_token == token or not batch:
                break
            token = new_token
    except Exception as e:  # noqa: BLE001
        files.append({"error": str(e)})

    downloaded, failed = [], []
    for f in files:
        name = f.get("name") or ""
        if not name:
            continue
        suffix = pathlib.PurePosixPath(name).suffix.lower()
        size = f.get("bytes") or 0
        if suffix not in CODE_EXT or size > 1_500_000:
            continue
        if name.startswith("kit/"):
            continue  # offline wheels / debs, not analyzable source
        try:
            a.competition_download_file(COMPETITION, name, path="downloads/competition_data", unzip=True, quiet=True)
            downloaded.append(name)
        except Exception:
            try:
                a.competition_download_file(COMPETITION, name, path="downloads/competition_data", quiet=True)
                downloaded.append(name)
            except Exception as e:  # noqa: BLE001
                failed.append({"name": name, "error": str(e)})
    return files, {"downloaded": downloaded, "failed": failed}


def main() -> None:
    try:
        _main()
    except SystemExit:
        raise
    except Exception as e:  # noqa: BLE001
        out = pathlib.Path("downloads")
        out.mkdir(parents=True, exist_ok=True)
        man = {"generated_at": now_iso(), "error": f"{type(e).__name__}: {e}"[:1500], "entries": [], "probes": {}}
        try:
            prev = json.loads((out / "manifest.json").read_text())
            prev.update(man)
            (out / "manifest.json").write_text(json.dumps(prev, indent=2, default=str) + "\n")
        except Exception:
            (out / "manifest.json").write_text(json.dumps(man, indent=2) + "\n")
        raise SystemExit(1) from e


def _main() -> None:
    ap = argparse.ArgumentParser()
    ap.add_argument("--out", default="downloads")
    ap.add_argument("--skip-competition-data", action="store_true")
    args = ap.parse_args()

    out = pathlib.Path(args.out)
    out.mkdir(parents=True, exist_ok=True)

    tok = resolve_token()
    install_token_file(tok)
    a = api()
    user = whoami(a) or "unknown"
    print(f"authenticated as {user}")

    manifest: dict = {
        "generated_at": now_iso(),
        "competition": COMPETITION,
        "kaggle_user": user,
        "entries": [],
        "probes": {},
    }

    # --- probes -------------------------------------------------------------
    try:
        lim = a.competition_get_submission_limits(COMPETITION)
        manifest["probes"]["submission_limits"] = {
            "num_today": lim.num_today,
            "num_total": lim.num_total,
            "num_allowed_now": lim.num_allowed_now,
            "limited_by_total": lim.limited_by_total,
        }
    except Exception as e:  # noqa: BLE001
        manifest["probes"]["submission_limits"] = {"error": str(e)}

    manifest["probes"]["rules_acceptance"] = try_accept_rules()
    manifest["probes"]["code_page_scores"] = scrape_code_page_scores()
    raw_list_kernels_dump()
    manifest["probes"]["models"] = probe_models(a)

    if not args.skip_competition_data:
        files, dl = probe_competition_files(a)
        manifest["probes"]["competition_files"] = files
        manifest["probes"]["competition_data_download"] = dl

    # --- top-10 code entries ------------------------------------------------
    from kaggle_common import retry as _retry
    kernels = _retry(lambda: a.kernels_list(competition=COMPETITION, sort_by="scoreDescending", page_size=20),
                     attempts=5, label="kernels_list") or []
    kernels = [k for k in kernels if k is not None]
    def _ref(k):  # ApiKernelMetadata.ref is the authoritative "{owner}/{slug}"
        return (getattr(k, "ref", None) or "").strip() or f"{k.author}/{k.slug}"

    manifest["probes"]["kernels_listed"] = [
        {"ref": _ref(k), "title": k.title, "version": k.current_version_number}
        for k in kernels[:20]
    ]

    code_page_scores = [
        p.get("score") for p in manifest["probes"].get("code_page_scores", []) if isinstance(p, dict) and p.get("score")
    ]

    for rank, k in enumerate(kernels[:TOP_N], 1):
        ref = _ref(k)
        meta = {
            "rank": rank,
            "title": k.title,
            "kind": "top10",
            "last_run_time": str(k.last_run_time),
            "version": k.current_version_number,
            "score": code_page_scores[rank - 1] if rank - 1 < len(code_page_scores) else None,
        }
        dest = out / "top10" / f"{rank:02d}_{ref.replace('/', '_')}"
        print(f"[{rank}/{TOP_N}] {ref}")
        entry = download_entry(a, ref, dest, meta)
        manifest["entries"].append(entry)

    # --- official starters (essential baselines, not score-sorted) ----------
    for ref in STARTERS:
        slug = ref.split("/", 1)[1]
        dest = out / "starters" / slug
        print(f"[starter] {ref}")
        entry = download_entry(a, ref, dest, {"kind": "starter", "rank": None})
        manifest["entries"].append(entry)

    # --- budget sweep -------------------------------------------------------
    total = dir_size(out)
    manifest["bytes_total"] = total
    if total > MAX_TOTAL:
        # drop the biggest output files until under budget
        while dir_size(out) > MAX_TOTAL:
            cands = [
                f
                for f in out.rglob("*")
                if f.is_file() and "output" in f.parts and f.name != "kernel-metadata.json"
            ]
            if not cands:
                break
            biggest = max(cands, key=lambda f: f.stat().st_size)
            biggest.unlink()

    (out / "manifest.json").write_text(json.dumps(manifest, indent=2, default=str) + "\n")
    top = manifest["entries"][0] if manifest["entries"] else {}
    print("DONE", json.dumps({
        "top_ref": top.get("ref"),
        "top_score": top.get("score"),
        "entries": len(manifest["entries"]),
        "bytes": dir_size(out),
        "limits": manifest["probes"].get("submission_limits"),
        "rules": manifest["probes"].get("rules_acceptance"),
    }, default=str))


if __name__ == "__main__":
    main()
