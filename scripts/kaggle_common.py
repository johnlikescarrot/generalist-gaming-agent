"""Shared Kaggle helpers for the GGA pipeline (runs inside GitHub Actions).

Auth is taken from the KAGGLE_API_TOKEN environment variable (KGAT_... token).
The kaggle SDK (>=2.x) introspects that token to discover the username.
"""
from __future__ import annotations

import json
import os
import sys
import time
from typing import Any

COMPETITION = "generalist-gaming-agent"

# Token is injected by the workflow from repository secrets; a local fallback
# keeps the scripts usable for manual runs.
_FALLBACK_TOKEN = os.environ.get("GGA_KAGGLE_TOKEN", "")


def token() -> str:
    tok = os.environ.get("KAGGLE_API_TOKEN") or _FALLBACK_TOKEN
    if not tok:
        raise SystemExit("KAGGLE_API_TOKEN is not set")
    return tok.strip()


def api():
    """Return an authenticated KaggleApi instance."""
    os.environ.setdefault("KAGGLE_API_TOKEN", token())
    from kaggle.api.kaggle_api_extended import KaggleApi

    a = KaggleApi()
    a.authenticate()
    return a


def username() -> str:
    try:
        return api().get_config_value("username") or ""
    except Exception:  # pragma: no cover - best effort
        return ""


def rest(path: str, method: str = "GET", body: Any = None, timeout: int = 120):
    """Raw REST call against www.kaggle.com/api/v1 with bearer auth."""
    import requests

    url = path if path.startswith("http") else f"https://www.kaggle.com/api/v1/{path.lstrip('/')}"
    headers = {"Authorization": f"Bearer {token()}", "Content-Type": "application/json"}
    for attempt in range(4):
        try:
            r = requests.request(method, url, headers=headers, json=body, timeout=timeout)
            if r.status_code in (429, 500, 502, 503, 504):
                time.sleep(2 + 3 * attempt)
                continue
            return r
        except Exception:
            time.sleep(2 + 3 * attempt)
    raise SystemExit(f"request failed after retries: {url}")


def list_kernels(page_size: int = 100, sort_by: str = "scoreDescending",
                 competition: str = COMPETITION, extra: str = "") -> list[dict]:
    """Return kernel metadata dicts for a competition, sorted as requested."""
    q = f"kernels/list?competition={competition}&sortBy={sort_by}&pageSize={page_size}{extra}"
    r = rest(q)
    if r.status_code != 200:
        raise SystemExit(f"kernels/list failed: {r.status_code} {r.text[:300]}")
    data = r.json()
    if isinstance(data, dict):
        data = data.get("kernels", [])
    return data


def log(msg: str) -> None:
    print(msg, flush=True)


def write_json(path: str, obj: Any) -> None:
    os.makedirs(os.path.dirname(path) or ".", exist_ok=True)
    with open(path, "w", encoding="utf-8") as f:
        json.dump(obj, f, indent=2, ensure_ascii=False)


def eprint(*a):
    print(*a, file=sys.stderr, flush=True)
