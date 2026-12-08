"""Submit a kernel version to the GGA competition (code submission) and record the result."""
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


def main():
    body = {"fileName": "submission.parquet", "competitionName": COMP,
            "submissionDescription": MESSAGE, "kernelOwner": OWNER, "kernelSlug": SLUG}
    if VERSION:
        body["kernelVersion"] = int(VERSION)
    st, b = call(f"{API}/competitions.CompetitionApiService/CreateCodeSubmission", method="POST", data=body, timeout=120)
    txt = b[:1500].decode("utf-8", "replace")
    print("CreateCodeSubmission ->", st)
    print(txt)
    rec = {"utc": time.strftime("%Y-%m-%dT%H:%M:%SZ", time.gmtime()), "status": st,
           "request": body, "response": txt}
    hist = OUT / "submit_history.jsonl"
    with hist.open("a") as f:
        f.write(json.dumps(rec) + "\n")
    if st == 200:
        st2, b2 = call(f"https://www.kaggle.com/api/v1/competitions/submissions/list/{COMP}")
        (OUT / "submissions.json").write_bytes(b2[:200000])
        print("submissions:", b2[:600])
    sys.exit(0 if st == 200 else 4)


if __name__ == "__main__":
    main()
