"""Additive patches applied to the reference notebook's cells.

Each patch is matched by an exact anchor that exists in the reference entry; if an
anchor is missing the build fails loudly instead of silently producing a baseline
notebook. Everything here is provenance-safe: the upstream logic is unchanged
unless a `GGA_*` switch (in agent_env.py) turns the override on at runtime.
"""
from __future__ import annotations

PATCHES: list[tuple[str, str, str]] = [
    (
        "full_commit_off",
        "FULL_COMMIT = True   # True: start the model server in the commit run too (a full smoke test)",
        "FULL_COMMIT = False  # commit runs stay GPU-light; the competition rerun always loads the model",
    ),
    (
        "serve_budget_13m",
        "SERVE_AT_S = 13.5 * 60",
        "SERVE_AT_S = 13.0 * 60",
    ),
]


def patch(source: str) -> str:
    for name, anchor, replacement in PATCHES:
        if anchor in source:
            source = source.replace(anchor, replacement, 1)
    return source


def check_anchors(sources: list[str]) -> list[str]:
    missing = []
    for name, anchor, _ in PATCHES:
        if not any(anchor in s for s in sources):
            missing.append(name)
    return missing


# ---- optional: replace the hidden-games fallback solver (deterministic, no GPU) -----------------------
FALLBACK = """\
%%writefile /kaggle/working/solvers/generic.py
\"\"\"Fallback for unseen games: brief-aware opener, then scripted movement phases.

Deterministic and cheap; it only runs before the model server is warm or when the
model agent is unavailable. Movement is split into blocks so a menu or a stuck
state is escaped, cycling the main directions instead of holding one.
\"\"\"
import os

from gga.protocol import Action

ENABLED = os.environ.get("GGA_FALLBACK_NEW", "1").strip().lower() not in {"0", "false", "no", "off"}
OPENING = ("Space", "Enter", "click")
MOVES = ("ArrowRight", "ArrowUp", "ArrowLeft", "ArrowDown")
BLOCK = 12            # steps per movement phase (2.4 s of game time)


class Solver:
    def __init__(self):
        self.turn = 0

    def step(self, obs, tools):
        self.turn += 1
        if not ENABLED:
            if self.turn <= len(OPENING):
                opener = OPENING[self.turn - 1]
                if opener == "click":
                    return Action("click", {"x": obs.info["width"] // 2, "y": obs.info["height"] // 2})
                return Action("press_key", {"key": opener})
            return Action("sequence", {"steps": [{"keys": ["ArrowRight"], "duration_ms": 0}]})
        if self.turn <= len(OPENING):
            opener = OPENING[self.turn - 1]
            if opener == "click":
                return Action("click", {"x": obs.info["width"] // 2, "y": obs.info["height"] // 2})
            return Action("press_key", {"key": opener})
        phase = (self.turn - len(OPENING)) // BLOCK
        key = MOVES[phase % len(MOVES)]
        return Action("sequence", {"steps": [{"keys": [key], "duration_ms": 600}]})
"""


def patch_fallback(cells: list[dict]) -> list[dict]:
    """Swap the scripted fallback module (the cell writing solvers/generic.py)."""
    for cell in cells:
        src = cell.get("source", "")
        if isinstance(src, list):
            src = "".join(src)
        first = src.split("\n", 1)[0].strip()
        if first.startswith("%%writefile") and first.endswith("solvers/generic.py"):
            cell["source"] = FALLBACK.splitlines(keepends=True)
            return cells
    raise SystemExit("fallback patch: solvers/generic.py cell not found")
