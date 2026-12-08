#!/usr/bin/env python3
"""Push the notebook (which triggers a Kaggle run), wait for it, save logs.

Used by the dev-run workflow for debugging without consuming a submission.
Never exits without writing scores/dev_state.json so the workflow PR can
carry diagnostics back even on failure.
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
    cache_username,
    kernel_dir_with_owner,
    kernel_owner_from_meta,
    kernel_slug_from_meta,
    now_iso,
    resolve_token,
    install_token_file,
    retry,
    username_from_ref,
    whoami,
)
from submit_notebook import wait_kernel_run  # noqa: E402


def write_state(out: dict) -> None:
    d = pathlib.Path("scores")
    d.mkdir(exist_ok=True)
    (d / "dev_state.json").write_text(json.dumps(out, indent=2, default=str) + "\n")


def _state_exists() -> bool:
    return pathlib.Path("scores/dev_state.json").exists()


def main() -> None:
    try:
        _main()
    except SystemExit as e:
        if e.code not in (0, None) and not _state_exists():
            write_state({"at": now_iso(), "action": "failed", "run_state": "failed",
                         "run_detail": str(e.code)[:1500], "log_tail": ""})
        raise
    except Exception as e:  # noqa: BLE001
        if not _state_exists():
            write_state({"at": now_iso(), "action": "failed", "run_state": "failed",
                         "run_detail": f"{type(e).__name__}: {e}"[:1500], "log_tail": ""})
        raise SystemExit(1) from e


def _main() -> None:
    ap = argparse.ArgumentParser()
    ap.add_argument("--wait-run-min", type=int, default=60)
    args = ap.parse_args()

    tok = resolve_token()
    install_token_file(tok)
    a = api()
    user = whoami(a)  # may be None: push response reveals the real owner
    slug = kernel_slug_from_meta(NOTEBOOK_DIR)
    owner = user or kernel_owner_from_meta(NOTEBOOK_DIR) or "unknown"
    kernel_ref = f"{owner}/{slug}"

    # rebuild notebook from cells so the pushed source matches the repo
    from build_cells_notebook import build as build_nb

    build_nb()

    push_dir = kernel_dir_with_owner(NOTEBOOK_DIR, user)
    print(f"pushing {kernel_ref} from {push_dir}")
    resp = retry(lambda: a.kernels_push(str(push_dir)), attempts=4, base=30, label="kernels_push")
    if getattr(resp, "error", None):
        print("PUSH_ERROR:", resp.error)
        write_state({"at": now_iso(), "action": "push_failed", "run_state": "push_failed",
                     "run_detail": str(resp.error)[:1500], "log_tail": ""})
        sys.exit(1)
    pushed_ref = getattr(resp, "ref", "") or ""
    real_user = username_from_ref(pushed_ref)
    if real_user:
        user = real_user
        cache_username(real_user)
        kernel_ref = pushed_ref if "/" in pushed_ref else f"{real_user}/{slug}"
    version = int(getattr(resp, "version_number", 0) or 0)
    print(f"pushed {kernel_ref} version {version}; waiting up to {args.wait_run_min} min")
    state, detail = wait_kernel_run(a, kernel_ref, args.wait_run_min)

    log = ""
    try:
        log = retry(lambda: a.kernels_logs(f"{kernel_ref}/{version}") or a.kernels_logs(kernel_ref) or "",
                    attempts=3, label="logs")
    except Exception as e:  # noqa: BLE001
        log = f"(logs unavailable: {e})"

    devlog_dir = pathlib.Path("devlogs")
    devlog_dir.mkdir(exist_ok=True)
    ts = now_iso().replace(":", "")
    log_path = devlog_dir / f"run-{ts}-v{version}.log"
    log_path.write_text(log[:200_000])

    write_state({
        "at": now_iso(),
        "kernel": kernel_ref,
        "kaggle_user": user,
        "version": version,
        "run_state": state,
        "run_detail": detail,
        "log_file": str(log_path),
        "log_tail": log[-3000:],
    })
    print(f"run_state={state} detail={detail} log={log_path}")
    if state != "complete":
        sys.exit(2)


if __name__ == "__main__":
    main()
