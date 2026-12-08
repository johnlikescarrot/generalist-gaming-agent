"""Poll kernel run status and outputs; record submissions."""
import json, os, pathlib, sys, time
sys.path.insert(0, "ci")
from kg import call, jcall

OWNER = os.environ.get("OWNER", "sonnguyen10")
SLUG = os.environ.get("KERNEL_SLUG", "gga-arena-submission")
OUT = pathlib.Path("ci_state"); OUT.mkdir(exist_ok=True)


def status():
    for url in [f"https://www.kaggle.com/api/v1/kernels/status?userName={OWNER}&kernelSlug={SLUG}",
                f"https://www.kaggle.com/api/i/kernels.KernelsApiService/GetKernelSessionStatus?userName={OWNER}&kernelSlug={SLUG}"]:
        st, b = call(url)
        print(f"status {url} -> {st} {b[:400]}")
        if st == 200:
            try:
                return json.loads(b)
            except Exception:
                pass
    return None


def output_log():
    st, j = jcall(f"https://www.kaggle.com/api/v1/kernels/output?userName={OWNER}&kernelSlug={SLUG}")
    if st != 200 or not isinstance(j, dict):
        print("output ->", st)
        return
    log = j.get("logNullable") or j.get("log") or ""
    pathlib.Path("ci_state/run_log.json").write_text(log if isinstance(log, str) else json.dumps(log))
    try:
        entries = json.loads(log) if isinstance(log, str) else log
        txt = "".join(e.get("data", "") for e in entries if isinstance(e, dict))
        pathlib.Path("ci_state/run_log.txt").write_text(txt)
        print("log chars", len(txt))
    except Exception as e:
        print("log parse", e)


def submissions():
    st, j = jcall("https://www.kaggle.com/api/v1/competitions/submissions/list/generalist-gaming-agent")
    print("submissions ->", st)
    if isinstance(j, list):
        pathlib.Path("ci_state/submissions.json").write_text(json.dumps(j, indent=2))
        for s in j:
            print(" ", s.get("ref") or s.get("id"), s.get("date"), s.get("status"), s.get("publicScore"), s.get("description"))


if __name__ == "__main__":
    what = sys.argv[1] if len(sys.argv) > 1 else "all"
    if what in ("all", "status"): status()
    if what in ("all", "log"): output_log()
    if what in ("all", "subs"): submissions()
