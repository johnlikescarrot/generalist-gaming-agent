#!/usr/bin/env python3
"""Minimal, dependency-light Kaggle API client used inside GitHub Actions.

Auth: KAGGLE_API_TOKEN holds a KGAT_ bearer token.
Also writes ~/.kaggle/kaggle.json so the official CLI works.
"""
from __future__ import annotations

import json
import os
import pathlib
import time
import urllib.error
import urllib.parse
import urllib.request

API = "https://www.kaggle.com/api/v1/"
INTERNAL = "https://www.kaggle.com/api/i/"
COMP = "generalist-gaming-agent"
COMP_ID = 165501


def token() -> str:
    tok = os.environ.get("KAGGLE_API_TOKEN", "")
    if not tok:
        raise SystemExit("KAGGLE_API_TOKEN not set")
    return tok


def setup_cli_auth() -> str:
    tok = token()
    d = pathlib.Path.home() / ".kaggle"
    d.mkdir(parents=True, exist_ok=True)
    (d / "kaggle.json").write_text(json.dumps({"username": "kaggleuser", "key": tok}))
    os.chmod(d / "kaggle.json", 0o600)
    os.environ.setdefault("KAGGLE_USERNAME", "kaggleuser")
    os.environ.setdefault("KAGGLE_KEY", tok)
    return tok


def headers() -> dict[str, str]:
    return {
        "Authorization": f"Bearer {token()}",
        "User-Agent": "kaggle-api/1.7.4",
        "Content-Type": "application/json",
    }


def request(url: str, data: bytes | None = None, method: str | None = None,
            retries: int = 4) -> tuple[int, bytes]:
    last = (-1, b"")
    for attempt in range(retries):
        req = urllib.request.Request(
            url, headers=headers(), data=data,
            method=method or ("POST" if data is not None else "GET"))
        try:
            with urllib.request.urlopen(req, timeout=180) as r:
                return r.status, r.read()
        except urllib.error.HTTPError as e:
            body = e.read()
            last = (e.code, body)
            if e.code in (429, 500, 502, 503, 504):
                time.sleep(2 ** attempt * 2)
                continue
            return last
        except Exception as e:  # noqa: BLE001
            last = (-1, str(e).encode())
            time.sleep(2 ** attempt)
    return last


def api_get(path: str, params: dict | None = None) -> tuple[int, bytes]:
    url = API + path
    if params:
        url += "?" + urllib.parse.urlencode(params)
    return request(url)


def api_post(path: str, payload: dict) -> tuple[int, bytes]:
    return request(API + path, json.dumps(payload).encode(), "POST")


def internal_post(path: str, payload: dict) -> tuple[int, bytes]:
    return request(INTERNAL + path, json.dumps(payload).encode(), "POST")


def jget(body: bytes, default=None):
    try:
        return json.loads(body)
    except Exception:  # noqa: BLE001
        return default


# ---------------------------------------------------------------- list kernels
def list_kernels(page_size: int = 30) -> list[dict]:
    """Return competition kernels sorted by score (desc) with scores if available."""
    st, body = internal_post("kernels.KernelsService/ListKernels", {
        "competitionId": COMP_ID, "sortBy": "SCORE_DESC", "pageSize": page_size,
    })
    d = jget(body, {}) if st == 200 else {}
    ks = d.get("kernels") or []
    if ks:
        return ks

    # v1 endpoint (no scores) as a fallback ordering
    st, body = api_get("kernels/list", {"competition": COMP, "sortBy": "scoreDescending",
                                        "pageSize": page_size, "page": 1})
    return jget(body, []) or []


def pull_kernel(ref: str) -> tuple[int, dict]:
    owner, slug = ref.split("/", 1)
    st, body = api_get("kernels/pull", {"userName": owner, "kernelSlug": slug})
    return st, (jget(body, {}) or {})


# ------------------------------------------------------------------- commands
def cmd_recon() -> int:
    setup_cli_auth()
    print("token prefix:", token()[:5], "len:", len(token()))
    checks = [
        ("competitions/list", lambda: api_get("competitions/list", {"search": "generalist"})),
        ("competitions/view", lambda: api_get("competitions/view/" + COMP)),
        ("kernels/list", lambda: api_get("kernels/list", {"competition": COMP, "pageSize": 3})),
        ("ListKernels(internal)", lambda: internal_post(
            "kernels.KernelsService/ListKernels",
            {"competitionId": COMP_ID, "sortBy": "SCORE_DESC", "pageSize": 5})),
        ("submissions/list", lambda: api_get(f"competitions/submissions/list/{COMP}")),
        ("kernels/output", lambda: api_get("kernels/output", {"userName": "kindasomethin",
                                                              "kernelSlug": "gga-0-415-thinking-coach-fast-actor-turn-mode"})),
    ]
    for name, fn in checks:
        st, body = fn()
        print(f"\n### {name} -> {st} ({len(body)}B)")
        print(body[:900].decode("utf-8", "replace"))
    return 0


def cmd_list() -> int:
    setup_cli_auth()
    ks = list_kernels(30)
    print(f"n={len(ks)}")
    rows = []
    for i, k in enumerate(ks):
        ref = k.get("ref") or f"{k.get('author')}/{k.get('slug')}"
        rows.append({
            "rank": i + 1, "ref": ref, "title": k.get("title"),
            "score": k.get("score"), "votes": k.get("totalVotes") or k.get("voteCount"),
            "lastRun": k.get("lastRunTime") or k.get("lastRunTimeNullable"),
        })
        print(json.dumps(rows[-1]))
    pathlib.Path("harvest").mkdir(exist_ok=True)
    pathlib.Path("harvest/kernels.json").write_text(json.dumps(rows, indent=1))
    return 0


def cmd_probe_submit() -> int:
    setup_cli_auth()
    # Can we push a private kernel and submit it? Use a trivial kernel.
    st, body = api_get("kernels/list", {"user": "kaggleuser", "pageSize": 3})
    print("my kernels:", st, body[:400].decode("utf-8", "replace"))
    st, body = api_get(f"competitions/submissions/list/{COMP}")
    print("submissions:", st, body[:1000].decode("utf-8", "replace"))
    return 0


def cmd_status() -> int:
    setup_cli_auth()
    st, body = api_get(f"competitions/submissions/list/{COMP}")
    print("submissions:", st)
    print(json.dumps(jget(body, body.decode("utf-8", "replace")), indent=1)[:3000])
    return 0


def main() -> int:
    import sys
    cmd = sys.argv[1] if len(sys.argv) > 1 else "recon"
    fn = {
        "recon": cmd_recon, "list": cmd_list, "probe_submit": cmd_probe_submit,
        "status": cmd_status,
    }.get(cmd)
    if fn is None:
        print("unknown command", cmd)
        return 2
    return fn()


if __name__ == "__main__":
    raise SystemExit(main())
