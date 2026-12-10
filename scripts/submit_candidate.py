#!/usr/bin/env python3
"""Push a candidate notebook, submit it to GGA, and maintain a score ledger.

Designed for GitHub Actions.  Authentication comes only from
``KAGGLE_API_TOKEN``.  The script is idempotent per notebook hash and respects
Kaggle's five-submissions-per-day limit.
"""
from __future__ import annotations

import argparse
import hashlib
import json
import shutil
import time
from datetime import datetime, timedelta, timezone
from pathlib import Path
from typing import Any

from kaggle_session import manual_api, sanitize_error
from kaggle_utils import COMPETITION, read_json, require_token, utc_now, write_json

ROOT = Path(__file__).resolve().parents[1]
LEDGER = ROOT / "research" / "submission_ledger.json"
CANDIDATES = ROOT / "research" / "candidates.json"


def parse_args() -> argparse.Namespace:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--candidate", default="", help="Candidate name from research/candidates.json; empty selects the next unsubmitted candidate")
    parser.add_argument("--mode", choices=("submit", "poll", "doctor"), default="submit")
    parser.add_argument("--wait-min", type=int, default=45)
    parser.add_argument("--force", action="store_true", help="Submit even if this notebook hash is already recorded")
    parser.add_argument("--no-submit", action="store_true", help="Push and run the notebook but do not submit it")
    return parser.parse_args()


def notebook_hash(path: Path) -> str:
    return hashlib.sha256(path.read_bytes()).hexdigest()


def normalize_model_source(source: str) -> str:
    parts = source.split("/")
    if len(parts) == 2:
        return source + "/transformers/default/1"
    return source


def load_candidates() -> list[dict[str, Any]]:
    rows = read_json(CANDIDATES, [])
    if not isinstance(rows, list):
        raise RuntimeError("research/candidates.json must contain a list")
    return sorted(rows, key=lambda row: int(row.get("priority", 999)))


def candidate_notebook(candidate: dict[str, Any]) -> Path:
    directory = (ROOT / candidate["dir"]).resolve()
    if not directory.is_relative_to(ROOT):
        raise ValueError(f"Candidate directory escapes repository: {candidate['dir']}")
    selected = candidate.get("notebook_file") or candidate.get("notebook")
    if selected:
        relative = Path(str(selected))
        notebook = (directory / relative).resolve()
        if relative.is_absolute() or not notebook.is_relative_to(directory):
            raise ValueError(f"Candidate notebook escapes its directory: {selected}")
        if notebook.suffix != ".ipynb" or not notebook.is_file():
            raise ValueError(f"Candidate notebook is missing or not an .ipynb file: {selected}")
        return notebook
    notebooks = sorted(directory.glob("*.ipynb"))
    metadata = read_json(directory / "kernel-metadata.json", {})
    filename = candidate.get("notebook") or metadata.get("code_file")
    if filename:
        notebook = (directory / filename).resolve()
        if not notebook.is_relative_to(directory) or notebook.suffix.lower() != ".ipynb":
            raise ValueError(f"Candidate notebook must be an .ipynb directly inside {directory}: {filename!r}")
        if not notebook.is_file():
            raise FileNotFoundError(f"Candidate notebook does not exist: {notebook}")
        return notebook
    if len(notebooks) != 1:
        raise RuntimeError(f"Expected one notebook or an explicit metadata code_file in {directory}, found {len(notebooks)}")
    return notebooks[0]


def select_candidate(name: str, ledger: dict[str, Any]) -> dict[str, Any] | None:
    candidates = load_candidates()
    if name:
        for candidate in candidates:
            if candidate["candidate"] == name:
                return candidate
        raise KeyError(f"Unknown candidate {name!r}")
    submitted_hashes = {row.get("notebook_sha256") for row in ledger.get("submissions", []) if row.get("submission_ref")}
    for candidate in candidates:
        if notebook_hash(candidate_notebook(candidate)) not in submitted_hashes:
            return candidate
    return None


def prepare_kernel_dir(candidate: dict[str, Any], username: str, slug: str, title: str) -> tuple[Path, dict[str, Any]]:
    source_dir = (ROOT / candidate["dir"]).resolve()
    notebook = candidate_notebook(candidate)
    target = ROOT / "artifacts" / "kaggle" / slug
    if target.exists():
        shutil.rmtree(target)
    target.mkdir(parents=True, exist_ok=True)
    shutil.copy2(notebook, target / notebook.name)
    metadata = read_json(source_dir / "kernel-metadata.json", {})
    kernel_title = " ".join(
        part.upper() if part.lower() == "gga" else part.capitalize()
        for part in slug.split("-")
    )
    metadata.update(
        {
            "id": f"{username}/{slug}",
            # Kaggle derives a kernel's slug from its title; keep both aligned.
            "title": kernel_title,
            "code_file": notebook.name,
            "language": "python",
            "kernel_type": "notebook",
            "is_private": True,
            "enable_gpu": True,
            "enable_tpu": False,
            "enable_internet": False,
            "machine_shape": "NvidiaRtxPro6000",
            "competition_sources": [COMPETITION],
            "dataset_sources": metadata.get("dataset_sources") or ["dfranzen/pennyroyal-v253"],
            "model_sources": [
                normalize_model_source(source)
                for source in metadata.get("model_sources")
                or [
                    "dfranzen/intel-qwen3.8-flash-next-w4a16-autoround",
                    "dfranzen/albucino-qwen3-8-flash-next-drafter",
                ]
            ],
            "kernel_sources": metadata.get("kernel_sources") or ["ozertuu/gga-sglang-cache-builder"],
        }
    )
    write_json(target / "kernel-metadata.json", metadata)
    return target, metadata


