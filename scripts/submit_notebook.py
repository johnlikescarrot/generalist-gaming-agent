#!/usr/bin/env python3
"""Collect submission scores, and (mode=submit) push + submit the notebook.

Flow (mode=auto|submit):
  1. collect: upsert every competition submission into scores/submissions.csv
  2. skip when a submission is still pending scoring (unless --force)
  3. skip when today's quota is exhausted (unless --force)
  4. build notebook, push kernel (runs it), wait for the run to complete
  5. CreateCodeSubmission(kernel version); poll briefly for instant failures
  6. write scores/state.json, scores/pr_title.txt, scores/pr_body.md,
     registry.md row

Exit code is 0 whenever the script reached a well-defined outcome (including
skips and recorded run failures) so the workflow can always open a PR.
"""
from __future__ import annotations

import argparse
import csv
import datetime
import json
import pathlib
import sys
import time

sys.path.insert(0, str(pathlib.Path(__file__).resolve().parent))

from kaggle_common import (  # noqa: E402
    COMPETITION,
    CSV_HEADER,
    NOTEBOOK_DIR,
    SCORES_DIR,
    api,
    cache_username,
    kernel_dir_with_owner,
    kernel_owner_from_meta,
    kernel_slug_from_meta,
    now_iso,
    read_csv_rows,
    resolve_token,
    install_token_file,
    retry,
    username_from_ref,
    whoami,
    write_csv_rows,
)

DONE_STATUSES = {"complete", "completed", "succeeded", "success", "finished", "ready"}
FAIL_STATUSES = {"error", "failed", "cancelled", "canceled"}


def sub_status_str(s) -> str:
    st = getattr(s, "status", "")
    name = getattr(st, "name", None)
    return (name or str(st)).upper()


def collect(a, rows: dict[int, dict]) -> list:
    subs = retry(lambda: a.competition_submissions(COMPETITION, page_size=50),
                 attempts=5, label="submissions") or []
    subs = [s for s in subs if s is not None]
    for s in subs:
        ref = int(getattr(s, "ref", 0) or 0)
        if not ref:
            continue
        date = getattr(s, "date", None)
        date_s = date.strftime("%Y-%m-%d %H:%M:%S") if isinstance(date, datetime.datetime) else str(date or "")
        prev = rows.get(ref, {})
        rows[ref] = {
            "ref": ref,
            "submitted_at": date_s,
            "kernel": prev.get("kernel", ""),
            "kernel_version": prev.get("kernel_version", ""),
            "status": sub_status_str(s),
            "public_score": getattr(s, "public_score", "") or "",
            "private_score": getattr(s, "private_score", "") or "",
            "message": getattr(s, "description", "") or "",
            "error": getattr(s, "error_description", "") or "",
            "first_seen": prev.get("first_seen") or now_iso(),
            "last_checked": now_iso(),
        }
    return subs


def wait_kernel_run(a, kernel_ref: str, timeout_min: int) -> tuple[str, str]:
    """Poll kernel session status. Returns (state, detail)."""
    deadline = time.time() + timeout_min * 60
    last = ""
    while time.time() < deadline:
        try:
            st = a.kernels_status(kernel_ref)
            status = getattr(st, "status", None)
            if status is None:
                status = st if isinstance(st, str) else str(st)
            status = str(status).lower().strip()
            last = status
            if status in DONE_STATUSES:
                return "complete", status
            if status in FAIL_STATUSES:
                return "error", status
        except Exception as e:  # noqa: BLE001
            last = f"status-error: {e}"
        time.sleep(30)
    return "timeout", last


