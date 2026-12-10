#!/usr/bin/env python3
"""Push one candidate notebook to Kaggle, wait for the run, optionally submit it,
and write every result back into `.gga/ops/out/` so the workspace can read it.

Runs **only** on a GitHub runner (the sandbox has no route to kaggle.com).
The candidate is verified locally first: every cell must parse, no base line may
have been dropped, and the merged controller features must execute.

    python scripts/push_candidate.py --dir submissions/synth-v1 --submit \
        --wait-min 300 --message "synth-v1: CtlState colour/lead/steer/dodge skills"

Exit code 0 means "the requested state was reached" (run COMPLETE, and, with
--submit, the submission call accepted); 1 means a fixable problem is printed.
"""
from __future__ import annotations

import argparse
import json
import os
import subprocess
import sys
import time
from datetime import datetime, timezone
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
COMP = "generalist-gaming-agent"
OUT = ROOT / ".gga" / "ops" / "out"


def sh(cmd: list[str], timeout: int = 900) -> tuple[int, str]:
    print("+", " ".join(cmd), flush=True)
    p = subprocess.run(cmd, capture_output=True, text=True, timeout=timeout)
    out = (p.stdout or "") + (p.stderr or "")
    print(out[-4000:], flush=True)
    return p.returncode, out


def state_of(ref: str) -> str:
    rc, out = sh(["kaggle", "kernels", "status", ref], timeout=180)
    low = out.lower()
    if "complete" in low and "incomplete" not in low:
        return "complete"
    if any(w in low for w in ("queued", "running", "pending", "started")):
        return "running"
    if any(w in low for w in ("error", "failed", "cancelled")):
        return "error"
    return "unknown"


def main() -> int:
    ap = argparse.ArgumentParser()
    ap.add_argument("--dir", required=True)
    ap.add_argument("--submit", action="store_true")
    ap.add_argument("--message", default="")
    ap.add_argument("--wait-min", type=int, default=300)
    ap.add_argument("--skip-verify", action="store_true")
    args = ap.parse_args()

    OUT.mkdir(parents=True, exist_ok=True)
    # the verification imports numpy/PIL; make the runner self-sufficient
    deps = subprocess.run([sys.executable, "-c", "import numpy, PIL"], capture_output=True)
    if deps.returncode != 0:
        print("installing numpy + pillow for the verification step", flush=True)
        sh([sys.executable, "-m", "pip", "install", "-q", "numpy", "pillow"], 600)
    kdir = (ROOT / args.dir).resolve()
    meta = json.loads((kdir / "kernel-metadata.json").read_text())
    ref = meta["id"]
    nb = kdir / meta["code_file"]
    report: dict = {"ref": ref, "dir": args.dir, "started": datetime.now(timezone.utc).isoformat(),
                    "notebook": str(nb), "events": []}

    def save() -> None:
        (OUT / f"push_{ref.split('/')[-1]}.json").write_text(json.dumps(report, indent=2))

    if not args.skip_verify:
        base = ROOT / "top10" / "08_ozertuu_gga-sglang-cache-builder" / "gga-sglang-cache-builder.ipynb"
        rc, out = sh([sys.executable, "scripts/verify_synth.py", str(nb), "--base-agent", str(base)], 300)
        report["verify"] = out[-3000:]
        if rc != 0:
            print("VERIFY FAILED - not pushing", flush=True)
            save()
            return 1
        rc, out = sh([sys.executable, "scripts/test_synth_features.py", str(nb)], 300)
        report["features"] = out[-3000:]
        if rc != 0:
            print("FEATURE TEST FAILED - not pushing", flush=True)
            save()
            return 1

    # 1. push a new version (a GPU session is needed for a runnable version)
    deadline = time.time() + args.wait_min * 60
    pushed = False
    attempt = 0
    while time.time() < deadline and attempt < 40:
        attempt += 1
        rc, out = sh(["kaggle", "kernels", "push", "-p", str(kdir)], 900)
        low = out.lower()
        ok = rc == 0 and "kernel push error" not in low and "maximum batch gpu" not in low
        report["events"].append({"t": datetime.now(timezone.utc).isoformat(), "push_attempt": attempt,
                                 "rc": rc, "tail": out[-1500:]})
        save()
        if ok:
            pushed = True
            break
        if "maximum batch gpu" in low or "gpu session" in low:
            print("no GPU session free; waiting 240 s", flush=True)
            time.sleep(240)
        else:
            time.sleep(60)
    if not pushed:
        print("PUSH NOT ACCEPTED", flush=True)
        return 1
    report["pushed"] = True

    # 2. wait for the run
    time.sleep(45)
    final = "unknown"
    while time.time() < deadline:
        final = state_of(ref)
        report["last_state"] = final
        save()
        if final in ("complete", "error"):
            break
        print(f"state={final}; waiting 60 s", flush=True)
        time.sleep(60)
    report["final_state"] = final
    save()
    if final == "error":
        d = OUT / "log"
        d.mkdir(exist_ok=True)
        sh(["kaggle", "kernels", "output", ref, "-p", str(d)], 900)
        return 1
    if final != "complete":
        print("run not complete inside the window; re-dispatch to poll", flush=True)
        return 1

    if not args.submit:
        return 0

    # 3. submit the version that just completed
    rc, out = sh(["kaggle", "kernels", "list", "--mine", "--page-size", "100", "--csv"], 300)
    _, out = sh(["kaggle", "competitions", "submissions", COMP, "--csv"], 300)
    report["submissions_before"] = out[-3000:]
    rc, out = sh(["kaggle", "competitions", "submit", COMP, "-k", ref, "-f", "submission.parquet",
                  "-m", args.message or "gga synth candidate"], 600)
    report["submit_rc"] = rc
    report["submit_out"] = out[-3000:]
    ok = rc == 0 and "error" not in out.lower()
    report["submitted"] = ok
    save()
    _, out = sh(["kaggle", "competitions", "submissions", COMP, "--csv"], 300)
    report["submissions_after"] = out[-3000:]
    save()
    print(f"SUBMITTED={ok}", flush=True)
    return 0 if ok else 1


if __name__ == "__main__":
    sys.exit(main())
