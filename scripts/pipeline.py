#!/usr/bin/env python3
"""Queue-and-submit pipeline: for each candidate, push -> wait -> submit.

Candidates are processed in priority order (best expected score first). Kaggle allows at
most a handful of concurrent GPU sessions across the account, so a push that hits the
limit is retried with backoff; the scores land ~6 h later and `status` records them.
"""
from __future__ import annotations

import json
import os
import sys
import time
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(Path(__file__).resolve().parent))
import gga_publish as pub  # noqa: E402

CANDIDATES = [
    # (directory, slug, title) — order = submission priority (best expected score first)
    ("submissions/v4", "gga-v4-fixes-plus", "GGA v4 fixes plus"),
    ("submissions/v3", "gga-v3-adaptive", "GGA v3 adaptive turn mode"),
]


def push_with_retry(nb_dir, slug, title, user, deadline):
    attempt = 0
    while time.time() < deadline:
        attempt += 1
        print(f"=== push {slug} attempt {attempt} ===", flush=True)
        rec = pub.push(Path(nb_dir), title, slug, user)
        if rec.get("version"):
            return rec
        tail = rec.get("output_tail") or ""
        print(f"push failed rc={rec.get('push_rc')}; tail:\n{tail[-800:]}", flush=True)
        if "GPU session count" in tail or "Too Many Requests" in tail or "429" in tail:
            time.sleep(300)
            continue
        time.sleep(120)
    return None


def main():
    only = os.environ.get("ONLY_SLUG", "").strip()
    no_submit = os.environ.get("NO_SUBMIT", "0") == "1"
    wait_min = float(os.environ.get("WAIT_MIN", "120"))
    user = pub.cached_owner() or pub.whoami()
    if not user:
        raise SystemExit("no Kaggle username")
    results = []
    for nb_dir, slug, title in CANDIDATES:
        if only and slug != only:
            continue
        deadline = time.time() + 4 * 3600
        rec = push_with_retry(nb_dir, slug, title, user, deadline)
        if not rec:
            results.append({"slug": slug, "stage": "push", "ok": False})
            pub.status()
            continue
        print(f"pushed {rec['ref']} v{rec['version']}", flush=True)
        state = pub.wait(rec["ref"], rec["version"], wait_min)
        print(f"upstream run state: {state}", flush=True)
        if state != "complete" or no_submit:
            results.append({"slug": slug, "stage": "wait", "state": state, "ok": state == "complete"})
            pub.status()
            continue
        sub = pub.submit(rec["ref"], rec["version"], f"{title} (v{rec['version']})")
        results.append({"slug": slug, "ref": rec["ref"], "version": rec["version"],
                        "submit_rc": sub["rc"], "ok": sub["rc"] == 0})
        print("submit:", json.dumps(sub)[:600], flush=True)
        pub.status()
    (ROOT / "out" / "publish").mkdir(parents=True, exist_ok=True)
    (ROOT / "out" / "publish" / "pipeline.json").write_text(json.dumps(results, indent=2), encoding="utf-8")
    print("PIPELINE RESULT:", json.dumps(results))


if __name__ == "__main__":
    main()
