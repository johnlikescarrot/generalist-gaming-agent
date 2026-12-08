#!/usr/bin/env python3
"""Resolve the authenticated Kaggle username, with long backoff for the
aggressive rate limiting on this token.

Prints the username on the final stdout line. Exits non-zero if unresolved.
"""
from __future__ import annotations

import json
import os
import sys
import time
import urllib.error
import urllib.request

API = "https://www.kaggle.com/api/v1"
TOKEN = os.environ.get("KAGGLE_API_TOKEN", "").strip()
TRIES = int(os.environ.get("RESOLVE_TRIES", "10"))
BASE = float(os.environ.get("RESOLVE_BASE", "45"))


def get(path: str, params: str = ""):
    url = API + path + (("?" + params) if params else "")
    req = urllib.request.Request(url, headers={
        "Accept": "application/json",
        "Authorization": f"Bearer {TOKEN}",
        "User-Agent": "kaggle-api",
    })
    with urllib.request.urlopen(req, timeout=90) as r:
        return json.loads(r.read().decode("utf-8", "replace"))


def rate_limited(exc: Exception) -> bool:
    return isinstance(exc, urllib.error.HTTPError) and exc.code == 429


def probe_all() -> list[str]:
    found: list[str] = []
    probes = [
        ("/kernels/list", "mine=true&pageSize=20"),
        ("/datasets/list", "mine=true&pageSize=20"),
        ("/kernels/list", "pageSize=20"),
    ]
    for path, params in probes:
        try:
            data = get(path, params)
        except Exception as exc:  # noqa: BLE001
            print(f"probe {path}?{params}: {exc}", file=sys.stderr)
            continue
        items = data if isinstance(data, list) else (data.get("kernels") or data.get("datasets") or [])
        print(f"probe {path}?{params}: {len(items)} items", file=sys.stderr)
        for it in items:
            if not isinstance(it, dict):
                continue
            for key in ("ref", "ownerName", "userName", "creatorName"):
                val = it.get(key)
                if isinstance(val, str) and val:
                    found.append(val.split("/")[0])
        if found:
            return found
    return found


def main() -> int:
    for attempt in range(TRIES):
        found = probe_all()
        if found:
            from collections import Counter
            user = Counter(found).most_common(1)[0][0]
            print(f"resolved from {sorted(set(found))}", file=sys.stderr)
            print(user)
            return 0
        wait = BASE * min(attempt + 1, 6)
        print(f"attempt {attempt + 1}/{TRIES} unresolved; sleeping {wait:.0f}s", file=sys.stderr)
        time.sleep(wait)
    print("UNRESOLVED", file=sys.stderr)
    return 1


if __name__ == "__main__":
    sys.exit(main())
