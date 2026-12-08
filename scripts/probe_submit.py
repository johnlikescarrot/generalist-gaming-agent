#!/usr/bin/env python3
"""Diagnose a code-competition submission failure by printing the raw HTTP body.

Kaggle's CLI swallows the reason behind a bad request; this script surfaces it.
Also reports the competition's rule-acceptance state and the kernel's status,
which are the two most common causes of CreateCodeSubmission 400s.
"""
from __future__ import annotations

import json
import os
import sys
import time
import urllib.error
import urllib.parse
import urllib.request

API = "https://www.kaggle.com/api/v1"
COMPETITION = "generalist-gaming-agent"
TOKEN = os.environ.get("KAGGLE_API_TOKEN", "").strip()


def req(method: str, path: str, params: dict | None = None, form: dict | None = None,
        timeout: int = 90) -> tuple[int, str]:
    url = API + path
    if params:
        url += "?" + urllib.parse.urlencode(params)
    data = None
    headers = {"Accept": "application/json", "Authorization": f"Bearer {TOKEN}",
               "User-Agent": "kaggle-api"}
    if form is not None:
        data = urllib.parse.urlencode(form).encode()
        headers["Content-Type"] = "application/x-www-form-urlencoded"
    r = urllib.request.Request(url, data=data, headers=headers, method=method)
    try:
        with urllib.request.urlopen(r, timeout=timeout) as resp:
            return resp.status, resp.read().decode("utf-8", "replace")
    except urllib.error.HTTPError as exc:
        return exc.code, exc.read().decode("utf-8", "replace")
    except Exception as exc:  # noqa: BLE001
        return -1, repr(exc)


def backoff(method, path, **kw):
    for i in range(8):
        code, body = req(method, path, **kw)
        if code != 429:
            return code, body
        wait = 30 * (1.5 ** i)
        print(f"  429 on {path}; sleeping {wait:.0f}s", flush=True)
        time.sleep(wait)
    return code, body


def main() -> int:
    kid = sys.argv[1] if len(sys.argv) > 1 else ""
    version = int(sys.argv[2]) if len(sys.argv) > 2 else 1
    user, _, slug = kid.partition("/")

    print("=== competition view ===", flush=True)
    code, body = backoff("GET", f"/competitions/view/{COMPETITION}")
    print(code, body[:2000], flush=True)

    print("=== user ===", flush=True)
    code, body = backoff("GET", "/kernels/list", params={"user": user, "pageSize": 50})
    print(code, body[:1500], flush=True)

    print("=== kernel output files ===", flush=True)
    code, body = backoff("GET", f"/kernels/output/{kid}")
    print(code, body[:1500], flush=True)

    print("=== try CreateCodeSubmission (form) ===", flush=True)
    form = {"competitionName": COMPETITION, "kernelRef": kid, "kernelVersionNumber": str(version),
            "fileName": "submission.parquet", "submissionDescription": "probe"}
    code, body = backoff("POST", "/competitions/submissions/submit", form=form)
    print(code, body[:3000], flush=True)

    print("=== try newest-style endpoint ===", flush=True)
    code, body = backoff("POST", f"/competitions/submissions/submit/{COMPETITION}",
                         form={"kernelRef": kid, "kernelVersionNumber": str(version),
                               "fileName": "submission.parquet",
                               "submissionDescription": "probe2"})
    print(code, body[:3000], flush=True)

    print("=== submissions list ===", flush=True)
    code, body = backoff("GET", f"/competitions/submissions/list/{COMPETITION}")
    print(code, body[:2500], flush=True)

    print("=== all public kernels for this competition (top scores + versions) ===", flush=True)
    code, body = backoff("GET", "/kernels/list", params={"competition": COMPETITION,
                                                         "sortBy": "scoreDescending",
                                                         "pageSize": 40})
    try:
        items = json.loads(body)
    except Exception:  # noqa: BLE001
        items = []
    for it in items if isinstance(items, list) else []:
        ref = it.get("ref") or ""
        ver = it.get("currentVersionNumber") or it.get("versionNumber")
        total = it.get("totalVotes")
        print(f"  {ref} votes={total} version={ver} last={it.get('lastRunTime')}", flush=True)
    print("=== our kernels ===", flush=True)
    code, body = backoff("GET", "/kernels/list", params={"user": user, "pageSize": 60})
    try:
        mine = json.loads(body)
    except Exception:  # noqa: BLE001
        mine = []
    for it in mine if isinstance(mine, list) else []:
        print(f"  {it.get('ref')} version={it.get('currentVersionNumber')} "
              f"last={it.get('lastRunTime')} title={it.get('title')}", flush=True)
    return 0


if __name__ == "__main__":
    sys.exit(main())
