#!/usr/bin/env python3
"""Push the notebook (which triggers a Kaggle run), wait for it, save logs.

Used by the dev-run workflow for debugging without consuming a submission.
"""
from __future__ import annotations

import argparse
import json
import pathlib
import sys
import time

sys.path.insert(0, str(pathlib.Path(__file__).resolve().parent))

from kaggle_common import (  # noqa: E402
    NOTEBOOK_DIR,
    api,
    kernel_dir_with_owner,
    kernel_slug_from_meta,
    now_iso,
    resolve_token,
    install_token_file,
    whoami,
)
from submit_notebook import wait_kernel_run  # noqa: E402


def main() -> None:
    ap = argparse.ArgumentParser()
    ap.add_argument("--wait-run-min", type=int, default=60)
    args = ap.parse_args()

    tok = resolve_token()
    install_token_file(tok)
    a = api()
    user = whoami(a)
    slug = kernel_slug_from_meta(NOTEBOOK_DIR)
    kernel_ref = f"{user}/{slug}"

    # rebuild notebook from cells so the pushed source matches the repo
    from build_cells_notebook import build as build_nb

    build_nb()

    push_dir = kernel_dir_with_owner(NOTEBOOK_DIR, user)
    print(f"pushing {kernel_ref} from {push_dir}")
    resp = a.kernels_push(str(push_dir))
    if getattr(resp, "error", None):
        print("PUSH_ERROR:", resp.error)
        pathlib.Path("scores/dev_state.json").write_text(
            json.dumps({"at": now_iso(), "action": "push_failed", "detail": str(resp.error)}, indent=2)
        )
        sys.exit(1)
    version = int(getattr(resp, "version_number", 0) or 0)
    print(f"pushed version {version}; waiting up to {args.wait_run_min} min")
    state, detail = wait_kernel_run(a, kernel_ref, args.wait_run_min)

    log = ""
    try:
        log = a.kernels_logs(f"{kernel_ref}/{version}") or a.kernels_logs(kernel_ref) or ""
    except Exception as e:  # noqa: BLE001
        log = f"(logs unavailable: {e})"

    devlog_dir = pathlib.Path("devlogs")
    devlog_dir.mkdir(exist_ok=True)
    ts = now_iso().replace(":", "")
    log_path = devlog_dir / f"run-{ts}-v{version}.log"
    log_path.write_text(log[:200_000])

    out = {
        "at": now_iso(),
        "kernel": kernel_ref,
        "version": version,
        "run_state": state,
        "run_detail": detail,
        "log_file": str(log_path),
        "log_tail": log[-3000:],
    }
    pathlib.Path("scores/dev_state.json").write_text(json.dumps(out, indent=2))
    print(f"run_state={state} detail={detail} log={log_path}")
    if state != "complete":
        sys.exit(2)


if __name__ == "__main__":
    main()
