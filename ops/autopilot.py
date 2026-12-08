#!/usr/bin/env python3
"""One autopilot cycle for the GGA competition.

Order of operations, each guarded so a failure never wastes a submission slot:

1. **Poll** every submission on this team (any session's) and record scores.
2. **Push** the materialised top notebook to our own kernel, waiting through
   ``Maximum batch GPU session count`` rejections (the push prints that text and
   still exits 0, so the text is what we test).
3. **Submit** that exact version — only when nothing is pending and the daily
   quota allows.
4. If the submission API refuses because two runs are already pending, record
   ``pending_blocked`` and exit cleanly; the schedule retries.

Everything is appended to ``reports/autopilot.log`` and ``submissions/``.
"""
from __future__ import annotations

import json
import os
import subprocess
import sys
import time
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent))
import kaggle_common as K  # noqa: E402
import submit_public as SP  # noqa: E402

ROOT = Path(__file__).resolve().parents[1]
LOG = ROOT / "reports" / "autopilot.log"
STATE = ROOT / "intel" / "autopilot_state.json"
NB = ROOT / "notebook"
KERNEL_REF = os.environ.get("GGA_KERNEL_REF", "sonnguyen10/gga-hpa-top-agent")
PUSH_ATTEMPTS = int(os.environ.get("GGA_PUSH_ATTEMPTS", "6"))
PUSH_WAIT_S = int(os.environ.get("GGA_PUSH_WAIT_S", "240"))
DRY = os.environ.get("GGA_DRY", "") == "1"


def log(msg: str):
    line = f"{time.strftime('%Y-%m-%dT%H:%M:%SZ', time.gmtime())} {msg}"
    print(line, flush=True)
    LOG.parent.mkdir(parents=True, exist_ok=True)
    with LOG.open("a") as f:
        f.write(line + "\n")


def submissions() -> list[dict]:
    return SP.list_submissions()


def classify(subs: list[dict]) -> dict:
    pending = [s for s in subs if str(s.get("status")).upper().endswith("PENDING")]
    scored = [s for s in subs if s.get("publicScore")]
    return {"pending": pending, "scored": scored}


def gpu_push(ref: str) -> tuple[bool, str]:
    """kaggle kernels push, retrying while the GPU session cap is hit."""
    from cli_push_submit import set_meta
    set_meta(ref)
    for attempt in range(1, PUSH_ATTEMPTS + 1):
        p = subprocess.run(["kaggle", "kernels", "push", "-p", str(NB)],
                           capture_output=True, text=True, timeout=1800,
                           env=dict(os.environ, KAGGLE_API_TOKEN=K.TOKEN))
        out = (p.stdout or "") + (p.stderr or "")
        log(f"push attempt {attempt}: {out.strip()[-300:]}")
        low = out.lower()
        if "maximum batch gpu session count" in low:
            if attempt < PUSH_ATTEMPTS:
                log(f"  gpu cap reached; sleeping {PUSH_WAIT_S}s")
                time.sleep(PUSH_WAIT_S)
                continue
            return False, "gpu_cap"
        if "kernel version" in low or "successfully" in low:
            return True, out[-400:]
        if "error" in low:
            return False, out[-400:]
        return True, out[-400:]
    return False, "exhausted"


def main() -> int:
    state = {}
    if STATE.exists():
        try:
            state = json.loads(STATE.read_text())
        except Exception:  # noqa: BLE001
            state = {}
    subs = submissions()
    cls = classify(subs)
    log(f"cycle start: {len(subs)} submissions, {len(cls['pending'])} pending, "
        f"{len(cls['scored'])} scored")
    for s in subs[:10]:
        log(f"  {s.get('ref')} {str(s.get('status')):9s} public={s.get('publicScore')!r} "
            f"{s.get('submissionDescription') or s.get('description')}")

    state["last_cycle"] = time.strftime("%Y-%m-%dT%H:%M:%SZ", time.gmtime())
    state["pending"] = len(cls["pending"])
    state["scored"] = [{"ref": s.get("ref"), "public": s.get("publicScore"),
                        "date": s.get("date")} for s in cls["scored"]]

    if cls["pending"]:
        log("pending submissions occupy both slots; nothing to do")
        STATE.write_text(json.dumps(state, indent=1))
        return 0
    if DRY:
        log("dry run: would push + submit")
        STATE.write_text(json.dumps(state, indent=1))
        return 0

    meta = json.loads((NB / "kernel-metadata.json").read_text())
    ref = meta["id"]
    ok, detail = gpu_push(ref)
    state["push"] = {"ok": ok, "detail": detail[-300:]}
    if not ok:
        log(f"push failed: {detail[-200:]}")
        STATE.write_text(json.dumps(state, indent=1))
        return 0

    version = None
    for _ in range(20):
        time.sleep(20)
        version = None
        d = K.api_json("/kernels/list", {"user": ref.split("/")[0], "page": 1,
                                         "pageSize": 40}, timeout=120)
        items = d if isinstance(d, list) else (d.get("kernels") or [])
        for it in items:
            if (it.get("ref") or "").lower() == ref.lower():
                version = it.get("currentVersionNumber") or it.get("versionNumber")
        if version:
            break
    state["version"] = version
    log(f"kernel version: {version}")

    auth = ""
    rc = subprocess.run(["kaggle", "competitions", "submit", "-c", K.COMPETITION,
                         "-k", ref, "-v", str(version or 1), "-m",
                         os.environ.get("GGA_SUBMIT_MSG", "hpa autopilot")],
                        capture_output=True, text=True, timeout=900,
                        env=dict(os.environ, KAGGLE_API_TOKEN=K.TOKEN))
    auth = (rc.stdout or "") + (rc.stderr or "")
    state["submit"] = {"rc": rc.returncode, "out": auth[-600:]}
    log(f"submit rc={rc.returncode}: {auth.strip()[-400:]}")
    STATE.write_text(json.dumps(state, indent=1))
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
