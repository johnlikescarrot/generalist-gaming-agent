#!/usr/bin/env python3
"""Download the top-scoring public code entries for the Generalist Gaming Agent
competition (165501) via the Kaggle API: notebooks, metadata (input sources),
outputs and logs where available, plus a text-only extract of the competition
data (harness/protocol + inventory). Writes top10/INDEX.md + index.json.

Auth: env KAGGLE_API_TOKEN (KGAT_...) as Bearer, or KAGGLE_USERNAME/KAGGLE_KEY.
"""
import argparse, csv, io, json, os, re, shutil, subprocess, sys, time, urllib.request, urllib.error, zipfile
from pathlib import Path, PurePosixPath

COMPETITION = "generalist-gaming-agent"
COMP_ID = 165501
API = "https://www.kaggle.com/api/v1"
TOKEN = os.environ.get("KAGGLE_API_TOKEN", "").strip()
USER = os.environ.get("KAGGLE_USERNAME", "").strip()
KEY = os.environ.get("KAGGLE_KEY", "").strip()
TEXT_EXTS = {".py", ".md", ".txt", ".json", ".yaml", ".yml", ".toml", ".html", ".htm", ".js", ".css", ".csv", ".parquet"}


def api_get(path, params=None, timeout=60):
    url = API + path
    if params:
        from urllib.parse import urlencode
        url += "?" + urlencode(params)
    req = urllib.request.Request(url, headers={"Accept": "application/json"})
    if TOKEN:
        req.add_header("Authorization", f"Bearer {TOKEN}")
    elif USER and KEY:
        import base64
        req.add_header("Authorization", "Basic " + base64.b64encode(f"{USER}:{KEY}".encode()).decode())
    for attempt in range(6):
        try:
            with urllib.request.urlopen(req, timeout=timeout) as r:
                return r.read()
        except urllib.error.HTTPError as e:
            if e.code in (429, 500, 502, 503) and attempt < 5:
                wait = 20 * (2 ** attempt)
                print(f"HTTP {e.code} on {path}, retry in {wait}s", flush=True)
                time.sleep(wait)
                continue
            raise


def api_json(path, params=None):
    return json.loads(api_get(path, params).decode("utf-8", "replace"))


def run(cmd, timeout=600, cwd=None):
    print("+", " ".join(cmd), flush=True)
    for attempt in range(4):
        try:
            p = subprocess.run(cmd, capture_output=True, text=True, timeout=timeout, cwd=cwd)
            print((p.stdout or "")[-4000:]); print((p.stderr or "")[-2000:], file=sys.stderr)
            out = (p.stdout or "") + (p.stderr or "")
            if p.returncode != 0 and ("429" in out or "TooManyRequests" in out or "rate limit" in out.lower()) and attempt < 3:
                wait = 30 * (2 ** attempt)
                print(f"rate-limited on {cmd[:3]}, retry in {wait}s", flush=True)
                time.sleep(wait)
                continue
            return p.returncode, out
        except subprocess.TimeoutExpired as e:
            print(f"TIMEOUT {cmd}: {e}", file=sys.stderr)
            return 124, str(e)


def list_kernels():
    attempts = [
        ("/kernels/list", {"competition": COMPETITION, "sort_by": "scoreDescending", "page": 1, "page_size": 30}),
        ("/kernels/list", {"competition": COMPETITION, "sort_by": "scoreDescending", "page": 1, "page_size": 30, "excludeNonAccessedDatasources": "true"}),
        ("/kernels/list", {"sort_by": "scoreDescending", "page": 1, "page_size": 50, "search": COMPETITION}),
    ]
    last_err = None
    for path, params in attempts:
        try:
            data = api_json(path, params)
            items = data if isinstance(data, list) else data.get("kernels") or data.get("items") or []
            if items:
                print(f"kernels/list via {params}: {len(items)} items")
                return items
        except Exception as e:
            last_err = e
            print(f"kernels/list {params} failed: {e}", file=sys.stderr)
    # CLI fallback
    rc, out = run(["kaggle", "kernels", "list", "--competition", COMPETITION,
                   "--sort-by", "scoreDescending", "--page-size", "30", "-v"], timeout=180)
    print("CLI kernels list raw (saved for inspection):\n", out[:8000])
    raise RuntimeError(f"Could not list kernels via API: {last_err}")


