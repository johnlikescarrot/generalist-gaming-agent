#!/usr/bin/env python3
"""Kaggle REST client + task runner for the Generalist Gaming Agent competition.

Runs inside GitHub Actions (the Arena sandbox cannot reach kaggle.com).
Auth: KAGGLE_API_TOKEN env var, else ops/kaggle_token.b64 (base64 of the KGAT_ token).

Tasks
  doctor     : auth check, competition metadata, files, leaderboard, submissions, kernel list
  download   : pull the top-N scoring kernels (source + metadata + output file list)
  probe      : probe submission endpoints to discover what the API allows
  notebook   : build the high-performance notebook file from entries/ (delegates to build.py)
  submit     : push+run a notebook version and submit it to the competition
  all        : doctor + download
"""
from __future__ import annotations

import base64
import json
import os
import re
import sys
import time
from pathlib import Path

import requests

ROOT = Path(__file__).resolve().parent.parent
COMP = "generalist-gaming-agent"
BASE = "https://www.kaggle.com/api/v1"
UA = {"User-Agent": "gga-agent/1.0"}


def token() -> str:
    t = os.environ.get("KAGGLE_API_TOKEN", "").strip()
    if t:
        return t
    p = ROOT / "ops" / "kaggle_token.b64"
    if p.exists():
        return base64.b64decode(p.read_text().strip()).decode().strip()
    raise SystemExit("no kaggle token available")


TOKEN = None


def s() -> requests.Session:
    global TOKEN
    TOKEN = TOKEN or token()
    sess = requests.Session()
    sess.headers.update(UA)
    sess.headers["Authorization"] = f"Bearer {TOKEN}"
    return sess


def call(method: str, path: str, *, params=None, json_body=None, files=None, raw=False, timeout=120):
    url = path if path.startswith("http") else BASE + path
    for attempt in range(3):
        try:
            r = s().request(method, url, params=params, json=json_body, files=files, timeout=timeout)
            break
        except Exception as e:  # transient TLS reset from the egress proxy
            print(f"  [retry {attempt}] {type(e).__name__}: {e}")
            time.sleep(3 * (attempt + 1))
    else:
        return None, "network-failure"
    if raw:
        return r, None
    try:
        return r.json(), None
    except Exception:
        return {"_text": r.text[:2000], "_status": r.status_code}, None


def brief(obj, n=400):
    t = json.dumps(obj, default=str) if not isinstance(obj, str) else obj
    return t[:n]


# --------------------------------------------------------------------------- doctor
def doctor() -> dict:
    out = {}
    r = call("GET", "/competitions/list", params={"search": COMP, "pageSize": 5})
    out["competitions_list"] = brief(r[0] if r else r, 800)

    for ep in ["/competitions/view/" + COMP, "/competitions/list"]:
        pass
    meta = call("GET", f"/competitions/view/{COMP}")
    out["view_status"] = (meta[0] or {}).get("_status", 200)
    out["view"] = brief(meta[0], 600)

    files = call("GET", f"/competitions/files/{COMP}", params={"pageSize": 20, "pageToken": ""})
    out["files"] = brief(files[0], 1200)

    lb = call("GET", f"/competitions/{COMP}/leaderboard/view")
    out["leaderboard"] = brief(lb[0], 800)

    subs = call("GET", f"/competitions/{COMP}/submissions")
    out["submissions"] = brief(subs[0], 800)

    k = call("GET", "/kernels/list", params={"competition": COMP, "sortBy": "scoreDescending", "pageSize": 50})
    if isinstance(k[0], dict) and isinstance(k[0].get("kernels", k[0]), (list,)):
        pass
    kk = k[0]
    if isinstance(kk, dict) and "kernels" in kk:
        kk = kk["kernels"]
    out["kernels_count"] = len(kk) if isinstance(kk, list) else kk
    if isinstance(kk, list):
        out["kernels"] = [
            {
                "ref": x.get("ref"),
                "title": x.get("title"),
                "score": x.get("totalVotes"),
                "lastRunTime": x.get("lastRunTime"),
                "language": x.get("language"),
            }
            for x in kk[:50]
        ]
    return out


