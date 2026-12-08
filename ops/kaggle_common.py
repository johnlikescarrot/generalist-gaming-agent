#!/usr/bin/env python3
"""Shared Kaggle helpers for the Generalist Gaming Agent (165501) pipeline.

The Arena workspace sandbox cannot reach kaggle.com, so every script here runs
on a GitHub Actions runner (or on Kaggle itself). Authentication is resolved in
this order:
  1. $KAGGLE_API_TOKEN  (KGAT_... bearer token)
  2. $KAGGLE_USERNAME / $KAGGLE_KEY (legacy basic auth)
  3. ops/kaggle_token.b64 (checked-in, base64 of the bearer token)
"""
from __future__ import annotations

import base64
import io
import json
import os
import re
import subprocess
import sys
import time
import urllib.error
import urllib.parse
import urllib.request
import zipfile
from pathlib import Path

API = "https://www.kaggle.com/api/v1"
COMPETITION = "generalist-gaming-agent"
COMP_ID = 165501
ROOT = Path(__file__).resolve().parents[1]
TOKEN_FILE = ROOT / "ops" / "kaggle_token.b64"


def _read_token() -> str:
    tok = os.environ.get("KAGGLE_API_TOKEN", "").strip()
    if tok:
        return tok
    if TOKEN_FILE.exists():
        try:
            return base64.b64decode(TOKEN_FILE.read_text().strip()).decode().strip()
        except Exception:
            return ""
    return ""


TOKEN = _read_token()
USER = os.environ.get("KAGGLE_USERNAME", "").strip()
KEY = os.environ.get("KAGGLE_KEY", "").strip()


def have_auth() -> bool:
    return bool(TOKEN or (USER and KEY))


def auth_header() -> dict:
    if TOKEN:
        return {"Authorization": f"Bearer {TOKEN}"}
    if USER and KEY:
        raw = base64.b64encode(f"{USER}:{KEY}".encode()).decode()
        return {"Authorization": f"Basic {raw}"}
    return {}


RETRY_STATUS = {429, 500, 502, 503, 504}
_MAX_BACKOFF = float(os.environ.get("GGA_MAX_BACKOFF", "180"))


def api_get(path: str, params: dict | None = None, timeout: int = 180, retries: int = 6) -> bytes:
    """GET with exponential backoff on rate limits / transient errors."""
    url = API + path
    if params:
        url += "?" + urllib.parse.urlencode(params)
    delay = 5.0
    last = None
    for attempt in range(retries + 1):
        req = urllib.request.Request(url, headers={"Accept": "application/json", **auth_header()})
        try:
            with urllib.request.urlopen(req, timeout=timeout) as r:
                return r.read()
        except urllib.error.HTTPError as e:
            last = e
            if e.code not in RETRY_STATUS:
                raise
            body = ""
            try:
                body = e.read().decode("utf-8", "replace")[:300]
            except Exception:  # noqa: BLE001
                pass
            print(f"  [{e.code}] {path} attempt {attempt + 1}/{retries + 1}; "
                  f"sleep {delay:.0f}s {body}", flush=True)
            time.sleep(min(delay, _MAX_BACKOFF))
            delay *= 2
        except Exception as e:  # noqa: BLE001
            last = e
            print(f"  [err] {path} attempt {attempt + 1}: {e}; sleep {delay:.0f}s", flush=True)
            time.sleep(min(delay, _MAX_BACKOFF))
            delay *= 2
    raise last if isinstance(last, Exception) else RuntimeError(f"failed {path}")


def api_json(path: str, params: dict | None = None, timeout: int = 180):
    return json.loads(api_get(path, params, timeout).decode("utf-8", "replace"))


def api_post(path: str, payload: dict, timeout: int = 300) -> bytes:
    data = json.dumps(payload).encode()
    req = urllib.request.Request(
        API + path,
        data=data,
        headers={"Accept": "application/json", "Content-Type": "application/json", **auth_header()},
        method="POST",
    )
    with urllib.request.urlopen(req, timeout=timeout) as r:
        return r.read()


def run(cmd, timeout=600, cwd=None, quiet=False):
    if not quiet:
        print("+", " ".join(str(c) for c in cmd), flush=True)
    env = dict(os.environ)
    if TOKEN:
        env["KAGGLE_API_TOKEN"] = TOKEN
        env.setdefault("KAGGLE_USERNAME", USER or "")
        env.setdefault("KAGGLE_KEY", KEY or "")
    try:
        p = subprocess.run(
            [str(c) for c in cmd],
            capture_output=True,
            text=True,
            timeout=timeout,
            cwd=cwd,
            env=env,
            errors="replace",
        )
        out = (p.stdout or "") + (p.stderr or "")
        if not quiet:
            print((p.stdout or "")[-4000:])
            if p.stderr:
                print(p.stderr[-2000:], file=sys.stderr)
        return p.returncode, out
    except subprocess.TimeoutExpired as e:
        print(f"TIMEOUT {cmd}: {e}", file=sys.stderr)
        return 124, str(e)


def cached_kernels(path: Path) -> list[dict]:
    try:
        return json.loads(Path(path).read_text()).get("kernels", [])
    except Exception:  # noqa: BLE001
        return []