def kernel_ref(item):
    if item.get("ref"):
        return item["ref"]
    author = item.get("author") or item.get("userName") or item.get("owner") or "unknown"
    slug = item.get("slug") or item.get("kernelSlug") or re.sub(r"[^a-z0-9]+", "-", (item.get("title") or "kernel").lower()).strip("-")
    return f"{author}/{slug}"


def safe_archive_path(root: Path, member: str):
    """Resolve a ZIP member inside root; reject absolute paths and traversal."""
    pure = PurePosixPath(member.replace("\\", "/"))
    if pure.is_absolute() or not pure.parts or any(part in ("", ".", "..") for part in pure.parts):
        return None
    if ":" in pure.parts[0]:
        return None
    root_resolved = root.resolve()
    target = (root_resolved / Path(*pure.parts)).resolve()
    if target != root_resolved and root_resolved not in target.parents:
        return None
    return target


def pull_kernel(ref, dest: Path):
    dest.mkdir(parents=True, exist_ok=True)
    errors = []
    rc, out = run(["kaggle", "kernels", "pull", ref, "-p", str(dest), "-m"], timeout=300)
    (dest / "pull.log").write_text(out, encoding="utf-8", errors="replace")
    if rc != 0:
        errors.append(f"CLI pull rc={rc}: {out[-500:]}")
    ipynbs = list(dest.rglob("*.ipynb"))
    if not ipynbs:
        # Direct API fallback: GET /kernels/pull/<ref> returns a zip
        try:
            raw = api_get(f"/kernels/pull/{ref}", timeout=180)
            if raw[:1] == b"{":
                errors.append(f"API pull JSON: {raw[:500]!r}")
            else:
                with zipfile.ZipFile(io.BytesIO(raw)) as z:
                    for member in z.infolist():
                        target = safe_archive_path(dest, member.filename)
                        if target is None:
                            errors.append(f"Skipped unsafe archive path: {member.filename!r}")
                            continue
                        if member.is_dir():
                            target.mkdir(parents=True, exist_ok=True)
                            continue
                        target.parent.mkdir(parents=True, exist_ok=True)
                        with z.open(member) as source, target.open("wb") as output:
                            shutil.copyfileobj(source, output)
                ipynbs = list(dest.rglob("*.ipynb"))
        except Exception as e:
            errors.append(f"API pull fallback failed: {e}")
            print(f"pull fallback failed for {ref}: {e}", file=sys.stderr)
    return ipynbs, errors


def pull_output(ref, dest: Path):
    """Best-effort: download all published output files and record inventory."""
    info = {"listed": None, "downloaded": []}
    try:
        info["listed"] = api_json(f"/kernels/output/{ref}")
    except Exception as e:
        info["listed_error"] = str(e)
    rc, out = run(["kaggle", "kernels", "files", ref], timeout=120)
    if rc == 0 and out.strip():
        (dest / "output_files_list.txt").write_text(out)
        info["files_list_tail"] = out[-2000:]
    outdir = dest / "output"
    rc, out = run(["kaggle", "kernels", "output", ref, "-p", str(outdir)], timeout=300)
    (dest / "output-command.log").write_text(out, encoding="utf-8", errors="replace")
    info["output_exit_code"] = rc
    if outdir.exists():
        for f in sorted(outdir.rglob("*")):
            if f.is_file():
                mb = f.stat().st_size / 1e6
                rel = str(f.relative_to(dest))
                # Retain all outputs; Actions artifact quotas may still cap the final bundle.
                info["downloaded"].append({"file": rel, "mb": round(mb, 3)})
    # Logs via CLI (kaggle 2.x `kernels logs`)
    rc, out = run(["kaggle", "kernels", "logs", ref], timeout=180)
    if rc == 0 and out.strip():
        (dest / "log.txt").write_text(out[-2_000_000:])
        info["log_cli"] = "kaggle kernels logs"
        return info
    # Logs: try a few known endpoints, save any text we get
    for lp in [f"/kernels/log/{ref}", f"/kernels/logs/{ref}"]:
        try:
            raw = api_get(lp, timeout=60)
            (dest / "log.txt").write_bytes(raw)
            info["log_endpoint"] = lp
            break
        except Exception:
            continue
    return info


