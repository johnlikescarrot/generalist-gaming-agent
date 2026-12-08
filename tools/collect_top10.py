#!/usr/bin/env python3
"""Collect the ten highest-ranked public Kaggle code entries and their inputs.

This script downloads source and output artifacts only; it never executes a
third-party notebook. Kaggle credentials are read exclusively from the
KAGGLE_API_TOKEN environment variable.
"""
from __future__ import annotations

import argparse
import json
import os
import re
import subprocess
import sys
import time
from datetime import datetime, timezone
from pathlib import Path
from typing import Any, Iterable
from urllib.parse import urlparse

COMPETITION = "generalist-gaming-agent"
TOP_N = 10
SAFE_COMPONENT = re.compile(r"[^A-Za-z0-9._-]+")
VALID_REF_PART = re.compile(r"^[A-Za-z0-9._-]+$")


def utc_now() -> str:
    return datetime.now(timezone.utc).isoformat(timespec="seconds")


def redact(text: str, token: str | None) -> str:
    return text.replace(token, "[REDACTED]") if token else text


def safe_component(value: str, fallback: str = "unknown") -> str:
    value = SAFE_COMPONENT.sub("-", str(value)).strip(".-_")
    return value[:96] or fallback


def canonical_kernel_ref(value: Any) -> str:
    """Normalize Kaggle refs/URLs without accepting arbitrary filesystem paths."""
    if not isinstance(value, str) or not value.strip():
        raise ValueError("kernel entry has no usable ref")
    value = value.strip()
    if value.startswith(("https://", "http://")):
        parsed = urlparse(value)
        parts = [part for part in parsed.path.split("/") if part]
        if parts and parts[0] in {"code", "kernels"}:
            parts = parts[1:]
        value = "/".join(parts)
    value = value.strip("/")
    parts = value.split("/")
    if len(parts) not in (2, 3) or any(not VALID_REF_PART.fullmatch(part) for part in parts):
        raise ValueError(f"invalid Kaggle kernel ref: {value!r}")
    if any(part in {".", ".."} for part in parts):
        raise ValueError(f"unsafe Kaggle kernel ref: {value!r}")
    return "/".join(parts)


def _json_payload(text: str) -> Any:
    """Parse JSON even when the CLI prepends a pagination-token notice."""
    decoder = json.JSONDecoder()
    for i, char in enumerate(text):
        if char not in "[{":
            continue
        try:
            value, _ = decoder.raw_decode(text[i:])
        except json.JSONDecodeError:
            continue
        if isinstance(value, (list, dict)):
            return value
    raise ValueError("Kaggle CLI did not return parseable JSON")


def parse_kernel_list(text: str) -> list[dict[str, Any]]:
    payload = _json_payload(text)
    if isinstance(payload, dict):
        payload = payload.get("kernels", payload.get("items", []))
    if not isinstance(payload, list):
        raise ValueError("expected a JSON list of kernels")
    rows: list[dict[str, Any]] = []
    for row in payload:
        if not isinstance(row, dict):
            continue
        try:
            ref = canonical_kernel_ref(row.get("ref") or row.get("url") or row.get("slug"))
        except ValueError:
            continue
        row = dict(row)
        row["ref"] = ref
        rows.append(row)
    return rows


def enrich_public_score(row: dict[str, Any]) -> dict[str, Any]:
    """Best-effort scrape of the public notebook page for score/version metadata."""
    parts = row["ref"].split("/")
    base_ref = "/".join(parts[:2])
    details: dict[str, Any]
    try:
        scripts_path = str(Path(__file__).resolve().parents[1] / "scripts")
        if scripts_path not in sys.path:
            sys.path.insert(0, scripts_path)
        from kaggle_utils import fetch_public_score

        details = fetch_public_score(base_ref)
    except Exception as exc:
        details = {"score": None, "best_version": None, "error": str(exc)}

    score = details.get("score")
    try:
        row["numeric_score"] = float(score) if score is not None else None
    except (TypeError, ValueError):
        row["numeric_score"] = None
    best_version = details.get("best_version")
    try:
        best_version = int(best_version) if best_version is not None else None
    except (TypeError, ValueError):
        best_version = None
    row["best_version"] = best_version
    row["score_details"] = details
    row["download_ref"] = f"{base_ref}/{best_version}" if best_version and len(parts) == 2 else row["ref"]
    return row


