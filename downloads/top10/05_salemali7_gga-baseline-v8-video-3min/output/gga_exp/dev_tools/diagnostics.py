"""Diagnostics dashboard for GGA run directories.

Analyzes episode.json, steps.jsonl, and optional saved frames/ to surface
latency bottlenecks, grid-lag distribution, action refusals, tool mix,
visual stagnation (stuck/menu %), and side-by-side run comparisons.

Usage:
    .venv/bin/python -m dev_tools.diagnostics --run runs/<stamp>_<agent>
    .venv/bin/python -m dev_tools.diagnostics --run runs/<run_b> --against runs/<run_a>
    .venv/bin/python -m dev_tools.diagnostics --run runs/<stamp>_<agent> --json report.json
"""
from __future__ import annotations

import argparse
import json
import math
import statistics
import sys
from collections import Counter
from pathlib import Path
from typing import Any

import numpy as np
from PIL import Image


def _percentile(values: list[float], p: float) -> float | None:
    if not values:
        return None
    ordered = sorted(values)
    k = (len(ordered) - 1) * (p / 100.0)
    lo = math.floor(k)
    hi = math.ceil(k)
    if lo == hi:
        return ordered[lo]
    return ordered[lo] + (ordered[hi] - ordered[lo]) * (k - lo)


def _load_steps(path: Path) -> list[dict[str, Any]]:
    if not path.is_file():
        return []
    out = []
    for line in path.read_text().splitlines():
        if not line.strip():
            continue
        try:
            out.append(json.loads(line))
        except ValueError:
            continue
    return out


