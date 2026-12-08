#!/usr/bin/env python3
"""Harvest the scored leaderboard entries (kernels) for GGA and download their sources.

Writes:
  harvest/index.json          - ordered list of entries with scores
  harvest/top10/<nn>__<ref>/  - kernel files for the top 10
  reports/summary.md gets a compact table via the workflow.
"""
from __future__ import annotations

import json
import os
import pathlib
import re
import subprocess
import sys

sys.path.insert(0, str(pathlib.Path(__file__).resolve().parent))
import kaggle_client as kc  # noqa: E402

TOP_N = int(os.environ.get("TOP_N", "10"))


def scored_entries() -> list[dict]:
    """Scored entries, best first.

    Primary: the public leaderboard JSON (kernelSourceIds order == score order).
    Secondary: v1 kernels/list (no scores) for title/author metadata.
    """
    st, body = kc.api_get(f"competitions/{kc.COMP}/leaderboard/view")
    print("leaderboard/view:", st, len(body))
    lb = kc.jget(body, {}) or {}
    submissions = lb.get("submissions") or []
    print("n submissions:", len(submissions))

    # metadata for every kernel in the competition
    meta: dict[str, dict] = {}
    for page in range(1, 8):
        st, body = kc.api_get("kernels/list", {
            "competition": kc.COMP, "sortBy": "dateCreated",
            "pageSize": 100, "page": page})
        ks = kc.jget(body, []) or []
        if not ks:
            break
        for k in ks:
            ref = k.get("ref") or f"{k.get('author')}/{k.get('slug')}"
            meta[ref] = k
        print(f"kernels/list page {page}: {len(ks)} (total {len(meta)})")
        if len(ks) < 100:
            break

    # score order comes from the leaderboard; names from 'teamName' or entries
    ordered: list[dict] = []
    for i, s in enumerate(submissions):
        ordered.append({"rank": i + 1, **s})
    pathlib.Path("harvest").mkdir(exist_ok=True)
    pathlib.Path("harvest/leaderboard.json").write_text(json.dumps(lb, indent=1)[:2_000_000])
    pathlib.Path("harvest/kernel_meta.json").write_text(
        json.dumps(meta, indent=1, default=str)[:5_000_000])
    return ordered


def resolve_refs(entries: list[dict], meta: dict[str, dict]) -> list[dict]:
    """Attach a kernel ref to each scored entry by name matching."""
    names = {f"{v.get('author','')}".lower(): r for r, v in meta.items()}
    out = []
    for e in entries:
        team = (e.get("teamName") or "").lower()
        sub = (e.get("submissionName") or "").lower()
        ref = None
        for r in meta:
            if sub and sub == r.split("/")[1].lower():
                ref = r
                break
        if ref is None and team:
            cands = [r for r in meta if team.split()[0] and team.split()[0] in r.lower()]
            if len(cands) == 1:
                ref = cands[0]
        out.append({**e, "ref": ref})
    return out


def main() -> int:
    entries = scored_entries()
    meta = json.loads(pathlib.Path("harvest/kernel_meta.json").read_text())
    resolved = resolve_refs(entries, meta)
    pathlib.Path("harvest/index.json").write_text(json.dumps(resolved, indent=1)[:2_000_000])

    print("\n=== scored entries ===")
    for e in resolved[:30]:
        print(json.dumps({k: e.get(k) for k in
                          ("rank", "teamName", "submissionDate", "score", "ref") if k in e}))
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
