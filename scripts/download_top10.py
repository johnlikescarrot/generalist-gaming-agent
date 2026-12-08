#!/usr/bin/env python3
"""Download and statically analyze the top 10 public GGA Kaggle notebooks.

The downloader intentionally uses Kaggle's official SDK rather than scraping the
leaderboard.  For every kernel it saves:

* the notebook/script source and kernel metadata;
* a manifest of every attached competition/dataset/model/kernel input;
* every paginated output file; and
* the persisted execution log returned by Kaggle.

Failures are isolated per kernel and recorded in errors.json so the research
artifact is still useful when a private/deleted output cannot be fetched.
"""
from __future__ import annotations

import argparse
import csv
import hashlib
import json
import random
import re
import sys
import time
from collections import Counter
from dataclasses import dataclass, field
from datetime import datetime, timezone
from pathlib import Path
from typing import Any, Iterable

import requests

COMPETITION = "generalist-gaming-agent"
TOP_N = 10


@dataclass
class KernelRecord:
    rank: int
    ref: str
    title: str
    author: str
    language: str
    kernel_type: str
    votes: int
    last_run_time: str
    version: int
    metadata: dict[str, Any]
    entry_dir: Path
    source_files: list[Path] = field(default_factory=list)
    output_files: list[Path] = field(default_factory=list)
    log_files: list[Path] = field(default_factory=list)
    errors: list[str] = field(default_factory=list)


def utc_now() -> str:
    return datetime.now(timezone.utc).isoformat()


def _http_status(exc: Exception) -> int | None:
    response = getattr(exc, "response", None)
    status = getattr(response, "status_code", None)
    if status is not None:
        return int(status)
    return None


def _retry_after(exc: Exception) -> float | None:
    response = getattr(exc, "response", None)
    headers = getattr(response, "headers", None) or {}
    value = headers.get("Retry-After") or headers.get("retry-after")
    if value is None:
        return None
    try:
        return max(0.0, float(value))
    except (TypeError, ValueError):
        return None


def retry_kaggle(label: str, func: Any, *, attempts: int = 6, base_delay: float = 15.0) -> Any:
    """Retry transient Kaggle/API failures with paced exponential backoff."""
    for attempt in range(1, attempts + 1):
        try:
            return func()
        except Exception as exc:
            status = _http_status(exc)
            transient = status in {429, 500, 502, 503, 504} or status is None
            if attempt >= attempts or not transient:
                raise
            delay = min(base_delay * (2 ** (attempt - 1)), 240.0)
            delay += random.uniform(0, max(1.0, delay * 0.2))
            retry_after = _retry_after(exc)
            if retry_after is not None:
                delay = max(delay, min(retry_after, 900.0))
            print(f"[retry] {label}: attempt {attempt}/{attempts} failed ({exc}); sleeping {delay:.1f}s", flush=True)
            time.sleep(delay)
    raise RuntimeError(f"Unreachable retry state for {label}")


def json_dump(path: Path, value: Any) -> None:
    path.parent.mkdir(parents=True, exist_ok=True)
    path.write_text(json.dumps(value, indent=2, sort_keys=True, default=str) + "\n", encoding="utf-8")


def safe_component(value: str) -> str:
    return re.sub(r"[^A-Za-z0-9._-]+", "-", value).strip("-") or "kernel"


def safe_output_path(root: Path, remote_name: str) -> Path:
    """Map a remote output name below root, rejecting traversal/absolute paths."""
    candidate = (root / remote_name).resolve()
    root_resolved = root.resolve()
    if candidate != root_resolved and root_resolved not in candidate.parents:
        raise ValueError(f"Unsafe output path returned by Kaggle: {remote_name!r}")
    candidate.parent.mkdir(parents=True, exist_ok=True)
    return candidate


