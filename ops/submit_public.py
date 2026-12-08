#!/usr/bin/env python3
"""Submit an existing public kernel version to the competition.

Kaggle's current API is protobuf-over-JSON at ``https://api.kaggle.com/v1/<service>/<method>``
(the ``/api/v1`` REST surface the old CLI used is gone for submissions).
``CompetitionApiService/CreateCodeSubmission`` takes
``{competitionName, kernelOwner, kernelSlug, kernelVersion, submissionDescription, fileName}``.

Trigger config (``triggers/submitpublic.json``)::

    {"ref": "ozertuu/gga-agent-0-429", "version": 22, "message": "..."}
"""
from __future__ import annotations

import json
import sys
import time
import urllib.error
import urllib.request
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent))
import kaggle_common as K  # noqa: E402

ROOT = Path(__file__).resolve().parents[1]
BASE = "https://api.kaggle.com/v1"


def call(service: str, method: str, payload: dict, retries: int = 4) -> tuple[int, str]:
    url = f"{BASE}/{service}/{method}"
    data = json.dumps(payload).encode()
    delay = 8.0
    for attempt in range(retries + 1):
        req = urllib.request.Request(url, data=data, method="POST",
                                     headers={"Content-Type": "application/json",
                                              "Accept": "application/json", **K.auth_header()})
        try:
            with urllib.request.urlopen(req, timeout=300) as r:
                return r.status, r.read().decode("utf-8", "replace")
        except urllib.error.HTTPError as e:
            body = e.read().decode("utf-8", "replace")[:1200]
            print(f"  [{e.code}] {service}/{method} {body}", flush=True)
            if e.code in (429, 500, 502, 503, 504) and attempt < retries:
                time.sleep(delay)
                delay = min(delay * 2, 120)
                continue
            return e.code, body
        except Exception as e:  # noqa: BLE001
            print(f"  [err] {service}/{method} {e}", flush=True)
            if attempt < retries:
                time.sleep(delay)
                delay = min(delay * 2, 120)
                continue
            return -1, str(e)
    return -1, "exhausted"


def list_submissions() -> list[dict]:
    status, body = call("competitions.CompetitionApiService", "ListSubmissions",
                        {"competitionName": K.COMPETITION})
    if status != 200:
        return []
    try:
        d = json.loads(body)
    except Exception:  # noqa: BLE001
        return []
    return d.get("submissions") or []


def known_version(ref: str) -> int | None:
    meta = ROOT / "top10" / "a" / ref.replace("/", "__") / "meta.json"
    if meta.exists():
        try:
            v = json.loads(meta.read_text()).get("version")
            if v:
                return int(v)
        except Exception:  # noqa: BLE001
            pass
    return None


def main() -> int:
    cfg = {}
    tp = ROOT / "triggers" / "submitpublic.json"
    if tp.exists():
        try:
            cfg = json.loads(tp.read_text())
        except Exception:  # noqa: BLE001
            cfg = {}
    ref = cfg.get("ref") or "ozertuu/gga-agent-0-429"
    owner, _, slug = ref.partition("/")
    version = cfg.get("version") or known_version(ref)
    message = cfg.get("message") or f"{slug} v{version}"
    print(f"submitting {ref} v{version}: {message}")
    if not version:
        print("no version resolved")
        return 1
    payload = {
        "competitionName": K.COMPETITION,
        "kernelOwner": owner,
        "kernelSlug": slug,
        "kernelVersion": int(version),
        "submissionDescription": message[:500],
        "fileName": "submission.parquet",
    }
    wait_min = float(cfg.get("wait_minutes") or 0)
    deadline = time.time() + wait_min * 60
    while True:
        status, body = call("competitions.CompetitionApiService", "CreateCodeSubmission", payload)
        print("status", status, body[:400], flush=True)
        if status == 200 or "pending submissions" not in body or time.time() > deadline:
            break
        print("  slot busy; sleeping 120s", flush=True)
        time.sleep(120)
    subs = list_submissions()
    print(f"\n{len(subs)} submissions on this team:")
    for s in subs[:12]:
        print("  ", s.get("ref"), s.get("date"), str(s.get("status")),
              "public=", repr(s.get("publicScore")), s.get("url"))
    (ROOT / "submissions").mkdir(exist_ok=True)
    stamp = time.strftime("%Y%m%d-%H%M%S")
    (ROOT / "submissions" / f"{stamp}-public.json").write_text(json.dumps(
        {"ref": ref, "version": version, "message": message, "payload": payload,
         "status": status, "body": body[:2000], "submissions": subs[:20]}, indent=1))
    return 0 if status == 200 else 1


if __name__ == "__main__":
    raise SystemExit(main())
