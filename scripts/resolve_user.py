#!/usr/bin/env python3
"""Resolve the authenticated Kaggle username and print it on the last stdout line."""
from __future__ import annotations

import json
import os
import sys
import urllib.request

API = "https://www.kaggle.com/api/v1"
TOKEN = os.environ.get("KAGGLE_API_TOKEN", "").strip()


def get(path: str, params: str = ""):
    url = API + path + (("?" + params) if params else "")
    req = urllib.request.Request(url, headers={
        "Accept": "application/json",
        "Authorization": f"Bearer {TOKEN}",
        "User-Agent": "kaggle-api",
    })
    with urllib.request.urlopen(req, timeout=60) as r:
        return json.loads(r.read().decode("utf-8", "replace"))


def main() -> int:
    candidates: list[str] = []
    probes = [
        ("/kernels/list", "mine=true&pageSize=10"),
        ("/kernels/list", "pageSize=10"),
        ("/datasets/list", "mine=true&pageSize=5"),
        ("/competitions/list", "pageSize=1"),
    ]
    for path, params in probes:
        try:
            data = get(path, params)
        except Exception as exc:  # noqa: BLE001
            print(f"probe {path}?{params} failed: {exc}", file=sys.stderr)
            continue
        items = data if isinstance(data, list) else (data.get("kernels") or data.get("datasets") or [])
        print(f"probe {path}?{params}: {len(items)} items", file=sys.stderr)
        for it in items:
            for key in ("ref", "ownerName", "userName", "author", "creatorName"):
                val = it.get(key) if isinstance(it, dict) else None
                if isinstance(val, str) and val:
                    candidates.append(val.split("/")[0])
        print(json.dumps(items[:1])[:600], file=sys.stderr)
        if candidates:
            break

    # Also try the CLI, which prints "Next Page Token" + refs for --mine
    if not candidates:
        import subprocess
        p = subprocess.run(["kaggle", "kernels", "list", "--mine", "--page-size", "5", "--csv"],
                           capture_output=True, text=True)
        print(p.stdout[:1000], p.stderr[:500], file=sys.stderr)
        for line in p.stdout.splitlines()[1:]:
            ref = line.split(",")[0].strip()
            if "/" in ref:
                candidates.append(ref.split("/")[0])

    if not candidates:
        print("UNRESOLVED", file=sys.stderr)
        return 1
    # most common wins
    from collections import Counter
    user = Counter(candidates).most_common(1)[0][0]
    print(user)
    return 0


if __name__ == "__main__":
    sys.exit(main())