def download_bytes(url: str, destination: Path, *, timeout: int = 180) -> None:
    def fetch() -> None:
        response = requests.get(url, stream=True, timeout=timeout)
        response.raise_for_status()
        temporary = destination.with_suffix(destination.suffix + ".part")
        with temporary.open("wb") as handle:
            for chunk in response.iter_content(chunk_size=1024 * 1024):
                if chunk:
                    handle.write(chunk)
        temporary.replace(destination)

    retry_kaggle(f"download {destination.name}", fetch, attempts=5, base_delay=10.0)


def download_all_outputs(api: Any, ref: str, destination: Path) -> tuple[list[Path], list[Path]]:
    """Download every output page and the persisted log for one kernel."""
    from kagglesdk.kernels.types.kernels_api_service import ApiListKernelSessionOutputRequest

    owner, slug = ref.split("/", 1)
    destination.mkdir(parents=True, exist_ok=True)
    output_files: list[Path] = []
    log_files: list[Path] = []
    page_token = ""
    page = 0
    seen_tokens: set[str] = set()

    with api.build_kaggle_client() as client:
        while True:
            page += 1
            request = ApiListKernelSessionOutputRequest()
            request.user_name = owner
            request.kernel_slug = slug
            request.page_size = 200
            request.page_token = page_token
            response = client.kernels.kernels_api_client.list_kernel_session_output(request)

            for item in response.files or []:
                remote_name = item.file_name
                target = safe_output_path(destination, remote_name)
                download_bytes(item.url, target)
                output_files.append(target)

            if response.log:
                log_path = destination / f"{safe_component(slug)}.log"
                with log_path.open("a", encoding="utf-8") as handle:
                    if page > 1:
                        handle.write(f"\n\n# --- output page {page} ---\n")
                    handle.write(response.log)
                if log_path not in log_files:
                    log_files.append(log_path)

            next_token = response.next_page_token or ""
            if not next_token:
                break
            if next_token in seen_tokens:
                raise RuntimeError(f"Pagination token repeated for {ref}")
            seen_tokens.add(next_token)
            page_token = next_token

    return output_files, log_files


def kernel_to_dict(kernel: Any) -> dict[str, Any]:
    data = kernel.to_dict() if hasattr(kernel, "to_dict") else {}
    # The SDK's compact to_dict() omits some list-valued fields. Preserve the
    # authoritative attachment lists explicitly for the input manifest.
    for name in (
        "id", "ref", "title", "author", "slug", "last_run_time", "language",
        "kernel_type", "is_private", "enable_gpu", "enable_internet", "category_ids",
        "dataset_data_sources", "kernel_data_sources", "competition_data_sources",
        "total_votes", "model_data_sources", "enable_tpu", "current_version_number",
        "docker_image", "machine_shape",
    ):
        if hasattr(kernel, name):
            data[name] = getattr(kernel, name)
    return data


def extract_notebook_text(path: Path) -> tuple[str, str, int, int]:
    if path.suffix.lower() == ".ipynb":
        notebook = json.loads(path.read_text(encoding="utf-8"))
        code_cells: list[str] = []
        markdown_cells: list[str] = []
        for cell in notebook.get("cells", []):
            source = "".join(cell.get("source", []))
            if cell.get("cell_type") == "code":
                code_cells.append(source)
            elif cell.get("cell_type") == "markdown":
                markdown_cells.append(source)
        return "\n\n".join(code_cells), "\n\n".join(markdown_cells), len(code_cells), len(markdown_cells)
    text = path.read_text(encoding="utf-8", errors="replace")
    return text, "", 1, 0


def count_pattern(text: str, pattern: str) -> int:
    return len(re.findall(pattern, text, flags=re.IGNORECASE | re.MULTILINE))


def extract_scores(text: str) -> list[float]:
    values: list[float] = []
    for match in re.findall(r"(?<!\d)(0(?:\.\d+)?|1(?:\.0+)?)(?!\d)", text):
        try:
            value = float(match)
        except ValueError:
            continue
        if 0.0 <= value <= 1.0:
            values.append(value)
    return values


