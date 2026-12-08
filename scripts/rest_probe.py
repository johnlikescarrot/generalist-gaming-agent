#!/usr/bin/env python3
"""Validate the REST endpoints we depend on (bounded, read-only + submit)."""
from __future__ import annotations

import json
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT / "scripts"))
import kaggle_api as api  # noqa: E402

COMP = "generalist-gaming-agent"
OWNER, SLUG = "sonnguyen10", "gga-generalist-agent"


def show(label: str, fn) -> None:
    try:
        out = fn()
        text = json.dumps(out, ensure_ascii=False)[:700] if not isinstance(out, str) else out[:700]
        print(f"[ok] {label}: {text}", flush=True)
    except Exception as exc:
        print(f"[fail] {label}: {exc!r}"[:900], flush=True)


def main() -> int:
    show("list_submissions", lambda: api.list_submissions(COMP)[:2])
    show("get_kernel_status", lambda: api.get_kernel_status(OWNER, SLUG))
    show("list_data_files", lambda: api.list_data_files(COMP)[:3])
    show("leaderboard_view", lambda: api.leaderboard_view(COMP)[:3])
    show("submit_notebook v1", lambda: api.create_code_submission(
        COMP, OWNER, SLUG, 1, "probe: baseline v1 (0.429 stack reproduction)"))
    return 0


if __name__ == "__main__":
    sys.exit(main())