_LAST_KAGGLE_CALL = 0.0
_RATE_LIMIT_DELAYS = (60, 120, 240, 300)


def run_kaggle(args: list[str], *, env: dict[str, str], token: str, cwd: Path | None = None) -> subprocess.CompletedProcess[str]:
    """Run the Kaggle CLI with pacing and capped 429 backoff.

    Immediate retries can extend Kaggle's account-level rate limit, so wait at
    least one minute before retrying and honor a larger Retry-After hint when
    one is present. Command output is captured and never echoed to Actions logs.
    """
    global _LAST_KAGGLE_CALL
    pace = max(0.0, float(env.get("KAGGLE_PACE_SECONDS", "4")))
    since_last = time.monotonic() - _LAST_KAGGLE_CALL
    if _LAST_KAGGLE_CALL and since_last < pace:
        time.sleep(pace - since_last)

    result: subprocess.CompletedProcess[str]
    retries = 0
    for attempt in range(len(_RATE_LIMIT_DELAYS) + 1):
        result = subprocess.run(
            ["kaggle", *args],
            cwd=str(cwd) if cwd else None,
            env=env,
            text=True,
            stdout=subprocess.PIPE,
            stderr=subprocess.PIPE,
            check=False,
        )
        _LAST_KAGGLE_CALL = time.monotonic()
        output = f"{result.stdout}\n{result.stderr}"
        rate_limited = result.returncode != 0 and (
            "429" in output or "too many requests" in output.lower() or "rate limit" in output.lower()
        )
        if not rate_limited or attempt >= len(_RATE_LIMIT_DELAYS):
            break
        delay = _RATE_LIMIT_DELAYS[attempt]
        retry_after = re.search(r"retry[- ]after[:\s]+(\d+)", output, flags=re.IGNORECASE)
        if retry_after:
            delay = max(delay, int(retry_after.group(1)))
        time.sleep(delay)
        retries += 1
    result.rate_limit_retries = retries
    return result


def save_command_result(
    directory: Path,
    stem: str,
    result: subprocess.CompletedProcess[str],
    token: str,
) -> dict[str, Any]:
    directory.mkdir(parents=True, exist_ok=True)
    (directory / f"{stem}.stdout.txt").write_text(redact(result.stdout, token), encoding="utf-8")
    (directory / f"{stem}.stderr.txt").write_text(redact(result.stderr, token), encoding="utf-8")
    return {
        "returncode": result.returncode,
        "ok": result.returncode == 0,
        "rate_limit_retries": getattr(result, "rate_limit_retries", 0),
    }


def clean_source_refs(value: Any) -> list[str]:
    """Return only conservative owner/slug[/version] identifiers."""
    if not isinstance(value, list):
        return []
    refs: list[str] = []
    for item in value:
        if not isinstance(item, str):
            continue
        try:
            refs.append(canonical_kernel_ref(item))
        except ValueError:
            # Non-kernel sources are validated by their kind-specific downloader.
            continue
    return refs


def clean_owner_slug(value: Any) -> str | None:
    if not isinstance(value, str):
        return None
    value = value.strip().strip("/")
    parts = value.split("/")
    if len(parts) != 2 or any(not VALID_REF_PART.fullmatch(part) or part in {".", ".."} for part in parts):
        return None
    return "/".join(parts)