def _analyze_frames(frames_dir: Path, max_frames: int = 400) -> dict[str, Any]:
    """Compute visual stagnation, menu-lock, and visual exploration proxies from saved frames."""
    if not frames_dir.is_dir():
        return {}
    files = sorted(p for p in frames_dir.glob("*.jpg") if not p.name.endswith("_strip.jpg"))
    if not files:
        return {}
    if len(files) > max_frames:
        stride = max(1, len(files) // max_frames)
        files = files[::stride]

    thumbs: list[np.ndarray] = []
    for f in files:
        try:
            im = Image.open(f).convert("L").resize((96, 60), Image.Resampling.BILINEAR)
            thumbs.append(np.asarray(im, dtype=np.float32))
        except Exception:
            continue
    if len(thumbs) < 2:
        return {"frames_analyzed": len(thumbs)}

    first = thumbs[0]
    diffs = [float(np.mean(np.abs(thumbs[i] - thumbs[i - 1]))) for i in range(1, len(thumbs))]
    static_steps = sum(d < 1.5 for d in diffs)
    same_as_start = sum(float(np.mean(np.abs(t - first))) < 3.0 for t in thumbs)

    # Longest streak of static consecutive frames
    longest_static = cur = 0
    for d in diffs:
        if d < 1.5:
            cur += 1
            longest_static = max(longest_static, cur)
        else:
            cur = 0

    # Unique coarse perceptual states (16x10 quantized bins)
    hashes = set()
    for t in thumbs:
        small = (t[::6, ::6] // 16).astype(np.uint8)
        hashes.add(small.tobytes())

    return {
        "frames_analyzed": len(thumbs),
        "mean_pixel_diff": round(statistics.fmean(diffs), 2),
        "static_pct": round(100.0 * static_steps / len(diffs), 1),
        "longest_static_streak": longest_static,
        "menu_like_pct": round(100.0 * same_as_start / len(thumbs), 1),
        "unique_visual_states": len(hashes),
    }


def analyze_episode(game_dir: Path) -> dict[str, Any]:
    ep_path = game_dir / "episode.json"
    meta = json.loads(ep_path.read_text()) if ep_path.is_file() else {"status": "missing"}
    steps = _load_steps(game_dir / "steps.jsonl")

    reply_ms = [s["reply_s"] * 1000.0 for s in steps if isinstance(s.get("reply_s"), (int, float))]
    agent_ms = [
        s["timings_s"]["agent"] * 1000.0
        for s in steps
        if isinstance(s.get("timings_s"), dict) and isinstance(s["timings_s"].get("agent"), (int, float))
    ]
    lag_grids = [
        max(1, round(s["latency_frames"] / 4.0))
        for s in steps
        if isinstance(s.get("latency_frames"), (int, float))
    ]

    tool_counts = Counter(s.get("tool", "?") for s in steps)
    refused = sum(not s.get("ok", True) and s.get("error") != "episode is stopped" for s in steps)
    replaced = sum(bool(s.get("replaced")) for s in steps)
    dropped = sum(len(s.get("dropped") or []) for s in steps)
    fallbacks = sum(bool((s.get("meta") or {}).get("fallback")) for s in steps)

    # First positive score timing & 90s checkpoint score if reader was active
    first_score_s = next((s.get("elapsed_s") for s in steps if (s.get("score") or 0) > 0), None)
    first_play_s = next((s.get("elapsed_s") for s in steps if s.get("state") == "playing"), None)
    scores_90 = [float(s["score"]) for s in steps if isinstance(s.get("score"), (int, float)) and (s.get("elapsed_s") or 0) <= 90.5]
    score_at_90s = round(max(scores_90), 5) if scores_90 else None

    lag_1_pct = round(100.0 * sum(g == 1 for g in lag_grids) / len(lag_grids), 1) if lag_grids else None
    lag_2_pct = round(100.0 * sum(g <= 2 for g in lag_grids) / len(lag_grids), 1) if lag_grids else None
    lag_slow_pct = round(100.0 * sum(g >= 5 for g in lag_grids) / len(lag_grids), 1) if lag_grids else None

    rs = meta.get("render_stats") or {}
    cs = meta.get("cadence_stats") or {}
    visual = _analyze_frames(game_dir / "frames")

    return {
        "game": meta.get("game", game_dir.name),
        "status": meta.get("status", "?"),
        "score": meta.get("score"),
        "raw_best": meta.get("raw_best"),
        "elapsed_s": meta.get("elapsed_s"),
        "steps": len(steps),
        "render_speed": rs.get("speed"),
        "reply_ms_p50": round(_percentile(reply_ms, 50), 1) if reply_ms else None,
        "reply_ms_p95": round(_percentile(reply_ms, 95), 1) if reply_ms else None,
        "reply_ms_max": round(max(reply_ms), 1) if reply_ms else None,
        "agent_ms_p50": round(_percentile(agent_ms, 50), 1) if agent_ms else None,
        "lag_1_pct": lag_1_pct,
        "lag_le2_pct": lag_2_pct,
        "lag_ge5_pct": lag_slow_pct,
        "refused": refused,
        "refused_pct": round(100.0 * refused / len(steps), 1) if steps else 0.0,
        "replaced": replaced,
        "dropped": dropped,
        "reloads": cs.get("reloads", 0),
        "relaunches": cs.get("relaunches", 0),
        "fallbacks": fallbacks,
        "first_play_s": first_play_s,
        "first_score_s": first_score_s,
        "score_at_90s": score_at_90s,
        "top_tools": dict(tool_counts.most_common(5)),
        "visual": visual,
    }


def analyze_run(run_dir: Path) -> dict[str, Any]:
    game_dirs = sorted(
        d for d in run_dir.iterdir()
        if d.is_dir() and not d.name.endswith(".crash1") and (d / "episode.json").is_file()
    )
    episodes = [analyze_episode(d) for d in game_dirs]
    scored = [e["score"] for e in episodes if isinstance(e.get("score"), (int, float))]
    scored_90 = [e["score_at_90s"] for e in episodes if isinstance(e.get("score_at_90s"), (int, float))]
    p50s = [e["reply_ms_p50"] for e in episodes if isinstance(e.get("reply_ms_p50"), (int, float))]
    lag1s = [e["lag_1_pct"] for e in episodes if isinstance(e.get("lag_1_pct"), (int, float))]

    summary = {
        "run_dir": str(run_dir),
        "games_count": len(episodes),
        "ok_count": sum(e["status"] == "ok" for e in episodes),
        "mean_score": round(statistics.fmean(scored), 4) if scored else None,
        "mean_score_at_90s": round(statistics.fmean(scored_90), 4) if scored_90 else None,
        "mean_reply_ms_p50": round(statistics.fmean(p50s), 1) if p50s else None,
        "mean_lag_1_pct": round(statistics.fmean(lag1s), 1) if lag1s else None,
        "total_refused": sum(e["refused"] for e in episodes),
        "total_fallbacks": sum(e["fallbacks"] for e in episodes),
        "total_reloads": sum(e["reloads"] for e in episodes),
    }
    return {"summary": summary, "episodes": episodes}


def _fmt(v: Any, fmt: str = "{}", dash: str = "-") -> str:
    return dash if v is None else fmt.format(v)


def print_report(report: dict[str, Any]) -> None:
    s = report["summary"]
    print(f"\n=== GGA Diagnostics: {s['run_dir']} ===")
    hdr = (
        f"{'game':22s} {'status':7s} {'score':>6s} {'raw':>7s} {'steps':>5s} "
        f"{'p50ms':>6s} {'p95ms':>6s} {'lag1%':>5s} {'ref':>3s} {'stck%':>5s} {'menu%':>5s} {'tools'}"
    )
    print(hdr)
    print("-" * len(hdr))
    for e in report["episodes"]:
        vis = e.get("visual") or {}
        tools = ", ".join(f"{k}:{v}" for k, v in list(e["top_tools"].items())[:3])
        print(
            f"{e['game'][:22]:22s} {e['status'][:7]:7s} "
            f"{_fmt(e['score'], '{:.3f}'):>6s} {_fmt(e['raw_best'], '{:.1f}'):>7s} "
            f"{e['steps']:5d} {_fmt(e['reply_ms_p50'], '{:.0f}'):>6s} "
            f"{_fmt(e['reply_ms_p95'], '{:.0f}'):>6s} {_fmt(e['lag_1_pct'], '{:.0f}'):>5s} "
            f"{e['refused']:3d} {_fmt(vis.get('static_pct'), '{:.0f}'):>5s} "
            f"{_fmt(vis.get('menu_like_pct'), '{:.0f}'):>5s} {tools}"
        )
    print("-" * len(hdr))
    print(
        f"Summary: {s['ok_count']}/{s['games_count']} ok | "
        f"mean_score={_fmt(s['mean_score'], '{:.4f}')} | "
        f"p50_reply={_fmt(s['mean_reply_ms_p50'], '{:.1f}ms')} | "
        f"lag1={_fmt(s['mean_lag_1_pct'], '{:.1f}%')} | "
        f"refused={s['total_refused']} | fallbacks={s['total_fallbacks']} | reloads={s['total_reloads']}\n"
    )


def print_compare(cur: dict[str, Any], base: dict[str, Any]) -> None:
    cur_map = {e["game"]: e for e in cur["episodes"]}
    base_map = {e["game"]: e for e in base["episodes"]}
    common = sorted(set(cur_map) & set(base_map))
    print(f"\n=== Paired Comparison: {cur['summary']['run_dir']} vs {base['summary']['run_dir']} ===")
    print(f"{'game':22s} {'base_sc':>7s} {'cur_sc':>7s} {'delta':>8s} {'base_p50':>8s} {'cur_p50':>8s}")
    deltas = []
    for g in common:
        b, c = base_map[g], cur_map[g]
        bs, cs = b.get("score"), c.get("score")
        d = (cs - bs) if (bs is not None and cs is not None) else None
        if d is not None:
            deltas.append(d)
        print(
            f"{g[:22]:22s} {_fmt(bs, '{:.3f}'):>7s} {_fmt(cs, '{:.3f}'):>7s} "
            f"{_fmt(d, '{:+.3f}'):>8s} {_fmt(b.get('reply_ms_p50'), '{:.0f}ms'):>8s} "
            f"{_fmt(c.get('reply_ms_p50'), '{:.0f}ms'):>8s}"
        )
    if deltas:
        print(f"Mean score delta across {len(deltas)} scored games: {statistics.fmean(deltas):+.4f}")


def main() -> None:
    ap = argparse.ArgumentParser(description=__doc__)
    ap.add_argument("--run", type=Path, required=True, help="Run directory (e.g. runs/smoke_4games)")
    ap.add_argument("--against", type=Path, default=None, help="Optional baseline run directory to compare against")
    ap.add_argument("--json", type=Path, default=None, help="Optional path to save JSON report")
    args = ap.parse_args()

    if not args.run.is_dir():
        sys.exit(f"Not a directory: {args.run}")
    report = analyze_run(args.run)
    print_report(report)
    if args.against is not None:
        if not args.against.is_dir():
            sys.exit(f"Not a directory: {args.against}")
        print_compare(report, analyze_run(args.against))
    if args.json is not None:
        args.json.parent.mkdir(parents=True, exist_ok=True)
        args.json.write_text(json.dumps(report, indent=2))
        print(f"Saved JSON report to {args.json}")


if __name__ == "__main__":
    main()

