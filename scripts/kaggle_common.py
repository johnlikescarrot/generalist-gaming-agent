"""Shared helpers for Kaggle-facing scripts (executed inside GitHub Actions).

Token resolution order (matches kagglesdk behaviour):
  1. env KAGGLE_API_TOKEN (raw token or path to a file containing it)
  2. ~/.kaggle/access_token  (written by the workflow from secret/input)
"""
from __future__ import annotations

import json
import os
import pathlib
import shutil
import sys

COMPETITION = "generalist-gaming-agent"
COMPETITION_ID = 165501
NOTEBOOK_DIR = pathlib.Path("notebook")
SCORES_DIR = pathlib.Path("scores")


def resolve_token(required: bool = True) -> str | None:
    tok = (os.environ.get("KAGGLE_API_TOKEN") or "").strip()
    if tok:
        p = pathlib.Path(tok)
        if p.exists():
            inner = p.read_text().strip()
            if inner:
                return inner
        return tok
    for cand in (
        pathlib.Path.home() / ".kaggle" / "access_token",
        pathlib.Path.home() / ".kaggle" / "access_token.txt",
    ):
        if cand.exists():
            inner = cand.read_text().strip()
            if inner:
                return inner
    if required:
        sys.exit("ERROR: no Kaggle token available (env KAGGLE_API_TOKEN or ~/.kaggle/access_token)")
    return None


def install_token_file(tok: str | None) -> None:
    if not tok:
        return
    d = pathlib.Path.home() / ".kaggle"
    d.mkdir(parents=True, exist_ok=True)
    p = d / "access_token"
    p.write_text(tok.strip() + "\n")
    p.chmod(0o600)


def api():
    from kaggle.api.kaggle_api_extended import KaggleApi

    a = KaggleApi()
    a.authenticate()
    return a


# ------------------------------------------------------------------ resilience

def is_transient(e: BaseException) -> bool:
    text = f"{type(e).__name__}: {e}".lower()
    return any(
        t in text
        for t in (
            "429",
            "too many requests",
            "rate limit",
            "502",
            "503",
            "504",
            "remotedisconnected",
            "connection reset",
            "temporarily unavailable",
            "timeout",
            "timed out",
        )
    )


def retry(fn, attempts: int = 6, base: int = 20, cap: int = 240, label: str = ""):
    """Run fn() retrying with capped exponential backoff on transient errors
    (Kaggle rate-limits this shared token heavily under concurrent runs)."""
    import random
    import time

    last = None
    for i in range(attempts):
        try:
            return fn()
        except SystemExit:
            raise
        except Exception as e:  # noqa: BLE001
            last = e
            if not is_transient(e) or i == attempts - 1:
                raise
            delay = min(cap, base * (2 ** i)) + random.randint(0, 10)
            print(f"transient error ({type(e).__name__}: {str(e)[:160]}); "
                  f"backoff {delay}s ({i + 1}/{attempts}){(' ' + label) if label else ''}",
                  flush=True)
            time.sleep(delay)
    raise last  # pragma: no cover


INTEL_ME = pathlib.Path("intel/me.json")


def cache_username(user: str) -> None:
    if not user:
        return
    try:
        INTEL_ME.parent.mkdir(parents=True, exist_ok=True)
        INTEL_ME.write_text(json.dumps({
            "username": user,
            "source": "runtime",
            "fetched_at": now_iso(),
        }, indent=2) + "\n")
    except Exception:
        pass


def username_from_ref(ref: str) -> str | None:
    if ref and "/" in ref:
        owner = ref.split("/", 1)[0].strip()
        return owner or None
    return None


def kernel_owner_from_meta(src_dir: str | pathlib.Path = NOTEBOOK_DIR) -> str | None:
    try:
        meta = json.loads((pathlib.Path(src_dir) / "kernel-metadata.json").read_text())
        kid = str(meta.get("id", ""))
        if "/" in kid:
            return kid.split("/", 1)[0]
    except Exception:
        pass
    return None


