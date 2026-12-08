"""Download the top-scoring public code entries for the GGA competition.

Batched and resumable: each invocation works through a small slice of the
queue so a rate-limited Kaggle API cannot stall the whole run. Per-entry
state lives in reports/state.json so later runs skip finished entries.

Per entry: notebook source (.ipynb + flattened .py), kernel metadata,
output zip listing + small text outputs, and truncated logs.

Also downloads the competition dataset once and keeps text-ish files
(harness code, briefs, starter template) for offline study.
"""
from __future__ import annotations
import io, json, os, re, shutil, sys, time, zipfile
from pathlib import Path
sys.path.insert(0, str(Path(__file__).resolve().parent))
import kgcfg as K

ENTRIES = K.ROOT / "entries"
REPORTS = K.ROOT / "reports"
TOP_N = int(os.environ.get("TOP_N", "10"))
BATCH = int(os.environ.get("BATCH", "3"))
TEXTISH = {".py", ".ipynb", ".md", ".txt", ".json", ".yaml", ".yml", ".csv", ".log",
           ".sh", ".toml", ".cfg", ".png", ".jpg", ".jpeg", ".js", ".html"}
MAX_TEXTSZ = 4_000_000
STATE = REPORTS / "state.json"


def safe(s: str) -> str:
    return re.sub(r"[^A-Za-z0-9_.-]+", "-", s)


def load_state() -> dict:
    if STATE.exists():
        return json.loads(STATE.read_text())
    return {"entries": {}, "compdata": {}, "kernels": []}


def save_state(st: dict) -> None:
    REPORTS.mkdir(exist_ok=True)
    STATE.write_text(json.dumps(st, indent=1))


def notebook_to_text(src: str) -> str:
    try:
        nb = json.loads(src)
    except Exception:
        return src
    out = []
    for i, c in enumerate(nb.get("cells", [])):
        body = c.get("source", "")
        if isinstance(body, list):
            body = "".join(body)
        out.append(f"\n#### [{i}] {c.get('cell_type','')} ####\n{body}")
    return "\n".join(out)


def list_kernels(n: int) -> list[dict]:
    got, seen = [], set()
    for page in range(1, 6):
        r = K.call("GET", "/kernels/list", params={
            "competition": K.COMP, "sortBy": "scoreDescending",
            "pageSize": 50, "page": page})
        if r.status_code != 200:
            print("list fail", r.status_code, r.text[:300], flush=True)
            break
        data = r.json()
        for x in data:
            ref = x.get("ref")
            if ref and ref not in seen:
                seen.add(ref)
                got.append(x)
            if len(got) >= n:
                return got[:n]
        if len(data) < 50:
            break
    return got[:n]


def pull_source(ref: str, dest: Path) -> dict:
    user, slug = ref.split("/", 1)
    r = K.call("GET", "/kernels/pull", params={"userName": user, "kernelSlug": slug})
    if r.status_code != 200:
        return {"error": f"{r.status_code} {r.text[:200]}"}
    d = r.json()
    blob = d.get("blob") or {}
    src = blob.get("source") or blob.get("sourceNullable") or ""
    meta = d.get("metadata") or {}
    dest.mkdir(parents=True, exist_ok=True)
    is_nb = src.lstrip().startswith("{")
    (dest / ("source.ipynb" if is_nb else "source.py")).write_text(src, encoding="utf-8")
    if is_nb:
        (dest / "source.py").write_text(notebook_to_text(src), encoding="utf-8")
    (dest / "kernel-metadata.json").write_text(json.dumps(meta, indent=1))
    return {
        "title": meta.get("title"), "version": meta.get("currentVersionNumber"),
        "gpu": meta.get("enableGpu"), "internet": meta.get("enableInternet"),
        "machine": meta.get("machineShape"),
        "datasets": meta.get("datasetDataSources"), "models": meta.get("modelDataSources"),
        "kernels": meta.get("kernelDataSources"),
        "competitions": meta.get("competitionDataSources"),
        "chars": len(src), "kind": "notebook" if is_nb else "script",
    }


def pull_output(ref: str, dest: Path) -> dict:
    user, slug = ref.split("/", 1)
    r = K.call("GET", "/kernels/output", params={"userName": user, "kernelSlug": slug}, timeout=900)
    if r.status_code != 200:
        return {"error": f"{r.status_code} {r.text[:200]}"}
    dest.mkdir(parents=True, exist_ok=True)
    try:
        zf = zipfile.ZipFile(io.BytesIO(r.content))
    except Exception as e:
        return {"error": f"zip: {e}"}
    listing = []
    for zi in zf.infolist():
        listing.append({"name": zi.filename, "bytes": zi.file_size})
        if zi.is_dir():
            continue
        p = Path(zi.filename)
        if p.suffix.lower() in TEXTISH and zi.file_size <= MAX_TEXTSZ:
            t = dest / p
            t.parent.mkdir(parents=True, exist_ok=True)
            try:
                t.write_bytes(zf.read(zi))
            except Exception:
                pass
    (dest / "listing.json").write_text(json.dumps(listing, indent=1))
    return {"files": len(listing), "total_mb": round(sum(x["bytes"] for x in listing) / 1e6, 2)}


