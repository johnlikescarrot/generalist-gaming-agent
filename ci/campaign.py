"""End-to-end campaign: publish -> wait for the kernel run -> submit, with retries for Kaggle quotas.

Kaggle limits us to 2 concurrent batch GPU sessions and 2 pending competition submissions, so every step
retries with backoff instead of failing the whole run.
"""
import json, os, pathlib, sys, time, traceback
sys.path.insert(0, "ci")
from kg import call, jcall

OWNER = os.environ.get("OWNER", "sonnguyen10")
SLUG = os.environ.get("KERNEL_SLUG", "gga-arena-submission")
TITLE = os.environ.get("TITLE", "GGA Arena Submission")
MESSAGE = os.environ.get("MESSAGE", "arena campaign")
VERSION = (os.environ.get("VERSION") or "").strip()
NB = pathlib.Path(os.environ.get("NB", "notebook/gga_submission.ipynb"))
STATE = pathlib.Path("ci_state"); STATE.mkdir(exist_ok=True)
API = "https://api.kaggle.com/v1"
BUDGET_S = int(os.environ.get("BUDGET_S", str(150 * 60)))
T0 = time.time()


def log(*a):
    print(f"[{time.time() - T0:7.1f}s]", *a, flush=True)


def left():
    return BUDGET_S - (time.time() - T0)


def kernel_id():
    st, j = jcall(f"https://www.kaggle.com/api/v1/kernels/pull/{OWNER}/{SLUG}")
    if st == 200 and isinstance(j, dict):
        md = j.get("metadata") or {}
        return int(md.get("id") or 0), md.get("title")
    return 0, None


def publish():
    kid, cur = kernel_id()
    log("kernel", kid, repr(cur))
    body = {"id": kid, "slug": SLUG, "newTitle": TITLE, "text": NB.read_text(), "language": "python",
            "kernelType": "notebook", "isPrivate": True, "enableGpu": True, "enableTpu": False,
            "enableInternet": False, "machineShape": "NvidiaRtxPro6000",
            "datasetDataSources": json.loads(os.environ.get("DATASETS") or '["dfranzen/pennyroyal-v253"]'),
            "kernelDataSources": json.loads(os.environ.get("KERNELS") or '["ozertuu/gga-sglang-cache-builder"]'),
            "competitionDataSources": ["generalist-gaming-agent"],
            "modelDataSources": json.loads(os.environ.get("MODELS") or json.dumps([
                "dfranzen/intel-qwen3.8-flash-next-w4a16-autoround/Transformers/default/1",
                "dfranzen/albucino-qwen3-8-flash-next-drafter/Transformers/default/1"])),
            "categoryIds": []}
    while left() > 60:
        st, b = call("https://www.kaggle.com/api/v1/kernels/push", method="POST", data=body, timeout=600)
        try:
            j = json.loads(b)
        except Exception:
            j = {"raw": b[:400].decode("utf-8", "replace")}
        log("push ->", st, str(j)[:300])
        ver = j.get("versionNumber") or 0
        if st == 200 and ver:
            (STATE / "publish.json").write_text(json.dumps({"utc": time.strftime("%Y-%m-%dT%H:%M:%SZ", time.gmtime()),
                                                            "version": ver, "kernel_id": kid, "response": j}, indent=2))
            with (STATE / "publish_history.jsonl").open("a") as f:
                f.write(json.dumps({"utc": time.time(), "version": ver, "title": TITLE}) + "\n")
            # the returned version number is the one that starts running
            size = j.get("versionNumber", 0)
            return int(size)
        time.sleep(120)
    raise RuntimeError("publish never accepted (GPU session cap?)")


def wait_run():
    while left() > 120:
        st, b = call("https://www.kaggle.com/api/v1/kernels/status?userName=%s&kernelSlug=%s" % (OWNER, SLUG))
        try:
            s = json.loads(b).get("status")
        except Exception:
            s = None
        log("kernel status:", s)
        if s in ("complete", "error", "cancelAcknowledged", "cancelRequested"):
            return s
        time.sleep(60)
    return "timeout"


def run_log(tag):
    st, b = call("https://www.kaggle.com/api/v1/kernels/output?userName=%s&kernelSlug=%s" % (OWNER, SLUG))
    try:
        j = json.loads(b)
        raw = j.get("logNullable") or j.get("log") or ""
        entries = json.loads(raw) if isinstance(raw, str) else raw
        txt = "".join(e.get("data", "") for e in entries if isinstance(e, dict))
        (STATE / f"run_log_{tag}.txt").write_text(txt)
        log("run log chars", len(txt))
        return txt
    except Exception as e:
        log("run log unavailable:", type(e).__name__, e)
        return ""


def submit(version):
    body = {"fileName": "submission.parquet", "competitionName": "generalist-gaming-agent",
            "submissionDescription": MESSAGE, "kernelOwner": OWNER, "kernelSlug": SLUG}
    if version:
        body["kernelVersion"] = int(version)
    while left() > 30:
        st, b = call(f"{API}/competitions.CompetitionApiService/CreateCodeSubmission", method="POST",
                     data=body, timeout=120)
        txt = b[:600].decode("utf-8", "replace")
        log("submit ->", st, txt)
        rec = {"utc": time.strftime("%Y-%m-%dT%H:%M:%SZ", time.gmtime()), "status": st,
               "request": body, "response": txt}
        with (STATE / "submit_history.jsonl").open("a") as f:
            f.write(json.dumps(rec) + "\n")
        if st == 200:
            st2, b2 = call("https://www.kaggle.com/api/v1/competitions/submissions/list/generalist-gaming-agent")
            (STATE / "submissions.json").write_bytes(b2[:200000])
            return True
        if "pending submissions" in txt or "429" in txt or st == 429:
            time.sleep(180)
            continue
        return False
    return False


def main():
    tag = os.environ.get("TAG", "campaign")
    log("start campaign", tag, "budget", BUDGET_S)
    try:
        ver = publish()
        log("published version", ver)
        if os.environ.get("SKIP_RUN") != "1":
            state = wait_run()
            log("run finished:", state)
            txt = run_log(tag)
            if state != "complete":
                log("run did not complete; not submitting")
                (STATE / f"campaign_{tag}.json").write_text(json.dumps({"version": ver, "state": state}, indent=2))
                return
        ok = submit(ver)
        log("submitted" if ok else "submit failed")
        (STATE / f"campaign_{tag}.json").write_text(json.dumps({"version": ver, "submitted": ok}, indent=2))
    except Exception as e:
        log("CAMPAIGN ERROR", repr(e))
        (STATE / f"campaign_{tag}_error.txt").write_text(traceback.format_exc())


if __name__ == "__main__":
    main()
