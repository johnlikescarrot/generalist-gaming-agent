#!/usr/bin/env python3
"""Download the top-scoring public code entries for the Generalist Gaming Agent
competition (165501) via the Kaggle API: notebooks, metadata (input sources),
outputs and logs where available, plus a text-only extract of the competition
data (harness/protocol + inventory). Writes top10/INDEX.md + index.json.

Auth: env KAGGLE_API_TOKEN (KGAT_...) as Bearer, or KAGGLE_USERNAME/KAGGLE_KEY.
"""
import argparse, csv, io, json, os, random, re, subprocess, sys, time, urllib.request, urllib.error, zipfile
from pathlib import Path

COMPETITION = "generalist-gaming-agent"
COMP_ID = 165501
API = "https://www.kaggle.com/api/v1"
TOKEN = os.environ.get("KAGGLE_API_TOKEN", "").strip()
USER = os.environ.get("KAGGLE_USERNAME", "").strip()
KEY = os.environ.get("KAGGLE_KEY", "").strip()
MAX_FILE_MB = 25
TEXT_EXTS = {".py", ".md", ".txt", ".json", ".yaml", ".yml", ".toml", ".html", ".htm", ".js", ".css", ".csv", ".parquet"}


def api_get(path, params=None, timeout=60, retries=8):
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
    last = None
    for attempt in range(retries):
        try:
            with urllib.request.urlopen(req, timeout=timeout) as r:
                return r.read()
        except urllib.error.HTTPError as e:
            last = e
            if e.code == 429 and attempt < retries - 1:
                wait = min(300, 20 * (2 ** attempt)) + random.uniform(0, 10)
                try:
                    ra = e.headers.get("Retry-After") if e.headers else None
                    if ra:
                        wait = max(wait, float(ra))
                except Exception:
                    pass
                print(f"429 on {path} (attempt {attempt + 1}/{retries}); sleeping {wait:.0f}s", flush=True)
                time.sleep(wait)
                continue
            raise
    raise last


def api_json(path, params=None):
    return json.loads(api_get(path, params).decode("utf-8", "replace"))


def run(cmd, timeout=600, cwd=None):
    print("+", " ".join(cmd), flush=True)
    try:
        p = subprocess.run(cmd, capture_output=True, text=True, timeout=timeout, cwd=cwd)
        print((p.stdout or "")[-4000:]); print((p.stderr or "")[-2000:], file=sys.stderr)
        return p.returncode, (p.stdout or "") + (p.stderr or "")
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
    rc, out = run_retry(["kaggle", "kernels", "list", "--competition", COMPETITION,
                   "--sort-by", "scoreDescending", "--page-size", "30", "-v"], timeout=180)
    print("CLI kernels list raw (saved for inspection):\n", out[:8000])
    raise RuntimeError(f"Could not list kernels via API: {last_err}")


def kernel_ref(item):
    if item.get("ref"):
        return item["ref"]
    author = item.get("author") or item.get("userName") or item.get("owner") or "unknown"
    slug = item.get("slug") or item.get("kernelSlug") or re.sub(r"[^a-z0-9]+", "-", (item.get("title") or "kernel").lower()).strip("-")
    return f"{author}/{slug}"


def run_retry(cmd, timeout=600, cwd=None, tries=5):
    """Run a Kaggle CLI command, retrying with backoff on rate limits (429)."""
    rc, out = 1, ""
    for attempt in range(tries):
        rc, out = run(cmd, timeout=timeout, cwd=cwd)
        if rc == 0 or ("429" not in out and "rate limit" not in out.lower()):
            return rc, out
        wait = min(300, 30 * (2 ** attempt)) + random.uniform(0, 10)
        print(f"CLI 429, retry {attempt + 1}/{tries} in {wait:.0f}s: {' '.join(cmd)}", flush=True)
        time.sleep(wait)
    return rc, out


def pull_kernel(ref, dest: Path):
    dest.mkdir(parents=True, exist_ok=True)
    errors = []
    # Skip re-pull if a notebook is already present (idempotent re-runs)
    if list(dest.rglob("*.ipynb")):
        return list(dest.rglob("*.ipynb")), errors
    rc, out = run_retry(["kaggle", "kernels", "pull", ref, "-p", str(dest), "-m"], timeout=300)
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
                    z.extractall(dest)
                ipynbs = list(dest.rglob("*.ipynb"))
        except Exception as e:
            errors.append(f"API pull fallback failed: {e}")
            print(f"pull fallback failed for {ref}: {e}", file=sys.stderr)
    return ipynbs, errors