def pull_logs(ref: str, dest: Path) -> dict:
    dest.mkdir(parents=True, exist_ok=True)
    import subprocess
    try:
        p = subprocess.run(["kaggle", "kernels", "logs", ref], capture_output=True, text=True, timeout=600)
        txt = (p.stdout or "") + (p.stderr or "")
    except Exception as e:
        txt = f"logs error: {e}"
    (dest / "logs.txt").write_text(txt[-500_000:], encoding="utf-8")
    return {"chars": len(txt)}


def pull_competition_data(keep: Path, st: dict) -> dict:
    if st.get("compdata", {}).get("done"):
        return st["compdata"]
    raw = K.ROOT / ".data" / "raw"
    zips = K.ROOT / ".data" / "zips"
    raw.mkdir(parents=True, exist_ok=True)
    zips.mkdir(parents=True, exist_ok=True)
    info = {}
    if not list(zips.glob("*.zip")):
        rc, out = K.kaggle_cli(["competitions", "download", "-c", K.COMP, "-p", str(zips)], timeout=3500)
        info["download_rc"] = rc
        info["tail"] = out[-1500:]
    for z in sorted(zips.glob("*.zip")):
        rc2, o2 = K.run_sh(["unzip", "-q", "-o", str(z), "-d", str(raw)])
        info.setdefault("unzip", []).append({"zip": z.name, "rc": rc2, "tail": o2[-500:]})
    inv, copied = [], 0
    for f in sorted(raw.rglob("*")):
        if not f.is_file():
            continue
        rel = f.relative_to(raw)
        mb = f.stat().st_size / 1e6
        inv.append({"path": str(rel), "mb": round(mb, 3)})
        if f.suffix.lower() in TEXTISH and mb < 4 and "/assets/" not in f"/{rel}":
            d = keep / rel
            d.parent.mkdir(parents=True, exist_ok=True)
            try:
                shutil.copy2(f, d)
                copied += 1
            except Exception:
                pass
    (REPORTS / "competition_inventory.json").write_text(json.dumps(inv, indent=1))
    info.update({"files": len(inv), "text_copied": copied, "done": True})
    return info


def write_report(st: dict) -> None:
    es = sorted(st["entries"].values(), key=lambda e: e.get("rank", 99))
    (REPORTS / "entries.json").write_text(json.dumps(es, indent=1))
    lines = ["# Top public code entries (snapshot)\n",
             "| # | ref | title | kind | chars | ver | GPU | out files | MB |",
             "|---|---|---|---|---|---|---|---|---|"]
    for e in es:
        o = e.get("output") or {}
        lines.append(f"| {e.get('rank')} | [{e['ref']}](https://www.kaggle.com/code/{e['ref']}) | "
                     f"{e.get('title')} | {e.get('kind')} | {e.get('chars')} | {e.get('version')} | "
                     f"{e.get('gpu')} | {o.get('files')} | {o.get('total_mb')} |")
    (REPORTS / "entries.md").write_text("\n".join(lines) + "\n")


def main() -> int:
    REPORTS.mkdir(exist_ok=True)
    st = load_state()
    try:
        print("== competition data", flush=True)
        st["compdata"] = pull_competition_data(K.ROOT / "competition_data", st)
        print(json.dumps(st["compdata"])[:800], flush=True)
    except Exception as e:
        print("compdata failed", e, flush=True)

    if not st.get("kernels"):
        st["kernels"] = list_kernels(TOP_N)
    tops = st["kernels"]
    print("queue", len(tops), flush=True)

    done, attempted = 0, 0
    for i, x in enumerate(tops, 1):
        ref = x["ref"]
        prev = st["entries"].get(ref) or {}
        if prev.get("complete"):
            continue
        if attempted >= BATCH:
            break
        attempted += 1
        d = ENTRIES / f"{i:02d}_{safe(ref)}"
        print(f"\n=== #{i} {ref}", flush=True)
        e = {**prev, "rank": i, "ref": ref, "title": x.get("title"),
             "votes": x.get("totalVotes"), "last_run": x.get("lastRunTime")}
        src = pull_source(ref, d / "src")
        if src.get("error"):
            e["pull_error"] = src["error"]
            print("  source error", src["error"], flush=True)
        else:
            e.update(src)
        try:
            e["output"] = pull_output(ref, d / "output")
        except Exception as ex:
            e["output"] = {"error": str(ex)}
        try:
            e["logs"] = pull_logs(ref, d / "output")
        except Exception as ex:
            e["logs"] = {"error": str(ex)}
        e["complete"] = not src.get("error")
        st["entries"][ref] = e
        save_state(st)
        write_report(st)
        print("  ", json.dumps({k: e.get(k) for k in ("kind", "chars", "version", "output")})[:400], flush=True)
        time.sleep(2)

    write_report(st)
    remaining = [x["ref"] for x in tops if not (st["entries"].get(x["ref"]) or {}).get("complete")]
    print("remaining:", remaining, flush=True)
    return 0


if __name__ == "__main__":
    if os.environ.get("REFRESH") == "1":
        st0 = load_state()
        st0["kernels"] = []
        save_state(st0)
    sys.exit(main())
