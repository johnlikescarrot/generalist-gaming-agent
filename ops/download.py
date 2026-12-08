"""Download the top-scoring public code entries for the GGA competition.

For each entry: notebook source (.ipynb + .py text), metadata, output file
listing + small text outputs, and execution logs (truncated).

Also (optionally) downloads the competition dataset and keeps only text-ish
files so the harness can be studied offline in this repo.

Writes reports/entries.json and reports/entries.md.
"""
from __future__ import annotations
import io, json, os, re, shutil, sys, zipfile
from pathlib import Path
sys.path.insert(0, str(Path(__file__).resolve().parent))
import kgcfg as K

ENTRIES = K.ROOT / "entries"
REPORTS = K.ROOT / "reports"
TOP_N = int(os.environ.get("TOP_N", "10"))
TEXTISH = {".py", ".ipynb", ".md", ".txt", ".json", ".yaml", ".yml", ".csv", ".log", ".sh", ".toml", ".cfg"}
MAX_TEXTSZ = 3_000_000


def safe(s: str) -> str:
    return re.sub(r"[^A-Za-z0-9_.-]+", "-", s)


def notebook_to_text(src: str) -> str:
    try:
        nb = json.loads(src)
    except Exception:
        return src
    out = []
    for i, c in enumerate(nb.get("cells", [])):
        ct = c.get("cell_type", "")
        body = c.get("source", "")
        if isinstance(body, list):
            body = "".join(body)
        out.append(f"\n#### [{i}] {ct} ####\n{body}")
    return "\n".join(out)


def list_kernels() -> list[dict]:
    got, seen = [], set()
    for page in range(1, 4):
        r = K.call("GET", "/kernels/list", params={
            "competition": K.COMP, "sortBy": "scoreDescending",
            "pageSize": 50, "page": page,
            "excludeNonAccessedDatasources": "true"})
        if r.status_code != 200:
            print("list fail", r.status_code, r.text[:300])
            break
        data = r.json()
        for x in data:
            if x.get("ref") and x["ref"] not in seen:
                seen.add(x["ref"])
                got.append(x)
            if len(got) >= TOP_N:
                return got[:TOP_N]
        if len(data) < 50:
            break
    return got[:TOP_N]


def pull_source(ref: str, dest: Path) -> dict:
    user, slug = ref.split("/", 1)
    r = K.call("GET", "/kernels/pull", params={"userName": user, "kernelSlug": slug})
    info = {"ref": ref}
    if r.status_code != 200:
        info["error"] = f"{r.status_code} {r.text[:300]}"
        return info
    d = r.json()
    blob = d.get("blob") or {}
    src = blob.get("source") or blob.get("sourceNullable") or ""
    meta = d.get("metadata") or {}
    dest.mkdir(parents=True, exist_ok=True)
    ext = ".ipynb" if blob.get("kernelType") == "notebook" or src.lstrip().startswith("{") else ".py"
    (dest / f"source{ext}").write_text(src, encoding="utf-8")
    if ext == ".ipynb":
        (dest / "source.py").write_text(notebook_to_text(src), encoding="utf-8")
    (dest / "kernel-metadata.json").write_text(json.dumps(meta, indent=1))
    info.update({
        "title": meta.get("title"),
        "version": meta.get("currentVersionNumber"),
        "gpu": meta.get("enableGpu"),
        "internet": meta.get("enableInternet"),
        "machine": meta.get("machineShape"),
        "datasets": meta.get("datasetDataSources"),
        "models": meta.get("modelDataSources"),
        "kernels": meta.get("kernelDataSources"),
        "competitions": meta.get("competitionDataSources"),
        "chars": len(src),
    })
    return info


def pull_output(ref: str, dest: Path) -> dict:
    user, slug = ref.split("/", 1)
    info = {}
    r = K.call("GET", "/kernels/output", params={"userName": user, "kernelSlug": slug}, timeout=600)
    info["status"] = r.status_code
    if r.status_code != 200:
        info["error"] = r.text[:300]
        return info
    dest.mkdir(parents=True, exist_ok=True)
    try:
        zf = zipfile.ZipFile(io.BytesIO(r.content))
    except Exception as e:
        info["error"] = f"zip: {e}"
        return info
    listing = []
    for zi in zf.infolist():
        listing.append({"name": zi.filename, "bytes": zi.file_size})
        if zi.is_dir():
            continue
        p = Path(zi.filename)
        if p.suffix.lower() in TEXTISH and zi.file_size <= MAX_TEXTSZ:
            target = dest / p
            target.parent.mkdir(parents=True, exist_ok=True)
            try:
                target.write_bytes(zf.read(zi))
            except Exception:
                pass
    (dest / "listing.json").write_text(json.dumps(listing, indent=1))
    info["files"] = len(listing)
    info["total_mb"] = round(sum(x["bytes"] for x in listing) / 1e6, 2)
    return info