def pull_output(ref, dest: Path):
    """Best-effort: list + download small output files; record inventory, prune big files."""
    info = {"listed": None, "downloaded": [], "skipped_big": []}
    try:
        info["listed"] = api_json(f"/kernels/output/{ref}")
    except Exception as e:
        info["listed_error"] = str(e)
    rc, out = run_retry(["kaggle", "kernels", "files", ref], timeout=120)
    if rc == 0 and out.strip():
        (dest / "output_files_list.txt").write_text(out)
        info["files_list_tail"] = out[-2000:]
    outdir = dest / "output"
    rc, out = run_retry(["kaggle", "kernels", "output", ref, "-p", str(outdir)], timeout=300)
    if outdir.exists():
        for f in sorted(outdir.rglob("*")):
            if f.is_file():
                mb = f.stat().st_size / 1e6
                rel = str(f.relative_to(dest))
                if mb > MAX_FILE_MB:
                    info["skipped_big"].append({"file": rel, "mb": round(mb, 2)})
                    f.unlink()
                else:
                    info["downloaded"].append({"file": rel, "mb": round(mb, 3)})
        # prune empty dirs
        for d in sorted(outdir.rglob("*"), reverse=True):
            if d.is_dir():
                try: d.rmdir()
                except OSError: pass
        if outdir.exists() and not any(outdir.iterdir()):
            outdir.rmdir()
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


def extract_competition_text(root: Path):
    """Download competition data in the runner, extract inventory + text files only."""
    res = {"inventory_csv": None, "extracted": [], "error": None}
    if (root / "_competition_inventory.csv").exists() and (root / "_competition_data_text").exists():
        res["inventory_csv"] = str(root / "_competition_inventory.csv")
        res["extracted"] = ["(cached from previous run)"]
        return res
    tmp = root / "_comp_tmp"; tmp.mkdir(parents=True, exist_ok=True)
    rc, out = run_retry(["kaggle", "competitions", "download", COMPETITION, "-p", str(tmp)], timeout=900)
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
                    data = z.read(zi.filename)
                    p = dest / zi.filename; p.parent.mkdir(parents=True, exist_ok=True); p.write_bytes(data)
                    res["extracted"].append(zi.filename)
                except Exception as e:
                    print(f"extract skip {zi.filename}: {e}", file=sys.stderr)
    res["inventory_csv"] = str(inv)
    run(["rm", "-rf", str(tmp)], timeout=60)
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
    # NOTE: no separate auth probe — every API call counts against the rate
    # limit (HTTP 429), so kernels/list below doubles as the auth test.
    try:
        items = list_kernels()
    except Exception as e:
        err = f"list_kernels failed: {type(e).__name__}: {e}"
        print(err, file=sys.stderr)
        (root / "index.json").write_text(json.dumps({"error": err}, indent=2))
        (root / "INDEX.md").write_text("# Top-10 download FAILED\n\n" + err + "\n")
        raise SystemExit(1)
    (root / "kernels_list_raw.json").write_text(json.dumps(items, indent=2)[:2_000_000])
    seen, refs = set(), []
    for it in items:
        ref = kernel_ref(it)
        if ref in seen:
            continue
        seen.add(ref); refs.append(it)
        if len(refs) >= args.top_n:
            break

    index = []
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
        if ipynbs:
            entry["summary"] = summarize_notebook(ipynbs[0])
        entry["output"] = pull_output(ref, dest)
        index.append(entry)
        (root / "index.json").write_text(json.dumps(index, indent=2, default=str)[:4_000_000])
        if rank < len(refs):
            time.sleep(5)  # pace API usage to avoid 429s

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
        lines.append(f"- Output files kept: {[d['file'] for d in o.get('downloaded', [])]} skipped_big: {o.get('skipped_big')}")
        lines.append("")
    lines.append(f"## Competition data extract\n- inventory: {comp.get('inventory_csv')}  error: {comp.get('error')}")
    lines.append(f"- text files extracted: {len(comp.get('extracted', []))}")
    (root / "INDEX.md").write_text("\n".join(lines))
    (root / "index.json").write_text(json.dumps({"kernels": index, "competition_data": comp}, indent=2, default=str)[:6_000_000])
    print("\n".join(lines))
    print("\nDONE top10 download")


if __name__ == "__main__":
    main()
