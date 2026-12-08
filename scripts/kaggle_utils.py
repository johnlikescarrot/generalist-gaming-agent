"""Shared, credential-safe Kaggle API helpers.

The API token is read only from the environment.  Nothing in this module writes
credentials to disk or prints them.
"""
from __future__ import annotations

import hashlib
import html
import json
import os
import re
import time
from datetime import datetime, timezone
from pathlib import Path
from typing import Any, Iterable

import requests

COMPETITION = "generalist-gaming-agent"
CODE_URL = (
    "https://www.kaggle.com/competitions/generalist-gaming-agent/code"
    "?competitionId=165501&sortBy=scoreDescending"
    "&excludeNonAccessedDatasources=true"
)


class KaggleAuthError(RuntimeError):
    """Raised when the workflow has not been given a Kaggle credential."""


def require_token() -> str:
    token = os.environ.get("KAGGLE_API_TOKEN", "").strip()
    if not token:
        raise KaggleAuthError(
            "KAGGLE_API_TOKEN is missing. Add it as a GitHub Actions repository "
            "secret, then dispatch the workflow again. Never put the token in "
            "a tracked file or workflow input."
        )
    return token


def make_api():
    """Authenticate the official client and return it."""
    require_token()
    from kaggle.api.kaggle_api_extended import KaggleApi

    api = KaggleApi()
    api.authenticate()
    return api


def utc_now() -> str:
    return datetime.now(timezone.utc).isoformat()


def write_json(path: Path, value: Any) -> None:
    path.parent.mkdir(parents=True, exist_ok=True)
    tmp = path.with_suffix(path.suffix + ".tmp")
    tmp.write_text(json.dumps(value, indent=2, ensure_ascii=False) + "\n", encoding="utf-8")
    tmp.replace(path)


def read_json(path: Path, default: Any = None) -> Any:
    if not path.exists():
        return default
    return json.loads(path.read_text(encoding="utf-8"))


def safe_ref(ref: str) -> str:
    """Validate an owner/slug reference before using it in a path."""
    if not re.fullmatch(r"[A-Za-z0-9_.-]+/[A-Za-z0-9_.-]+", ref):
        raise ValueError(f"Unsafe Kaggle kernel reference: {ref!r}")
    if any(part in {".", ".."} for part in ref.split("/")):
        raise ValueError(f"Unsafe Kaggle kernel reference: {ref!r}")
    return ref


def sha256_file(path: Path, chunk_size: int = 1024 * 1024) -> str:
    digest = hashlib.sha256()
    with path.open("rb") as handle:
        for chunk in iter(lambda: handle.read(chunk_size), b""):
            digest.update(chunk)
    return digest.hexdigest()


def file_inventory(root: Path) -> list[dict[str, Any]]:
    rows: list[dict[str, Any]] = []
    if not root.exists():
        return rows
    for path in sorted(item for item in root.rglob("*") if item.is_file()):
        rows.append(
            {
                "path": path.relative_to(root).as_posix(),
                "bytes": path.stat().st_size,
                "sha256": sha256_file(path),
            }
        )
    return rows


def _clean_page_text(raw: str) -> str:
    text = re.sub(r"<script\b[^>]*>.*?</script>", " ", raw, flags=re.I | re.S)
    text = re.sub(r"<style\b[^>]*>.*?</style>", " ", text, flags=re.I | re.S)
    text = re.sub(r"<[^>]+>", " ", text)
    return re.sub(r"\s+", " ", html.unescape(text))


def fetch_public_score(ref: str, session: requests.Session | None = None) -> dict[str, Any]:
    """Best-effort public score/version lookup.

    Kaggle's official list endpoint supplies score ordering but its current SDK
    metadata model does not expose the numeric score.  The public notebook page
    does, so we scrape only that public metadata.  Failure is non-fatal: the
    server-side ordering remains authoritative.
    """
    own_session = session is None
    session = session or requests.Session()
    try:
        response = session.get(
            f"https://www.kaggle.com/code/{safe_ref(ref)}",
            timeout=45,
            headers={"User-Agent": "generalist-gaming-agent-research/1.0"},
        )
        response.raise_for_status()
        raw = response.text
        text = _clean_page_text(raw)
        score = None
        version = None
        script_version_id = None

        match = re.search(r"Best Score\s+(?:\[\s*)?([0-9]+(?:\.[0-9]+)?)", text, re.I)
        if match:
            score = float(match.group(1))
        match = re.search(r"Best Score.*?\bV\s*(\d+)\b", text, re.I)
        if match:
            version = int(match.group(1))
        match = re.search(r"scriptVersionId\s*=\s*(\d+)", raw)
        if match:
            script_version_id = int(match.group(1))
        return {
            "score": score,
            "best_version": version,
            "script_version_id": script_version_id,
            "source": f"https://www.kaggle.com/code/{ref}",
        }
    except Exception as exc:  # metadata enrichment must not lose the source archive
        return {"score": None, "best_version": None, "script_version_id": None, "error": str(exc)}
    finally:
        if own_session:
            session.close()


def retry_call(func, attempts: int = 5, base_delay: float = 2.0, **kwargs):
    """Retry transient API failures, including Kaggle's rate limiting.

    A ``Retry-After`` header is honored when available.  Failed calls are
    spaced out so a runner's repeated probes do not look like a scrape.
    """
    last: Exception | None = None
    for attempt in range(attempts):
        try:
            return func(**kwargs)
        except Exception as exc:
            last = exc
            if attempt + 1 >= attempts:
                break
            response = getattr(exc, "response", None)
            delay = base_delay * (2**attempt)
            if response is not None:
                retry_after = response.headers.get("Retry-After")
                if retry_after:
                    try:
                        delay = max(delay, float(retry_after))
                    except ValueError:
                        pass
                if response.status_code not in {408, 409, 425, 429} and response.status_code < 500:
                    break
            time.sleep(delay)
    assert last is not None
    raise last


def source_list(api, kernel: str, page_size: int = 200) -> list[dict[str, Any]]:
    """List notebook input/output files with pagination and safe names."""
    rows: list[dict[str, Any]] = []
    token = None
    while True:
        response = retry_call(
            api.kernels_list_files,
            kernel=kernel,
            page_token=token,
            page_size=page_size,
        )
        for item in response.files or []:
            name = item.name or ""
            if name:
                rows.append({"name": name, "bytes": int(item.size or 0)})
        token = response.next_page_token
        if not token:
            return rows


def data_sources(metadata: Any) -> dict[str, list[str]]:
    """Normalize the four input-source lists from Kaggle kernel metadata."""
    result: dict[str, list[str]] = {}
    for field in (
        "competition_data_sources",
        "dataset_data_sources",
        "model_data_sources",
        "kernel_data_sources",
    ):
        value = getattr(metadata, field, None) or []
        if isinstance(value, str):
            value = [value]
        result[field] = [str(item) for item in value]
    return result