def status_name(value: Any) -> str:
    text = str(value)
    if "." in text:
        text = text.rsplit(".", 1)[-1]
    text = text.replace("KERNEL_WORKER_STATUS_", "").replace("KERNEL_WORKER_STATUS.", "")
    return text.upper()


def wait_for_kernel(api, ref: str, wait_min: int) -> tuple[bool, str]:
    deadline = time.time() + max(1, wait_min) * 60
    last = "unknown"
    while time.time() < deadline:
        status = api.kernels_status(ref)
        last = status_name(getattr(status, "status", status))
        failure = str(getattr(status, "failure_message", "") or "")
        print(f"Kernel {ref}: {last}" + (f" ({failure})" if failure else ""), flush=True)
        if last in {"ERROR", "FAILED", "CANCELLED", "CANCELED"} or failure:
            return False, last + (f": {failure}" if failure else "")
        time.sleep(20)
    return False, f"timeout after {wait_min}m (last status {last})"


def parse_date(value: Any) -> datetime | None:
    if not value:
        return None
    if isinstance(value, datetime):
        return value if value.tzinfo else value.replace(tzinfo=timezone.utc)
    text = str(value).replace("Z", "+00:00")
    try:
        parsed = datetime.fromisoformat(text)
        return parsed if parsed.tzinfo else parsed.replace(tzinfo=timezone.utc)
    except ValueError:
        return None


def recent_submission_count(submissions: list[dict[str, Any]], now: datetime | None = None) -> int:
    now = now or datetime.now(timezone.utc)
    cutoff = now - timedelta(hours=24)
    count = 0
    for row in submissions:
        submitted_at = parse_date(row.get("date") or row.get("submitted_at"))
        if submitted_at and submitted_at >= cutoff:
            count += 1
    return count


def pending_submission_count(submissions: list[dict[str, Any]]) -> int:
    return sum(status_name(row.get("status", "")) == "PENDING" for row in submissions)


def normalize_submission(value: Any) -> dict[str, Any]:
    def get(name: str, default: Any = None) -> Any:
        return getattr(value, name, None) or default

    return {
        "ref": get("ref"),
        "date": str(get("date", "")),
        "description": get("description", ""),
        "file_name": get("file_name", ""),
        "status": str(get("status", "")),
        "public_score": str(get("public_score", "")),
        "private_score": str(get("private_score", "")),
        "error_description": get("error_description", ""),
    }


def fetch_submissions(api) -> list[dict[str, Any]]:
    values = api.competition_submissions(COMPETITION, page_size=100) or []
    return [normalize_submission(value) for value in values]


def update_ledger_scores(ledger: dict[str, Any], submissions: list[dict[str, Any]]) -> dict[str, Any]:
    by_ref = {str(row.get("ref")): row for row in submissions}
    for row in ledger.get("submissions", []):
        remote = by_ref.get(str(row.get("submission_ref")))
        if not remote:
            continue
        row["status"] = remote.get("status", row.get("status", ""))
        row["public_score"] = remote.get("public_score", row.get("public_score", ""))
        row["private_score"] = remote.get("private_score", row.get("private_score", ""))
        row["error_description"] = remote.get("error_description", "")
        row["last_polled_at"] = utc_now()
    ledger["updated_at"] = utc_now()
    return ledger


def doctor(api, username: str) -> dict[str, Any]:
    limits = api.competition_get_submission_limits(COMPETITION)
    submissions = fetch_submissions(api)
    return {
        "checked_at": utc_now(),
        "username": username,
        "competition": COMPETITION,
        "submission_limits": str(limits),
        "recent_submissions_24h": recent_submission_count(submissions),
        "recent_submissions": submissions[:10],
        "auth_method": "KGAT token injected into official SDK (no interactive introspection)",
    }