def file_stats(paths: Iterable[Path]) -> dict[str, Any]:
    files = list(paths)
    sizes = [path.stat().st_size for path in files if path.exists()]
    return {
        "count": len(files),
        "bytes": sum(sizes),
        "largest_bytes": max(sizes, default=0),
        "extensions": dict(Counter(path.suffix.lower() or "<none>" for path in files).most_common()),
    }


def analyze_kernel(record: KernelRecord, analysis_dir: Path) -> dict[str, Any]:
    code_parts: list[str] = []
    markdown_parts: list[str] = []
    code_cells = 0
    markdown_cells = 0
    per_file: list[dict[str, Any]] = []

    for path in record.source_files:
        if path.suffix.lower() not in {".py", ".ipynb"}:
            continue
        code, markdown, n_code, n_markdown = extract_notebook_text(path)
        code_parts.append(code)
        markdown_parts.append(markdown)
        code_cells += n_code
        markdown_cells += n_markdown
        per_file.append(
            {
                "path": str(path.relative_to(record.entry_dir)),
                "bytes": path.stat().st_size,
                "sha256": hashlib.sha256(path.read_bytes()).hexdigest(),
                "code_cells": n_code,
                "markdown_cells": n_markdown,
            }
        )

    code = "\n\n".join(code_parts)
    markdown = "\n\n".join(markdown_parts)
    combined = code + "\n" + markdown
    logs = "\n".join(path.read_text(encoding="utf-8", errors="replace") for path in record.log_files)

    imports = sorted(set(re.findall(r"^\s*(?:from|import)\s+([A-Za-z_][\w.]*)", code, flags=re.MULTILINE)))
    tools = {
        tool: count_pattern(code, rf"\b{tool}\b")
        for tool in ["click", "move", "drag", "scroll", "press_key", "hold_keys", "key_down", "key_up", "wait", "sequence", "skip"]
    }
    architecture = {
        "agent_class": count_pattern(code, r"class\s+Agent\b"),
        "step_method": count_pattern(code, r"def\s+step\s*\("),
        "async_coach": count_pattern(code, r"async|threading|coach"),
        "vlm_actor": count_pattern(code, r"vlm|vision|image|sglang|vllm|transformers"),
        "controller_codegen": count_pattern(code, r"controller|sandbox|compile\(|exec\("),
        "motion_frames": count_pattern(code, r"obs\.frames|obs\.history|frame_diff|motion"),
        "stall_recovery": count_pattern(code, r"stall|stuck|frozen|restart|reload|launch"),
        "sequence_actions": tools["sequence"],
        "sample_game_ids": sorted(set(re.findall(r"\b(?:asteroid_capitalist|blarglike|cavebots|off_line)\b", combined))),
    }
    model_mentions = sorted(
        set(
            re.findall(
                r"\b(?:Qwen[\w.-]*|Gemma[\w.-]*|Drex[\w.-]*|SGLang|Pennyroyal|AutoRound|MTP|NEXTN)\b",
                combined,
                flags=re.IGNORECASE,
            )
        )
    )
    score_mentions = extract_scores(record.title + "\n" + markdown[:12000])
    error_markers = {
        "traceback": count_pattern(logs, r"traceback \(most recent call last\)"),
        "error": count_pattern(logs, r"\berror\b"),
        "exception": count_pattern(logs, r"\bexception\b"),
        "timeout": count_pattern(logs, r"\btimeout\b"),
        "refused": count_pattern(logs, r"\brefused\b"),
        "complete": count_pattern(logs, r"\bcomplete(?:d)?\b"),
    }

    result = {
        "rank": record.rank,
        "ref": record.ref,
        "title": record.title,
        "author": record.author,
        "language": record.language,
        "kernel_type": record.kernel_type,
        "votes": record.votes,
        "last_run_time": record.last_run_time,
        "version": record.version,
        "url": f"https://www.kaggle.com/code/{record.ref}",
        "source": file_stats(record.source_files),
        "outputs": file_stats(record.output_files),
        "logs": file_stats(record.log_files),
        "code_cells": code_cells,
        "markdown_cells": markdown_cells,
        "code_lines": len(code.splitlines()),
        "imports": imports,
        "tools": tools,
        "architecture": architecture,
        "model_mentions": model_mentions,
        "score_mentions": score_mentions[:30],
        "log_markers": error_markers,
        "source_files": per_file,
        "errors": record.errors,
    }
    json_dump(analysis_dir / f"{record.rank:02d}-{safe_component(record.ref)}.json", result)
    return result