def whoami(a=None) -> str | None:
    """Best-effort authenticated Kaggle username. NEVER exits.

    Order: env KAGGLE_USERNAME -> intel/me.json -> my kernels -> my submissions
    -> raw API probes (with backoff). Returns None when undetermined.
    """
    env_user = (os.environ.get("KAGGLE_USERNAME") or "").strip()
    if env_user:
        cache_username(env_user)
        return env_user
    try:
        if INTEL_ME.exists():
            cached = json.loads(INTEL_ME.read_text()).get("username")
            if cached:
                return str(cached)
    except Exception:
        pass
    if a is None:
        try:
            a = api()
        except Exception:
            return None
    # author of one of my kernels
    try:
        ks = retry(lambda: a.kernels_list(mine=True, page_size=5), attempts=4, label="kernels_list")
        for k in ks or []:
            if k is not None and getattr(k, "author", None):
                cache_username(k.author)
                return k.author
    except Exception:
        pass
    # submitted_by on an existing competition submission
    try:
        subs = retry(lambda: a.competition_submissions(COMPETITION, page_size=1), attempts=3, label="submissions")
        for s in subs or []:
            if s is not None and getattr(s, "submitted_by", None):
                cache_username(s.submitted_by)
                return s.submitted_by
    except Exception:
        pass
    # raw endpoints (best effort)
    tok = resolve_token(required=False)
    if tok:
        import requests

        candidates = [
            "/api/v1/users/account",
            "/api/v1/users/me",
            "/api/i/users.UserService/GetCurrentUser",
            "/api/v1/kernels/list?mine=true&page=1&page_size=1",
        ]
        for path in candidates:
            for attempt in range(3):
                try:
                    r = requests.get(
                        "https://www.kaggle.com" + path,
                        headers={"Authorization": f"Bearer {tok}"},
                        timeout=30,
                    )
                    if r.status_code == 429 and attempt < 2:
                        import time as _t

                        _t.sleep(20 * (attempt + 1))
                        continue
                    if not r.ok:
                        break
                    data = r.json()
                    found = None
                    if isinstance(data, dict):
                        for key in ("userName", "username", "user_name"):
                            if data.get(key):
                                found = str(data[key])
                                break
                        if not found:
                            for nest in ("user", "currentUser", "profile", "account"):
                                u = data.get(nest)
                                if isinstance(u, dict):
                                    for key in ("userName", "username", "user_name"):
                                        if u.get(key):
                                            found = str(u[key])
                                            break
                    if isinstance(data, list) and data and isinstance(data[0], dict):
                        for key in ("author", "userName", "username"):
                            if data[0].get(key):
                                found = str(data[0][key])
                                break
                    if found:
                        cache_username(found)
                        return found
                    break
                except Exception:
                    break
    return None


def kernel_dir_with_owner(src_dir: str | pathlib.Path, owner: str | None) -> pathlib.Path:
    """Copy a kernel folder to a temp location with the metadata id owned by `owner`.

    When owner is None the metadata id is left untouched (the server resolves
    the real owner from the API token; response.ref reveals it).
    """
    src = pathlib.Path(src_dir)
    dst = pathlib.Path("/tmp/kernel-push")
    if dst.exists():
        shutil.rmtree(dst)
    shutil.copytree(src, dst)
    if owner:
        meta_p = dst / "kernel-metadata.json"
        meta = json.loads(meta_p.read_text())
        kid = str(meta.get("id", ""))
        slug = kid.split("/", 1)[1] if "/" in kid else kid
        meta["id"] = f"{owner}/{slug}"
        meta.setdefault("title", slug)
        meta_p.write_text(json.dumps(meta, indent=2))
    return dst


def kernel_slug_from_meta(src_dir: str | pathlib.Path = NOTEBOOK_DIR) -> str:
    meta = json.loads((pathlib.Path(src_dir) / "kernel-metadata.json").read_text())
    kid = str(meta.get("id", ""))
    return kid.split("/", 1)[1] if "/" in kid else kid


# ---------------------------------------------------------------- score files

CSV_PATH = SCORES_DIR / "submissions.csv"
CSV_HEADER = [
    "ref",
    "submitted_at",
    "kernel",
    "kernel_version",
    "status",
    "public_score",
    "private_score",
    "message",
    "error",
    "first_seen",
    "last_checked",
]


def read_csv_rows() -> list[dict]:
    import csv

    if not CSV_PATH.exists():
        return []
    with CSV_PATH.open() as f:
        return list(csv.DictReader(f))


def write_csv_rows(rows: list[dict]) -> None:
    import csv

    CSV_PATH.parent.mkdir(parents=True, exist_ok=True)
    with CSV_PATH.open("w", newline="") as f:
        w = csv.DictWriter(f, fieldnames=CSV_HEADER, extrasaction="ignore")
        w.writeheader()
        for r in rows:
            w.writerow({k: r.get(k, "") for k in CSV_HEADER})


def now_iso() -> str:
    import datetime

    return datetime.datetime.utcnow().strftime("%Y-%m-%dT%H:%M:%SZ")