def main() -> int:
    args = parse_args()
    token = require_token()
    api, username = manual_api(token=token, discover_username=args.mode != "doctor")
    if args.mode == "doctor" and not username:
        raise RuntimeError("Could not resolve the Kaggle username; set optional KAGGLE_USERNAME secret to skip probing")
    ledger = read_json(LEDGER, {"updated_at": utc_now(), "submissions": []})

    if args.mode == "doctor":
        result = doctor(api, username)
        write_json(ROOT / "research" / "kaggle_doctor.json", result)
        print(json.dumps(result, indent=2))
        return 0

    submissions = fetch_submissions(api)
    ledger = update_ledger_scores(ledger, submissions)
    write_json(LEDGER, ledger)

    if args.mode == "poll":
        print("Score ledger refreshed")
        return 0

    pending = pending_submission_count(submissions)
    if pending >= 2:
        print(f"Submission limit reached ({pending} submissions are still pending); no new competition submission made")
        return 0

    if not args.candidate and select_candidate("", ledger) is None:
        print("No unsubmitted candidate selected; score ledger refreshed")
        return 0

    candidate = select_candidate(args.candidate, ledger)
    if candidate is None:
        print("No unsubmitted candidate selected; score ledger refreshed")
        return 0
    notebook = candidate_notebook(candidate)
    digest = notebook_hash(notebook)
    existing = next(
        (row for row in ledger.get("submissions", []) if row.get("notebook_sha256") == digest and row.get("submission_ref")),
        None,
    )
    if existing and not args.force:
        print(f"Candidate {candidate['candidate']} already submitted as {existing['submission_ref']}; use --force to resubmit")
        return 0

    quota = recent_submission_count(submissions)
    if quota >= 5:
        print(f"Daily submission limit reached ({quota}/24h); no submission made")
        return 0

    slug = candidate.get("slug") or f"gga-high-performance-{candidate['candidate']}"
    title = candidate.get("title") or f"GGA high performance {candidate['candidate']}"
    kernel_dir, metadata = prepare_kernel_dir(candidate, username, slug, title)
    result: dict[str, Any] = {
        "candidate": candidate["candidate"],
        "notebook": str(notebook.relative_to(ROOT)),
        "notebook_sha256": digest,
        "username": username,
        "kernel_ref": metadata["id"],
        "kernel_slug": slug,
        "title": title,
        "started_at": utc_now(),
        "metadata": metadata,
    }
    print(f"Pushing {result['kernel_ref']} from {result['notebook']}", flush=True)
    try:
        response = api.kernels_push(str(kernel_dir), timeout="32400", acc="NvidiaRtxPro6000")
        result.update(
            {
                "push_ref": getattr(response, "ref", ""),
                "kernel_version": getattr(response, "version_number", None),
                "kernel_url": getattr(response, "url", ""),
                "push_error": getattr(response, "error", ""),
                "invalid_model_sources": str(getattr(response, "invalid_model_sources", "")),
                "invalid_dataset_sources": str(getattr(response, "invalid_dataset_sources", "")),
                "invalid_kernel_sources": str(getattr(response, "invalid_kernel_sources", "")),
                "invalid_competition_sources": str(getattr(response, "invalid_competition_sources", "")),
            }
        )
        if result["push_error"]:
            raise RuntimeError(result["push_error"])
        if not result["kernel_version"]:
            raise RuntimeError("Kaggle did not return a kernel version number")

        ok, status = wait_for_kernel(api, result["kernel_ref"], args.wait_min)
        result["kernel_status"] = status
        if not ok:
            raise RuntimeError(f"Kernel run did not complete: {status}")

        if not args.no_submit:
            message = candidate.get("message") or f"GGA {candidate['candidate']}: top-10 synthesis, notebook {digest[:12]}"
            submission = api.competition_submit_code(
                "submission.parquet",
                message,
                COMPETITION,
                kernel=result["kernel_ref"],
                kernel_version=int(result["kernel_version"]),
            )
            result["submission_ref"] = getattr(submission, "ref", None)
            result["submission_message"] = getattr(submission, "message", "")
            if not result["submission_ref"]:
                raise RuntimeError("Kaggle did not return a submission reference")
            print(f"Submitted {result['kernel_ref']} V{result['kernel_version']} as submission {result['submission_ref']}")
    except Exception as exc:
        result["error"] = sanitize_error(exc, token)
        result["finished_at"] = utc_now()
        write_json(ROOT / "artifacts" / "kaggle" / f"{slug}-result.json", result)
        write_json(ROOT / "research" / "submission_error.txt", result["error"] + "\n")
        raise

    result["finished_at"] = utc_now()
    row = {
        "candidate": candidate["candidate"],
        "notebook": result["notebook"],
        "notebook_sha256": digest,
        "kernel_ref": result["kernel_ref"],
        "kernel_version": result["kernel_version"],
        "kernel_url": result["kernel_url"],
        "submission_ref": result.get("submission_ref"),
        "submitted_at": result["finished_at"],
        "status": "pending" if result.get("submission_ref") else "pushed",
        "public_score": "",
        "private_score": "",
        "message": candidate.get("message") or "",
    }
    ledger.setdefault("submissions", []).append(row)
    ledger["updated_at"] = utc_now()
    write_json(LEDGER, ledger)
    write_json(ROOT / "artifacts" / "kaggle" / f"{slug}-result.json", result)
    print(json.dumps(result, indent=2))
    return 0


if __name__ == "__main__":
    try:
        raise SystemExit(main())
    except SystemExit:
        raise
    except Exception as exc:
        from kaggle_session import sanitize_error

        message = sanitize_error(exc) + "\n"
        (ROOT / "research").mkdir(parents=True, exist_ok=True)
        (ROOT / "research" / "submission_error.txt").write_text(message, encoding="utf-8")
        print(message, file=__import__("sys").stderr)
        raise