def pull_logs(ref: str, dest: Path) -> dict:
    dest.mkdir(parents=True, exist_ok=True)
    rc, out = K.kaggle_cli(["kernels", "output", ref, "-p", str(dest / "_log_out")], timeout=900)
    txt = out or ""
    # fall back: any log file produced by the output pull
    (dest / "logs.txt").write_text(txt[-400_000:], encoding="utf-8")
    return {"rc": rc, "chars": len(txt)}


def pull_competition_data(keep: Path) -> dict:
    raw = K.ROOT / ".data" / "raw"
    zips = K.ROOT / ".data" / "zips"
    raw.mkdir(parents=True, exist_ok=True)
    zips.mkdir(parents=True, exist_ok=True)
    rc, out = K.kaggle_cli(["competitions", "download", "-c", K.COMP, "-p", str(zips)], timeout=3600)
    info = {"download_rc": rc, "tail": out[-2000:]}
    for z in sorted(zips.glob("*.zip")):
        rc2, o2 = K.run_sh(["unzip", "-q", "-o", str(z), "-d", str(raw)], 3600) if hasattr(K, "run_sh") else (0, "")
        info.setdefault("unzip", []).append({"zip": z.name, "rc": rc2})
    inv, copied = [], 0
    for f in sorted(raw.rglob("*")):
        if not f.is_file():
            continue
        rel = f.relative_to(raw)
        mb = f.stat().st_size / 1e6
        inv.append({"path": str(rel), "mb": round(mb, 3)})
        if f.suffix.lower() in TEXTISH and mb < 4 and "/assets/" not in str(rel):
            d = keep / rel
            d.parent.mkdir(parents=True, exist_ok=True)
            try:
                shutil.copy2(f, d)
                copied += 1
            except Exception:
                pass
    (K.ROOT / "reports" / "competition_inventory.json").write_text(json.dumps(inv, indent=1))
    info["files"] = len(inv)
    info["text_copied"] = copied
    return info


def main():
    REPORTS.mkdir(exist_ok=True)
    entries = []
    if os.environ.get("DO_COMPDATA", "1") == "1":
        print("== competition data", flush=True)
        try:
            print(json.dumps(pull_competition_data(K.ROOT / "competition_data"), indent=1)[-3000:], flush=True)
        except Exception as e:
            print("compdata failed", e, flush=True)

    tops = list_kernels()
    print("found", len(tops), flush=True)
    for i, x in enumerate(tops, 1):
        ref = x["ref"]
        d = ENTRIES / f"{i:02d}_{safe(ref)}"
        print(f"\n=== #{i} {ref}", flush=True)
        e = {"rank": i, "ref": ref, "title": x.get("title"), "votes": x.get("totalVotes"),
             "last_run": x.get("lastRunTime")}
        e.update(pull_source(ref, d / "src"))
        try:
            e["output"] = pull_output(ref, d / "output")
        except Exception as ex:
            e["output"] = {"error": str(ex)}
        entries.append(e)
        print(json.dumps({k: v for k, v in e.items() if k in ("ref", "chars", "version", "output")}, indent=1)[:600], flush=True)

    (REPORTS / "entries.json").write_text(json.dumps(entries, indent=1))
    lines = ["# Top public code entries (snapshot)\n", "| # | ref | title | nb chars | version | output files | MB |\n|---|---|---|---|---|---|---|\n"]
    for e in entries:
        o = e.get("output") or {}
        lines.append(f"| {e['rank']} | [{e['ref']}](https://www.kaggle.com/code/{e['ref']}) | {e.get('title')} | "
                     f"{e.get('chars')} | {e.get('version')} | {o.get('files')} | {o.get('total_mb')} |\n")
    (REPORTS / "entries.md").write_text("".join(lines))
    print("done")


if __name__ == "__main__":
    main()