def download_external_source(
    kind: str,
    ref: str,
    root: Path,
    env: dict[str, str],
    token: str,
) -> dict[str, Any]:
    source_dir = root / "inputs" / kind / safe_component(ref.replace("/", "--"))
    source_dir.mkdir(parents=True, exist_ok=True)
    status_path = source_dir / "download-status.json"
    if status_path.exists():
        try:
            previous = json.loads(status_path.read_text(encoding="utf-8"))
            if previous.get("ref") == ref and previous.get("ok") is True:
                return previous
        except (OSError, json.JSONDecodeError):
            pass

    actual_ref = ref
    if kind == "competitions":
        args = ["competitions", "download", ref, "--path", str(source_dir), "--quiet", "--force"]
    elif kind == "datasets":
        args = ["datasets", "download", "-d", ref, "--path", str(source_dir), "--quiet", "--force"]
    elif kind == "models":
        parts = ref.split("/")
        if len(parts) == 4:
            listing = run_kaggle(
                ["models", "variations", "versions", "list", ref, "--format", "json"],
                env=env,
                token=token,
            )
            if listing.returncode != 0:
                status = {
                    "kind": kind, "ref": ref, "ok": False,
                    "error": redact(listing.stderr, token)[-4000:] or "could not list model versions",
                }
                status_path.write_text(json.dumps(status, indent=2), encoding="utf-8")
                return status
            try:
                versions = _json_payload(listing.stdout)
                if isinstance(versions, dict):
                    versions = versions.get("versions", versions.get("items", []))
                version_numbers = [
                    int(item.get("versionNumber", item.get("version_number", item.get("version"))))
                    for item in versions if isinstance(item, dict)
                    and item.get("versionNumber", item.get("version_number", item.get("version"))) is not None
                ]
                if not version_numbers:
                    raise ValueError("no version number returned")
                actual_ref = f"{ref}/{max(version_numbers)}"
            except (TypeError, ValueError, json.JSONDecodeError) as exc:
                status = {"kind": kind, "ref": ref, "ok": False, "error": f"could not resolve latest model version: {exc}"}
                status_path.write_text(json.dumps(status, indent=2), encoding="utf-8")
                return status
        elif len(parts) != 5:
            status = {"kind": kind, "ref": ref, "ok": False, "error": "model ref needs owner/model/framework/variation[/version]"}
            status_path.write_text(json.dumps(status, indent=2), encoding="utf-8")
            return status
        args = [
            "models", "variations", "versions", "download", actual_ref,
            "--path", str(source_dir), "--quiet", "--force",
        ]
    else:
        raise ValueError(f"unsupported source type: {kind}")

    result = run_kaggle(args, env=env, token=token)
    command_status = save_command_result(source_dir, "download", result, token)
    status = {"kind": kind, "ref": ref, "resolved_ref": actual_ref, **command_status}
    if not status["ok"]:
        status["error"] = (redact(result.stderr, token) or redact(result.stdout, token))[-4000:]
    status_path.write_text(json.dumps(status, indent=2, ensure_ascii=False), encoding="utf-8")
    return status


def download_kernel_outputs(
    ref: str,
    output_dir: Path,
    log_dir: Path,
    env: dict[str, str],
    token: str,
) -> dict[str, Any]:
    """Download every output page using the CLI's opaque page tokens."""
    output_dir.mkdir(parents=True, exist_ok=True)
    log_dir.mkdir(parents=True, exist_ok=True)
    page_token: str | None = None
    seen_tokens: set[str] = set()
    page_results: list[dict[str, Any]] = []
    for page in range(1, 101):
        args = [
            "kernels", "output", ref, "--path", str(output_dir), "--force", "--quiet", "--page-size", "200",
        ]
        if page_token:
            args.extend(["--page-token", page_token])
        result = run_kaggle(args, env=env, token=token)
        page_status = save_command_result(log_dir, f"output-page-{page:03d}", result, token)
        page_results.append(page_status)
        if not page_status["ok"]:
            break
        output = f"{result.stdout}\n{result.stderr}"
        match = re.search(r"next page token:\s*(\S+)", output, flags=re.IGNORECASE)
        next_token = match.group(1) if match else None
        if not next_token:
            break
        if next_token in seen_tokens:
            page_results[-1]["ok"] = False
            page_results[-1]["error"] = "Kaggle repeated an output page token"
            break
        seen_tokens.add(next_token)
        page_token = next_token
    else:
        page_results[-1]["ok"] = False
        page_results[-1]["error"] = "output pagination exceeded 100 pages"

    status = {
        "ref": ref,
        "pages": len(page_results),
        "files": sum(1 for path in output_dir.rglob("*") if path.is_file()),
        "ok": bool(page_results) and all(page.get("ok") for page in page_results),
        "rate_limit_retries": sum(page.get("rate_limit_retries", 0) for page in page_results),
        "page_results": page_results,
    }
    (log_dir / "output-download-status.json").write_text(json.dumps(status, indent=2), encoding="utf-8")
    return status