# --------------------------------------------------------------------------- download
def kernel_list_top(n: int = 10) -> list[dict]:
    """Top-n kernels of the competition ordered by public score (desc)."""
    got, seen = [], set()
    for page in range(1, 8):
        k = call("GET", "/kernels/list", params={
            "competition": COMP, "sortBy": "scoreDescending", "pageSize": 50, "page": page})
        data = k[0]
        if isinstance(data, dict) and "kernels" in data:
            data = data["kernels"]
        if not isinstance(data, list) or not data:
            break
        for x in data:
            ref = x.get("ref")
            if ref and ref not in seen:
                seen.add(ref)
                got.append(x)
        if len(got) >= n:
            break
    return got[:n]


def kernel_score(x: dict) -> float:
    for key in ("publicScore", "bestPublicScore", "score", "totalVotes"):
        v = x.get(key)
        if isinstance(v, (int, float)):
            return float(v)
    return -1.0


def pull_kernel(ref: str, dest: Path) -> dict:
    user, slug = ref.split("/", 1)
    j, _ = call("GET", "/kernels/pull", params={"userName": user, "kernelSlug": slug})
    info = {"ref": ref}
    if not isinstance(j, dict) or "blob" not in j:
        info["error"] = brief(j, 300)
        return info
    dest.mkdir(parents=True, exist_ok=True)
    src = j["blob"].get("source") or j["blob"].get("script") or ""
    (dest / "notebook.py").write_text(src)
    (dest / "pull_meta.json").write_text(json.dumps(j, indent=1, default=str)[:400000])
    md = j.get("metadata", {}) or {}
    info.update({
        "title": md.get("title"),
        "lang": j["blob"].get("language"),
        "score": j.get("publicScore") or md.get("publicScore"),
        "lastRun": j.get("lastRunTime"),
        "votes": j.get("totalVotes"),
        "lines": src.count("\n"),
        "chars": len(src),
    })
    return info


# --------------------------------------------------------------------------- probe
def probe() -> dict:
    """Discover which submission endpoints exist / are permitted."""
    res = {}
    checks = [
        ("GET", f"/competitions/{COMP}/submissions", None),
        ("GET", "/competitions/list", {"search": COMP}),
        ("GET", "/kernels/list", {"user": "me", "pageSize": 5}),
    ]
    for m, p, params in checks:
        r, _ = call(m, p, params=params, raw=True)
        res[f"{m} {p}"] = getattr(r, "status_code", "ERR")
        res[f"{m} {p} body"] = (getattr(r, "text", "") or "")[:200]
    return res


# --------------------------------------------------------------------------- main
def main() -> None:
    task = sys.argv[1] if len(sys.argv) > 1 else "doctor"
    (ROOT / "reports").mkdir(exist_ok=True)

    if task in ("doctor", "all"):
        d = doctor()
        (ROOT / "reports" / "doctor.json").write_text(json.dumps(d, indent=1, default=str))
        print(json.dumps(d, indent=1, default=str)[:8000])

    if task in ("download", "all"):
        n = int(os.environ.get("TOP_N", "10"))
        tops = kernel_list_top(n)
        print(f"found {len(tops)} kernels")
        index = []
        for i, x in enumerate(tops, 1):
            ref = x.get("ref")
            if not ref:
                continue
            slug = re.sub(r"[^A-Za-z0-9_.-]+", "-", ref.replace("/", "__"))
            dest = ROOT / "entries" / f"{i:02d}_{slug}"
            info = pull_kernel(ref, dest)
            info["rank"] = i
            info["list_score"] = kernel_score(x)
            index.append(info)
            print(i, ref, info.get("score"), info.get("lines"), info.get("error", ""))
        (ROOT / "entries" / "index.json").write_text(json.dumps(index, indent=1, default=str))

    if task == "probe":
        p = probe()
        (ROOT / "reports" / "probe.json").write_text(json.dumps(p, indent=1, default=str))
        print(json.dumps(p, indent=1)[:4000])

    if task == "notebook":
        os.system(f"{sys.executable} {ROOT/'ops'/'build.py'}")

    if task == "submit":
        os.system(f"{sys.executable} {ROOT/'ops'/'submit.py'} {os.environ.get('SUBMIT_VERSION','0')} "
                  f"'{os.environ.get('SUBMIT_MSG','auto')}'")


if __name__ == "__main__":
    main()
