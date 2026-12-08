#!/usr/bin/env python3
"""Push candidate notebooks to Kaggle and submit them to the competition.

One candidate = one folder under kernels/<name>/ holding kernel-metadata.json
plus the notebook/script it points at.

Modes
  push        save + run the notebook on Kaggle (returns the version number)
  submit      submit an existing output version to the competition
  status      print run status / output metadata for a candidate
  submissions list the account's submissions for the competition

Every command appends a line to research/submission_log.jsonl so the PR review
can see what was submitted and what it scored.
"""
from __future__ import annotations

import argparse
import json
import os
import sys
import time
import traceback

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
sys.path.insert(0, ROOT)
from scripts.kaggle_common import COMPETITION, api, log, rest, write_json  # noqa: E402

KERNELS = os.path.join(ROOT, "kernels")
LOG = os.path.join(ROOT, "research", "submission_log.jsonl")


def meta_of(folder: str) -> dict:
    with open(os.path.join(folder, "kernel-metadata.json"), encoding="utf-8") as f:
        return json.load(f)


def append_log(entry: dict) -> None:
    os.makedirs(os.path.dirname(LOG), exist_ok=True)
    with open(LOG, "a", encoding="utf-8") as f:
        f.write(json.dumps(entry, ensure_ascii=False) + "\n")
    log(f"logged: {entry}")


def wait_status(k, ref: str, timeout: int = 900, poll: int = 20) -> dict:
    """Poll kernels_status until the run finishes (or timeout)."""
    t0 = time.time()
    last = {}
    while time.time() - t0 < timeout:
        try:
            st = k.kernels_status(kernel=ref)
        except Exception as e:
            last = {"error": str(e)[:200]}
            time.sleep(poll)
            continue
        raw = getattr(st, "status", None) or str(st)
        last = {"status": str(raw), "elapsed_s": round(time.time() - t0, 1)}
        if "complete" in last["status"].lower() or "error" in last["status"].lower() or "cancel" in last["status"].lower():
            return last
        time.sleep(poll)
    return {"status": "timeout", **last}


def cmd_push(args) -> int:
    folder = os.path.join(KERNELS, args.candidate)
    if not os.path.isdir(folder):
        raise SystemExit(f"no such candidate: {folder}")
    meta = meta_of(folder)
    k = api()
    log(f"pushing {meta['id']} ({meta['code_file']})")
    version = None
    err = ""
    for attempt in range(args.retries):
        backoff = min(600, args.retry_sleep * (attempt + 1))
        try:
            resp = k.kernels_push(folder=folder)
            version = getattr(resp, "version_number", None)
            err = getattr(resp, "error", "") or ""
        except Exception as e:                       # 429 / transient transport errors
            err = f"exception: {e}"
            version = None
        log(f"  attempt {attempt + 1}/{args.retries}: version={version} error={err[:200]!r}")
        if version:
            break
        low = err.lower()
        if "session count" in low or "too many" in low or "429" in low or "exception" in low:
            log(f"  retrying in {backoff}s")
            time.sleep(backoff)
            continue
        break
    append_log(
        {
            "ts": time.strftime("%Y-%m-%dT%H:%M:%SZ", time.gmtime()),
            "candidate": args.candidate,
            "ref": meta["id"],
            "action": "push",
            "version": version,
            "error": err,
        }
    )
    if version:
        with open(os.path.join(folder, "VERSION"), "w") as f:
            f.write(str(version))
    if not args.wait:
        return 0
    st = wait_status(k, meta["id"], timeout=args.timeout)
    log(f"  run status: {st}")
    append_log({"candidate": args.candidate, "ref": meta["id"], "action": "status", **st})
    return 0


def cmd_ship(args) -> int:
    """push (with retries), wait for the run, then submit the produced version."""
    cmd_push(args)
    folder = os.path.join(KERNELS, args.candidate)
    vf = os.path.join(folder, "VERSION")
    if not os.path.isfile(vf):
        log("no version recorded; cannot submit")
        return 1
    args.version = int(open(vf).read().strip())
    return cmd_submit(args)