def list_kernels(page_size: int = 50, cache: Path | None = None) -> list[dict]:
    """Top-scoring public notebooks for the competition (cached on disk)."""
    if cache is not None:
        got = cached_kernels(cache)
        if got:
            print(f"using cached kernel list ({len(got)} items) from {cache}", flush=True)
            return got
    attempts = [
        ("/kernels/list", {"competition": COMPETITION, "sort_by": "scoreDescending",
                           "page": 1, "page_size": page_size}),
        ("/kernels/list", {"group": "competition", "competitionId": COMP_ID,
                           "sortBy": "scoreDescending", "pageSize": page_size}),
        ("/kernels/list", {"search": COMPETITION, "sort_by": "scoreDescending",
                           "page": 1, "page_size": page_size}),
    ]
    for path, params in attempts:
        try:
            data = api_json(path, params)
            items = data if isinstance(data, list) else (
                data.get("kernels") or data.get("items") or data.get("results") or [])
            if items:
                print(f"kernels/list ok via {params} -> {len(items)} items", flush=True)
                if cache is not None:
                    Path(cache).parent.mkdir(parents=True, exist_ok=True)
                    Path(cache).write_text(json.dumps({"kernels": items}, indent=1))
                return items
            print(f"kernels/list empty via {params}", file=sys.stderr)
        except Exception as e:  # noqa: BLE001
            print(f"kernels/list failed via {params}: {e}", file=sys.stderr)
    return []


def kernel_ref(item: dict) -> str:
    if item.get("ref"):
        return item["ref"]
    author = item.get("author") or item.get("userName") or item.get("owner") or "unknown"
    slug = item.get("slug") or re.sub(r"[^a-z0-9]+", "-",
                                      (item.get("title") or "kernel").lower()).strip("-")
    return f"{author}/{slug}"


def slug_of(ref: str) -> str:
    return ref.split("/", 1)[-1]


def author_of(ref: str) -> str:
    return ref.split("/", 1)[0]


def pull_kernel(ref: str, dest: Path) -> list[Path]:
    """Download notebook .ipynb + metadata. Returns notebook paths."""
    dest.mkdir(parents=True, exist_ok=True)
    run(["kaggle", "kernels", "pull", ref, "-p", str(dest), "-m"], timeout=600)
    ipynbs = sorted(dest.glob("*.ipynb"))
    if not ipynbs:
        try:
            raw = api_get(f"/kernels/pull/{ref}", timeout=300)
            with zipfile.ZipFile(io.BytesIO(raw)) as z:
                z.extractall(dest)
            ipynbs = sorted(dest.glob("*.ipynb"))
        except Exception as e:  # noqa: BLE001
            print(f"pull fallback failed for {ref}: {e}", file=sys.stderr)
    return ipynbs


def pull_output(ref: str, dest: Path, max_mb: float = 40.0) -> dict:
    dest.mkdir(parents=True, exist_ok=True)
    info: dict = {"ref": ref, "downloaded": [], "skipped_big": [], "errors": []}
    try:
        info["listing"] = api_json(f"/kernels/output/{ref}")
    except Exception as e:  # noqa: BLE001
        info["errors"].append(f"listing: {e}")
    run(["kaggle", "kernels", "output", ref, "-p", str(dest)], timeout=900)
    for f in sorted(dest.rglob("*")):
        if not f.is_file():
            continue
        mb = f.stat().st_size / 1e6
        rel = str(f.relative_to(dest))
        if mb > max_mb:
            info["skipped_big"].append({"file": rel, "mb": round(mb, 2)})
            try:
                f.unlink()
            except OSError:
                pass
        else:
            info["downloaded"].append({"file": rel, "mb": round(mb, 3)})
    return info


def pull_logs(ref: str, dest: Path) -> str:
    dest.mkdir(parents=True, exist_ok=True)
    rc, out = run(["kaggle", "kernels", "logs", ref], timeout=600)
    (dest / "execution.log").write_text(out or "", encoding="utf-8")
    return out or ""


def notebook_to_text(path: Path) -> str:
    try:
        nb = json.loads(path.read_text(encoding="utf-8", errors="replace"))
    except Exception:
        return path.read_text(encoding="utf-8", errors="replace")
    return nb_json_to_text(nb)


def nb_json_to_text(nb: dict) -> str:
    parts = []
    for i, cell in enumerate(nb.get("cells", [])):
        src = cell.get("source")
        if isinstance(src, list):
            src = "".join(src)
        parts.append(f"# --- cell {i} [{cell.get('cell_type')}] ---\n{src or ''}")
        for o in cell.get("outputs") or []:
            txt = o.get("text") or (o.get("data") or {}).get("text/plain")
            if isinstance(txt, list):
                txt = "".join(txt)
            if txt:
                parts.append(f"# >>> output cell {i}\n{str(txt)[:4000]}")
    return "\n".join(parts)


def num(x, default=0.0):
    try:
        return float(x)
    except (TypeError, ValueError):
        return default


def wait_seconds(s: float):
    time.sleep(s)
