#!/usr/bin/env python3
"""Analyze a downloaded top-10 notebook artifact and build a reviewable candidate.

Only derived reports and the selected public baseline notebook are written to
Git.  The raw artifact stays under the ignored ``artifacts/`` directory.
"""
from __future__ import annotations

import argparse
import difflib
import json
import re
import shutil
from collections import Counter
from pathlib import Path
from typing import Any

from kaggle_utils import read_json, write_json

ROOT = Path(__file__).resolve().parents[1]
COMPETITION = "generalist-gaming-agent"

FEATURE_PATTERNS = {
    "sglang": r"\bsglang\b",
    "qwen": r"qwen",
    "background_coach": r"background.?coach|coach_thread|COACH_EVERY",
    "stateful_coach": r"stateful|coach_history|prefix.?cache",
    "fast_actor": r"fast.?actor|ACT_SECONDS|ACTOR",
    "closed_loop_controller": r"def\s+(?:ctl|control)\s*\(|CTL_HZ|closed.?loop",
    "turn_mode": r"turn.?mode|TURN_SETTLE|MODE:\s*turns",
    "game_area_crop": r"game.?area|_crop|CROP",
    "program_commit": r"program.?commit|_program_end|COMMIT",
    "motion_mask": r"motion.?mask|_motion",
    "grid_helpers": r"\bgrid\b|_GRID",
    "sample_game_solvers": r"sample.?game|off_line|asteroid|solver",
    "speculative_decoding": r"speculative|MTP|drafter",
    "prebuilt_cache": r"cache.?builder|prebuilt|SM120",
    "failure_notes": r"failure.?notes|lesson|journal",
    "cycle_detection": r"cycle|loop.?detect|no.?op",
    "controller_trial": r"\btrial\s*\(|rollback",
    "lead_prediction": r"\blead\s*\(|lead.?predict",
    "drag_fix": r"drag.?fix|drag\s*\(",
    "score_parser": r"score.?parser|_score|stagnation",
}

KEY_CONSTANTS = re.compile(
    r"^([A-Z][A-Z0-9_]{2,})\s*=\s*([^\n]{1,220})$", re.M
)
MODEL_RE = re.compile(
    r"[A-Za-z0-9_.-]+/[A-Za-z0-9_.-]*(?:qwen|gemma|llama|flash|drafter|autoround)[A-Za-z0-9_.-]*",
    re.I,
)
TOKEN_RE = re.compile(r"KGAT_[A-Za-z0-9_-]{12,}")


def source(cell: dict[str, Any]) -> str:
    value = cell.get("source", "")
    return "".join(value) if isinstance(value, list) else str(value)


def code_of(notebook: dict[str, Any]) -> str:
    return "\n\n".join(source(cell) for cell in notebook.get("cells", []) if cell.get("cell_type") == "code")


def markdown_of(notebook: dict[str, Any]) -> str:
    return "\n\n".join(source(cell) for cell in notebook.get("cells", []) if cell.get("cell_type") == "markdown")


def metadata_id(path: Path) -> str:
    for parent in (path.parent, path.parent.parent):
        candidate = parent / "kernel-metadata.json"
        if candidate.exists():
            try:
                value = read_json(candidate, {})
                if isinstance(value, dict) and value.get("id"):
                    return str(value["id"])
            except Exception:
                pass
    return ""


def match_ref(path: Path, notebook: dict[str, Any], ref: str) -> int:
    owner, slug = ref.lower().split("/", 1)
    path_text = path.as_posix().lower()
    meta = metadata_id(path).lower()
    title = markdown_of(notebook)[:4000].lower()
    score = 0
    if meta == ref.lower():
        score += 200
    if owner in path_text and slug in path_text:
        score += 120
    elif slug in path_text:
        score += 60
    # Archive bundles contain both the best-scoring and latest version. Prefer
    # the exact public-score version when metadata IDs otherwise tie.
    if "source_best" in path_text:
        score += 50
    if owner in title and slug in title:
        score += 30
    return score


