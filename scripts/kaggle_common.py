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


def whoami(a) -> str:
    """Best-effort authenticated Kaggle username."""
    # 1) author of one of my kernels
    try:
        ks = a.kernels_list(mine=True, page_size=5) or []
        for k in ks:
            if k is not None and getattr(k, "author", None):
                return k.author
    except Exception:
        pass
    # 2) submitted_by on an existing competition submission
    try:
        subs = a.competition_submissions(COMPETITION, page_size=1) or []
        for s in subs:
            if s is not None and getattr(s, "submitted_by", None):
                return s.submitted_by
    except Exception:
        pass
    # 3) raw endpoints
    tok = resolve_token(required=False)
    if tok:
        import requests

        candidates = [
            ("GET", "/api/i/users.UserService/GetCurrentUser", None),
            ("GET", "/api/i/users.UserService/GetMyProfile", None),
            ("GET", "/api/v1/users/me", None),
            ("GET", "/api/v1/kernels/list?mine=true&page=1&pageSize=1", None),
        ]
        for method, path, body in candidates:
            try:
                r = requests.request(
                    method,
                    "https://www.kaggle.com" + path,
                    headers={"Authorization": f"Bearer {tok}"},
                    json=body,
                    timeout=30,
                )
                if not r.ok:
                    continue
                data = r.json()
                if isinstance(data, dict):
                    for key in ("userName", "username", "user_name", "slug"):
                        if data.get(key):
                            return str(data[key])
                    for nest in ("user", "currentUser", "profile"):
                        u = data.get(nest)
                        if isinstance(u, dict):
                            for key in ("userName", "username", "slug"):
                                if u.get(key):
                                    return str(u[key])
                if isinstance(data, list) and data and isinstance(data[0], dict):
                    for key in ("author", "userName", "username"):
                        if data[0].get(key):
                            return str(data[0][key])
            except Exception:
                continue
    sys.exit("ERROR: could not determine the authenticated Kaggle username")


def kernel_dir_with_owner(src_dir: str | pathlib.Path, owner: str) -> pathlib.Path:
    """Copy a kernel folder to a temp location with the metadata id owned by `owner`."""
    src = pathlib.Path(src_dir)
    dst = pathlib.Path("/tmp/kernel-push")
    if dst.exists():
        shutil.rmtree(dst)
    shutil.copytree(src, dst)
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
