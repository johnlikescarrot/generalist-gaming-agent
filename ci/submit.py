"""Submit a kernel version to the competition (code submission) + poll results.

Transport: POST https://api.kaggle.com/v1/competitions.CompetitionApiService/CreateCodeSubmission
"""
import json, os, pathlib, sys, time
sys.path.insert(0, "ci")
from kg import call, jcall

OWNER = os.environ.get("OWNER", "sonnguyen10")
SLUG = os.environ.get("KERNEL_SLUG", "gga-arena-submission")
VERSION = (os.environ.get("VERSION") or "").strip()
MESSAGE = os.environ.get("MESSAGE", "arena continuous submission")
COMP = "generalist-gaming-agent"
OUT = pathlib.Path("ci_state"); OUT.mkdir(exist_ok=True)
API = "https://api.kaggle.com/v1"


def kernel_status():
    st, b = call(f"https://www.kaggle.com/api/v1/kernels/status?userName={OWNER}&kernelSlug={SLUG}")
    try:
        return st, json.loads(b)
    except Exception:
        return st, {"raw": b[:200].decode("utf-8", "replace")}


def main():
    ver = int(VERSION) if VERSION else None
    st, ks = kernel_status()
    print("kernel status:", st, ks)
    body = {"fileName": "submission.parquet", "competitionName": COMP,
            "submissionDescription": MESSAGE, "kernelOwner": OWNER, "kernelSlug": SLUG}
    if ver:
        body["kernelVersion"] = ver
    st, b = call(f"{API}/competitions.CompetitionApiService/CreateCodeSubmission", method="POST", data=body)
    txt = b[:1200].decode("utf-8", "replace")
    print("CreateCodeSubmission ->", st, txt)
    rec = {"utc": time.strftime("%Y-%m-%dT%H:%M:%SZ", time.gmtime()), "status": st,
           "request": body, "response": txt, "kernel_status": ks}
    try:
        j = json.loads(b)
        if j.get("ref") or j.get("submissionId"):
            rec["submission"] = j
    except Exception:
        pass
    hist = OUT / "submit_history.json"
    h = json.loads(hist.read_text()) if hist.exists() else []
    h.append(rec); hist.write_text(json.dumps(h, indent=2)[:400000])
    st2, j2 = jcall(f"https://www.kaggle.com/api/v1/competitions/submissions/list/{COMP}")
    print("submissions:", json.dumps(j2)[:2000])
    (OUT / "submissions.json").write_text(json.dumps(j2, indent=2)[:400000])
    if st != 200:
        sys.exit(3)


if __name__ == "__main__":
    main()
