#!/usr/bin/env python3
"""Minimal direct Kaggle REST client for GitHub Actions (bearer token auth).

The `kaggle` CLI wraps every call in retries that can hang for many minutes on a
429, which stalls the whole job. These helpers make one bounded HTTP attempt per
call so the pipeline can decide what to do next.

The kernels service lives on api.kaggle.com; legacy v1 paths live on www.kaggle.com.
"""
from __future__ import annotations

import json
import os
import time
import urllib.error
import urllib.parse
import urllib.request
from typing import Any

TOKEN = os.environ.get("KAGGLE_API_TOKEN", "").strip()
KERNELS_BASE = "https://api.kaggle.com/v1"
LEGACY_BASE = "https://www.kaggle.com/api/v1"


class RateLimited(RuntimeError):
    pass


def _multipart(fields: dict) -> tuple[bytes, str]:
    """Kaggle's submission endpoints (ApiCreateSubmissionRequest &
    ApiCreateCodeSubmissionRequest) are declared as form requests, so a JSON body is
    rejected with 'requires an output FileName'."""
    boundary = "----gga" + os.urandom(8).hex()
    out = bytearray()
    for key, value in fields.items():
        if value is None:
            continue
        out += f"--{boundary}\r\n".encode()
        out += f'Content-Disposition: form-data; name="{key}"\r\n\r\n'.encode()
        out += f"{value}\r\n".encode()
    out += f"--{boundary}--\r\n".encode()
    return bytes(out), f"multipart/form-data; boundary={boundary}"


def request(url: str, body: dict | None = None, method: str | None = None,
            timeout: int = 60, tries: int = 1, sleep_s: int = 15,
            form: dict | None = None) -> Any:
    """One bounded call (or `tries` attempts) returning parsed JSON or text."""
    data = None
    headers = {"Authorization": f"Bearer {TOKEN}", "Accept": "application/json"}
    if form is not None:
        data, content_type = _multipart(form)
        headers["Content-Type"] = content_type
    elif body is not None:
        data = json.dumps(body).encode()
        headers["Content-Type"] = "application/json"
    last = None
    for attempt in range(tries):
        req = urllib.request.Request(url, data=data, headers=headers, method=method or ("POST" if data else "GET"))
        try:
            with urllib.request.urlopen(req, timeout=timeout) as r:
                raw = r.read().decode("utf-8", "replace")
                return json.loads(raw) if raw.strip().startswith(("{", "[")) else raw
        except urllib.error.HTTPError as e:
            detail = e.read().decode("utf-8", "replace")[:400]
            if e.code == 429:
                last = RateLimited(f"429 {url} {detail}")
                if attempt + 1 < tries:
                    time.sleep(sleep_s * (attempt + 1))
                    continue
                raise last
            raise RuntimeError(f"HTTP {e.code} {url} {detail}") from None
    raise last  # pragma: no cover


def get_kernel(owner: str, slug: str, version: str | None = None) -> dict:
    q = {"userName": owner, "kernelSlug": slug}
    if version:
        q["versionLabel"] = version if str(version).startswith("Version") else f"Version {version}"
    return request(f"{KERNELS_BASE}/kernels.KernelsApiService/GetKernel?{urllib.parse.urlencode(q)}", timeout=60)


def get_kernel_status(owner: str, slug: str, version: int | None = None) -> dict:
    """Session status of a notebook. Legacy v1 path on www.kaggle.com (the api.kaggle.com
    gRPC-style path returns the HTML app shell for this method)."""
    q = {"userName": owner, "kernelSlug": slug}
    if version:
        q["versionLabel"] = f"Version {version}"
    return request(f"{LEGACY_BASE}/kernels/status?{urllib.parse.urlencode(q)}", timeout=60, tries=2)


def list_kernel_output(owner: str, slug: str, version: int | None = None, page_size: int = 100) -> dict:
    q = {"userName": owner, "kernelSlug": slug, "pageSize": page_size}
    if version:
        q["versionLabel"] = f"Version {version}"
    return request(f"{KERNELS_BASE}/kernels.KernelsApiService/ListKernelSessionOutput?{urllib.parse.urlencode(q)}",
                   timeout=120, tries=2)


def create_code_submission(competition: str, owner: str, slug: str, version: int, message: str,
                           file_name: str = "submission.parquet") -> dict:
    body = {
        "fileName": file_name,
        "competitionName": competition,
        "kernelOwner": owner,
        "kernelSlug": slug,
        "kernelVersion": int(version),
        "submissionDescription": message,
    }
    form = {
        "competitionName": competition,
        "kernelOwner": owner,
        "kernelSlug": slug,
        "kernelVersion": str(int(version)),
        "fileName": file_name,
        "submissionDescription": message,
    }
    return request(f"{LEGACY_BASE}/competitions/submissions/submit-notebook/{competition}",
                   form=form, timeout=120)


def list_submissions(competition: str, page_size: int = 50) -> list[dict]:
    """The service wraps the list in {"submissions": [...]} on recent builds."""
    out = request(f"{LEGACY_BASE}/competitions/submissions/list/{competition}?pageSize={page_size}",
                  timeout=60, tries=2)
    if isinstance(out, dict):
        for key in ("submissions", "items", "data"):
            if isinstance(out.get(key), list):
                return out[key]
        return []
    return out if isinstance(out, list) else []


def list_data_files(competition: str) -> list[dict]:
    out = request(f"{LEGACY_BASE}/competitions/data/list/{competition}", timeout=60)
    if isinstance(out, dict):
        for key in ("files", "datasetFiles", "items"):
            if isinstance(out.get(key), list):
                return out[key]
        return []
    return out if isinstance(out, list) else []


def leaderboard_view(competition: str, group: str = "all", page_size: int = 20) -> list[dict]:
    q = urllib.parse.urlencode({"pageSize": page_size})
    out = request(f"{LEGACY_BASE}/competitions/{competition}/leaderboard/view?{q}", timeout=60)
    if isinstance(out, dict):
        for key in ("submissions", "entries", "rows"):
            if isinstance(out.get(key), list):
                return out[key]
        return [out]
    return out if isinstance(out, list) else []


def download_output_file(url: str, dest: str, timeout: int = 300) -> str:
    """Fetch a pre-signed output URL (no auth header: it is a signed blob URL)."""
    with urllib.request.urlopen(urllib.request.Request(url), timeout=timeout) as r, open(dest, "wb") as fh:
        while chunk := r.read(1 << 20):
            fh.write(chunk)
    return dest


if __name__ == "__main__":  # tiny manual probe: python scripts/kaggle_api.py owner slug
    import sys
    o, s = sys.argv[1], sys.argv[2]
    print(json.dumps(get_kernel_status(o, s), indent=2)[:2000])
