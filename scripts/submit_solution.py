#!/usr/bin/env python3
"""Push the solution notebook to Kaggle, submit it to the competition, record the
score, and open a score-labelled PR (auto-merged by the workflow).

Runs inside GitHub Actions with KAGGLE_API_TOKEN set.
"""
from __future__ import annotations

import datetime as dt
import json
import os
import re
import subprocess
import sys
from pathlib import Path

COMP = "generalist-gaming-agent"
ROOT = Path(__file__).resolve().parents[1]
SOL = ROOT / "solution"
SCORES = ROOT / "scores"
MARKER = "SOLUTION_READY"


def run(args, timeout=1200):
    print("+", " ".join(str(a) for a in args), flush=True)
    try:
        p = subprocess.run(
            [str(a) for a in args],
            capture_output=True,
            text=True,
            encoding="utf-8",
            errors="replace",
            timeout=timeout,
        )
    except subprocess.TimeoutExpired:
        print(f"TIMEOUT after {timeout}s: {args}", file=sys.stderr)
        return None
    if p.returncode != 0:
        print(f"rc={p.returncode}", file=sys.stderr)
        print((p.stdout or "")[-2000:], file=sys.stderr)
        print((p.stderr or "")[-2000:], file=sys.stderr)
    return p


def parse_json(text):
    if not text:
        return None
    dec = json.JSONDecoder()
    for m in re.finditer(r"[\[{]", text):
        try:
            obj, _ = dec.raw_decode(text[m.start():])
            return obj
        except Exception:
            continue
    return None


def save(path: Path, data):
    path.parent.mkdir(parents=True, exist_ok=True)
    if isinstance(data, (dict, list)):
        path.write_text(json.dumps(data, indent=2, ensure_ascii=False))
    else:
        path.write_text(str(data) if data is not None else "")


def discover_username() -> str | None:
    intel_me = ROOT / "intel" / "me.json"
    if intel_me.exists():
        try:
            u = json.loads(intel_me.read_text()).get("username")
            if u:
                return str(u)
        except Exception:  # noqa: BLE001
            pass
    env_user = os.environ.get("KAGGLE_USERNAME")
    if env_user:
        return env_user
    p = run(["kaggle", "kernels", "list", "--mine", "--format", "json", "--page-size", "5"])
    items = parse_json(p.stdout if p else None)
    if isinstance(items, list):
        for k in items:
            ref = k.get("ref") or k.get("kernelRef") or ""
            if "/" in str(ref):
                return str(ref).split("/")[0]
            if k.get("author"):
                return str(k["author"])
    p = run(["kaggle", "datasets", "list", "--mine", "--format", "json", "--page-size", "5"])
    items = parse_json(p.stdout if p else None)
    if isinstance(items, list):
        for d in items:
            ref = d.get("ref") or d.get("datasetRef") or ""
            if "/" in str(ref):
                return str(ref).split("/")[0]
    return None


def extract_score() -> str | None:
    p = run(["kaggle", "competitions", "submissions", COMP, "--format", "json", "--page-size", "10"])
    items = parse_json(p.stdout if p else None)
    if not isinstance(items, list) or not items:
        return None
    save(SCORES / "last_submissions.json", items)
    best = None
    for it in items:
        if not isinstance(it, dict):
            continue
        sc = it.get("publicScore") or it.get("privateScore")
        st = str(it.get("status", "")).lower()
        if sc in (None, ""):
            continue
        if "complete" in st or "success" in st:
            return str(sc)
        if best is None:
            best = str(sc)
    return best


