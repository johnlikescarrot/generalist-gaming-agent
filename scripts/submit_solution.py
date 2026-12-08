#!/usr/bin/env python3
"""Push the solution notebook to Kaggle, submit it to the competition, poll the
score of our latest submission, record results, and open a score-labelled PR
(auto-merged by the workflow).

Runs inside GitHub Actions with KAGGLE_API_TOKEN set.

Scoring on this competition takes ~6h, so runs are split: a changed notebook is
submitted immediately; unchanged runs poll for the pending score instead of
burning one of the 5 daily submission slots.
"""
from __future__ import annotations

import datetime as dt
import hashlib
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
DESC_PREFIX = "generalist-agent solution v"


def run(args, timeout=1200, retries=7):
    """Run a command, retrying with capped backoff while Kaggle rate-limits us
    (the account is shared with many concurrent automation runs)."""
    import time

    p = None
    for attempt in range(retries):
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
        blob = (p.stdout or "") + (p.stderr or "")
        transient = any(t in blob for t in ("429", "Too Many Requests", "rate limited",
                                            "503", "502", "RemoteDisconnected", "Connection reset",
                                            "GPU session"))
        if p.returncode == 0 or not transient or attempt == retries - 1:
            break
        wait = min(30 * (2 ** attempt), 300)
        print(f"transient failure; backing off {wait}s ({attempt + 1}/{retries})", flush=True)
        time.sleep(wait)
    if p.returncode != 0:
        print(f"rc={p.returncode}", file=sys.stderr)
        print((p.stdout or "")[-2000:], file=sys.stderr)
        print((p.stderr or "")[-2000:], file=sys.stderr)
    else:
        # always surface stdout (push output carries the kernel version)
        tail = (p.stdout or "")[-2000:]
        if tail.strip():
            print(tail)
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
                checkpoint(f"username from intel/me.json: {u}")
                return str(u)
        except Exception:  # noqa: BLE001
            pass
    env_user = os.environ.get("KAGGLE_USERNAME")
    if env_user:
        checkpoint(f"username from env: {env_user}")
        save(INTEL_ME := ROOT / "intel" / "me.json",
             {"username": env_user, "source": "env",
              "fetched_at": dt.datetime.now(dt.timezone.utc).isoformat()})
        return env_user
    # direct API probe (Bearer auth), independent of CLI quirks
    tok = os.environ.get("KAGGLE_API_TOKEN", "").strip()
    if tok:
        import urllib.request

        for path in ("/kernels/list?mine=true&page=1&page_size=5",
                     "/datasets/list?mine=true&page=1&page_size=5"):
            try:
                req = urllib.request.Request(
                    "https://www.kaggle.com/api/v1" + path,
                    headers={"Accept": "application/json", "Authorization": f"Bearer {tok}"},
                )
                with urllib.request.urlopen(req, timeout=60) as resp:
                    data = json.loads(resp.read().decode("utf-8", "replace"))
                text = json.dumps(data)
                m = re.search(r'"ref"\s*:\s*"([^"/]+)/', text)
                if m:
                    checkpoint(f"username via API probe {path}: {m.group(1)}")
                    save(ROOT / "intel" / "me.json",
                         {"username": m.group(1), "source": "api",
                          "fetched_at": dt.datetime.now(dt.timezone.utc).isoformat()})
                    return m.group(1)
            except Exception as exc:  # noqa: BLE001
                print(f"API probe {path} failed: {exc}", file=sys.stderr)
    for cmd in (
        ["kaggle", "kernels", "list", "--mine", "--format", "json", "--page-size", "5"],
        ["kaggle", "datasets", "list", "--mine", "--format", "json", "--page-size", "5"],
    ):
        p = run(cmd, timeout=300)
        items = parse_json(p.stdout if p else None)
        if isinstance(items, list):
            for k in items:
                ref = k.get("ref") or k.get("kernelRef") or ""
                if "/" in str(ref):
                    checkpoint(f"username via CLI {cmd[2]}: {ref.split('/')[0]}")
                    save(ROOT / "intel" / "me.json",
                         {"username": str(ref).split("/")[0], "source": "cli",
                          "fetched_at": dt.datetime.now(dt.timezone.utc).isoformat()})
                    return str(ref).split("/")[0]
                if k.get("author"):
                    checkpoint(f"username via CLI author: {k['author']}")
                    save(ROOT / "intel" / "me.json",
                         {"username": str(k["author"]), "source": "cli",
                          "fetched_at": dt.datetime.now(dt.timezone.utc).isoformat()})
                    return str(k["author"])
    return None


