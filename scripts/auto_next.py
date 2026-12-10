#!/usr/bin/env python3
"""Submit the next best candidate when a Kaggle submission slot is free.

The competition allows 2 concurrently pending submissions and 5 per rolling day.
Every workflow that pushes a kernel also needs a GPU batch session, and the
account allows only 2 of those.  So the reliable path to "a high-scoring
notebook is actually submitted" is:

  1. read the live submission list;
  2. if nothing is pending and the daily quota allows, take the highest-priority
     candidate in ``research/candidates.json`` that has never been submitted;
  3. ``kaggle kernels push --no-run`` (saves a version without spending a GPU
     session -- the competition's own rerun is what executes the notebook);
  4. ``kaggle competitions submit -k <ref> -v <version>``;
  5. append the record to ``ops/history.jsonl`` and write ``ops/auto_next.json``
     plus ``ops/pr_title.txt`` / ``ops/pr_body.md`` for the workflow's PR.

This never blocks on a run and never retries into a busy GPU pool, so it can be
scheduled often.  All credentials come from the environment (repository secret).
"""
from __future__ import annotations

import argparse
import csv
import io
import json
import os
import re
import shutil
import subprocess
import sys
import time
from datetime import datetime, timezone
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
OPS = ROOT / "ops"
COMP = "generalist-gaming-agent"
OUTPUT_FILE = "submission.parquet"
MAX_PENDING = 2
MAX_PER_DAY = 5


def now() -> str:
    return datetime.now(timezone.utc).isoformat()


def log(msg: str) -> None:
    print(f"[{time.strftime('%H:%M:%SZ', time.gmtime())}] {msg}", flush=True)


def run(args: list[str], timeout: int = 600) -> tuple[int, str]:
    res = subprocess.run(args, text=True, capture_output=True, timeout=timeout)
    out = (res.stdout or "") + (res.stderr or "")
    log(f"$ {' '.join(args)} -> rc={res.returncode}")
    if out.strip():
        log(out.strip()[-1200:])
    return res.returncode, out


def owner() -> str:
    for var in ("KAGGLE_USERNAME", "KAGGLE_OWNER"):
        if os.environ.get(var):
            return os.environ[var].strip()
    identity = OPS / "identity.json"
    if identity.is_file():
        try:
            value = str(json.loads(identity.read_text(encoding="utf-8")).get("username") or "")
            if value:
                return value
        except Exception:  # noqa: BLE001
            pass
    for rel in (".gga/username.txt", "research/account.txt"):
        path = ROOT / rel
        if path.is_file():
            first = path.read_text(encoding="utf-8", errors="replace").strip().splitlines()
            if first and re.fullmatch(r"[A-Za-z0-9_.-]+", first[0].strip()):
                return first[0].strip()
    raise SystemExit("cannot resolve the Kaggle owner: set KAGGLE_USERNAME")


def submissions() -> list[dict[str, str]]:
    code, out = run(["kaggle", "competitions", "submissions", COMP, "--csv"], timeout=300)
    if code != 0:
        return []
    start = out.find("ref,")
    if start < 0:
        return []
    return list(csv.DictReader(io.StringIO(out[start:])))


def pending_count(rows: list[dict[str, str]]) -> int:
    return sum("PENDING" in (row.get("status") or "").upper() for row in rows)


def used_today(rows: list[dict[str, str]]) -> int:
    today = datetime.now(timezone.utc).strftime("%Y-%m-%d")
    return sum(today in (row.get("date") or "") for row in rows)


def history_refs() -> set[str]:
    path = OPS / "history.jsonl"
    refs: set[str] = set()
    if not path.is_file():
        return refs
    for line in path.read_text(encoding="utf-8").splitlines():
        try:
            row = json.loads(line)
        except ValueError:
            continue
        if row.get("kind") == "submit" and row.get("ref"):
            refs.add(str(row["ref"]))
    return refs


def candidates() -> list[dict]:
    path = ROOT / "research" / "candidates.json"
    rows = json.loads(path.read_text(encoding="utf-8"))
    return sorted(rows, key=lambda row: int(row.get("priority", 999)))


def candidate_notebook(candidate: dict) -> Path:
    directory = (ROOT / candidate["dir"]).resolve()
    if not directory.is_relative_to(ROOT):
        raise SystemExit(f"candidate escapes the repository: {candidate['dir']}")
    if candidate.get("notebook_file"):
        return directory / candidate["notebook_file"]
    notebooks = sorted(directory.glob("*.ipynb"))
    if len(notebooks) != 1:
        raise SystemExit(f"expected one notebook in {directory}, found {len(notebooks)}")
    return notebooks[0]


def ref_of(slug: str) -> str:
    return slug if "/" in slug else f"{owner()}/{slug}"


