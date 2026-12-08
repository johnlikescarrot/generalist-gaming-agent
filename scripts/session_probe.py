#!/usr/bin/env python3
"""Report Kaggle GPU session quota and any running sessions (diagnostics)."""
import json, os, sys
sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.abspath(__file__))))
from scripts.kaggle_common import api, log as _log, rest

OUT = os.path.join(os.path.dirname(os.path.dirname(os.path.abspath(__file__))), "research", "runs")
os.makedirs(OUT, exist_ok=True)
_P = open(os.path.join(OUT, "session_probe.txt"), "w", encoding="utf-8")


def log(msg):
    _log(msg)
    _P.write(str(msg) + "\n")
    _P.flush()

k = api()
try:
    q = k.quota_view()
    log(f"gpu quota: {q.gpu_quota}")
    log(f"tpu quota: {q.tpu_quota}")
except Exception as e:
    log(f"quota_view failed: {e}")

for path in ("kernels/list?group=profile&pageSize=50",):
    r = rest(path)
    log(f"{path} -> {r.status_code}")
    if r.status_code == 200:
        for item in (r.json() or [])[:30]:
            if isinstance(item, dict):
                log(f"  {item.get('ref')}  run={item.get('lastRunTime')}  v={item.get('currentVersionNumber')}")

r = rest("competitions/submissions/list/generalist-gaming-agent")
log(f"submissions -> {r.status_code}")
if r.status_code == 200:
    for s in r.json()[:10]:
        log(f"  {s.get('date')} {s.get('status')} score={s.get('publicScore')} {s.get('description','')[:50]} error={s.get('errorDescription','')[:80]}")
