"""Submit a kernel version to the competition (code submission)."""
import json, os, pathlib, sys, time
sys.path.insert(0, "ci")
from kg import call, jcall

OWNER = os.environ.get("OWNER", "sonnguyen10")
SLUG = os.environ.get("KERNEL_SLUG", "gga-arena-submission")
VERSION = (os.environ.get("VERSION") or "").strip()
MESSAGE = os.environ.get("MESSAGE", "arena continuous submission")
COMP = "generalist-gaming-agent"
OUT = pathlib.Path("ci_state"); OUT.mkdir(exist_ok=True)


def latest_version():
    st, j = jcall(f"https://www.kaggle.com/api/v1/kernels/list?group=profile&pageSize=100")
    for k in j or []:
        if k["ref"] == f"{OWNER}/{SLUG}":
            print("found kernel:", k["ref"], k.get("lastRunTime"))
    st, j2 = jcall(f"https://www.kaggle.com/api/v1/kernels/output?userName={OWNER}&kernelSlug={SLUG}")
    return None


def main():
    ver = int(VERSION) if VERSION else None
    body = {"fileName": "submission.parquet", "competitionName": COMP,
            "submissionDescription": MESSAGE, "kernelOwner": OWNER, "kernelSlug": SLUG}
    if ver:
        body["kernelVersion"] = ver
    st, b = call("https://www.kaggle.com/api/i/competitions.CompetitionApiService/CreateCodeSubmission",
                 method="POST", data=body)
    print("CreateCodeSubmission ->", st, b[:800])
    rec = {"utc": time.strftime("%Y-%m-%dT%H:%M:%SZ", time.gmtime()), "status": st,
           "request": body, "response": b[:2000].decode("utf-8", "replace")}
    # fallback transports
    if st != 200:
        for url, payload in [
            ("https://www.kaggle.com/api/v1/competitions/submit", {**body, "file": "submission.parquet"}),
            ("https://www.kaggle.com/api/i/competitions.CompetitionService/CreateCodeSubmission", body),
        ]:
            st2, b2 = call(url, method="POST", data=payload)
            print("fallback", url, "->", st2, b2[:400])
            rec.setdefault("fallbacks", []).append({"url": url, "status": st2,
                                                    "body": b2[:800].decode("utf-8", "replace")})
    hist = OUT / "submit_history.json"
    h = json.loads(hist.read_text()) if hist.exists() else []
    h.append(rec); hist.write_text(json.dumps(h, indent=2)[:400000])
    st2, j2 = jcall(f"https://www.kaggle.com/api/v1/competitions/submissions/list/{COMP}")
    print("submissions now:", json.dumps(j2)[:1500])
    (OUT / "submissions.json").write_text(json.dumps(j2, indent=2)[:400000])


if __name__ == "__main__":
    main()