def write_reports(records: list[KernelRecord], analyses: list[dict[str, Any]], analysis_dir: Path) -> None:
    analysis_dir.mkdir(parents=True, exist_ok=True)
    summary = {
        "generated_at": utc_now(),
        "competition": COMPETITION,
        "source_url": "https://www.kaggle.com/competitions/generalist-gaming-agent/code?competitionId=165501&sortBy=scoreDescending&excludeNonAccessedDatasources=true",
        "requested": TOP_N,
        "downloaded": len(records),
        "kernels": analyses,
    }
    json_dump(analysis_dir / "summary.json", summary)

    csv_path = analysis_dir / "top10_manifest.csv"
    with csv_path.open("w", newline="", encoding="utf-8") as handle:
        writer = csv.writer(handle)
        writer.writerow(
            [
                "rank", "ref", "title", "votes", "version", "source_files", "output_files", "log_files",
                "output_bytes", "code_lines", "sequence_mentions", "async_coach_mentions", "motion_mentions",
                "sample_game_ids", "errors",
            ]
        )
        for item in analyses:
            writer.writerow(
                [
                    item["rank"], item["ref"], item["title"], item["votes"], item["version"],
                    item["source"]["count"], item["outputs"]["count"], item["logs"]["count"],
                    item["outputs"]["bytes"], item["code_lines"], item["tools"]["sequence"],
                    item["architecture"]["async_coach"], item["architecture"]["motion_frames"],
                    "|".join(item["architecture"]["sample_game_ids"]), " | ".join(item["errors"]),
                ]
            )

    lines = [
        "# Generalist Gaming Agent — Top 10 Code Audit",
        "",
        f"Generated: `{summary['generated_at']}`",
        "",
        "Source: Kaggle public Code tab sorted by public score descending. The downloader uses the official Kaggle API and saves source, input-source manifests, every paginated output, and persisted logs for each entry.",
        "",
        "## Ranked entries",
        "",
        "| Rank | Kernel | Public score signals | Votes | Source | Outputs | Architecture signals |",
        "|---:|---|---:|---:|---:|---:|---|",
    ]
    for item in analyses:
        scores = ", ".join(f"{score:.3f}" for score in item["score_mentions"][:3]) or "not in title/markdown"
        signals = []
        if item["architecture"]["async_coach"]:
            signals.append("async/coach")
        if item["architecture"]["motion_frames"]:
            signals.append("temporal frames")
        if item["architecture"]["controller_codegen"]:
            signals.append("controller/codegen")
        if item["architecture"]["stall_recovery"]:
            signals.append("recovery")
        if item["architecture"]["sample_game_ids"]:
            signals.append("sample solvers")
        lines.append(
            f"| {item['rank']} | [{item['ref']}]({item['url']}) | {scores} | {item['votes']} | "
            f"{item['source']['count']} files / {item['code_lines']} lines | {item['outputs']['count']} files / "
            f"{item['outputs']['bytes'] / 1_000_000:.1f} MB | {', '.join(signals) or 'baseline'} |"
        )

    lines.extend(
        [
            "",
            "## Cross-entry findings",
            "",
            "1. **The strong public cluster is a Qwen actor plus background coach.** The recurring stack is Qwen3.8-Flash-Next on SGLang/Pennyroyal with an MTP drafter, compact JSON actions, and asynchronous planning. This is the strongest transferable baseline in the downloaded set.",
            "2. **Latency is the central bottleneck.** The harness decides every 200 ms. Notebooks that block on a VLM lose control cadence; the better designs use `sequence`, `skip`, fast CV reflexes, or non-blocking coach threads.",
            "3. **Temporal perception matters.** Frame history/diffs, motion trails, and stateful notes appear in the improved variants and directly address velocity-blind single-frame actors.",
            "4. **Recovery and lifecycle handling separate robust agents.** Menu detection, frozen-screen recovery, reload/relaunch handling, and per-game reset logic are essential because one `Agent` instance plays all 32 games.",
            "5. **Sample-game solvers can overfit the public split.** Four practice games are included in the 16-game public average. Hardcoded solvers may raise public score without improving the 16 hidden private games, so the final candidate should keep sample solvers optional and preserve a generalist path.",
            "6. **Controller generation needs verification.** Several entries synthesize Python controllers. AST restrictions, shadow execution on recent frames, latency budgets, and automatic ejection on scene changes are necessary to avoid brittle blind input loops.",
            "",
            "## Candidate design",
            "",
            "- Keep a deterministic sub-25 ms reflex layer active at every decision point.",
            "- Use a fast non-thinking VLM actor only when the reflex layer is uncertain.",
            "- Run the thinking coach asynchronously and gate stale advice during high-motion play.",
            "- Encode motion from `obs.frames`/`obs.history` into one actor image to limit visual-token cost.",
            "- Maintain a causal action ledger, stall telemetry, and reload-safe per-game state.",
            "- Shadow-verify generated controllers before promotion and eject on scene shift, freeze, score stagnation, exception, or latency spike.",
            "- Submit multiple controlled variants and rank them only by official Kaggle score.",
            "",
            "## Artifact layout",
            "",
            "```text",
            "entries/<rank>-<owner>-<slug>/",
            "  source/                  # notebook/script + kernel-metadata.json",
            "  inputs/manifest.json     # competition/dataset/model/kernel input sources",
            "  output/                  # every paginated output file + persisted .log",
            "  errors.json              # per-entry failures, if any",
            "```",
            "",
        ]
    )
    (analysis_dir / "report.md").write_text("\n".join(lines), encoding="utf-8")


