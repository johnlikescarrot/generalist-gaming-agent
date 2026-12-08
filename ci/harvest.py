"""Harvest: wider kernel listing (score + recency), missing entries, and the competition harness code."""
import json, pathlib, re, sys, time
sys.path.insert(0, "ci")
from kg import call, jcall

COMP = "generalist-gaming-agent"
OUT = pathlib.Path("entries"); OUT.mkdir(exist_ok=True)
HARNESS = pathlib.Path("harness"); HARNESS.mkdir(exist_ok=True)


def kernels(sort, pages=3, size=50):
    out = []
    for p in range(1, pages + 1):
        st, j = jcall(f"https://www.kaggle.com/api/v1/kernels/list?competition={COMP}&sortBy={sort}&pageSize={size}&page={p}")
        if st != 200 or not isinstance(j, list):
            print("list fail", sort, st); break
        out += j
        if len(j) < size: break
        time.sleep(2)
    seen, u = set(), []
    for k in out:
        if k["ref"] not in seen:
            seen.add(k["ref"]); u.append(k)
    return u


def score_of(t):
    m = re.search(r"(?:^|\D)0?\.(\d{2,4})(?:\D|$)", t or "")
    return float("0." + m.group(1)) if m else None


def main():
    by_score = kernels("scoreDescending")
    by_date = kernels("dateRun", pages=2)
    by_vote = kernels("voteCount", pages=1)
    allk = {k["ref"]: k for k in by_score + by_date + by_vote}
    rows = []
    for k in allk.values():
        rows.append({"ref": k["ref"], "title": k.get("title"), "author": k.get("author"),
                     "votes": k.get("totalVotes"), "last_run": k.get("lastRunTime"),
                     "title_score": score_of(k.get("title"))})
    rows.sort(key=lambda r: (-(r["title_score"] or 0), -(r["votes"] or 0)))
    (OUT / "kernels_all.json").write_text(json.dumps(rows, indent=2)[:900000])
    print(f"total distinct kernels seen: {len(rows)}")
    print("top by title score:")
    for r in rows[:15]:
        print(f"  {r['title_score']}  {r['ref']:62s} v{r['votes']:<4} {r['title']!r}")

    # missing entries (pull failed earlier)
    for ref in ["shoryakumarmishra/gga-rebuild-0-399-credited-kindasomethin"]:
        owner, slug = ref.split("/")
        st, j = jcall(f"https://www.kaggle.com/api/v1/kernels/pull/{ref}")
        print("pull", ref, st)
        if st == 200 and j:
            d = OUT / "extra__" + ref.replace("/", "__"); d.mkdir(exist_ok=True)
            (d / "source.py").write_text((j.get("blob") or {}).get("source", ""))
            (d / "metadata.json").write_text(json.dumps(j.get("metadata", {}), indent=2)[:200000])
        time.sleep(3)

    # competition data file listing -> grab the harness sources
    st, j = jcall(f"https://www.kaggle.com/api/v1/competitions/data/list/{COMP}")
    print("data list ->", st, len(j) if isinstance(j, list) else j)
    if isinstance(j, list):
        (HARNESS / "data_list.json").write_text(json.dumps(j, indent=2)[:900000])
        want = [f for f in j if re.search(r"(gga/|kaggle_evaluation/|kit/)", f.get("name", ""))
                and (f.get("name", "").endswith((".py", ".json", ".txt", ".md", ".yaml")))]
        print("harness candidates:", len(want))
        for f in want[:120]:
            name = f["name"]
            st2, b = call(f"https://www.kaggle.com/api/v1/competitions/data/download/{COMP}/{name}", raw=True)
            if st2 == 200:
                p = HARNESS / name
                p.parent.mkdir(parents=True, exist_ok=True)
                p.write_bytes(b)
                print("  saved", name, len(b))
            else:
                print("  fail", name, st2)
            time.sleep(1.5)


if __name__ == "__main__":
    main()
