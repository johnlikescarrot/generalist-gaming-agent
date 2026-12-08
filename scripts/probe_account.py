#!/usr/bin/env python3
"""Probe account/competition/dataset/model permissions needed to push+submit."""
import json
import os
import urllib.error
import urllib.request

TOKEN = os.environ.get("KAGGLE_API_TOKEN", "").strip()
API = "https://www.kaggle.com/api/v1"


def get(path):
    req = urllib.request.Request(API + path, headers={"Accept": "application/json"})
    req.add_header("Authorization", f"Bearer {TOKEN}")
    try:
        with urllib.request.urlopen(req, timeout=60) as r:
            return r.status, r.read()[:1500].decode("utf-8", "replace")
    except urllib.error.HTTPError as e:
        return e.code, e.read()[:600].decode("utf-8", "replace")
    except Exception as e:
        return -1, repr(e)


paths = [
    "/competitions/list?search=generalist-gaming-agent",
    "/competitions/list?competition=generalist-gaming-agent",
    "/competitions/submissions/list/generalist-gaming-agent",
    "/datasets/view/dfranzen/pennyroyal-v253",
    "/datasets/list?search=pennyroyal",
    "/models/dfranzen/intel-qwen3.8-flash-next-w4a16-autoround",
    "/kernels/list?mine=true&page=1&page_size=10",
    "/users/account",
]
out = []
for p in paths:
    s, b = get(p)
    out.append(f"### GET {p}\nstatus={s}\n{b}\n")
open("collection/probe2.txt", "w").write("\n".join(out))
print("\n".join(out)[:6000])
