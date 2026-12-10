"""Kaggle authentication for CI without the SDK's interactive token introspection.

The official SDK's ``authenticate()`` calls an OAuth introspection endpoint.
Some hosted runners can reach the Kaggle REST API but not that endpoint.  We
resolve the username through the proven ``www.kaggle.com/api/v1`` route, then
inject the already-issued KGAT token directly into the SDK client.  No
credential is printed or written to disk.
"""
from __future__ import annotations

import json
import os
import re
from pathlib import Path
from typing import Any

import requests

from kaggle_utils import KaggleAuthError, require_token, retry_call


def _request_json(session: requests.Session, path: str, params: dict[str, Any] | None = None, *, timeout: int = 20) -> Any:
    def call():
        response = session.get(f"{API_BASE}{path}", params=params, timeout=timeout)
        response.raise_for_status()
        return response.json()

    return retry_call(call, attempts=3, base_delay=1.0)

API_BASE = "https://www.kaggle.com/api/v1"


def probe_username(token: str | None = None, session: requests.Session | None = None) -> str:
    token = token or require_token()
    own_session = session is None
    session = session or requests.Session()
    session.headers.update({"Authorization": f"Bearer {token}", "User-Agent": "gga-actions/1.0"})
    try:
        data = _request_json(session, "/kernels/list", {"mine": "true", "page": 1, "page_size": 1})
        items = data if isinstance(data, list) else data.get("kernels") or data.get("items") or []
        for item in items:
            ref = item.get("ref") or ""
            match = re.match(r"^([A-Za-z0-9_.-]+)/", ref)
            if match:
                return match.group(1)
        # Fallback for accounts with no public/visible kernel refs.
        for path in ("/users/account", "/user/account", "/account"):
            try:
                account = _request_json(session, path)
                text = str(account)
                match = re.search(r"[\"']?(?:userName|username|user_name)[\"']?\s*:\s*[\"']([^\"']+)[\"']", text)
                if match:
                    return match.group(1)
            except Exception:
                continue
        raise KaggleAuthError("Could not resolve the Kaggle username from the API token")
    finally:
        if own_session:
            session.close()


def _username_from_repo_files() -> str:
    """Read the known account name from committed, credential-free state files."""
    for candidate in (".gga/username.txt", "research/account.txt", "intel/me.json"):
        path = Path(candidate)
        if not path.is_file():
            continue
        try:
            text = path.read_text(encoding="utf-8")
        except OSError:
            continue
        if path.suffix == ".json":
            try:
                value = json.loads(text).get("username") or ""
            except Exception:
                value = ""
        else:
            match = re.search(r"(?:username|user)\s*[:=]\s*([A-Za-z0-9_.-]+)", text)
            value = match.group(1) if match else text.strip().splitlines()[0].strip() if text.strip() else ""
        value = (value or "").strip()
        if re.fullmatch(r"[A-Za-z0-9_.-]+", value or ""):
            return value
    return ""


def resolve_username(token: str, *, discover: bool = True) -> str:
    """Resolve the Kaggle account name without ever printing the credential.

    Order: ``KAGGLE_USERNAME`` env -> API probe -> committed state files.  A
    kernel push needs ``owner/slug``; an empty owner produces an opaque
    "Kernel must be specified in the form ..." error, so fail loudly instead.
    """
    username = os.environ.get("KAGGLE_USERNAME", "").strip()
    if username:
        return username
    if discover:
        try:
            username = probe_username(token)
        except Exception as exc:
            print(f"Username probe skipped: {sanitize_error(exc, token)}", flush=True)
    if not username:
        username = _username_from_repo_files()
        if username:
            print(f"Username resolved from committed state: {username}", flush=True)
    return (username or "").strip()


def manual_api(username: str | None = None, token: str | None = None, *, discover_username: bool = True):
    """Return an authenticated official SDK client without calling authenticate().

    ``probe_username`` is best-effort: authenticated SDK calls already carry
    the token, so a rate-limited public profile probe must not block them.
    """
    token = token or require_token()
    username = (username or "").strip() or resolve_username(token, discover=discover_username)
    if not username:
        raise KaggleAuthError(
            "Could not resolve the Kaggle username (needed for owner/slug kernel refs). "
            "Set the KAGGLE_USERNAME repository secret or commit .gga/username.txt."
        )
    from kaggle.api.kaggle_api_extended import KaggleApi

    api = KaggleApi()
    api.config_values[api.CONFIG_NAME_USER] = username
    api.config_values[api.CONFIG_NAME_TOKEN] = token
    return api, username


def sanitize_error(exc: Exception, token: str | None = None) -> str:
    text = f"{type(exc).__name__}: {exc}"
    secret = token or os.environ.get("KAGGLE_API_TOKEN", "")
    if secret:
        text = text.replace(secret, "[REDACTED]")
    return text