def summarize(path: Path, ref: str | None = None, score: float | None = None) -> dict[str, Any]:
    notebook = read_json(path, {})
    code = code_of(notebook)
    markdown = markdown_of(notebook)
    constants = {name: value.strip() for name, value in KEY_CONSTANTS.findall(code)}
    key_constants = {
        name: value
        for name, value in constants.items()
        if any(
            token in name
            for token in (
                "ACT", "COACH", "TURN", "CTL", "CACHE", "CROP", "MODEL", "SGLANG",
                "TIMEOUT", "CONTEXT", "IMAGE", "PROGRAM", "COMMIT", "WARMUP", "THREAD",
                "TEMPERATURE", "MAX_TOKENS", "PROBE", "START", "GRID", "HISTORY",
            )
        )
    }
    features = {name: bool(re.search(pattern, code, re.I | re.S)) for name, pattern in FEATURE_PATTERNS.items()}
    return {
        "path": str(path),
        "ref": ref,
        "score": score,
        "metadata_id": metadata_id(path),
        "cells": len(notebook.get("cells", [])),
        "code_cells": sum(cell.get("cell_type") == "code" for cell in notebook.get("cells", [])),
        "code_lines": code.count("\n") + 1,
        "code_chars": len(code),
        "sha256": __import__("hashlib").sha256(path.read_bytes()).hexdigest(),
        "features": features,
        "constants": key_constants,
        "model_refs": sorted(set(MODEL_RE.findall(code)))[:30],
        "tools_mentioned": sorted(
            set(
                re.findall(
                    r"\b(click|move|drag|scroll|press_key|hold_keys|key_down|key_up|wait|sequence|skip)\b",
                    code,
                )
            )
        ),
        "has_agent_write": bool(
            re.search(r"%%writefile\s+/kaggle/working/agent\.py", code)
            or ("agent.py" in code and "%%writefile" in code)
            or ("/kaggle/working/agent.py" in code and "write_text" in code)
        ),
        "has_server": "GGAInferenceServer" in code and bool(re.search(r"\.run\s*\(", code)),
        "has_internet_install": bool(re.search(r"pip\s+install|https?://", code)),
        "credential_literal": bool(TOKEN_RE.search(code + markdown)),
        "markdown_excerpt": re.sub(r"\s+", " ", markdown)[:1800],
    }


def discover(input_root: Path) -> list[Path]:
    return sorted(path for path in input_root.rglob("*.ipynb") if path.is_file())


def select_entries(paths: list[Path], snapshot: list[dict[str, Any]]) -> tuple[list[dict[str, Any]], list[dict[str, Any]]]:
    summaries = [summarize(path) for path in paths]
    selected: list[dict[str, Any]] = []
    used: set[str] = set()
    for expected in snapshot:
        ref = expected["ref"]
        candidates = []
        for path, summary in zip(paths, summaries):
            strength = match_ref(path, read_json(path, {}), ref)
            if strength:
                candidates.append((strength, path, summary))
        if candidates:
            _, path, summary = max(candidates, key=lambda row: (row[0], row[2]["code_lines"]))
            summary = dict(summary)
            summary.update({"ref": ref, "score": expected.get("score"), "match_strength": max(candidates)[0]})
            selected.append(summary)
            used.add(str(path))
        else:
            selected.append({"ref": ref, "score": expected.get("score"), "missing": True})
    unmatched = [summary for path, summary in zip(paths, summaries) if str(path) not in used]
    return selected, unmatched