def lookup_current_version(ref: str) -> int | None:
    """Find the kernel's current version via API, then CLI (CLI survived 429s before)."""
    tok = os.environ.get("KAGGLE_API_TOKEN", "").strip()
    try:
        import urllib.request

        req = urllib.request.Request(
            "https://www.kaggle.com/api/v1/kernels/list?mine=true&page=1&page_size=30",
            headers={"Accept": "application/json", "Authorization": f"Bearer {tok}"},
        )
        with urllib.request.urlopen(req, timeout=60) as resp:
            data = json.loads(resp.read().decode("utf-8", "replace"))
        for it in (data if isinstance(data, list) else []):
            if str(it.get("ref", "")).lower() == ref.lower():
                for key in ("currentVersionNumber", "versionNumber", "version", "latestVersion"):
                    if it.get(key):
                        v = int(it[key])
                        if v > 0:
                            return v
        if isinstance(data, list):
            save(SCORES / "last_push_list.json", data)
    except Exception as exc:  # noqa: BLE001
        print(f"API version query failed: {exc}", file=sys.stderr)
    p = run(["kaggle", "kernels", "list", "--mine", "--format", "json", "--page-size", "30"],
            timeout=300, retries=2)
    if p is not None and p.returncode == 0:
        try:
            items = json.loads(p.stdout)
            for it in items if isinstance(items, list) else []:
                if str(it.get("ref", "")).lower() == ref.lower():
                    for key in ("currentVersionNumber", "versionNumber", "version", "latestVersion"):
                        if it.get(key):
                            v = int(it[key])
                            if v > 0:
                                return v
            if isinstance(items, list):
                save(SCORES / "last_push_list.json", items)
        except Exception as exc:  # noqa: BLE001
            print(f"CLI version parse failed: {exc}", file=sys.stderr)
    return None


def fetch_submissions():
    # soft-fail quickly: a rate-limited poll must not eat the run's budget
    p = run(["kaggle", "competitions", "submissions", COMP, "--format", "json", "--page-size", "20"],
            timeout=300, retries=2)
    items = parse_json(p.stdout if p else None)
    if isinstance(items, list):
        save(SCORES / "last_submissions.json", items)
        return items
    return []


def ours(items):
    """Our submissions, newest first (the API returns newest first)."""
    out = []
    for it in items:
        if not isinstance(it, dict):
            continue
        desc = str(it.get("description", ""))
        if desc.startswith(DESC_PREFIX):
            out.append(it)
    return out


def score_of(item) -> str | None:
    if not item:
        return None
    sc = item.get("publicScore") or item.get("privateScore")
    st = str(item.get("status", "")).lower()
    if sc not in (None, ""):
        if "complete" in st or "success" in st or st in ("", "pending"):
            return str(sc)
    return None


def version_of(item) -> int | None:
    if not item:
        return None
    m = re.search(r"v(\d+)", str(item.get("description", "")))
    return int(m.group(1)) if m else None


def append_record(record: dict):
    with (SCORES / "submissions.jsonl").open("a") as fh:
        fh.write(json.dumps(record) + "\n")


def write_step_summary(text: str):
    summary = os.environ.get("GITHUB_STEP_SUMMARY")
    if summary:
        with open(summary, "a") as fh:
            fh.write(text)


def checkpoint(text: str):
    """Append a progress line so failures are diagnosable from the committed file."""
    SCORES.mkdir(parents=True, exist_ok=True)
    with (SCORES / "progress.txt").open("a") as fh:
        fh.write(f"{dt.datetime.now(dt.timezone.utc).isoformat()} {text}\n")
    print(f"[progress] {text}", flush=True)


