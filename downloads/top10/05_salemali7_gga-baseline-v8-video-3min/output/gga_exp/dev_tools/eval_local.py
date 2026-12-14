"""Unified local evaluation runner for GGA (with real local scoring + diagnostics).

Runs official sample games, extra multi-genre generalization games, or all 10 genres
using dev_tools.local_gateway (zero modifications to gga/), producing scored episode.json
files and printing the full diagnostics dashboard.

Usage:
    .venv/bin/python -m dev_tools.eval_local --suite sample --agent submission/agent.py --minutes 0.5 --frames
    .venv/bin/python -m dev_tools.eval_local --suite extra  --agent submission/agent.py --minutes 0.5
    .venv/bin/python -m dev_tools.eval_local --suite all    --agent submission/agent.py --minutes 1
    .venv/bin/python -m dev_tools.eval_local --game off_line --agent submission/agent.py --minutes 0.5 --frames
"""
from __future__ import annotations

import argparse
import os
import subprocess
import sys
import time
import zlib
from pathlib import Path

import gga.runner as runner
import gga.scoring as scoring
import gga.spec as spec

from dev_tools.diagnostics import analyze_run, print_report
from dev_tools.local_gateway import BENCHMARK_18_IDS, install_local_extensions


def _ensure_local_env() -> None:
    repo = spec.REPO
    os.environ.setdefault("GGA_HEADLESS", "1")
    kit_browsers = repo / "kit" / "browsers"
    if "PLAYWRIGHT_BROWSERS_PATH" not in os.environ and kit_browsers.is_dir():
        os.environ["PLAYWRIGHT_BROWSERS_PATH"] = str(kit_browsers)


def _patch_runner_gateway() -> None:
    """Redirect gga.runner._launch_gateway to invoke dev_tools.local_gateway."""
    def _launch_local_gateway(game_id: str, port: int, minutes: float | None, out: Path) -> subprocess.Popen:
        env = dict(os.environ)
        env.pop("DISPLAY", None)
        if runner._lifeline is None:
            runner._lifeline = os.pipe()
        env["GGA_RUNNER_FD"] = str(runner._lifeline[0])
        return subprocess.Popen(
            runner._xvfb_run()
            + [
                sys.executable,
                "-m",
                "dev_tools.local_gateway",
                "--game",
                game_id,
                "--port",
                str(port),
                "--video-dir",
                str(out / "video"),
            ]
            + (["--minutes", str(minutes)] if minutes else []),
            cwd=spec.REPO,
            env=env,
            stdout=(out / "gateway.log").open("w"),
            stderr=subprocess.STDOUT,
            start_new_session=True,
            pass_fds=(runner._lifeline[0],),
        )

    runner._launch_gateway = _launch_local_gateway


def main() -> None:
    _ensure_local_env()
    all_specs, extra_ids = install_local_extensions()
    bench18_ids = set(BENCHMARK_18_IDS)
    sample_ids = sorted(set(all_specs) - extra_ids - bench18_ids)
    extra_sorted = sorted(extra_ids)
    bench18_sorted = sorted(bench18_ids)

    # Ensure runner & scoring also see merged games
    runner.load_games = spec.load_games
    scoring.load_games = spec.load_games
    _patch_runner_gateway()

    ap = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    sel = ap.add_mutually_exclusive_group(required=True)
    sel.add_argument("--game", help="Single game id (sample or extra)")
    sel.add_argument("--games", help="Comma-separated list of game ids (e.g. radius_raid,pacman,game_2048)")
    sel.add_argument(
        "--suite",
        choices=("sample", "extra", "benchmark18", "all"),
        help="sample (4 official games), extra (generalization games), benchmark18 (18 pixel games), or all",
    )
    ap.add_argument("--agent", default="submission/agent.py", help="Path to agent.py")
    ap.add_argument("--minutes", type=float, default=0.5, help="Minutes per game (default: 0.5)")
    ap.add_argument("--frames", action="store_true", help="Save per-step screenshots for visual diagnostics")
    ap.add_argument("--out", type=Path, default=None, help="Output run directory")
    ap.add_argument("--salt", default=None, help="Optional per-game seed salt (matches Kaggle seeding)")
    args = ap.parse_args()

    if args.game:
        if args.game not in all_specs:
            sys.exit(f"Unknown game {args.game!r}. Available: {', '.join(sorted(all_specs))}")
        games = [args.game]
    elif args.games:
        games = [g.strip() for g in args.games.split(",") if g.strip()]
        bad = [g for g in games if g not in all_specs]
        if bad or not games:
            sys.exit(f"Unknown game(s) {bad!r}. Available: {', '.join(sorted(all_specs))}")
    elif args.suite == "sample":
        games = sample_ids
    elif args.suite == "extra":
        games = extra_sorted
    elif args.suite == "benchmark18":
        games = bench18_sorted
    else:
        games = sample_ids + extra_sorted + bench18_sorted

    stamp = time.strftime("%Y%m%d_%H%M%S")
    root = args.out or (spec.REPO / "runs" / f"{stamp}_eval_{runner._label(args.agent)}")
    root.mkdir(parents=True, exist_ok=True)

    session = runner.AgentSession(args.agent, str(root / "agent.log"))
    failed = []
    try:
        for i, gid in enumerate(games, 1):
            tag = "BENCH18" if gid in bench18_ids else ("EXTRA" if gid in extra_ids else "SAMPLE")
            print(f"[{i}/{len(games)}] ({tag}) {gid} ...", flush=True)
            if args.salt:
                os.environ["GGA_SEED"] = str(zlib.crc32(f"{args.salt}:{gid}".encode()) & 0xFFFFFFFF)
            meta = runner.run_game(gid, args.agent, args.minutes, root / gid, args.frames, session=session)
            sc = meta.get("score")
            sc_str = "-" if sc is None else f"{sc:.3f}"
            print(f"  {meta['status']}  steps={meta['steps']}  score={sc_str}  raw={meta.get('raw_best')}", flush=True)
            runner._report(meta, root / gid / "episode.json")
            if meta["status"] != "ok":
                failed.append(gid)
            if meta["status"] == "agent_load_error":
                break
    finally:
        session.close()

    report = analyze_run(root)
    print_report(report)
    (root / "diagnostics.json").write_text(
        __import__("json").dumps(report, indent=2)
    )
    print(f"Artifacts saved to: {root}")
    if failed:
        sys.exit(f"{len(failed)} game(s) did not finish cleanly: {', '.join(failed)}")


if __name__ == "__main__":
    main()