def update_registry(state: dict) -> None:
    """Keep registry.md sorted by score (best first)."""
    reg = pathlib.Path("registry.md")
    rows = read_csv_rows()
    scored = []
    for r in rows:
        try:
            score = float(r.get("public_score") or "")
        except ValueError:
            score = None
        scored.append((score, r))
    scored.sort(key=lambda t: (t[0] is not None, t[0] or 0), reverse=True)

    lines = [
        "# Notebook submission registry",
        "",
        "PRs are organized by the public score of the notebook they delivered.",
        "Best-scoring notebook lives in `notebook/` (what the submit workflow pushes).",
        "",
        "| public score | submission ref | kernel version | submitted (UTC) | status | message |",
        "|---|---|---|---|---|---|",
    ]
    for score, r in scored:
        s = f"{score:.4f}" if score is not None else "—"
        lines.append(
            f"| {s} | {r.get('ref','')} | {r.get('kernel_version','')} | {r.get('submitted_at','')} "
            f"| {r.get('status','')} | {(r.get('message') or '').replace('|','/')} |"
        )
    lines.append("")
    lines.append(f"_last run: {state.get('updated_at','')} — {state.get('action_taken','')} — {state.get('detail','')}_")
    lines.append("")
    reg.write_text("\n".join(lines))


def write_outputs(state: dict, pr_title: str, pr_body: str) -> None:
    SCORES_DIR.mkdir(parents=True, exist_ok=True)
    (SCORES_DIR / "state.json").write_text(json.dumps(state, indent=2, default=str) + "\n")
    (SCORES_DIR / "pr_title.txt").write_text(pr_title + "\n")
    (SCORES_DIR / "pr_body.md").write_text(pr_body + "\n")
    update_registry(state)


def main() -> None:
    try:
        _main()
    except SystemExit as e:
        if e.code not in (0, None):
            _record_failure(str(e.code))
        raise
    except Exception as e:  # noqa: BLE001
        _record_failure(f"{type(e).__name__}: {e}")
        raise SystemExit(1) from e


def _record_failure(detail: str) -> None:
    """Persist the failure so the workflow's always-on PR step carries it back."""
    try:
        SCORES_DIR.mkdir(parents=True, exist_ok=True)
        state = {
            "updated_at": now_iso(),
            "action_taken": "failed",
            "detail": detail[:2000],
        }
        prev = {}
        sp = SCORES_DIR / "state.json"
        if sp.exists():
            try:
                prev = json.loads(sp.read_text())
            except Exception:
                prev = {}
        prev.update({k: v for k, v in state.items() if k != "action_taken"} | {"action_taken": "failed", "detail": detail[:2000]})
        sp.write_text(json.dumps(prev, indent=2, default=str) + "\n")
        (SCORES_DIR / "pr_title.txt").write_text(f"submit failed: {detail[:120]}\n")
        (SCORES_DIR / "pr_body.md").write_text(f"```\n{detail[:3500]}\n```\n")
    except Exception:
        pass


