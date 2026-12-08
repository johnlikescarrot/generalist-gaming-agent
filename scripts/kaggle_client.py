#!/usr/bin/env python3
"""Minimal Kaggle API client + helpers shared by the repo's CI scripts.

The Arena sandbox cannot reach kaggle.com, so every network operation happens
inside GitHub Actions. Credentials come from KAGGLE_API_TOKEN.
"""
from __future__ import annotations

import base64
import json
import os
import subprocess
import sys
import urllib.error
import urllib.parse
import urllib.request

API = "https://www.kaggle.com/api/v1"
USER_AGENT = "kaggle-api/collector"

TOKEN = os.environ.get("KAGGLE_API_TOKEN", "").strip()
USER = os.environ.get("KAGGLE_USERNAME", "").strip()
KEY = os.environ.get("KAGGLE_KEY", "").strip()


def _auth_header() -> str | None:
    if TOKEN:
        return f"Bearer {TOKEN}"
    if USER and KEY:
        raw = f"{USER}:{KEY}".encode()
        return "Basic " + base64.b64encode(raw).decode()
    return None


def api_raw(path: str, params: dict | None = None, timeout: int = 120) -> bytes:
    url = API + path
    if params:
        url += "?" + urllib.parse.urlencode(params)
    req = urllib.request.Request(url, headers={
        "Accept": "application/json",
        "User-Agent": USER_AGENT,
    })
    hdr = _auth_header()
    if hdr:
        req.add_header("Authorization", hdr)
    with urllib.request.urlopen(req, timeout=timeout) as resp:
        return resp.read()


def api_json(path: str, params: dict | None = None, timeout: int = 120):
    return json.loads(api_raw(path, params, timeout).decode("utf-8", "replace"))


def log(msg: str) -> None:
    print(msg, flush=True)


def run(cmd: list[str], timeout: int = 600, cwd: str | None = None) -> tuple[int, str]:
    log("+ " + " ".join(cmd))
    try:
        p = subprocess.run(cmd, capture_output=True, text=True, timeout=timeout, cwd=cwd)
    except subprocess.TimeoutExpired as exc:
        log(f"TIMEOUT after {timeout}s: {cmd}")
        return 124, str(exc)
    out = (p.stdout or "") + (p.stderr or "")
    log(out[-3000:] if out else "(no output)")
    return p.returncode, out


def write_json(path, obj, limit: int | None = None) -> None:
    text = json.dumps(obj, indent=2, default=str)
    if limit:
        text = text[:limit]
    path.parent.mkdir(parents=True, exist_ok=True)
    path.write_text(text, encoding="utf-8")


def main() -> int:
    """Bootstrap checks: auth identity + reachability."""
    for name, val in (("KAGGLE_API_TOKEN", TOKEN), ("KAGGLE_USERNAME", USER), ("KAGGLE_KEY", KEY)):
        log(f"{name}: {'present len=' + str(len(val)) if val else 'absent'}")
    try:
        who = api_json("/users/view/me")
        log("users/view/me -> " + json.dumps(who)[:500])
    except Exception as exc:
        log(f"users/view/me failed: {exc}")
    try:
        lst = api_json("/kernels/list", {
            "competition": "generalist-gaming-agent",
            "sortBy": "scoreDescending",
            "page": 1,
            "pageSize": 5,
        })
        log("kernels/list -> " + json.dumps(lst)[:800])
    except Exception as exc:
        log(f"kernels/list failed: {exc}")
    return 0


if __name__ == "__main__":
    sys.exit(main())
