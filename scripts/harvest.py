#!/usr/bin/env python3
"""Harvest the top-scoring public notebook entries for GGA and download their sources.

Robust to Kaggle's aggressive rate limiting: retries with backoff, small page sizes,
and it never needs the (often 429) leaderboard endpoint - the public Code tab is
already sorted by score.
"""
from __future__ import annotations

import json
import os
import pathlib
import sys
import time

sys.path.insert(0, str(pathlib.Path(__file__).resolve().parent))
import kaggle_client as kc  # noqa: E402

TOP_N = int(os.environ.get("TOP_N", "10"))


def list_all_kernels() -> list[dict]:
    """All public kernels for the competition, newest-first pages until exhausted."""
    seen: dict[str, dict] = {}
    for page in range(1, 9):
        for attempt in range(5):
            st, body = kc.api_get("kernels/list", {
                "competition": kc.COMP, "sortBy": "dateCreated",
                "pageSize": 50, "page": page})
            if st == 200:
                break
            print(f"  page {page} attempt {attempt}: status {st}; backing off")
            time.sleep(5 * (attempt + 1))
        else:
            print(f"  page {page}: giving up")
            break
        data = kc.jget(body, None)
        if not isinstance(data, list):
            print(f"  page {page}: unexpected payload {str(data)[:120]}")
            break
        added = 0
        for k in data:
            if not isinstance(k, dict):
                continue
            ref = k.get("ref")
            if not ref:
                continue
            if ref not in seen:
                seen[ref] = k
                added += 1
        print(f"  page {page}: {len(data)} rows, {added} new (total {len(seen)})")
        if len(data) < 50:
            break
    return list(seen.values())


def pull(ref: str) -> tuple[int, dict]:
    for attempt in range(4):
        st, d = kc.pull_kernel(ref)
        if st == 200:
            return st, d
        print(f"  pull {ref} -> {st}; retry")
        time.sleep(4 * (attempt + 1))
    return st, {}


def main() -> int:
    kc.setup_cli_auth()
    out = pathlib.Path("harvest")
    out.mkdir(parents=True, exist_ok=True)

    kernels = list_all_kernels()
    # Rank proxy: Kaggle's Code tab uses (score, then votes/recency). We sort by votes
    # desc then most recent run, and record everything we know.
    def key(k: dict):
        return (-(k.get("totalVotes") or 0), str(k.get("lastRunTime") or ""))

    kernels.sort(key=key)
    (out / "kernels.json").write_text(json.dumps(kernels, indent=1, default=str)[:4_000_000])
    print(f"\ncollected {len(kernels)} kernels")

    index = []
    for i, k in enumerate(kernels[:TOP_N]):
        ref = k["ref"]
        st, d = pull(ref)
        rec = {"rank": i + 1, "ref": ref, "title": k.get("title"),
               "votes": k.get("totalVotes"), "lastRun": k.get("lastRunTime"),
               "pull_status": st}
        if st == 200:
            files = d.get("files") or []
            d_dir = out / "top10" / f"{i+1:02d}__{ref.replace('/', '__')}"
            d_dir.mkdir(parents=True, exist_ok=True)
            total = 0
            for f in files:
                name = (f.get("name") or "file").lstrip("/")
                content = f.get("content") or ""
                total += len(content)
                p = d_dir / name
                p.parent.mkdir(parents=True, exist_ok=True)
                try:
                    p.write_text(content)
                except Exception as e:  # noqa: BLE001
                    rec.setdefault("errors", []).append(f"{name}: {e}")
            (d_dir / "_meta.json").write_text(json.dumps(
                {**k, "files": [f.get("name") for f in files]}, indent=1, default=str))
            rec.update({"n_files": len(files), "bytes": total})
            print(f"[{i+1}] {ref} votes={rec['votes']} files={len(files)} bytes={total}")
        else:
            print(f"[{i+1}] {ref} FAILED {st}")
        index.append(rec)
        time.sleep(1.5)

    (out / "index.json").write_text(json.dumps(index, indent=1))
    print("\n=== TOP ENTRIES ===")
    for r in index:
        print(f"{r['rank']:2d}. {r['ref']} votes={r['votes']} "
              f"files={r.get('n_files')} bytes={r.get('bytes')} | {r['title']}")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