def _main() -> None:
    ap = argparse.ArgumentParser()
    ap.add_argument("--mode", choices=["auto", "submit", "collect"], default="auto")
    ap.add_argument("--wait-run-min", type=int, default=45)
    ap.add_argument("--poll-min", type=int, default=12)
    ap.add_argument("--force", action="store_true")
    ap.add_argument("--file-name", default="submission.parquet")
    args = ap.parse_args()

    tok = resolve_token()
    install_token_file(tok)
    a = api()
    user = whoami(a)  # may be None: the push response reveals the real owner
    slug = kernel_slug_from_meta(NOTEBOOK_DIR)
    kernel_ref = f"{user or kernel_owner_from_meta(NOTEBOOK_DIR) or 'unknown'}/{slug}"

    rows: list[dict] = read_csv_rows()
    row_map: dict[int, dict] = {}
    for r in rows:
        try:
            row_map[int(r["ref"])] = r
        except (KeyError, ValueError):
            continue
    prev_status = {ref: (r.get("status") or "") for ref, r in row_map.items()}

    subs = collect(a, row_map)

    # Which submissions newly reached COMPLETE with a score since last run?
    newly_scored = []
    for ref, r in row_map.items():
        if prev_status.get(ref) != "COMPLETE" and (r.get("status") == "COMPLETE") and r.get("public_score"):
            try:
                newly_scored.append((float(r["public_score"]), ref, r))
            except ValueError:
                continue
    newly_scored.sort(key=lambda t: t[0], reverse=True)

    pending = [s for s in subs if sub_status_str(s) == "PENDING"]
    scored = [
        s for s in subs
        if sub_status_str(s) == "COMPLETE" and getattr(s, "public_score", "")
    ]
    scored.sort(key=lambda s: getattr(s, "date") or datetime.datetime.min)
    best = None
    for s in scored:
        try:
            v = float(s.public_score)
        except (TypeError, ValueError):
            continue
        best = v if best is None else max(best, v)

    last_sub = None
    if subs:
        last_sub = max(subs, key=lambda s: getattr(s, "date") or datetime.datetime.min)

    state: dict = {
        "updated_at": now_iso(),
        "kaggle_user": user,
        "kernel": kernel_ref,
        "best_public_score": best,
        "pending_refs": [int(getattr(s, "ref", 0)) for s in pending],
        "newly_scored": [
            {"ref": ref, "public_score": r.get("public_score"), "kernel_version": r.get("kernel_version")}
            for _, ref, r in newly_scored
        ],
        "action_taken": "",
        "detail": "",
        "last_submission": None,
        "quota": None,
        "last_run": None,
    }

    def score_title_for(newest) -> str:
        score, ref, r = newest
        ver = r.get("kernel_version") or "?"
        return f"score {r.get('public_score')} — submission #{ref} (kernel v{ver})"

    def score_body_for(newest) -> str:
        score, ref, r = newest
        return (
            f"Submission **#{ref}** scored **{r.get('public_score')}** "
            f"(kernel v{r.get('kernel_version')}, {r.get('submitted_at')}).\n\n"
            f"- best public score: **{best}**\n"
            f"- quota: {state.get('quota')}\n"
        )
    if last_sub is not None:
        state["last_submission"] = {
            "ref": int(getattr(last_sub, "ref", 0) or 0),
            "status": sub_status_str(last_sub),
            "public_score": getattr(last_sub, "public_score", "") or "",
            "message": getattr(last_sub, "description", "") or "",
            "kernel_version": row_map.get(int(getattr(last_sub, "ref", 0)), {}).get("kernel_version", ""),
        }

    # ---------------------------------------------------------------- collect
    write_csv_rows([row_map[k] for k in sorted(row_map, reverse=True)])
    new_score_seen = bool(scored) and (
        state["last_submission"] is not None
        and state["last_submission"]["status"] == "COMPLETE"
        and state["last_submission"]["public_score"]
    )

    if args.mode == "collect":
        if newly_scored:
            state["action_taken"] = "collected_score"
            state["detail"] = f"new score {newly_scored[0][0]} on #{newly_scored[0][1]}"
            write_outputs(state, score_title_for(newly_scored[0]), score_body_for(newly_scored[0]))
        else:
            state["action_taken"] = "collect_only"
            state["detail"] = f"{len(subs)} submissions known, {len(pending)} pending"
            write_outputs(
                state,
                f"scores: update ({len(subs)} known, {len(pending)} pending)",
                f"Collect-only run.\n\n- known: {len(subs)}\n- pending: {len(pending)}\n- best: {best}",
            )
        print("collect-only done")
        return

    # ---------------------------------------------------------------- submit
    try:
        lim = retry(lambda: a.competition_get_submission_limits(COMPETITION), attempts=4, label="limits")
        state["quota"] = {
            "num_today": lim.num_today,
            "num_total": lim.num_total,
            "num_allowed_now": lim.num_allowed_now,
            "limited_by_total": lim.limited_by_total,
        }
    except Exception as e:  # noqa: BLE001
        state["quota"] = {"error": str(e)}

    quota = state["quota"] or {}
    if not args.force:
        if pending:
            state["action_taken"] = "collected_score" if newly_scored else "skipped_pending"
            state["detail"] = f"submission {state['pending_refs']} still pending scoring"
            if newly_scored:
                write_outputs(state, score_title_for(newly_scored[0]), score_body_for(newly_scored[0])
                              + f"\nSkipped new submission: {state['detail']}.\n")
            else:
                write_outputs(
                    state,
                    f"collect only: submission #{state['pending_refs'][0]} still pending scoring",
                    f"Skipped new submission: {state['detail']}.",
                )
            print("skip: pending submission")
            return
        allowed = quota.get("num_allowed_now")
        if isinstance(allowed, int) and allowed <= 0:
            state["action_taken"] = "collected_score" if newly_scored else "skipped_quota"
            state["detail"] = f"used {quota.get('num_today')}/{quota.get('num_total')} (allowed_now=0)"
            if newly_scored:
                write_outputs(state, score_title_for(newly_scored[0]), score_body_for(newly_scored[0])
                              + f"\nSkipped new submission: {state['detail']}.\n")
            else:
                write_outputs(
                    state,
                    f"collect only: submission quota exhausted today ({state['detail']})",
                    f"Skipped new submission: {state['detail']}.",
                )
            print("skip: quota")
            return

    # build notebook from cells (always rebuild so pushed source == repo source)
    try:
        sys.path.insert(0, str(pathlib.Path(__file__).resolve().parent))
        from build_cells_notebook import build as build_nb

        build_nb()
    except Exception as e:  # noqa: BLE001
        state["action_taken"] = "run_failed_build"
        state["detail"] = str(e)
        write_outputs(state, f"KERNEL BUILD FAILED: {e}", f"```\n{e}\n```")
        print("build failed:", e)
        return

    push_dir = kernel_dir_with_owner(NOTEBOOK_DIR, user)
    print(f"pushing kernel from {push_dir}")
    try:
        resp = retry(lambda: a.kernels_push(str(push_dir)), attempts=4, base=30, label="kernels_push")
    except Exception as e:  # noqa: BLE001
        state["action_taken"] = "run_failed_push"
        state["detail"] = str(e)
        write_outputs(state, f"KERNEL PUSH FAILED: {e}", f"```\n{e}\n```")
        print("push failed:", e)
        return
    if getattr(resp, "error", None):
        state["action_taken"] = "run_failed_push"
        state["detail"] = str(resp.error)
        write_outputs(state, f"KERNEL PUSH FAILED: {resp.error}", f"```\n{resp.error}\n```")
        print("push error:", resp.error)
        return
    # The push response carries the REAL owner (server resolves it from the token).
    pushed_ref = getattr(resp, "ref", "") or ""
    real_user = username_from_ref(pushed_ref)
    if real_user:
        user = real_user
        cache_username(real_user)
        kernel_ref = pushed_ref if "/" in pushed_ref else f"{real_user}/{slug}"
        state["kaggle_user"] = real_user
        state["kernel"] = kernel_ref
    version = int(getattr(resp, "version_number", 0) or 0)
    print(f"pushed kernel version {version}; waiting up to {args.wait_run_min} min for the run")
    run_state, run_detail = wait_kernel_run(a, kernel_ref, args.wait_run_min)
    state["last_run"] = {"kernel_version": version, "status": run_state, "detail": run_detail}

    if run_state != "complete":
        # grab logs for the PR body
        log_tail = ""
        try:
            log = a.kernels_logs(f"{kernel_ref}/{version}") or a.kernels_logs(kernel_ref)
            log_tail = (log or "")[-4000:]
        except Exception as e:  # noqa: BLE001
            log_tail = f"(logs unavailable: {e})"
        devlog_dir = pathlib.Path("devlogs")
        devlog_dir.mkdir(exist_ok=True)
        (devlog_dir / f"failed-run-v{version}.log").write_text(log_tail)
        state["action_taken"] = f"run_failed_{run_state}"
        state["detail"] = run_detail
        write_outputs(
            state,
            f"KERNEL RUN FAILED — kernel v{version}: {run_detail}",
            f"Kernel run ended with **{run_state}** ({run_detail}).\n\n```\n{log_tail}\n```",
        )
        print("kernel run failed:", run_state, run_detail)
        return

    # submit this exact kernel version
    msg = f"arena {now_iso()} v{version}"
    print(f"submitting {kernel_ref} v{version}")
    try:
        resp = retry(
            lambda: a.competition_submit_code(
                file_name=args.file_name,
                message=msg,
                competition=COMPETITION,
                kernel=kernel_ref,
                kernel_version=version,
                quiet=False,
            ),
            attempts=4,
            base=30,
            label="submit",
        )
    except Exception as e:  # noqa: BLE001
        state["action_taken"] = "submit_failed"
        state["detail"] = str(e)
        write_outputs(state, f"SUBMIT FAILED: {e}", f"```\n{e}\n```")
        print("submit failed:", e)
        return

    ref = int(getattr(resp, "ref", 0) or 0)
    print(f"submission ref {ref}; polling up to {args.poll_min} min for instant feedback")
    deadline = time.time() + args.poll_min * 60
    status, pub, err = "PENDING", "", ""
    while time.time() < deadline:
        try:
            s = retry(lambda: a.get_submission(ref), attempts=3, base=10)
            status = sub_status_str(s)
            pub = getattr(s, "public_score", "") or ""
            err = getattr(s, "error_description", "") or ""
            if status in ("COMPLETE", "ERROR"):
                break
        except Exception:  # noqa: BLE001
            pass
        time.sleep(20)

    prev = row_map.get(ref, {})
    row_map[ref] = {
        "ref": ref,
        "submitted_at": now_iso(),
        "kernel": kernel_ref,
        "kernel_version": str(version),
        "status": status,
        "public_score": pub,
        "private_score": "",
        "message": msg,
        "error": err,
        "first_seen": prev.get("first_seen") or now_iso(),
        "last_checked": now_iso(),
    }
    write_csv_rows([row_map[k] for k in sorted(row_map, reverse=True)])

    state["last_submission"] = {
        "ref": ref,
        "status": status,
        "public_score": pub,
        "message": msg,
        "kernel_version": str(version),
    }
    if status == "ERROR":
        state["action_taken"] = "submitted_error"
        state["detail"] = err
        title = f"submission #{ref} errored — kernel v{version}"
        body = f"Submission **#{ref}** finished with ERROR.\n\n```\n{err}\n```"
        if newly_scored:
            title = score_title_for(newly_scored[0])
            body = score_body_for(newly_scored[0]) + f"\nAlso queued submission **#{ref}** (kernel v{version}), which errored:\n\n```\n{err}\n```"
    elif status == "COMPLETE":
        state["action_taken"] = "submitted"
        state["detail"] = f"public_score={pub}"
        title = f"score {pub} — submission #{ref} (kernel v{version})"
        body = f"Submission **#{ref}** scored **{pub}** (kernel v{version})."
    else:
        state["action_taken"] = "submitted"
        state["detail"] = "pending scoring (~6h)"
        title = f"submission #{ref} pending — kernel v{version} (public score lands ~6h)"
        body = (
            f"Submission **#{ref}** queued (kernel v{version}).\n\n"
            f"- quota: {state.get('quota')}\n"
            f"- best public score so far: {best}\n"
            f"- score typically appears ~6h after submission; the next scheduled run records it."
        )
        if newly_scored:
            title = score_title_for(newly_scored[0])
            body = score_body_for(newly_scored[0]) + (
                f"\nAlso queued submission **#{ref}** (kernel v{version}) — pending scoring.\n"
            )
    write_outputs(state, title, body)
    print("OK:", title)


if __name__ == "__main__":
    main()
