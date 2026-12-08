"""Download the top-scoring Kaggle notebook entries for the GGA competition.

Runs inside GitHub Actions (the sandbox cannot reach kaggle.com directly).
Writes notebooks + entry metadata under entries/top_<rank>__<ref-slug>/ and
a manifest at entries/MANIFEST.json, then commits them to the branch.
"""
import json, os, re, time, urllib.request, urllib.error, pathlib, sys

TOK = os.environ["KAGGLE_API_TOKEN"]
COMP = "generalist-gaming-agent"
TOP_N = int(os.environ.get("TOP_N", "10"))
OUT = pathlib.Path("entries")
OUT.mkdir(exist_ok=True)

HDR = {"Authorization": f"Bearer {TOK}", "User-Agent": "kaggle-api/1.7", "Content-Type": "application/json"}


def get(url, timeout=60):
    req = urllib.request.Request(url, headers=HDR)
    try:
        with urllib.request.urlopen(req, timeout=timeout) as r:
            return r.status, r.read()
    except urllib.error.HTTPError as e:
        return e.code, e.read()
    except Exception as e:
        return None, f"{type(e).__name__}: {e}".encode()


def jget(url, **kw):
    st, b = get(url, **kw)
    try:
        return st, json.loads(b)
    except Exception:
        return st, None


# ---------------------------------------------------------------- leaderboard
def leaderboard():
    """Public LB: score per team. Not per notebook, but useful context."""
    for url in [f"https://www.kaggle.com/api/v1/competitions/{COMP}/leaderboard/view"]:
        st, j = jget(url)
        print("leaderboard", url, st)
        if st == 200 and j:
            return j
    return None


# ------------------------------------------------------- top scoring notebooks
def list_kernels(pages=3, sort="scoreDescending", page_size=50, **extra):
    out = []
    for p in range(1, pages + 1):
        q = f"competition={COMP}&sortBy={sort}&pageSize={page_size}&page={p}"
        for k, v in extra.items():
            q += f"&{k}={v}"
        st, j = jget(f"https://www.kaggle.com/api/v1/kernels/list?{q}")
        print(f"kernels/list sort={sort} page={p} -> {st} n={len(j) if isinstance(j,list) else j}")
        if st != 200 or not isinstance(j, list):
            break
        out.extend(j)
        if len(j) < page_size:
            break
        time.sleep(1)
    # dedupe
    seen, uniq = set(), []
    for k in out:
        if k["ref"] not in seen:
            seen.add(k["ref"]); uniq.append(k)
    return uniq


def parse_score(title):
    m = re.search(r"0?\.(\d{2,4})", title or "")
    return float("0." + m.group(1)) if m else None


def pull_kernel(ref):
    st, j = jget(f"https://www.kaggle.com/api/v1/kernels/pull/{ref}", timeout=120)
    if st != 200 or not j:
        return st, None
    return st, j


def kernel_files(ref, version=None):
    url = f"https://www.kaggle.com/api/v1/kernels/list/{ref}" + (f"?versionNumber={version}" if version else "")
    st, j = jget(url)
    return st, j


def write_notebook(dirp, src, meta):
    """Store raw source + a .ipynb reconstruction."""
    dirp.mkdir(parents=True, exist_ok=True)
    (dirp / "source.raw.txt").write_text(src)
    # try to rebuild the ipynb from the %%cell markers Kaggle uses
    try:
        import nbformat  # type: ignore
        nb = nbformat.v4.new_notebook()
        cells = re.split(r"^#%%|^# In\[.*\]:\s*$", src, flags=re.M)
        cells = [c for c in cells if c.strip()]
        nb.cells = [nbformat.v4.new_code_cell(c) for c in cells]
        nbformat.write(nb, str(dirp / "notebook.ipynb"))
    except Exception:
        pass
    (dirp / "metadata.json").write_text(json.dumps(meta, indent=2)[:200000])


def main():
    lb = leaderboard()
    if lb:
        (OUT / "leaderboard.json").write_text(json.dumps(lb, indent=2)[:400000])

    cands = {}
    for sort in ["scoreDescending", "voteCount", "dateRun"]:
        for k in list_kernels(pages=2, sort=sort):
            cands[k["ref"]] = k

    ranked = sorted(
        cands.values(),
        key=lambda k: (-(parse_score(k.get("title")) or 0.0), -(k.get("totalVotes") or 0)),
    )
    for k in ranked:
        k["parsed_score"] = parse_score(k.get("title"))

    manifest = {"competition": COMP, "generated_utc": time.strftime("%Y-%m-%dT%H:%M:%SZ", time.gmtime()),
                "entries": [], "all_listed": ranked[:200]}
    for i, k in enumerate(ranked[:TOP_N], 1):
        ref = k["ref"]
        slug = ref.replace("/", "__")
        dirp = OUT / f"top_{i:02d}__{slug}"
        st, j = pull_kernel(ref)
        rec = {**k, "rank": i, "pull_status": st}
        if st == 200 and j:
            src = j.get("blob", {}).get("source", "")
            meta = j.get("metadata", {})
            rec["source_chars"] = len(src)
            rec["kernel_meta"] = {kk: meta.get(kk) for kk in
                                  ("ref", "title", "author", "enableGpu", "enableInternet",
                                   "machineShape", "dockerImageNullable", "currentVersionNumberNullable",
                                   "datasetDataSources", "kernelDataSources", "competitionDataSources",
                                   "modelDataSources", "lastRunTime")}
            rec["model_sources"] = meta.get("modelDataSources") or meta.get("modelDataSourcesNullable") or []
            rec["dataset_sources"] = meta.get("datasetDataSources") or meta.get("datasetDataSourcesNullable") or []
            rec["kernel_sources"] = meta.get("kernelDataSources") or meta.get("kernelDataSourcesNullable") or []
            rec["competition_sources"] = meta.get("competitionDataSources") or []
            # extra data: notebook listing files, output files if exposed
            st2, files = kernel_files(ref)
            if st2 == 200:
                rec["listing"] = files
                (dirp).mkdir(parents=True, exist_ok=True)
                (dirp / "listing.json").write_text(json.dumps(files, indent=2)[:300000])
            write_notebook(dirp, src, meta)
        manifest["entries"].append(rec)
        print(f"[{i}/{TOP_N}] {ref} pull={st} score={k['parsed_score']} votes={k.get('totalVotes')}")

    (OUT / "MANIFEST.json").write_text(json.dumps(manifest, indent=2)[:900000])
    print("done", len(manifest["entries"]))


if __name__ == "__main__":
    main()