def write_notebook_diffs(selected: list[dict[str, Any]], output_root: Path) -> list[dict[str, Any]]:
    """Write compact public-code diffs against the top-scoring notebook."""
    output_root.mkdir(parents=True, exist_ok=True)
    usable = [row for row in selected if not row.get("missing")]
    if not usable:
        return []
    baseline = usable[0]
    baseline_code = code_of(read_json(Path(baseline["path"]), {})).splitlines()
    index = []
    for row in usable[1:]:
        other_code = code_of(read_json(Path(row["path"]), {})).splitlines()
        lines = list(
            difflib.unified_diff(
                baseline_code,
                other_code,
                fromfile=baseline["ref"],
                tofile=row["ref"],
                n=3,
                lineterm="",
            )
        )
        truncated = len(lines) > 8000
        if truncated:
            lines = lines[:8000] + ["... diff truncated at 8000 lines ..."]
        path = output_root / f"{int(row['rank']):02d}-{row['ref'].replace('/', '-')}.diff"
        path.write_text("\n".join(lines) + "\n", encoding="utf-8")
        index.append(
            {
                "rank": row["rank"],
                "ref": row["ref"],
                "score": row.get("score"),
                "path": str(path.relative_to(ROOT)),
                "diff_lines": len(lines),
                "truncated": truncated,
            }
        )
    write_json(output_root / "index.json", index)
    return index


def render_report(selected: list[dict[str, Any]], unmatched: list[dict[str, Any]], candidate: dict[str, Any]) -> str:
    lines = [
        "# Top-10 GGA notebook analysis",
        "",
        "Generated by `scripts/process_archive.py` from a GitHub Actions download artifact. ",
        "Scores are the public best-score snapshot in `research/notebooks.json`; ",
        "author claims are not treated as controlled experimental evidence.",
        "",
        "## Ranked inventory",
        "",
        "| Rank | Notebook | Score | Version / match | Code lines | Coach | Actor | Controller | Turn mode | Crop | Cache |",
        "|---:|---|---:|---|---:|---|---|---|---|---|",
    ]
    for rank, row in enumerate(selected, 1):
        if row.get("missing"):
            lines.append(f"| {rank} | `{row['ref']}` | {row.get('score')} | missing from artifact | — | — | — | — | — | — | — |")
            continue
        f = row["features"]
        yes = lambda key: "✓" if f.get(key) else "—"
        lines.append(
            f"| {rank} | `{row['ref']}` | {row.get('score')} | {row.get('metadata_id') or 'matched by path'} "
            f"| {row['code_lines']} | {yes('background_coach')} | {yes('fast_actor')} | "
            f"{yes('closed_loop_controller')} | {yes('turn_mode')} | {yes('game_area_crop')} | {yes('prebuilt_cache')} |"
        )

    lines += ["", "## Per-entry findings", ""]
    for rank, row in enumerate(selected, 1):
        lines += [f"### {rank}. `{row['ref']}` — {row.get('score')}", ""]
        if row.get("missing"):
            lines += ["Not present in the downloaded artifact; do not infer its implementation from the title.", ""]
            continue
        lines += [
            f"- Notebook: `{row['path']}`",
            f"- SHA-256: `{row['sha256']}`",
            f"- Size: {row['code_lines']} code lines, {row['cells']} cells",
            f"- Model references: {', '.join(row['model_refs']) or 'none detected'}",
            f"- Tools: {', '.join(row['tools_mentioned']) or 'none detected'}",
            f"- Agent writer: {row['has_agent_write']}; inference server: {row['has_server']}",
            f"- Internet/install references: {row['has_internet_install']}; credential literal: {row['credential_literal']}",
            "- Detected features: " + ", ".join(key for key, value in row["features"].items() if value),
            "- Key constants:",
        ]
        for name, value in list(row["constants"].items())[:45]:
            lines.append(f"  - `{name} = {value}`")
        lines += ["", "Author summary / claims:", "", row["markdown_excerpt"], ""]

    if unmatched:
        lines += ["## Unmatched notebooks in artifact", ""]
        for row in unmatched:
            lines.append(f"- `{row['path']}` ({row['code_lines']} lines, metadata `{row['metadata_id'] or 'unknown'}`)")

    counts = Counter()
    for row in selected:
        for key, value in row.get("features", {}).items():
            counts[key] += int(value)
    lines += [
        "",
        "## Cross-entry synthesis",
        "",
        "The public entries are largely derivatives, not ten independent solutions. ",
        "Feature frequency across the ten ranked entries:",
        "",
        "| Feature | Entries |",
        "|---|---:|",
    ]
    for name, count in counts.most_common():
        lines.append(f"| {name} | {count} |")

    lines += [
        "",
        "### Highest-value experiment matrix",
        "",
        "1. **Baseline:** exact best-scoring public version, unchanged, to measure account/run noise.",
        "2. **Safety/determinism:** baseline plus action guard, fixed hash seed and CUDA workspace; no policy change.",
        "3. **Latency:** reduce routine coach thinking/replan cadence only after scene changes and first turns; preserve deep thinking for stalls.",
        "4. **Controller:** keep the 5 Hz controller for verified moving-colour/motion games; trial actions with rollback and exit on persistent unprompted motion.",
        "5. **Memory/stall:** retain stateful coach context, change/game-over frames, failure notes, and stale-advice guards; avoid blind restart probes after the opening window.",
        "",
        "Public scores are noisy (the data page quotes typical 0.001–0.01 run variation). ",
        "A single 0.429-to-0.44 move is not evidence of a real improvement. ",
        "The 0.588 leaderboard target is from a private notebook and is not explained by the accessible top-10; ",
        "no derivative can be claimed to exceed it without a measured competition score.",
        "",
        "## Candidate provenance",
        "",
        f"- Selected baseline: `{candidate['ref']}`",
        f"- Public baseline score: {candidate.get('score')}",
        f"- Source notebook: `{candidate['path']}`",
        f"- Source SHA-256: `{candidate['sha256']}`",
        "- Modifications: attribution cell, deterministic subprocess environment, exception/invalid-tool action guard.",
        "- Policy, prompts, model and controller logic are otherwise unchanged in this baseline candidate.",
        "",
        "Raw notebook outputs and logs are intentionally not committed. ",
        "Review upstream licenses and the competition's data-security rules before redistributing any derivative.",
        "",
    ]
    return "\n".join(lines)


