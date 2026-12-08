#!/usr/bin/env python3
"""Push / run / submit a kernel directory to Kaggle via the v1 API.

  python3 scripts/kernel_ops.py whoami
  python3 scripts/kernel_ops.py push  <dir>            # create/update kernel -> new version
  python3 scripts/kernel_ops.py status <owner/slug> [version]
  python3 scripts/kernel_ops.py submit <owner/slug> <version> [message]
  python3 scripts/kernel_ops.py subs
"""
from __future__ import annotations

import json
import os
import pathlib
import sys
import time
import urllib.error
import urllib.parse
import urllib.request

API = "https://www.kaggle.com/api/v1/"
COMP = "generalist-gaming-agent"


def tok() -> str:
    t = os.environ.get("KAGGLE_API_TOKEN", "")
    if not t:
        raise SystemExit("KAGGLE_API_TOKEN missing")
    return t


def req(url: str, data: bytes | None = None, method: str | None = None,
        ctype: str | None = None, retries: int = 4):
    h = {"Authorization": f"Bearer {tok()}", "User-Agent": "kaggle-api/1.7.4"}
    if ctype:
        h["Content-Type"] = ctype
    last = (-1, b"")
    for a in range(retries):
        r = urllib.request.Request(url, headers=h, data=data,
                                   method=method or ("POST" if data else "GET"))
        try:
            with urllib.request.urlopen(r, timeout=300) as resp:
                return resp.status, resp.read()
        except urllib.error.HTTPError as e:
            last = (e.code, e.read())
            if e.code in (429, 500, 502, 503, 504):
                time.sleep(4 * 2 ** a)
                continue
            return last
        except Exception as e:  # noqa: BLE001
            last = (-1, str(e).encode())
            time.sleep(2 ** a)
    return last


def js(b, d=None):
    try:
        return json.loads(b)
    except Exception:  # noqa: BLE001
        return d


def whoami() -> str | None:
    st, body = req(API + "users/me")
    d = js(body, {}) if st == 200 else {}
    u = (d or {}).get("username") or (d or {}).get("userName")
    print("users/me ->", st, u)
    if not u:
        # fall back to the kernel list of the token owner
        for name in ("kaggleuser",):
            st2, b2 = req(API + f"kernels/list?user={name}&pageSize=1")
            if st2 == 200:
                u = name
                break
    return u


def push(kdir: pathlib.Path, username: str) -> tuple[int, dict]:
    meta = json.loads((kdir / "kernel-metadata.json").read_text())
    meta["id"] = f"{username.split('/')[-1]}/{meta['id'].split('/')[-1]}"
    files = []
    for p in sorted(kdir.rglob("*")):
        if p.is_file() and p.name != "kernel-metadata.json":
            files.append({"name": str(p.relative_to(kdir)),
                          "data": p.read_bytes().decode("utf-8", "replace")})
    payload = json.dumps({"metadata": meta, "files": files}).encode()
    (kdir / "_push_payload.json").write_text(json.dumps({"meta": meta,
                                                          "n_files": len(files)}))
    st, body = req(API + "kernels/push?convertToJson=true", payload, "POST",
                   ctype="application/json")
    print("push ->", st, body[:600].decode("utf-8", "replace"))
    return st, js(body, {}) or {}


def status(ref: str, version: int | None = None) -> dict:
    owner, slug = ref.split("/", 1)
    params = {"userName": owner, "kernelSlug": slug}
    if version:
        params["kernelVersionNumber"] = version
    st, body = req(API + "kernels/status?" + urllib.parse.urlencode(params))
    d = js(body, {}) or {}
    print("status ->", st, json.dumps(d)[:400])
    return d


def submit(ref: str, version: int, message: str = "A65 Cognita") -> tuple[int, dict]:
    payload = {"competitionDataSources": [{"competitionId": 165501}],
               "kernelDataSource": f"{ref}/{version}",
               "submissionMessage": message,
               "competitionId": 165501}
    st, body = req(API + f"competitions/submissions/submit/165501", json.dumps(payload).encode(),
                   "POST", ctype="application/json")
    print("submit ->", st, body[:800].decode("utf-8", "replace"))
    return st, js(body, {}) or {}


def subs() -> None:
    st, body = req(API + f"competitions/submissions/list/{COMP}")
    print("submissions ->", st)
    print(json.dumps(js(body, body.decode("utf-8", "replace")), indent=1)[:4000])


def main() -> int:
    cmd = sys.argv[1] if len(sys.argv) > 1 else "whoami"
    if cmd == "whoami":
        print("username:", whoami())
        return 0
    if cmd == "push":
        u = whoami() or "kaggleuser"
        if not u:
            print("cannot resolve username")
            return 2
        st, d = push(pathlib.Path(sys.argv[2]), u)
        return 0 if st in (200, 201) else 1
    if cmd == "status":
        status(sys.argv[2], int(sys.argv[3]) if len(sys.argv) > 3 else None)
        return 0
    if cmd == "submit":
        ref = sys.argv[2]
        ver = sys.argv[3] if len(sys.argv) > 3 else "latest"
        if str(ver) == "latest":
            owner = ref.split("/")[0]
            slug = ref.split("/")[-1]
            st, body = req(API + f"kernels/list?user={owner}&pageSize=100")
            best = 1
            for k in (js(body, []) or []):
                if isinstance(k, dict) and str(k.get("ref", "")).endswith(slug):
                    best = max(best, int(k.get("currentVersionNumber") or 1))
            ver = best
            print("resolved latest version:", ver)
        st, d = submit(ref, int(ver), sys.argv[4] if len(sys.argv) > 4 else "A65 Cognita")
        return 0 if st in (200, 201) else 1
    if cmd == "subs":
        subs()
        return 0
    print(__doc__)
    return 2


if __name__ == "__main__":
    raise SystemExit(main())
