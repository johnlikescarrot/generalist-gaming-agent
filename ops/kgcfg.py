"""Shared config/helpers for GGA Kaggle operations (run inside GitHub Actions)."""
from __future__ import annotations
import json, os, re, time
from pathlib import Path
import requests

ROOT = Path(__file__).resolve().parent.parent
COMP = "generalist-gaming-agent"
BASE = "https://www.kaggle.com/api/v1"
UA = {"User-Agent": "gga-agent/1.0"}
TOKEN = os.environ.get("KAGGLE_API_TOKEN", "").strip() or "KGAT_085c61579a428621ece4c36b896b0c94"

_SESS = None

def session() -> requests.Session:
    global _SESS
    if _SESS is None:
        s = requests.Session()
        s.headers.update(UA)
        s.headers["Authorization"] = f"Bearer {TOKEN}"
        _SESS = s
    return _SESS


def call(method, path, params=None, json_body=None, timeout=180, retries=6):
    """HTTP call with exponential backoff on transport errors and 429/5xx."""
    url = path if path.startswith("http") else BASE + path
    last = None
    for attempt in range(retries):
        try:
            r = session().request(method, url, params=params, json=json_body, timeout=timeout)
            if r.status_code in (429, 500, 502, 503, 504) and attempt < retries - 1:
                wait = min(90, 5 * (2 ** attempt))
                print(f"  [{r.status_code}] backoff {wait}s (attempt {attempt})", flush=True)
                time.sleep(wait)
                continue
            return r
        except Exception as e:
            last = e
            wait = min(60, 4 * (attempt + 1))
            print(f"  [net {attempt}] {type(e).__name__}: {e}; sleep {wait}s", flush=True)
            time.sleep(wait)
    if last:
        raise RuntimeError(f"network failure: {last}")
    return r

def jget(method, path, **kw):
    r = call(method, path, **kw)
    try:
        return r.json()
    except Exception:
        return {"_status": r.status_code, "_text": r.text[:2000]}

def kaggle_cli(args, timeout=3600):
    import subprocess
    p = subprocess.run(["kaggle"] + args, capture_output=True, text=True, timeout=timeout)
    return p.returncode, (p.stdout or "") + (p.stderr or "")


def run_sh(args, timeout=3600):
    import subprocess
    p = subprocess.run(args, capture_output=True, text=True, timeout=timeout)
    return p.returncode, (p.stdout or "") + (p.stderr or "")