def push(ref: str, notebook: Path) -> int | None:
    """Save a kernel version without running it. Returns the version number."""
    work = OPS / "push" / re.sub(r"[^A-Za-z0-9]+", "_", notebook.stem)[:40]
    shutil.rmtree(work, ignore_errors=True)
    work.mkdir(parents=True, exist_ok=True)
    shutil.copy2(notebook, work / notebook.name)
    metadata: dict = {}
    side = notebook.parent / "kernel-metadata.json"
    if side.is_file():
        metadata = json.loads(side.read_text(encoding="utf-8"))
    metadata.pop("id_no", None)
    metadata.update(
        {
            "id": ref,
            "code_file": notebook.name,
            "language": "python",
            "kernel_type": "notebook",
            "is_private": True,
            "enable_gpu": True,
            "enable_tpu": False,
            "enable_internet": False,
            "competition_sources": [COMP],
        }
    )
    slug = ref.split("/", 1)[1]
    metadata["title"] = " ".join(part.capitalize() for part in slug.split("-"))
    (work / "kernel-metadata.json").write_text(json.dumps(metadata, indent=2) + "\n", encoding="utf-8")

    code, out = run(["kaggle", "kernels", "push", "--no-run", "-p", str(work)], timeout=1800)
    match = re.search(r"Kernel version (\d+) successfully (?:pushed|saved)", out)
    if match:
        return int(match.group(1))
    if "Maximum batch GPU session count" in out:
        log("GPU batch sessions are busy; --no-run should not hit this, retrying as a fresh version")
    return None


def submit(ref: str, version: int, message: str) -> dict:
    code, out = run(
        ["kaggle", "competitions", "submit", "-c", COMP, "-f", OUTPUT_FILE, "-k", ref, "-v", str(version), "-m", message],
        timeout=900,
    )
    return {"exit": code, "tail": out[-1500:], "submitted": code == 0}


def write_scores(rows: list[dict[str, str]]) -> None:
    """ops/scores.md -- every submission ordered by public score, best first.

    The ledger is what PR merges are ordered by, so it must be regenerated from
    the live Kaggle list rather than hand-edited.
    """
    def key(row: dict[str, str]) -> tuple[int, float]:
        value = (row.get("publicScore") or "").strip()
        try:
            return (0, -float(value))
        except ValueError:
            return (1, 0.0)

    ordered = sorted(rows, key=key)
    lines = [
        "# Kaggle submissions (score ordered)",
        "",
        f"Generated {now()} by `scripts/auto_next.py`.",
        "",
        "| public score | ref | submitted (UTC) | status | message |",
        "|---|---|---|---|---|",
    ]
    for row in ordered:
        score = (row.get("publicScore") or "").strip() or "pending"
        ref = (row.get("ref") or "").strip() or "-"
        date = (row.get("date") or "").strip()[:19] or "-"
        status = (row.get("status") or "").replace("SubmissionStatus.", "")
        message = (row.get("description") or "").replace("|", "/")[:110]
        lines.append(f"| **{score}** | `{ref}` | {date} | {status} | {message} |")
    lines.append("")
    OPS.mkdir(parents=True, exist_ok=True)
    (OPS / "scores.md").write_text("\n".join(lines), encoding="utf-8")


def fingerprint(state: dict) -> str:
    """A stable summary of what a reviewer would care about."""
    rows = state.get("submissions") or []
    parts = [
        f"pending={state.get('pending')}",
        f"used={state.get('used_today')}",
        f"best={state.get('best_public'):.3f}",
    ]
    for row in sorted(rows, key=lambda r: str(r.get("ref"))):
        parts.append(
            f"{row.get('ref')}:{(row.get('status') or '').replace('SubmissionStatus.', '')}:"
            f"{(row.get('publicScore') or '').strip() or 'na'}"
        )
    return "|".join(parts)


def write_state_only(state: dict, title: str, body: str) -> None:
    """Record state; only ask for a PR when the queue/score picture changed.

    A scheduled run every 30 minutes must not open a PR every 30 minutes while
    two submissions sit pending, so the last published fingerprint is kept in
    ``ops/.auto_next_fingerprint``.
    """
    OPS.mkdir(parents=True, exist_ok=True)
    (OPS / "auto_next.json").write_text(json.dumps(state, indent=2) + "\n", encoding="utf-8")
    current = fingerprint(state)
    marker = OPS / ".auto_next_fingerprint"
    previous = marker.read_text(encoding="utf-8").strip() if marker.is_file() else ""
    if current == previous:
        log("state unchanged since the last published record; no PR")
        return
    marker.write_text(current + "\n", encoding="utf-8")
    write_pr(title, body)


def write_pr(title: str, body: str) -> None:
    OPS.mkdir(parents=True, exist_ok=True)
    (OPS / "pr_title.txt").write_text(title.strip() + "\n", encoding="utf-8")
    (OPS / "pr_body.md").write_text(body, encoding="utf-8")