def main() -> int:
    SCORES.mkdir(parents=True, exist_ok=True)
    nb_path = SOL / "notebook.ipynb"
    if not nb_path.exists():
        print("FATAL: solution/notebook.ipynb missing", file=sys.stderr)
        return 1

    nb_text = nb_path.read_text(encoding="utf-8", errors="replace")
    if MARKER not in nb_text:
        print(f"GUARD: notebook does not contain {MARKER}; skipping submission.")
        save(SCORES / "LAST_RUN.md", f"skipped: no {MARKER} marker at {dt.datetime.now(dt.timezone.utc).isoformat()}\n")
        return 0

    # change detection: skip if the notebook is unchanged and was submitted <6h ago
    import hashlib

    nb_sha = hashlib.sha256(nb_path.read_bytes()).hexdigest()
    last_path = SCORES / "last_result.json"
    if os.environ.get("FORCE_SUBMIT", "false").lower() != "true" and last_path.exists():
        try:
            last = json.loads(last_path.read_text())
            if last.get("sha") == nb_sha and last.get("ts"):
                last_ts = dt.datetime.fromisoformat(last["ts"])
                age_h = (dt.datetime.now(dt.timezone.utc) - last_ts).total_seconds() / 3600.0
                if age_h < 6.0:
                    print(f"SKIP: notebook unchanged (sha {nb_sha[:12]}), last submit {age_h:.1f}h ago (<6h).")
                    save(
                        SCORES / "LAST_RUN.md",
                        f"# Last run\n\n- time: {dt.datetime.now(dt.timezone.utc).isoformat()}\n"
                        f"- action: skipped (unchanged, last submit {age_h:.1f}h ago)\n"
                        f"- last score: **{last.get('score')}** (v{last.get('version')})\n",
                    )
                    return 0
        except Exception as exc:  # noqa: BLE001
            print(f"could not parse last_result.json: {exc}")

    # quota check (best-effort: format unknown, so only skip on explicit zero)
    p = run(["kaggle", "competitions", "submission-limits", COMP, "--json"])
    save(SCORES / "last_limits.txt", ((p.stdout if p else "") or "") + "\n" + ((p.stderr if p else "") or ""))

    user = discover_username()
    if not user:
        print("FATAL: could not discover Kaggle username", file=sys.stderr)
        return 1
    kernel_ref = f"{user}/generalist-agent-solution"
    print("kernel:", kernel_ref)

    # write kernel metadata with the real username
    meta_path = SOL / "kernel-metadata.json"
    meta = json.loads(meta_path.read_text())
    meta["id"] = kernel_ref
    meta_path.write_text(json.dumps(meta, indent=2))

    # ------------------------------------------------------------------ push
    push = run(["kaggle", "kernels", "push", "-p", str(SOL)], timeout=3600)
    if push is None or push.returncode != 0:
        print("FATAL: kernels push failed", file=sys.stderr)
        save(SCORES / "LAST_RUN.md", "push failed\n")
        return 1
    blob = (push.stdout or "") + "\n" + (push.stderr or "")
    save(SCORES / "last_push.txt", blob)
    m = re.search(r"version\s+(\d+)", blob, re.I)
    if not m:
        print("FATAL: could not parse kernel version from push output", file=sys.stderr)
        return 1
    version = int(m.group(1))
    print("pushed kernel version:", version)

    # ---------------------------------------------------------------- submit
    submit_args = [
        "kaggle", "competitions", "submit", COMP,
        "-k", kernel_ref,
        "-v", str(version),
        "-m", f"generalist-agent solution v{version}",
        "--wait", "9000", "--poll-interval", "60",
    ]
    sub = run(submit_args, timeout=10800)
    sub_blob = ((sub.stdout if sub else "") or "") + "\n" + ((sub.stderr if sub else "") or "")
    save(SCORES / "last_submit.txt", sub_blob)

    if sub is not None and sub.returncode != 0:
        low = sub_blob.lower()
        if any(t in low for t in ("limit", "quota", "daily allowance", "exceeded")):
            print("Submission skipped: daily quota exhausted.")
            save(SCORES / "LAST_RUN.md", f"quota exhausted at {dt.datetime.now(dt.timezone.utc).isoformat()}\n")
            return 0
        print("FATAL: submission failed", file=sys.stderr)
        return 1

    score = extract_score()
    if score is None:
        # maybe still scoring; record what we have
        m2 = re.search(r"score\s*[=:]\s*([0-9.]+)", sub_blob, re.I)
        score = m2.group(1) if m2 else "pending"

    record = {
        "ts": dt.datetime.now(dt.timezone.utc).isoformat(),
        "kernel": kernel_ref,
        "version": version,
        "score": score,
        "sha": nb_sha,
        "git_sha": os.environ.get("GITHUB_SHA", ""),
    }
    with (SCORES / "submissions.jsonl").open("a") as fh:
        fh.write(json.dumps(record) + "\n")

    save(
        SCORES / "LAST_RUN.md",
        f"# Last run\n\n- time: {record['ts']}\n- kernel: `{kernel_ref}` v{version}\n- score: **{score}**\n",
    )

    summary = os.environ.get("GITHUB_STEP_SUMMARY")
    if summary:
        with open(summary, "a") as fh:
            fh.write(f"## Submission v{version}\n\n- score: **{score}**\n- kernel: `{kernel_ref}`\n")

    print(f"SCORE={score} VERSION={version}")
    # exported for the workflow step that opens the PR
    save(SCORES / "last_result.json", record)
    return 0


if __name__ == "__main__":
    sys.exit(main())
