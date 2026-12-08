#!/usr/bin/env python3
"""One careful probe pass: competition entry state, kernel APIs, output/log endpoints.

Kaggle throttles this token hard (HTTP 429), so every call is retried with long
backoff and results are written incrementally to collection/probe3.txt.
"""
import json
import os
import subprocess
import time
import urllib.error
import urllib.request
from pathlib import Path

TOKEN = os.environ.get("KAGGLE_API_TOKEN", "").strip()
API = "https://www.kaggle.com/api/v1"
COMP = "generalist-gaming-agent"
OUT = Path("collection")
OUT.mkdir(exist_ok=True)
LOG = OUT / "probe3.txt"
buf = []


def emit(s):
    buf.append(s)
    LOG.write_text("\n".join(buf))
    print(s[:1200], flush=True)


def get(path, tries=8, base=8):
    for i in range(tries):
        req = urllib.request.Request(API + path, headers={"Accept": "application/json"})
        if TOKEN:
            req.add_header("Authorization", f"Bearer {TOKEN}")
        try:
            with urllib.request.urlopen(req, timeout=90) as r:
                return r.status, r.read()
        except urllib.error.HTTPError as e:
            body = e.read()[:800]
            if e.code in (429, 500, 502, 503, 504):
                time.sleep(min(90, base * (2 ** i)))
                continue
            return e.code, body
        except Exception as e:
            time.sleep(3)
            return -1, repr(e).encode()
    return 429, b"exhausted retries"


def show(path, limit=1200):
    s, b = get(path)
    try:
        txt = json.dumps(json.loads(b.decode("utf-8", "replace")), indent=1)[:limit]
    except Exception:
        txt = b.decode("utf-8", "replace")[:limit]
    emit(f"### GET {path}\nstatus={s}\n{txt}\n")
    return s, txt


# 1. is the account entered in the competition?
s, txt = show(f"/competitions/list?search={COMP}", 3000)
emit("competitions/list search done")

# 2. my submissions
show(f"/competitions/submissions/list/{COMP}", 2000)

# 3. kernel pull structure: which keys are present
s, b = get("/kernels/pull/ozertuu/gga-agent-0-429")
try:
    j = json.loads(b.decode("utf-8", "replace"))
    emit("### pull keys: " + json.dumps(sorted(j.keys())))
    blob = j.get("blob") or {}
    emit("### blob keys: " + json.dumps(sorted(blob.keys())))
    for k, v in blob.items():
        if k == "sourceNullable":
            continue
        emit(f"   {k} = {str(v)[:300]}")
except Exception as e:
    emit(f"### pull parse error {e}: {b[:400]!r}")

# 4. output-file endpoints
for path in ("/kernels/output/ozertuu/gga-agent-0-429",
             "/kernels/output/ozertuu/gga-agent-0-429/22",
             "/kernels/files/ozertuu/gga-agent-0-429",
             "/kernels/log/ozertuu/gga-agent-0-429"):
    s, txt = show(path, 800)

# 5. my kernels (is anything already pushed?)
show("/kernels/list?mine=true&page=1&page_size=20", 2500)

emit("PROBE DONE")