def main() -> int:
    parser = argparse.ArgumentParser()
    parser.add_argument("--dry-run", action="store_true", help="report state, submit nothing")
    parser.add_argument("--force-candidate", default="", help="candidate name from research/candidates.json")
    args = parser.parse_args()

    rows = submissions()
    pending = pending_count(rows)
    used = used_today(rows)
    scored = [row.get("publicScore", "").strip() for row in rows if row.get("publicScore", "").strip()]
    best = max((float(value) for value in scored if re.fullmatch(r"0\.\d+", value)), default=0.0)
    state = {"at": now(), "pending": pending, "used_today": used, "best_public": best, "submissions": rows}
    log(json.dumps({k: state[k] for k in ("pending", "used_today", "best_public")}))
    write_scores(rows)

    if pending >= MAX_PENDING:
        write_state_only(
            state,
            f"[score: {best:.3f}] queue full: {pending} submissions pending, nothing new sent",
            "Two submissions are still pending (Kaggle allows 2 concurrent), so this run only "
            "recorded state. The queue frees itself when Kaggle finishes scoring.\n",
        )
    if pending >= MAX_PENDING or used >= MAX_PER_DAY:
        (OPS / "auto_next.json").write_text(json.dumps(state, indent=2) + "\n", encoding="utf-8")
        if used >= MAX_PER_DAY and pending < MAX_PENDING:
            write_state_only(
                state,
                f"[score: {best:.3f}] daily quota reached ({used}/{MAX_PER_DAY})",
                "The rolling 24h submission quota is used up. No new submission was made.\n",
            )
        return 0

    already = history_refs()
    chosen: dict | None = None
    for candidate in candidates():
        slug = candidate.get("slug") or f"gga-{candidate['candidate']}"
        if ref_of(slug) in already:
            continue
        if args.force_candidate and candidate.get("candidate") != args.force_candidate:
            continue
        chosen = {**candidate, "_slug": slug, "_notebook": candidate_notebook(candidate)}
        break

    if chosen is None:
        log("every candidate has already been submitted; nothing to do")
        (OPS / "auto_next.json").write_text(json.dumps(state, indent=2) + "\n", encoding="utf-8")
        write_state_only(
            state,
            f"[score: {best:.3f}] no unsubmitted candidate left",
            "All candidates in `research/candidates.json` are in the submission history.\n",
        )
        return 0

    ref = ref_of(chosen["_slug"])
    record: dict = {
        "candidate": chosen.get("candidate"),
        "notebook": str(chosen["_notebook"].relative_to(ROOT)),
        "ref": ref,
        "started_at": now(),
    }
    if args.dry_run:
        record["dry_run"] = True
        log(f"would push {record['notebook']} -> {ref}")
        (OPS / "auto_next.json").write_text(json.dumps(record, indent=2) + "\n", encoding="utf-8")
        return 0

    version = push(ref, chosen["_notebook"])
    record["version"] = version
    if version is None:
        record["ok"] = False
        record["reason"] = "push did not yield a version"
        (OPS / "auto_next.json").write_text(json.dumps(record, indent=2) + "\n", encoding="utf-8")
        write_pr(
            f"[score: {best:.3f}] push blocked for {chosen.get('candidate')} ({ref})",
            "Kaggle did not accept a new kernel version (see `ops/auto_next.json` and the run log).\n",
        )
        return 5

    message = chosen.get("message") or f"GGA {chosen.get('candidate')}: top-10 synthesis"
    result = submit(ref, version, message)
    record.update({"submitted_at": now(), "ok": result["submitted"], **result})
    (OPS / "auto_next.json").write_text(json.dumps(record, indent=2) + "\n", encoding="utf-8")
    OPS.mkdir(parents=True, exist_ok=True)
    with (OPS / "history.jsonl").open("a", encoding="utf-8") as handle:
        handle.write(json.dumps({"kind": "submit", "at": record["submitted_at"], "ref": ref,
                                 "version": version, "exit": result["exit"],
                                 "candidate": chosen.get("candidate")}) + "\n")

    body = "\n".join(
        [
            f"* candidate: **{chosen.get('candidate')}**",
            f"* notebook: `{record['notebook']}`",
            f"* kernel: `{ref}` version **{version}** (saved with `--no-run`; the competition rerun executes it)",
            f"* submission exit: `{result['exit']}`",
            f"* previous best public score: **{best:.3f}**, pending before this run: {pending}",
            "",
            "```",
            result["tail"].strip()[-1200:],
            "```",
            "",
            "Merging this PR records the submission in the ledger. Score arrives with the next poll.",
        ]
    )
    write_pr(f"[score: pending] submit {chosen.get('candidate')} ({ref} v{version})", body)
    log(f"submitted {ref} v{version} exit={result['exit']}")
    return 0 if result["submitted"] else 9


if __name__ == "__main__":
    sys.exit(main())