ATTRIBUTION = """# GGA high-performance candidate v2 — public baseline + safety guard

This notebook is derived from the public Kaggle notebook `{ref}` (best public score {score}).
It preserves the upstream model server, coach, actor, controller, prompts and sample-game solvers.
Changes are limited to provenance, deterministic subprocess environment, and a final action guard that
turns exceptions or unknown tools into `skip`. See `CHANGES.md` and `provenance.json`.

Upstream authors and dependencies retain their respective licenses. This candidate is private by default.
"""

SETUP_CELL = """# Deterministic subprocess environment (policy and sampling remain upstream defaults).
import os
os.environ["PYTHONHASHSEED"] = "0"
os.environ["CUBLAS_WORKSPACE_CONFIG"] = ":4096:8"
os.environ["TOKENIZERS_PARALLELISM"] = "false"
print("Deterministic environment prepared; upstream policy unchanged.")
"""

ACTION_GUARD = r'''

# --- v2 safety guard: preserve upstream policy, prevent malformed replies from killing a step. ---
_GGA_V2_BASE_AGENT = Agent
_GGA_V2_TOOLS = {
    "click", "move", "drag", "scroll", "press_key", "hold_keys",
    "key_down", "key_up", "wait", "sequence", "skip",
}


def _gga_v2_guard_action(action, tools):
    if action is None:
        return Action(tool="skip", params={})
    tool = getattr(action, "tool", None)
    params = getattr(action, "params", {}) or {}
    allowed = set(_GGA_V2_TOOLS)
    try:
        for spec in tools or []:
            name = spec.get("name") if isinstance(spec, dict) else getattr(spec, "name", None)
            if name:
                allowed.add(name)
    except Exception:
        pass
    if tool not in allowed or not isinstance(params, dict):
        return Action(tool="skip", params={})
    # Reject non-finite coordinates without changing the upstream coordinate system.
    import math
    for key in ("x", "y", "x2", "y2", "dx", "dy"):
        if key in params:
            try:
                if not math.isfinite(float(params[key])):
                    return Action(tool="skip", params={})
            except (TypeError, ValueError):
                return Action(tool="skip", params={})
    return action


class Agent(_GGA_V2_BASE_AGENT):
    def step(self, obs, tools):
        try:
            action = super().step(obs, tools)
        except Exception:
            return Action(tool="skip", params={})
        try:
            return _gga_v2_guard_action(action, tools)
        except Exception:
            return Action(tool="skip", params={})
'''


