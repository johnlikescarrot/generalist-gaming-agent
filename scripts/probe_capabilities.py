#!/usr/bin/env python3
"""Probe what the KAGGLE_API_TOKEN may do, and record it in the repository.

Kaggle's Python CLI reports auth failures as opaque 4xx errors, and its logs are
not downloadable from the development sandbox. This script talks to the public
REST API directly with the same token and writes a small report
(``reports/capabilities.md`` + ``.json``) that is committed by the workflow, so
the answer is visible in git.

It uses only the token's own permissions; nothing is uploaded except an optional
tiny throwaway kernel when ``--push-test`` is given.
"""
from __future__ import annotations

import json
import os
import sys
from pathlib import Path

import requests

API = "https://www.kaggle.com/api/v1"
COMPETITION = "generalist-gaming-agent"
ROOT = Path(__file__).resolve().parents[1]
OUT = ROOT / "reports"


def token() -> str:
    value = os.environ.get("KAGGLE_API_TOKEN", "").strip()
    if not value:
        raise SystemExit("KAGGLE_API_TOKEN is not set")
    return value


def session() -> requests.Session:
    s = requests.Session()
    s.headers.update({"Authorization": f"Bearer {token()}",
                      "User-Agent": "gga-capability-probe/1.0"})
    return s


def probe(s: requests.Session, method: str, path: str, **kwargs) -> dict:
    url = f"{API}{path}"
    try:
        r = s.request(method, url, timeout=60, **kwargs)
        body = r.text[:1500]
    except Exception as exc:  # noqa: BLE001
        return {"request": f"{method} {path}", "error": repr(exc)}
    return {"request": f"{method} {path}", "status": r.status_code,
            "content_type": r.headers.get("content-type"), "body": body}


def main() -> int:
    s = session()
    report = {"api": API, "probes": []}
    report["probes"].append(probe(s, "GET", "/kernels/list", params={"mine": "true", "pageSize": 5}))
    report["probes"].append(probe(s, "GET", "/competitions/list", params={"search": "generalist", "pageSize": 3}))
    report["probes"].append(probe(s, "GET", f"/competitions/submissions/list/{COMPETITION}", params={"pageSize": 5}))
    report["probes"].append(probe(s, "GET", f"/competitions/list/{COMPETITION}/leaderboard/view"))
    report["probes"].append(probe(s, "GET", "/datasets/list", params={"search": "pennyroyal-v253", "pageSize": 3}))

    if "--push-test" in sys.argv:
        # A trivially small notebook whose only purpose is to prove write access.
        nb = {"cells": [{"cell_type": "markdown", "metadata": {},
                         "source": ["capability probe - safe to delete"]}],
              "metadata": {"language_info": {"name": "python"}}, "nbformat": 4, "nbformat_minor": 5}
        meta = {"id": "<owner>/gga-capability-probe", "title": "gga capability probe",
                "code_file": "probe.ipynb", "language": "python", "kernel_type": "notebook",
                "is_private": True, "enable_gpu": False, "enable_internet": False,
                "competition_sources": [COMPETITION], "dataset_sources": [],
                "kernel_sources": [], "model_sources": []}
        files = {"file": ("probe.ipynb", json.dumps(nb).encode(), "application/json")}
        data = {"metadata": json.dumps(meta)}
        report["probes"].append(probe(s, "POST", "/kernels/push", files=files, data=data))

    OUT.mkdir(parents=True, exist_ok=True)
    (OUT / "capabilities.json").write_text(json.dumps(report, indent=2) + "\n", encoding="utf-8")
    lines = ["# Kaggle token capabilities", ""]
    for p in report["probes"]:
        lines.append(f"## `{p['request']}`")
        lines.append("")
        if "error" in p:
            lines.append(f"network error: `{p['error']}`")
        else:
            lines.append(f"status **{p['status']}**")
            lines.append("```")
            lines.append((p.get("body") or "")[:1200])
            lines.append("```")
        lines.append("")
    (OUT / "capabilities.md").write_text("\n".join(lines) + "\n", encoding="utf-8")
    for p in report["probes"]:
        print(p["request"], p.get("status", p.get("error")))
    return 0


if __name__ == "__main__":
    sys.exit(main())
