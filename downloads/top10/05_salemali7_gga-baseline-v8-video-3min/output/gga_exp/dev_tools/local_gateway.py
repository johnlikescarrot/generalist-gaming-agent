"""Local-only GGA HTTP gateway with dev score readers and extra multi-genre games enabled.

Never modifies any file inside gga/. Injects in-memory readers and optional
extra-game registry before delegating to gga.gateway.main().
"""
from __future__ import annotations

import os
import sys
import types
from pathlib import Path

import gga.browser
import gga.game
import gga.readers
import gga.spec

from dev_tools.local_readers import (
    BENCHMARK_18_DIR,
    EXTRA_GAMES_DIR,
    build_benchmark18_readers,
    build_extra_readers,
    build_sample_readers,
)

EXTRA_GAMES_JSON = EXTRA_GAMES_DIR / "extra_games.json"
BENCHMARK_18_JSON = BENCHMARK_18_DIR / "games.json"

BENCHMARK_18_IDS: set[str] = set()
GAME_ROOTS: dict[str, Path] = {}


def install_local_extensions() -> tuple[dict[str, gga.spec.GameSpec], set[str]]:
    """Patch gga.readers, gga.readers.pause, and gga.spec.load_games in memory only."""
    # 1. Provide no-op gga.readers.pause module (withheld from public dataset)
    if "gga.readers.pause" not in sys.modules:
        pause_mod = types.ModuleType("gga.readers.pause")
        pause_mod.without_pause = lambda reader: reader
        pause_mod.pause_input_script = lambda game_id: None
        sys.modules["gga.readers.pause"] = pause_mod

    # 2. Load sample games + optional extra generalization games + benchmark18 suite
    orig_load_games = gga.spec.load_games
    sample_games = orig_load_games()
    extra_games: dict[str, gga.spec.GameSpec] = {}
    if EXTRA_GAMES_JSON.is_file():
        extra_games = orig_load_games(EXTRA_GAMES_JSON)
    bench18_games: dict[str, gga.spec.GameSpec] = {}
    if BENCHMARK_18_JSON.is_file():
        bench18_games = orig_load_games(BENCHMARK_18_JSON)

    extra_ids = set(extra_games.keys())
    BENCHMARK_18_IDS.clear()
    BENCHMARK_18_IDS.update(bench18_games.keys())
    GAME_ROOTS.clear()
    for gid in sample_games:
        GAME_ROOTS[gid] = gga.spec.REPO / "assets"
    for gid in extra_games:
        GAME_ROOTS[gid] = EXTRA_GAMES_DIR
    for gid in bench18_games:
        GAME_ROOTS[gid] = BENCHMARK_18_DIR

    merged = {**sample_games, **extra_games, **bench18_games}

    def merged_load_games(path: Path = gga.spec.GAMES_JSON) -> dict[str, gga.spec.GameSpec]:
        if path == gga.spec.GAMES_JSON:
            return dict(merged)
        return orig_load_games(path)

    gga.spec.load_games = merged_load_games
    gga.game.load_games = merged_load_games

    # 3. Register local dev readers (for sample, extra, and benchmark18 games)
    readers = {}
    readers.update(build_sample_readers())
    readers.update(build_extra_readers(extra_games))
    readers.update(build_benchmark18_readers(bench18_games))
    gga.readers.READERS.update(readers)
    gga.game.READERS = gga.readers.READERS

    return merged, extra_ids


def configure_assets_root(game_id: str, extra_ids: set[str]) -> None:
    """Point gga.spec.ASSETS / gga.browser.ASSETS to the matching game suite directory."""
    if game_id in GAME_ROOTS:
        root = GAME_ROOTS[game_id]
    elif game_id in BENCHMARK_18_IDS:
        root = BENCHMARK_18_DIR
    elif game_id in extra_ids:
        root = EXTRA_GAMES_DIR
    else:
        root = gga.spec.REPO / "assets"
    gga.spec.ASSETS = root
    gga.browser.ASSETS = root


def main() -> None:
    _, extra_ids = install_local_extensions()
    # Peek at --game argument to set the proper assets directory before Game() starts
    for i, arg in enumerate(sys.argv):
        if arg == "--game" and i + 1 < len(sys.argv):
            configure_assets_root(sys.argv[i + 1], extra_ids)
            break
        if arg.startswith("--game="):
            configure_assets_root(arg.split("=", 1)[1], extra_ids)
            break

    # Delegate to official gga.gateway.main()
    import gga.gateway
    gga.gateway.main()


if __name__ == "__main__":
    main()