def download_kernel_dependency(
    ref: str,
    root: Path,
    env: dict[str, str],
    token: str,
) -> dict[str, Any]:
    directory = root / "inputs" / "kernel-dependencies" / safe_component(ref.replace("/", "--"))
    source_dir = directory / "source"
    source_dir.mkdir(parents=True, exist_ok=True)
    pull = run_kaggle(["kernels", "pull", ref, "--path", str(source_dir), "--metadata"], env=env, token=token)
    pull_status = save_command_result(directory, "pull", pull, token)
    output_dir = directory / "output"
    output_status = download_kernel_outputs(ref, output_dir, directory / "output-download-logs", env, token)
    logs = run_kaggle(["kernels", "logs", ref], env=env, token=token)
    (directory / "kernel-run.log").write_text(redact(logs.stdout, token), encoding="utf-8")
    (directory / "kernel-run.stderr.txt").write_text(redact(logs.stderr, token), encoding="utf-8")
    status = {
        "kind": "kernel-dependency",
        "ref": ref,
        "source_ok": pull_status["ok"],
        "output_ok": output_status["ok"],
        "logs_ok": logs.returncode == 0,
        "ok": pull_status["ok"] and output_status["ok"] and logs.returncode == 0,
    }
    (directory / "download-status.json").write_text(json.dumps(status, indent=2), encoding="utf-8")
    return status


def load_metadata(directory: Path) -> dict[str, Any] | None:
    path = directory / "source" / "kernel-metadata.json"
    try:
        payload = json.loads(path.read_text(encoding="utf-8"))
    except (OSError, json.JSONDecodeError):
        return None
    return payload if isinstance(payload, dict) else None


