"""Fetch the top-N scored public notebooks for the GGA competition + their logs/output listings."""
import json, os, pathlib, re, time, sys
sys.path.insert(0, str(pathlib.Path(__file__).parent))
from kg import call, jcall

COMP = os.environ.get("COMP", "generalist-gaming-agent")
TOP_N = int(os.environ.get("TOP_N", "10"))
OUT = pathlib.Path("entries"); OUT.mkdir(exist_ok=True)


def list_kernels(sort="scoreDescending", page_size=20, page=1):
    q = f"{COMP}&sortBy={sort}&pageSize={page_size}&page={page}"
    st, j = jcall(f"https://www.kaggle.com/api/v1/kernels/list?competition={q}")
    if st != 200 or not isinstance(j, list):
        print("  list failed", sort, st, str(j)[:200])
        return []
    return j


def score_from_title(t):
    m = re.search(r"(?:^|\D)0?\.(\d{2,4})(?:\D|$)", t or "")
    return float("0." + m.group(1)) if m else None


def main():
    ranked = list_kernels("scoreDescending", 30, 1)
    print("score-sorted candidates:", len(ranked))
    for i, k in enumerate(ranked, 1):
        print(f"  {i:2d}. {k['ref']:60s} votes={k.get('totalVotes'):4d} title={k.get('title')!r}")
    # also grab vote-sorted to know the wider field
    votes = list_kernels("voteCount", 20, 1)
    (OUT / "candidates.json").write_text(json.dumps(
        {"by_score": ranked, "by_votes": votes}, indent=2)[:800000])
    time.sleep(3)

    manifest = {"competition": COMP,
                "generated_utc": time.strftime("%Y-%m-%dT%H:%M:%SZ", time.gmtime()),
                "entries": []}
    for rank, k in enumerate(ranked[:TOP_N], 1):
        ref = k["ref"]
        owner, slug = ref.split("/")
        d = OUT / f"top_{rank:02d}__{owner}__{slug}"
        d.mkdir(parents=True, exist_ok=True)
        print(f"[{rank}/{TOP_N}] pull {ref}")
        st, j = jcall(f"https://www.kaggle.com/api/v1/kernels/pull/{ref}")
        rec = {"rank": rank, "ref": ref, "title": k.get("title"), "author": k.get("author"),
               "votes": k.get("totalVotes"), "last_run": k.get("lastRunTime"),
               "title_score": score_from_title(k.get("title")), "pull_status": st}
        if st == 200 and j:
            meta = j.get("metadata", {}) or {}
            src = (j.get("blob", {}) or {}).get("source", "") or ""
            (d / "source.py").write_text(src)
            keep = {kk: meta.get(kk) for kk in (
                "ref", "title", "author", "language", "kernelType", "enableGpu", "enableTpu",
                "enableInternet", "machineShape", "dockerImageNullable", "currentVersionNumberNullable",
                "datasetDataSources", "datasetDataSourcesNullable", "kernelDataSources",
                "kernelDataSourcesNullable", "competitionDataSources", "competitionDataSourcesNullable",
                "modelDataSources", "modelDataSourcesNullable", "dockerImagePinningType")}
            (d / "metadata.json").write_text(json.dumps(keep, indent=2))
            rec.update({f"m_{kk}": v for kk, v in keep.items() if v})
            rec["source_chars"] = len(src)
            rec["imports"] = sorted(set(re.findall(r"^\s*(?:from|import)\s+([A-Za-z0-9_.]+)", src, re.M)))[:80]
            rec["env_vars"] = sorted(set(re.findall(r"os\.environ(?:\.get)?[\[(]\"([A-Z0-9_]+)\"", src)))[:40]
            pct = sorted(set(re.findall(r"%%(writefile|capture|bash|sh|time)\s*(\S*)", src)))[:20]
            rec["magics"] = pct
        time.sleep(2)
        # execution log of the latest run (useful for analysis / scores)
        st2, j2 = jcall(f"https://www.kaggle.com/api/v1/kernels/output?userName={owner}&kernelSlug={slug}")
        if st2 == 200 and isinstance(j2, dict):
            (d / "output_meta.json").write_text(json.dumps({k2: (v if k2 != "logNullable" else "...") for k2, v in j2.items()}, indent=2)[:100000])
            log = j2.get("logNullable") or j2.get("log") or ""
            if log:
                (d / "run_log.json").write_text(log if isinstance(log, str) else json.dumps(log))
                rec["run_log_chars"] = len(log)
                try:
                    entries = json.loads(log) if isinstance(log, str) else log
                    txt = "".join(e.get("data", "") for e in entries if isinstance(e, dict))
                    (d / "run_log.txt").write_text(txt)
                    rec["run_log_text_chars"] = len(txt)
                    rec["quick_score_lines"] = [l for l in txt.splitlines() if re.search(r"score|SCORE", l)][-12:]
                except Exception as e:
                    print("   log parse err", e)
        time.sleep(2)
        manifest["entries"].append(rec)
        print(f"   st={st} chars={rec.get('source_chars')} models={rec.get('m_modelDataSources')}")
    (OUT / "MANIFEST.json").write_text(json.dumps(manifest, indent=2)[:900000])
    print("wrote manifest with", len(manifest["entries"]), "entries")


if __name__ == "__main__":
    main()