def cmd_submit(args) -> int:
    folder = os.path.join(KERNELS, args.candidate)
    meta = meta_of(folder)
    k = api()
    version = args.version
    if not version:
        vf = os.path.join(folder, "VERSION")
        version = int(open(vf).read().strip()) if os.path.isfile(vf) else None
    msg = args.message or f"{args.candidate} {time.strftime('%m-%d %H:%M')}"
    log(f"submitting {meta['id']} v{version or 'latest'} -> {COMPETITION}")
    resp = k.competition_submit_code(
        file_name=args.file_name,
        message=msg[:200],
        competition=COMPETITION,
        kernel=meta["id"],
        kernel_version=version,
    )
    log(f"  response: {resp}")
    append_log(
        {
            "ts": time.strftime("%Y-%m-%dT%H:%M:%SZ", time.gmtime()),
            "candidate": args.candidate,
            "ref": meta["id"],
            "action": "submit",
            "version": version,
            "message": msg[:200],
            "response": str(resp)[:500],
        }
    )
    return 0


def cmd_status(args) -> int:
    k = api()
    if args.candidate:
        meta = meta_of(os.path.join(KERNELS, args.candidate))
        st = k.kernels_status(kernel=meta["id"])
        log(f"{meta['id']}: {st}")
    rows = submissions()
    write_json(os.path.join(ROOT, "research", "my_submissions.json"), rows)
    for r in rows[:20]:
        log(f"  {r.get('date')}  {r.get('publicScore')}  {r.get('description','')[:60]}")
    return 0


def submissions() -> list[dict]:
    r = rest(f"competitions/submissions/list/{COMPETITION}")
    if r.status_code != 200:
        log(f"submissions/list -> {r.status_code} {r.text[:200]}")
        return []
    out = []
    for s in r.json():
        out.append(
            {
                "ref": s.get("ref"),
                "date": s.get("date"),
                "description": s.get("description") or "",
                "publicScore": s.get("publicScore"),
                "privateScore": s.get("privateScore"),
                "status": s.get("status"),
                "error": s.get("errorDescription") or "",
                "fileName": s.get("fileName"),
            }
        )
    return out


def cmd_submissions(args) -> int:
    rows = submissions()
    write_json(os.path.join(ROOT, "research", "my_submissions.json"), rows)
    print(json.dumps(rows, indent=2)[:4000])
    return 0


def cmd_outputs(args) -> int:
    """Download a kernel's output (log + submission.parquet) for inspection."""
    meta = meta_of(os.path.join(KERNELS, args.candidate))
    k = api()
    dest = os.path.join(ROOT, "research", "runs", args.candidate)
    os.makedirs(dest, exist_ok=True)
    files, _ = k.kernels_output(kernel=meta["id"], path=dest, force=True, quiet=True)
    for f in files:
        log(f"  {os.path.relpath(f, ROOT)}  {os.path.getsize(f)} bytes")
    return 0


def main() -> int:
    ap = argparse.ArgumentParser()
    sub = ap.add_subparsers(dest="cmd", required=True)

    p = sub.add_parser("push")
    p.add_argument("candidate")
    p.add_argument("--wait", action="store_true")
    p.add_argument("--timeout", type=int, default=900)
    p.add_argument("--retries", type=int, default=12)
    p.add_argument("--retry-sleep", dest="retry_sleep", type=int, default=90)

    sh = sub.add_parser("ship")
    sh.add_argument("candidate")
    sh.add_argument("--wait", action="store_true", default=True)
    sh.add_argument("--timeout", type=int, default=3600)
    sh.add_argument("--retries", type=int, default=24)
    sh.add_argument("--retry-sleep", dest="retry_sleep", type=int, default=90)
    sh.add_argument("--version", type=int, default=0)
    sh.add_argument("--file-name", default="submission.parquet")
    sh.add_argument("--message", default="")

    s = sub.add_parser("submit")
    s.add_argument("candidate")
    s.add_argument("--version", type=int, default=0)
    s.add_argument("--file-name", default="submission.parquet")
    s.add_argument("--message", default="")

    st = sub.add_parser("status")
    st.add_argument("candidate", nargs="?")

    sub.add_parser("submissions")
    o = sub.add_parser("outputs")
    o.add_argument("candidate")

    args = ap.parse_args()
    try:
        return {"push": cmd_push, "submit": cmd_submit, "ship": cmd_ship, "status": cmd_status,
                "submissions": cmd_submissions, "outputs": cmd_outputs}[args.cmd](args)
    except Exception:
        traceback.print_exc()
        return 1


if __name__ == "__main__":
    sys.exit(main())