def main() -> int:
    SCORES.mkdir(parents=True, exist_ok=True)
    nb_path = SOL / "notebook.ipynb"
    if not nb_path.exists():
        print("FATAL: solution/notebook.ipynb missing", file=sys.stderr)
        return 1
    checkpoint("start")

    nb_text = nb_path.read_text(encoding="utf-8", errors="replace")
    if MARKER not in nb_text:
        print(f"GUARD: notebook does not contain {MARKER}; skipping submission.")
        save(SCORES / "LAST_RUN.md", f"skipped: no {MARKER} marker at {dt.datetime.now(dt.timezone.utc).isoformat()}\n")
        return 0

    nb_sha = hashlib.sha256(nb_path.read_bytes()).hexdigest()
    now = dt.datetime.now(dt.timezone.utc)
    last_path = SCORES / "last_result.json"
    last = None
    if last_path.exists():
        try:
            last = json.loads(last_path.read_text())
        except Exception as exc:  # noqa: BLE001
            print(f"could not parse last_result.json: {exc}")

    # -------------------------------------------------- poll pending score
    items = []
    if (SCORES / "last_result.json").exists():
        checkpoint("polling submissions")
        items = fetch_submissions()
    mine = ours(items)
    latest = mine[0] if mine else None
    latest_score = score_of(latest)
    print(f"our latest submission: {latest} -> score={latest_score}")

    force = os.environ.get("FORCE_SUBMIT", "false").lower() == "true"
    unchanged = last is not None and last.get("sha") == nb_sha
    if unchanged and not force and last:
        age_h = (now - dt.datetime.fromisoformat(last["ts"])).total_seconds() / 3600.0 if last.get("ts") else 99.0
        pending_here = last.get("score") in (None, "", "pending")
        if pending_here and age_h < 10.0 and latest_score is None:
            # our previous submission is still being scored (~6h) - just poll
            print(f"SKIP: awaiting score of v{last.get('version')} ({age_h:.1f}h old).")
            save(
                SCORES / "LAST_RUN.md",
                f"# Last run\n\n- time: {now.isoformat()}\n- action: polled (awaiting score)\n"
                f"- version: {last.get('version')}\n- current score: **{latest_score or 'pending'}**\n",
            )
            if latest_score and latest_score != last.get("score"):
                rec = dict(last)
                rec["score"] = latest_score
                rec["scored_at"] = now.isoformat()
                append_record(rec)
                save(SCORES / "last_result.json", rec)
                write_step_summary(f"## Score arrived: **{latest_score}** (v{rec.get('version')})\n")
            return 0
        if latest_score is not None and age_h < 6.0:
            print(f"SKIP: unchanged, scored {latest_score} {age_h:.1f}h ago (<6h).")
            save(
                SCORES / "LAST_RUN.md",
                f"# Last run\n\n- time: {now.isoformat()}\n- action: skipped (recently scored)\n"
                f"- score: **{latest_score}** (v{last.get('version')})\n",
            )
            if latest_score != last.get("score"):
                rec = dict(last)
                rec["score"] = latest_score
                append_record(rec)
                save(SCORES / "last_result.json", rec)
            return 0

    # ---------------------------------------------------------------- push
    checkpoint("discovering username")
    user = discover_username()
    if not user:
        print("FATAL: could not discover Kaggle username", file=sys.stderr)
        save(SCORES / "last_error.txt", "could not discover Kaggle username "
             "(no intel/me.json, no KAGGLE_USERNAME, API/CLI probes empty). "
             f"token_present={bool(os.environ.get('KAGGLE_API_TOKEN'))}\n")
        return 1
    kernel_ref = f"{user}/generalist-agent-solution"
    checkpoint(f"kernel_ref={kernel_ref}")

    meta_path = SOL / "kernel-metadata.json"
    meta = json.loads(meta_path.read_text())
    meta["id"] = kernel_ref
    meta_path.write_text(json.dumps(meta, indent=2))

    checkpoint("kernels push starting")
    push = run(["kaggle", "kernels", "push", "-p", str(SOL)], timeout=3600)

    def push_failed(p):
        if p is None or p.returncode != 0:
            return True
        blob = ((p.stdout or "") + (p.stderr or ""))
        # kaggle CLI exits 0 even when it prints "Kernel push error: ..."
        return "Kernel push error" in blob

    push_blob = ((push.stdout if push else "") or "") + "\n" + ((push.stderr if push else "") or "")
    if push_failed(push) and "GPU session" in push_blob:
        # account GPU session limit reached (other runs hold both slots):
        # save the version without starting an interactive session
        checkpoint("push failed on GPU session limit; retrying with --no-run")
        push = run(["kaggle", "kernels", "push", "-p", str(SOL), "--no-run"], timeout=1800)
        push_blob = ((push.stdout if push else "") or "") + "\n" + ((push.stderr if push else "") or "")
    if push_failed(push):
        print("FATAL: kernels push failed", file=sys.stderr)
        save(SCORES / "LAST_RUN.md", "push failed\n")
        save(SCORES / "last_error.txt", "kernels push failed\n" + push_blob[-3000:])
        return 1
    save(SCORES / "last_push.txt", push_blob)
    m = re.search(r"version\s*[:#]?\s*(\d+)", push_blob, re.I)
    version = int(m.group(1)) if m else None
    if version is None:
        # fall back to querying our kernel's current version number
        checkpoint("push output had no version; querying kernels list")
        version = lookup_current_version(kernel_ref)
    if version is None:
        print("FATAL: could not determine kernel version after push", file=sys.stderr)
        save(SCORES / "last_error.txt", "could not determine kernel version:\n" + push_blob[-3000:])
        return 1
    checkpoint(f"pushed kernel version {version}")

    # -------------------------------------------------------------- submit
    # Scoring takes ~6h; do not block the job for it. A bounded wait catches
    # immediate rejections (bad metadata, quota); the next scheduled run polls.
    submit_args = [
        "kaggle", "competitions", "submit", COMP,
        "-k", kernel_ref,
        "-v", str(version),
        "-m", f"{DESC_PREFIX}{version}",
        "--wait", "300", "--poll-interval", "30",
    ]
    checkpoint("submit starting")
    sub = run(submit_args, timeout=900)
    sub_blob = ((sub.stdout if sub else "") or "") + "\n" + ((sub.stderr if sub else "") or "")
    save(SCORES / "last_submit.txt", sub_blob)
    checkpoint("submit command finished")

    if sub is not None and sub.returncode != 0:
        low = sub_blob.lower()
        if any(t in low for t in ("limit", "quota", "daily allowance", "exceeded")):
            print("Submission skipped: daily quota exhausted.")
            save(SCORES / "LAST_RUN.md", f"quota exhausted at {now.isoformat()}\n")
            return 0
        print("WARNING: submit command failed; checking whether it registered anyway", file=sys.stderr)

    # find our submission for this version
    items = fetch_submissions()
    mine = ours(items)
    target = next((it for it in mine if version_of(it) == version), None)
    score = score_of(target) or "pending"

    record = {
        "ts": now.isoformat(),
        "kernel": kernel_ref,
        "version": version,
        "score": score,
        "sha": nb_sha,
        "git_sha": os.environ.get("GITHUB_SHA", ""),
    }
    append_record(record)
    save(SCORES / "last_result.json", record)

    save(
        SCORES / "LAST_RUN.md",
        f"# Last run\n\n- time: {record['ts']}\n- kernel: `{kernel_ref}` v{version}\n"
        f"- score: **{score}** (pending scores arrive ~6h after submission)\n",
    )
    write_step_summary(f"## Submission v{version}\n\n- score: **{score}**\n- kernel: `{kernel_ref}`\n")
    print(f"SCORE={score} VERSION={version}")
    return 0


if __name__ == "__main__":
    try:
        sys.exit(main())
    except Exception:
        import traceback

        tb = traceback.format_exc()
        print(tb, file=sys.stderr)
        try:
            SCORES.mkdir(parents=True, exist_ok=True)
            (SCORES / "last_error.txt").write_text(tb)
        except Exception:  # noqa: BLE001
            pass
        sys.exit(1)