def markdown_cell(text: str) -> dict[str, Any]:
    return {"cell_type": "markdown", "metadata": {}, "source": text.splitlines(keepends=True)}


def code_cell(text: str) -> dict[str, Any]:
    return {
        "cell_type": "code",
        "execution_count": None,
        "metadata": {},
        "outputs": [],
        "source": text.splitlines(keepends=True),
    }


def build_candidate(selected: list[dict[str, Any]], output_dir: Path) -> dict[str, Any]:
    baseline = next((row for row in selected if row.get("ref") and not row.get("missing")), None)
    if not baseline:
        raise RuntimeError("No ranked notebook matched the artifact; cannot build a candidate")
    if not baseline.get("has_agent_write") or not baseline.get("has_server"):
        raise RuntimeError(
            f"Selected baseline {baseline['ref']} is not a complete GGA submission notebook: "
            f"agent_write={baseline.get('has_agent_write')} server={baseline.get('has_server')}"
        )

    if output_dir.exists():
        shutil.rmtree(output_dir)
    output_dir.mkdir(parents=True, exist_ok=True)
    notebook_path = Path(baseline["path"])
    notebook = read_json(notebook_path)
    cells = notebook.get("cells", [])
    cells.insert(0, markdown_cell(ATTRIBUTION.format(ref=baseline["ref"], score=baseline.get("score"))))
    cells.insert(1, code_cell(SETUP_CELL))

    patched = 0
    # Preferred layout: the complete agent source lives in a %%writefile cell.
    for cell in cells:
        if cell.get("cell_type") != "code":
            continue
        text = source(cell)
        if "%%writefile" in text and "/kaggle/working/agent.py" in text:
            cell["source"] = (text.rstrip() + ACTION_GUARD).splitlines(keepends=True)
            patched += 1
    if patched == 0:
        # The top public notebook defines Agent in __main__, then writes
        # ``from __main__ import Agent`` to agent.py in its final server cell.
        # Wrap the in-memory class immediately before that cell; appending to
        # the server cell would be too late because run() blocks.
        for index, cell in enumerate(cells):
            text = source(cell)
            if cell.get("cell_type") == "code" and "GGAInferenceServer" in text and re.search(r"\.run\s*\(", text):
                cells.insert(index, code_cell(ACTION_GUARD))
                patched = 1
                break
    if patched != 1:
        raise RuntimeError(f"Expected one agent.py writer cell, found {patched}")
    notebook["cells"] = cells
    candidate_path = output_dir / "gga-high-performance.ipynb"
    write_json(candidate_path, notebook)

    metadata: dict[str, Any] = {
        "title": "GGA high-performance candidate v2",
        "code_file": candidate_path.name,
        "language": "python",
        "kernel_type": "notebook",
        "is_private": True,
        "enable_gpu": True,
        "enable_internet": False,
        "competition_sources": [COMPETITION],
        "dataset_sources": ["dfranzen/pennyroyal-v253"],
        "model_sources": [
            "dfranzen/intel-qwen3.8-flash-next-w4a16-autoround/transformers/default/1",
            "dfranzen/albucino-qwen3-8-flash-next-drafter/transformers/default/1",
        ],
        "kernel_sources": ["ozertuu/gga-sglang-cache-builder"],
    }
    source_metadata = notebook_path.parent / "kernel-metadata.json"
    if source_metadata.exists():
        upstream = read_json(source_metadata, {})
        for key in ("dataset_sources", "model_sources", "kernel_sources"):
            if upstream.get(key):
                metadata[key] = upstream[key]
    write_json(output_dir / "kernel-metadata.json", metadata)
    provenance = {
        "candidate": "v2",
        "baseline_ref": baseline["ref"],
        "baseline_public_score": baseline.get("score"),
        "baseline_sha256": baseline["sha256"],
        "baseline_path": baseline["path"],
        "modifications": [
            "attribution and provenance markdown",
            "deterministic subprocess environment",
            "exception and invalid-tool action guard",
        ],
        "policy_changed": False,
        "raw_artifact_committed": False,
    }
    write_json(output_dir / "provenance.json", provenance)
    (output_dir / "CHANGES.md").write_text(
        "# Candidate v2\n\n"
        f"- Baseline: `{baseline['ref']}` (public best score {baseline.get('score')}).\n"
        "- Preserves upstream policy, prompts, model server, controller and solvers.\n"
        "- Adds deterministic subprocess environment and a malformed-action guard.\n"
        "- Private notebook; internet disabled; RTX Pro 6000 requested by the submit workflow.\n"
        "- This is a baseline/safety candidate, not a claimed >0.588 result.\n",
        encoding="utf-8",
    )
    return {"baseline": baseline, "candidate_path": str(candidate_path), "metadata": metadata}