def collect(output: Path, *, limit: int = TOP_N) -> int:
    token = os.environ.get("KAGGLE_API_TOKEN", "")
    if not token:
        print("KAGGLE_API_TOKEN is not set. Add it as a GitHub Actions repository secret.", file=sys.stderr)
        return 2

    env = dict(os.environ)
    env["KAGGLE_API_TOKEN"] = token
    output.mkdir(parents=True, exist_ok=True)
    entries_dir = output / "entries"
    entries_dir.mkdir(parents=True, exist_ok=True)

    command = [
        "kernels", "list", "--competition", COMPETITION, "--kernel-type", "notebook",
        "--sort-by", "scoreDescending", "--page-size", str(limit), "--format", "json",
    ]
    listing = run_kaggle(command, env=env, token=token)
    (output / "ranking.stdout.txt").write_text(redact(listing.stdout, token), encoding="utf-8")
    (output / "ranking.stderr.txt").write_text(redact(listing.stderr, token), encoding="utf-8")
    if listing.returncode != 0:
        print("Kaggle could not list competition notebooks; see ranking.stderr.txt in the artifact.", file=sys.stderr)
        return 1

    try:
        rows = parse_kernel_list(listing.stdout)
    except ValueError as exc:
        print(f"Could not parse Kaggle's ranked kernel listing: {exc}", file=sys.stderr)
        return 1

    seen: set[str] = set()
    ranked: list[dict[str, Any]] = []
    for row in rows:
        ref = row["ref"]
        if ref in seen:
            continue
        seen.add(ref)
        ranked.append(row)
        if len(ranked) >= limit:
            break

    for position, row in enumerate(ranked):
        enrich_public_score(row)
        if position + 1 < len(ranked):
            time.sleep(1)

    ranking = {
        "competition": COMPETITION,
        "collected_at_utc": utc_now(),
        "sort": "scoreDescending",
        "rank_basis": "Kaggle kernels list API ordering, with best-effort numeric score/version enrichment from each public code page",
        "requested_entries": limit,
        "entries_returned": len(ranked),
        "entries": [],
    }
    (output / "ranking.json").write_text(json.dumps(ranking, indent=2, ensure_ascii=False), encoding="utf-8")
    if len(ranked) < limit:
        print(f"Warning: Kaggle returned {len(ranked)} entries; {limit} were requested.", file=sys.stderr)

    results: list[dict[str, Any]] = []
    issues: list[str] = []
    for position, row in enumerate(ranked, start=1):
        ref = row["ref"]
        parts = ref.split("/")
        dir_name = f"{position:02d}-{safe_component(parts[0])}-{safe_component(parts[1])}"
        entry_dir = entries_dir / dir_name
        source_dir = entry_dir / "source"
        output_dir = entry_dir / "output"
        entry_dir.mkdir(parents=True, exist_ok=True)
        source_dir.mkdir(parents=True, exist_ok=True)
        output_dir.mkdir(parents=True, exist_ok=True)

        download_ref = row.get("download_ref") or ref
        pull = run_kaggle(["kernels", "pull", download_ref, "--path", str(source_dir), "--metadata"], env=env, token=token)
        pull_status = save_command_result(entry_dir, "source-download", pull, token)
        if not pull_status["ok"]:
            issues.append(f"source download failed for rank {position}: {ref}")

        output_status = download_kernel_outputs(
            download_ref, output_dir, entry_dir / "output-download-logs", env, token
        )
        logs_result = run_kaggle(["kernels", "logs", download_ref], env=env, token=token)
        (entry_dir / "kernel-run.log").write_text(redact(logs_result.stdout, token), encoding="utf-8")
        (entry_dir / "kernel-run.stderr.txt").write_text(redact(logs_result.stderr, token), encoding="utf-8")
        if logs_result.returncode != 0:
            (entry_dir / "kernel-run-status.json").write_text(
                json.dumps({"ok": False, "returncode": logs_result.returncode}, indent=2), encoding="utf-8"
            )

        results.append({
            "rank": position,
            "ref": ref,
            "download_ref": download_ref,
            "title": row.get("title"),
            "author": row.get("author"),
            "lastRunTime": row.get("lastRunTime"),
            "totalVotes": row.get("totalVotes"),
            "numeric_score": row.get("numeric_score"),
            "best_version": row.get("best_version"),
            "score_details": row.get("score_details"),
            "directory": str(entry_dir.relative_to(output)),
            "source_download": pull_status,
            "output_download": output_status,
            "logs_download": {"ok": logs_result.returncode == 0, "returncode": logs_result.returncode},
        })
        score = row.get("numeric_score")
        score_label = f" score={score:.3f}" if isinstance(score, (int, float)) else " score=unknown"
        print(f"[{position:02d}/{len(ranked):02d}] {ref}:{score_label} source={'ok' if pull_status['ok'] else 'FAILED'}")

    # Download competition data once, then every direct input source listed in
    # each retrieved kernel's metadata. Archives are kept intact for auditability.
    source_statuses: list[dict[str, Any]] = []
    competition_refs = {COMPETITION}
    dataset_refs: set[str] = set()
    model_refs: set[str] = set()
    kernel_refs: set[str] = set()
    for result in results:
        metadata = load_metadata(output / result["directory"])
        if not metadata:
            continue
        for ref in metadata.get("competition_sources", []) if isinstance(metadata.get("competition_sources"), list) else []:
            if isinstance(ref, str):
                source = ref.strip().strip("/")
                if VALID_REF_PART.fullmatch(source) and source not in {".", ".."}:
                    competition_refs.add(source)
        for raw in metadata.get("dataset_sources", []) if isinstance(metadata.get("dataset_sources"), list) else []:
            ref = clean_owner_slug(raw)
            if ref:
                dataset_refs.add(ref)
        for raw in metadata.get("model_sources", []) if isinstance(metadata.get("model_sources"), list) else []:
            if isinstance(raw, str):
                ref = raw.strip().strip("/")
                if len(ref.split("/")) in (4, 5) and all(VALID_REF_PART.fullmatch(p) and p not in {".", ".."} for p in ref.split("/")):
                    model_refs.add(ref)
        kernel_refs.update(clean_source_refs(metadata.get("kernel_sources", [])))

    for ref in sorted(competition_refs):
        status = download_external_source("competitions", ref, output, env, token)
        source_statuses.append(status)
        if not status["ok"]:
            issues.append(f"competition data download failed: {ref}")
    for ref in sorted(dataset_refs):
        status = download_external_source("datasets", ref, output, env, token)
        source_statuses.append(status)
        if not status["ok"]:
            issues.append(f"dataset download failed: {ref}")
    for ref in sorted(model_refs):
        status = download_external_source("models", ref, output, env, token)
        source_statuses.append(status)
        if not status["ok"]:
            issues.append(f"model download failed: {ref}")
    for ref in sorted(kernel_refs):
        status = download_kernel_dependency(ref, output, env, token)
        source_statuses.append(status)
        if not status["ok"]:
            issues.append(f"kernel dependency download failed: {ref}")

    ranking["entries"] = results
    ranking["source_downloads"] = source_statuses
    ranking["issues"] = issues
    (output / "ranking.json").write_text(json.dumps(ranking, indent=2, ensure_ascii=False), encoding="utf-8")

    try:
        analysis = subprocess.run(
            [sys.executable, str(Path(__file__).with_name("analyze_top10.py")), "--root", str(output)],
            text=True,
            stdout=subprocess.PIPE,
            stderr=subprocess.STDOUT,
            check=False,
        )
        (output / "analysis-run.log").write_text(analysis.stdout, encoding="utf-8")
        if analysis.returncode != 0:
            issues.append("static analysis report generation failed")
            ranking["issues"] = issues
            (output / "ranking.json").write_text(json.dumps(ranking, indent=2, ensure_ascii=False), encoding="utf-8")
    except OSError as exc:
        issues.append(f"static analysis could not start: {exc}")

    optional_failures = [
        f"rank {entry['rank']} ({entry['ref']}): {kind} unavailable"
        for entry in results
        for kind, ok in (
            ("output files", entry["output_download"]["ok"]),
            ("execution logs", entry["logs_download"]["ok"]),
        )
        if not ok
    ]
    issues.extend(optional_failures)
    manifest = {
        "competition": COMPETITION,
        "created_at_utc": utc_now(),
        "requested_entries": limit,
        "entries_collected": len(results),
        "all_sources_downloaded": not any(not status.get("ok", False) for status in source_statuses),
        "all_entry_code_downloads_succeeded": all(entry["source_download"]["ok"] for entry in results),
        "all_requested_downloads_succeeded": not issues and not optional_failures and len(results) == limit,
        "optional_or_missing_outputs_and_logs": optional_failures,
        "notes": [
            "Rank reflects Kaggle's scoreDescending API order; numeric public score and best version are enriched from each notebook page when available.",
            "Notebook code was downloaded but never executed.",
            "Kaggle input archives and notebook outputs are stored under inputs/ and entries/.",
            "The browser URL's excludeNonAccessedDatasources filter has no equivalent option in the current Kaggle CLI; inaccessible inputs are recorded as download failures.",
        ],
        "issues": issues,
    }
    (output / "manifest.json").write_text(json.dumps(manifest, indent=2, ensure_ascii=False), encoding="utf-8")
    print(f"Collected {len(results)} ranked entry sources; {len(source_statuses)} dependency/data sources processed.")
    if issues:
        print(f"Collection finished with {len(issues)} issue(s); details are in manifest.json.", file=sys.stderr)
        return 1
    if len(results) != limit:
        return 1
    return 0


def main(argv: Iterable[str] | None = None) -> int:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--output", type=Path, required=True, help="Destination for the collected artifact")
    parser.add_argument("--limit", type=int, default=TOP_N, choices=range(1, TOP_N + 1))
    args = parser.parse_args(argv)
    return collect(args.output, limit=args.limit)


if __name__ == "__main__":
    raise SystemExit(main())
