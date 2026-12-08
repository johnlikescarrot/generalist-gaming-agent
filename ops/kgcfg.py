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

def session() -> requests.Session:
    s = requests.Session()
    s.headers.update(UA)
    s.headers["Authorization"] = f"Bearer {TOKEN}"
    return s

def call(method, path, params=None, json_body=None, timeout=180, retries=3):
    url = path if path.startswith("http") else BASE + path
    last = None
    for attempt in range(retries):
        try:
            r = session().request(method, url, params=params, json=json_body, timeout=timeout)
            return r
        except Exception as e:
            last = e
            print(f"  [retry {attempt}] {type(e).__name__}: {e}", flush=True)
            time.sleep(3 * (attempt + 1))
    raise RuntimeError(f"network failure: {last}")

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