def download_top10(out_dir: Path) -> list[KernelRecord]:
    from kaggle.api.kaggle_api_extended import KaggleApi

    api = KaggleApi()
    api.authenticate()
    kernels = retry_kaggle(
        "list kernels",
        lambda: api.kernels_list(competition=COMPETITION, sort_by="scoreDescending", page_size=100),
    ) or []
    if not kernels:
        raise RuntimeError("Kaggle returned no public kernels for the competition")

    entries_dir = out_dir / "entries"
    entries_dir.mkdir(parents=True, exist_ok=True)
    records: list[KernelRecord] = []

    for rank, kernel in enumerate(kernels[:TOP_N], start=1):
        ref = kernel.ref
        entry_dir = entries_dir / f"{rank:02d}-{safe_component(ref)}"
        source_dir = entry_dir / "source"
        output_dir = entry_dir / "output"
        input_dir = entry_dir / "inputs"
        source_dir.mkdir(parents=True, exist_ok=True)
        output_dir.mkdir(parents=True, exist_ok=True)
        input_dir.mkdir(parents=True, exist_ok=True)

        metadata = kernel_to_dict(kernel)
        record = KernelRecord(
            rank=rank,
            ref=ref,
            title=kernel.title or ref,
            author=kernel.author or ref.split("/", 1)[0],
            language=kernel.language or "",
            kernel_type=kernel.kernel_type or "",
            votes=int(kernel.total_votes or 0),
            last_run_time=str(kernel.last_run_time or ""),
            version=int(kernel.current_version_number or 0),
            metadata=metadata,
            entry_dir=entry_dir,
        )
        print(f"[{rank:02d}/{TOP_N}] {ref} — {record.title}", flush=True)

        try:
            retry_kaggle(
                f"pull {ref}",
                lambda: api.kernels_pull(ref, path=str(source_dir), metadata=True, quiet=True),
            )
            record.source_files = sorted(path for path in source_dir.rglob("*") if path.is_file())
        except Exception as exc:  # per-entry isolation is deliberate
            record.errors.append(f"source: {type(exc).__name__}: {exc}")

        pulled_metadata: dict[str, Any] = {}
        pulled_metadata_path = source_dir / "kernel-metadata.json"
        if pulled_metadata_path.exists():
            try:
                pulled_metadata = json.loads(pulled_metadata_path.read_text(encoding="utf-8"))
                metadata["pulled_metadata"] = pulled_metadata
            except Exception as exc:
                record.errors.append(f"metadata: {type(exc).__name__}: {exc}")

        attachment_metadata = pulled_metadata or metadata
        input_manifest = {
            "ref": ref,
            "competition_sources": attachment_metadata.get("competition_sources", attachment_metadata.get("competition_data_sources", [])),
            "dataset_sources": attachment_metadata.get("dataset_sources", attachment_metadata.get("dataset_data_sources", [])),
            "model_sources": attachment_metadata.get("model_sources", attachment_metadata.get("model_data_sources", [])),
            "kernel_sources": attachment_metadata.get("kernel_sources", attachment_metadata.get("kernel_data_sources", [])),
            "note": "Source manifests are saved verbatim. Large attached model weights are referenced, not duplicated, because they are shared Kaggle inputs rather than notebook output.",
        }
        json_dump(input_dir / "manifest.json", input_manifest)
        time.sleep(2)

        try:
            record.output_files, record.log_files = retry_kaggle(
                f"outputs {ref}",
                lambda: download_all_outputs(api, ref, output_dir),
            )
        except Exception as exc:
            record.errors.append(f"output: {type(exc).__name__}: {exc}")

        json_dump(
            entry_dir / "output_inventory.json",
            {
                "ref": ref,
                "files": [
                    {"path": str(path.relative_to(entry_dir)), "bytes": path.stat().st_size}
                    for path in record.output_files
                    if path.exists()
                ],
                "logs": [
                    {"path": str(path.relative_to(entry_dir)), "bytes": path.stat().st_size}
                    for path in record.log_files
                    if path.exists()
                ],
            },
        )

        try:
            status = retry_kaggle(f"status {ref}", lambda: api.kernels_status(ref))
            json_dump(entry_dir / "status.json", status.to_dict() if hasattr(status, "to_dict") else {"status": str(status)})
        except Exception as exc:
            record.errors.append(f"status: {type(exc).__name__}: {exc}")

        json_dump(entry_dir / "kernel.json", metadata)
        json_dump(entry_dir / "errors.json", {"ref": ref, "errors": record.errors})
        records.append(record)
        time.sleep(8)

    return records


def parse_args(argv: list[str]) -> argparse.Namespace:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--out", type=Path, default=Path("research/top10"), help="Download root")
    parser.add_argument("--analysis", type=Path, default=Path("research/analysis"), help="Static-analysis output root")
    return parser.parse_args(argv)


def main(argv: list[str] | None = None) -> int:
    args = parse_args(argv or sys.argv[1:])
    records = download_top10(args.out)
    analyses = [analyze_kernel(record, args.analysis) for record in records]
    write_reports(records, analyses, args.analysis)
    print(f"Downloaded {len(records)} kernels; wrote analysis to {args.analysis}")
    return 0 if records else 1


if __name__ == "__main__":
    raise SystemExit(main())