def validate_candidate(output_dir: Path) -> None:
    notebook_path = output_dir / "gga-high-performance.ipynb"
    notebook = read_json(notebook_path)
    code = code_of(notebook)
    metadata = read_json(output_dir / "kernel-metadata.json")
    assert "GGAInferenceServer" in code and re.search(r"\.run\s*\(", code)
    assert "agent.py" in code and ("%%writefile" in code or "write_text" in code)
    assert metadata.get("enable_internet") is False
    assert metadata.get("enable_gpu") is True
    assert metadata.get("kernel_type") == "notebook"
    for path in output_dir.iterdir():
        if path.is_file():
            assert not TOKEN_RE.search(path.read_text(encoding="utf-8", errors="ignore")), f"credential literal in {path}"


def main() -> int:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--input", type=Path, default=ROOT / "artifacts" / "top10-notebooks")
    parser.add_argument("--output-dir", type=Path, default=ROOT / "submissions" / "v2")
    parser.add_argument("--report", type=Path, default=ROOT / "research" / "top10_analysis.md")
    parser.add_argument("--metrics", type=Path, default=ROOT / "research" / "top10_metrics.json")
    parser.add_argument("--research-only", action="store_true", help="Refresh analysis/diffs without writing the candidate")
    parser.add_argument("--diff-dir", type=Path, default=ROOT / "research" / "notebook_diffs")
    args = parser.parse_args()

    paths = discover(args.input)
    inventory = [
        {
            "path": str(path),
            "bytes": path.stat().st_size,
            "metadata_id": metadata_id(path),
        }
        for path in paths
    ]
    write_json(args.metrics.parent / "artifact_inventory.json", {"count": len(paths), "files": inventory})
    if not paths:
        raise SystemExit(f"No .ipynb files found under {args.input}")
    snapshot = read_json(ROOT / "research" / "notebooks.json", [])
    selected, unmatched = select_entries(paths, snapshot)
    candidate = None
    if not args.research_only:
        candidate = build_candidate(selected, args.output_dir)
        validate_candidate(args.output_dir)
    diffs = write_notebook_diffs(selected, args.diff_dir)
    baseline = candidate["baseline"] if candidate else next((row for row in selected if not row.get("missing")), None)
    args.report.parent.mkdir(parents=True, exist_ok=True)
    args.report.write_text(render_report(selected, unmatched, baseline), encoding="utf-8")
    write_json(
        args.metrics,
        {
            "artifact_file_count": len(paths),
            "ranked_entries": selected,
            "unmatched_notebooks": unmatched,
            "candidate": candidate,
            "diffs": diffs,
        },
    )
    print(f"Analyzed {len(paths)} notebooks; matched {sum(not row.get('missing') for row in selected)}/{len(selected)} ranked refs")
    print(f"Wrote {args.report}, {args.diff_dir}, and {args.output_dir if candidate else '(candidate unchanged)'}")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
