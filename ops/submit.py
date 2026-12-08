"""Push the built notebook to Kaggle, optionally wait, then submit it.

Reads notebook/kernel-metadata.json. Pushes a new kernel version with
`kaggle kernels push`, polls `kaggle kernels status`, then submits the version
to the competition with the code-submission API. Every submission (and its
public score, once Kaggle finishes the ~6 h rerun) is appended to
submissions/history.jsonl so this repo keeps the audit trail.
"""
from __future__ import annotations
import json, os, subprocess, sys, time
from pathlib import Path
sys.path.insert(0, str(Path(__file__).resolve().parent))
import kgcfg as K

NB = K.ROOT / "notebook"
HIST = K.ROOT / "submissions" / "history.jsonl"
PUSH_TIMEOUT_MIN = int(os.environ.get("PUSH_TIMEOUT_MIN", "150"))


def sh(args, timeout=3600):
    p = subprocess.run(args, capture_output=True, text=True, timeout=timeout)
    out = (p.stdout or "") + (p.stderr or "")
    print("$", " ".join(args), "\n", out[-2500:], flush=True)
    return p.returncode, out


def main() -> int:
    meta = json.loads((NB / "kernel-metadata.json").read_text())
    ref = meta["id"]
    print("kernel:", ref)
    rc, out = sh(["kaggle", "kernels", "push", "-p", str(NB)])
    rec = {"at": time.strftime("%Y-%m-%dT%H:%M:%SZ", time.gmtime()), "kernel": ref,
           "push_rc": rc, "push_tail": out[-800:]}
    if rc != 0 and "unchanged" not in out.lower():
        print("push failed; not submitting")
        _append(rec)
        return 1

    # which version are we on?
    version = None
    j = K.jget("GET", "/kernels/pull", params={"userName": ref.split("/")[0],
                                               "kernelSlug": ref.split("/")[1]})
    version = ((j or {}).get("metadata") or {}).get("currentVersionNumber")
    rec["version"] = version
    print("current version:", version)

    if os.environ.get("SUBMIT", "1") != "1":
        _append(rec)
        return 0

    # wait for the run to finish (a commit-run must write submission.parquet first)
    deadline = time.time() + PUSH_TIMEOUT_MIN * 60
    while time.time() < deadline:
        rc, out = sh(["kaggle", "kernels", "status", ref], timeout=300)
        low = out.lower()
        if "complete" in low and "incomplete" not in low:
            break
        if any(w in low for w in ("error", "failed", "cancelled")):
            print("run failed")
            rec["status"] = "failed"
            _append(rec)
            return 1
        time.sleep(60)

    msg = os.environ.get("SUBMIT_MSG", "GGA v1: deterministic opening + interludes" + (
        " + VLM advisor" if meta.get("model_sources") else ""))
    from kaggle.api.kaggle_api_extended import KaggleApi
    api = KaggleApi()
    api.authenticate()
    try:
        resp = api.competition_submit_code("submission.parquet", msg, K.COMP,
                                           kernel=ref, kernel_version=int(version), quiet=False)
        rec["submit"] = str(resp)
        print("submitted:", resp)
    except Exception as e:
        rec["submit_error"] = f"{type(e).__name__}: {e}"
        print("submit failed:", rec["submit_error"])
        _append(rec)
        return 1
    _append(rec)
    return 0


def _append(rec: dict) -> None:
    HIST.parent.mkdir(exist_ok=True)
    with HIST.open("a") as f:
        f.write(json.dumps(rec) + "\n")
    print("history:", rec)


if __name__ == "__main__":
    sys.exit(main())