def download_declared_inputs(metadata, dest: Path, shared_cache: dict):
    """Download declared dataset/competition sources once, when permissions allow."""
    results = []
    if not isinstance(metadata, dict):
        return results
    for kind, field in (("dataset", "dataset_sources"), ("competition", "competition_sources")):
        sources = metadata.get(field) or []
        if not isinstance(sources, list):
            continue
        for item in sources:
            ref = item if isinstance(item, str) else (item.get("ref") or item.get("source") if isinstance(item, dict) else "")
            ref = str(ref).strip()
            if not ref:
                continue
            if not re.fullmatch(r"[A-Za-z0-9_.-]+(?:/[A-Za-z0-9_.-]+)?", ref):
                results.append({"type": kind, "ref": ref, "status": "skipped-invalid-ref"})
                continue
            key = (kind, ref)
            if key in shared_cache:
                results.append({"type": kind, "ref": ref, "status": "available-in-shared-inputs", "path": shared_cache[key]})
                continue
            target = dest / kind / re.sub(r"[^A-Za-z0-9_.-]", "_", ref)
            target.mkdir(parents=True, exist_ok=True)
            command = (["kaggle", "datasets", "download", ref, "-p", str(target)]
                       if kind == "dataset" else ["kaggle", "competitions", "download", ref, "-p", str(target)])
            rc, out = run(command, timeout=1800)
            log = target / "download.log"
            log.write_text(out, encoding="utf-8", errors="replace")
            status = "downloaded" if rc == 0 else f"failed (exit {rc})"
            if rc == 0:
                shared_cache[key] = str(target)
            results.append({"type": kind, "ref": ref, "status": status, "path": str(target), "log": str(log)})
    return results


def extract_competition_text(root: Path):
    """Download competition data in the runner, extract inventory + text files only."""
    res = {"inventory_csv": None, "extracted": [], "error": None}
    tmp = root / "_competition_data"; tmp.mkdir(parents=True, exist_ok=True)
    rc, out = run(["kaggle", "competitions", "download", COMPETITION, "-p", str(tmp)], timeout=900)
    (tmp / "download.log").write_text(out, encoding="utf-8", errors="replace")
    zips = list(tmp.glob("*.zip"))
    if not zips:
        res["error"] = f"competition download produced no zip (rc={rc}): {out[-1000:]}"
        return res
    dest = root / "_competition_data_text"; dest.mkdir(parents=True, exist_ok=True)
    inv = root / "_competition_inventory.csv"
    with zipfile.ZipFile(zips[0]) as z, open(inv, "w", newline="") as fh:
        w = csv.writer(fh); w.writerow(["path", "size_bytes"])
        for zi in z.infolist():
            w.writerow([zi.filename, zi.file_size])
            if zi.is_dir() or zi.file_size > 10_000_000:
                continue
            if Path(zi.filename).suffix.lower() in TEXT_EXTS:
                try:
                    p = safe_archive_path(dest, zi.filename)
                    if p is None:
                        raise ValueError("unsafe archive path")
                    data = z.read(zi.filename)
                    p.parent.mkdir(parents=True, exist_ok=True)
                    p.write_bytes(data)
                    res["extracted"].append(zi.filename)
                except Exception as e:
                    print(f"extract skip {zi.filename}: {e}", file=sys.stderr)
    res["archive_files"] = [str(path) for path in zips]
    res["inventory_csv"] = str(inv)
    return res


