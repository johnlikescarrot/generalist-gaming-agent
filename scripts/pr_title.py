#!/usr/bin/env python3
"""Print a PR title line for workflow runs (stdout only)."""
from __future__ import annotations

import argparse
import json
import pathlib
import sys


def main() -> None:
    ap = argparse.ArgumentParser()
    ap.add_argument("--kind", choices=["download", "submit", "dev"], required=True)
    ap.add_argument("--manifest", default="downloads/manifest.json")
    args = ap.parse_args()

    if args.kind == "download":
        p = pathlib.Path(args.manifest)
        if not p.exists():
            print("chore: refresh competition downloads")
            return
        m = json.loads(p.read_text())
        entries = m.get("entries", [])
        top = entries[0] if entries else {}
        score = top.get("score")
        ref = top.get("ref", "?")
        title = f"downloads: top-10 code entries (top: {ref}" + (f" @ {score}" if score else "") + ")"
        print(title)
        return

    state_p = pathlib.Path("scores/state.json")
    if not state_p.exists():
        print("scores: state update")
        return
    st = json.loads(state_p.read_text())
    action = st.get("action_taken", "")
    last = st.get("last_submission") or {}
    score = last.get("public_score") or st.get("best_public_score")
    ref = last.get("ref", "")
    ver = last.get("kernel_version", "")
    if action == "submitted" and last.get("status") == "COMPLETE" and score:
        print(f"score {score} — submission #{ref} (kernel v{ver})")
    elif action == "submitted":
        print(f"submission #{ref} pending — kernel v{ver} (public score lands ~6h)")
    elif action == "collected_score" and score:
        print(f"score {score} recorded — submission #{ref} (kernel v{ver})")
    elif action.startswith("run_failed"):
        print(f"KERNEL RUN FAILED — kernel v{ver}: {st.get('detail', '')[:80]}")
    elif action == "skipped_quota":
        print(f"collect only: submission quota exhausted today ({st.get('detail', '')})")
    elif action == "skipped_pending":
        print(f"collect only: submission #{ref} still pending scoring")
    else:
        print(f"scores: update ({action}) {st.get('detail', '')[:80]}".strip())
    sys.exit(0)


if __name__ == "__main__":
    main()
