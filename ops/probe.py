#!/usr/bin/env python3
"""Probe Kaggle API/CLI behaviour so the rest of the pipeline can be written
against facts rather than guesses. Writes a report to stdout."""
from __future__ import annotations

import json
import sys
import traceback
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent))
import kaggle_common as K  # noqa: E402


def show(title, fn):
    print(f"\n===== {title} =====", flush=True)
    try:
        out = fn()
        print(json.dumps(out, indent=1)[:8000] if not isinstance(out, str) else out[:8000], flush=True)
        return out
    except Exception as e:  # noqa: BLE001
        print("ERROR:", type(e).__name__, e, flush=True)
        traceback.print_exc(limit=4)
        return None


def main():
    print("have_auth:", K.have_auth(), "token_len:", len(K.TOKEN))
    show("kernels/list", lambda: K.api_json("/kernels/list", {
        "competition": K.COMPETITION, "sort_by": "scoreDescending", "page": 1, "page_size": 12}))
    show("competitions/list search", lambda: K.api_json("/competitions/list", {
        "search": "generalist gaming", "page": 1}))
    show("competitions/view", lambda: K.api_json(f"/competitions/view/{K.COMPETITION}"))
    show("CLI submissions", lambda: K.run(["kaggle", "competitions", "submissions",
                                           "-c", K.COMPETITION], timeout=120)[1])
    show("CLI config", lambda: K.run(["kaggle", "config", "view"], timeout=60)[1])
    show("CLI kernels list mine", lambda: K.run(["kaggle", "kernels", "list", "--mine",
                                                  "--page-size", "10"], timeout=120)[1])
    show("files listing competition", lambda: K.run(["kaggle", "competitions", "files",
                                                      "-c", K.COMPETITION], timeout=180)[1])
    show("leaderboard", lambda: K.run(["kaggle", "competitions", "leaderboard",
                                        "-c", K.COMPETITION, "--download", "-p", "reports/lb"],
                                       timeout=180)[1])
    lb = Path("reports/lb")
    if lb.exists():
        for f in lb.iterdir():
            print("LB FILE", f, f.stat().st_size, flush=True)
            print(f.read_text(encoding="utf-8", errors="replace")[:4000], flush=True)


if __name__ == "__main__":
    main()