CONST_RE = re.compile(r"^([A-Z][A-Z0-9_]{2,})\s*=\s*(.+)$", re.M)
KEYWORDS = ["ACT_SECONDS", "TURN_SETTLE", "COACH", "ACTOR", "TIMEOUT", "TEMPERATURE", "MAX_TOKENS",
            "MODEL", "SGLANG", "VLLM", "GRID", "CTL_", "TURN_MODE", "BUDGET", "INTERVAL", "CONTEXT",
            "CROP", "WARMUP", "THREADS", "IMAGE", "SKIP", "PROGRAM", "COMMIT", "HISTORY", "FRAMES"]


def summarize_notebook(ipynb: Path):
    try:
        nb = json.loads(ipynb.read_text(errors="replace"))
    except Exception as e:
        return {"error": str(e)}
    cells = nb.get("cells", [])
    code_cells = [c for c in cells if c.get("cell_type") == "code"]
    code = "\n".join("".join(c.get("source", [])) for c in code_cells)
    consts = {}
    for name, val in CONST_RE.findall(code):
        if any(k in name for k in KEYWORDS):
            consts[name] = val.strip()[:160]
    models = sorted(set(re.findall(r"[\w.-]+/[\w.-]*(?:qwen|gemma|llama|model)[\w.-]*", code, re.I)))[:20]
    return {
        "cells": len(cells), "code_cells": len(code_cells), "code_lines": code.count("\n") + 1,
        "code_chars": len(code), "constants": consts, "model_refs": models,
        "has_agent_py": "%%writefile" in code and "agent.py" in code,
        "has_server_run": "GGAInferenceServer" in code,
        "tools_mentioned": sorted(set(re.findall(r"\b(click|move|drag|scroll|press_key|hold_keys|key_down|key_up|wait|sequence|skip)\b", code))),
    }


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--top-n", type=int, default=10)
    ap.add_argument("--out", default="top10")
    ap.add_argument("--skip-competition-data", action="store_true")
    args = ap.parse_args()
    if not 1 <= args.top_n <= 10:
        ap.error("--top-n must be between 1 and 10")
    root = Path(args.out); root.mkdir(parents=True, exist_ok=True)
    if not (TOKEN or (USER and KEY)):
        raise SystemExit("Missing KAGGLE_API_TOKEN (or KAGGLE_USERNAME/KAGGLE_KEY) env var")

    snapshot_scores = {}
    snap = Path("research/notebooks.json")
    if snap.exists():
        try:
            snapshot_scores = {e["ref"]: e.get("score") for e in json.loads(snap.read_text())}
        except Exception:
            pass
    try:
        items = list_kernels()
    except Exception as e:
        print(f"list_kernels failed ({e}); falling back to research/notebooks.json snapshot", file=sys.stderr)
        snap_path = Path("research/notebooks.json")
        if not snap_path.exists():
            raise
        items = [{"ref": e2["ref"], "publicScore": e2.get("score")} for e2 in json.loads(snap_path.read_text())]
        time.sleep(30)
    (root / "kernels_list_raw.json").write_text(json.dumps(items, indent=2)[:2_000_000])
    seen, refs = set(), []
    for it in items:
        ref = kernel_ref(it)
        if not re.fullmatch(r"[A-Za-z0-9_.-]+/[A-Za-z0-9_.-]+", ref):
            print(f"Skipping malformed kernel reference: {ref!r}", file=sys.stderr)
            continue
        if ref in seen:
            continue
        seen.add(ref); refs.append(it)
        if len(refs) >= args.top_n:
            break

    index = []
    shared_source_cache = {}
    if not args.skip_competition_data:
        shared_source_cache[("competition", COMPETITION)] = str(root / "_competition_data")
    for rank, it in enumerate(refs, 1):
        ref = kernel_ref(it)
        slug = ref.split("/", 1)[-1]
        author = ref.split("/", 1)[0]
        dest = root / f"{rank:02d}_{author}_{slug}"
        print(f"\n=== #{rank} {ref} score={it.get('publicScore') or it.get('score')} votes={it.get('totalVotes')} ===")
        entry = {
            "rank": rank, "ref": ref, "title": it.get("title"), "author": it.get("author") or author,
            "public_score": it.get("publicScore", it.get("score")) or snapshot_scores.get(ref), "total_votes": it.get("totalVotes"),
            "last_run_time": it.get("lastRunTime"), "list_item": it, "dir": str(dest),
        }
        ipynbs, pull_errors = pull_kernel(ref, dest)
        entry["pull_errors"] = pull_errors
        entry["notebooks"] = [str(p) for p in ipynbs]
        meta_files = list(dest.glob("*metadata*.json"))
        if meta_files:
            try: entry["metadata"] = json.loads(meta_files[0].read_text(errors="replace"))
            except Exception: pass
        entry["declared_inputs"] = download_declared_inputs(entry.get("metadata"), dest / "declared_inputs", shared_source_cache)
        if ipynbs:
            entry["summary"] = summarize_notebook(ipynbs[0])
        entry["output"] = pull_output(ref, dest)
        time.sleep(5)
        index.append(entry)
        (root / "index.json").write_text(json.dumps(index, indent=2, default=str)[:4_000_000])

    comp = {} if args.skip_competition_data else extract_competition_text(root)

    lines = ["# Top-10 Public Code Entries — Generalist Gaming Agent (165501)", "",
             "Downloaded via GitHub Actions (`scripts/download_top10.py`). Sorted by public score (descending).", ""]
    for e in index:
        lines.append(f"## #{e['rank']} {e['ref']} — score {e['public_score']}")
        lines.append(f"- Title: {e.get('title')} | Author: {e.get('author')} | Votes: {e.get('total_votes')} | Last run: {e.get('last_run_time')}")
        s = e.get("summary") or {}
        if s and "code_lines" in s:
            lines.append(f"- Notebook: {s.get('cells')} cells ({s.get('code_cells')} code), {s.get('code_lines')} code lines, server_run={s.get('has_server_run')}, agent_py={s.get('has_agent_py')}")
            if s.get("constants"):
                lines.append("- Key constants:")
                for k, v in list(s["constants"].items())[:40]:
                    lines.append(f"  - `{k} = {v}`")
        m = e.get("metadata") or {}
        if m:
            lines.append(f"- Metadata sources: datasets={m.get('dataset_sources')} models={m.get('model_sources')} kernels={m.get('kernel_sources')} competition={m.get('competition_sources')}")
        o = e.get("output") or {}
        lines.append(f"- Published output files fetched: {[d['file'] for d in o.get('downloaded', [])]}")
        if e.get("declared_inputs"):
            lines.append(f"- Declared dataset/competition inputs: {e['declared_inputs']}")
        lines.append("")
    lines.append(f"## Competition inputs\n- archive(s): {comp.get('archive_files')}  inventory: {comp.get('inventory_csv')}  error: {comp.get('error')}")
    lines.append(f"- text files extracted for inspection: {len(comp.get('extracted', []))}")
    (root / "INDEX.md").write_text("\n".join(lines))
    (root / "index.json").write_text(json.dumps({"kernels": index, "competition_data": comp}, indent=2, default=str)[:6_000_000])
    print("\n".join(lines))
    print("\nDONE top10 download")


if __name__ == "__main__":
    try:
        main()
    except Exception:
        import traceback
        tb = traceback.format_exc()
        print(tb, file=sys.stderr)
        try:
            Path("top10").mkdir(parents=True, exist_ok=True)
            Path("top10/ERROR.txt").write_text(tb)
        except Exception:
            pass
        raise
