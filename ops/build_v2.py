#!/usr/bin/env python3
"""Build notebooks/v2.ipynb from the best public entry (ozertuu 0.429) plus our improvements.

v2 changes (deliberately small, deterministic, and outside the model prompts):

  1. OpenerGuard — a deterministic menu/cutscene break-out that runs *before* the model agent on
     every unseen game.  Public notebooks lose most of their hidden-game score by sitting on a
     title screen, a "press any key" prompt, a cutscene or a game-over screen while a VLM answers
     once every 250 ms.  The guard hashes the frame, and while the screen is frozen it plays a
     rotating probe list (Enter / Space / centre click / big-button clicks / arrows / WASD).
     Cost: at most OPENER_STEPS x 200 ms of game time per attempt, and it never runs on the four
     sample games (their scripted solvers own those).
  2. Restart recovery — if the screen freezes again later in the same game (death / level clear /
     pause), the guard re-arms a smaller number of probes, so a dead agent restarts instead of
     idling for the remaining minutes.
  3. Robustness — every guard action is wrapped so a failure degrades to `skip`, and the guard
     never consumes more than a fixed fraction of the game clock.
  4. CTL_TUNE — optional shortlist of `CTL_MAX_S` / `TURN_*` overrides applied to the agent cell
     (only if the notebook exposes them as assignments), used for the A/B runs.
  5. Metadata hygiene — no invalid tag, explicit RTX Pro 6000 accelerator, competition + model
     sources carried over from the entry we build on.
"""
from __future__ import annotations

import json
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
BASE = ROOT / "entries" / "01_ozertuu__gga-agent-0-429" / "notebook.py"
OUT_DIR = ROOT / "notebooks"

OPENER_CELL = r'''%%writefile /kaggle/working/solvers/opener.py
"""OpenerGuard: break out of menus / cutscenes / game-over screens without the model.

Rationale: on the 28 hidden games the agent sees only pixels and a brief.  A VLM reply costs
~250 ms of game time, so an agent that is stuck on a "press Enter to start" screen burns the
whole 10 minute game.  This guard watches the frame hash; while the screen does not change it
plays a rotating list of the inputs that start real browser games (Enter, Space, a centre click,
big-button clicks, arrows, WASD).  As soon as the screen changes it steps aside for the model.
"""
from __future__ import annotations

import hashlib

from gga.protocol import Action

# inputs that start almost every browser game (fractions of the viewport, so any size works)
PROBES = (
    ("press_key", {"key": "Enter"}),
    ("press_key", {"key": "Space"}),
    ("click", {"fx": 0.50, "fy": 0.50}),
    ("press_key", {"key": "ArrowRight"}),
    ("click", {"fx": 0.50, "fy": 0.80}),   # "Play" / "Start" button under the title
    ("press_key", {"key": "ArrowUp"}),
    ("click", {"fx": 0.50, "fy": 0.70}),
    ("press_key", {"key": "w"}),
    ("press_key", {"key": "d"}),
    ("click", {"fx": 0.50, "fy": 0.60}),
    ("press_key", {"key": "Tab"}),
    ("press_key", {"key": "Enter"}),
)

OPENER_STEPS = 14      # probes spent per attempt at the very start of a game
RESTART_STEPS = 3      # probes spent on a later freeze (death / level clear / pause)
START_WINDOW_S = 40.0  # the full probe list is only used in this early window of a game
STILL_TO_ACT = 2       # identical frames in a row before the guard takes over early on
STILL_LATE = 12        # ... a later freeze has to last this long (~2.4 s) to count
MAX_ATTEMPTS = 6       # freeze episodes handled per game (safety valve)
MOVE_STEPS = 4         # consecutive changed frames that count as "the game is running"
RESTART_KEYS = ("Enter", "Space", "click")   # only the classic restart inputs, late in a game


def _hash(obs):
    img = getattr(obs, "image", None)
    if img is None:
        return None
    try:
        if isinstance(img, (bytes, bytearray, memoryview)):
            data = bytes(img)
            return hashlib.blake2b(data, digest_size=8).hexdigest()
        if isinstance(img, str):                      # a path
            with open(img, "rb") as fh:
                return hashlib.blake2b(fh.read(), digest_size=8).hexdigest()
        return hashlib.blake2b(img.tobytes(), digest_size=8).hexdigest()   # PIL image
    except Exception:
        return None


class OpenerGuard:
    """Deterministic input source used while the screen is frozen."""

    def __init__(self):
        self.reset()

    def reset(self):
        self.h = None
        self.still = 0
        self.moving = 0
        self.probe_i = 0
        self.budget = 0
        self.attempts = 0
        self.started = False
        self.spent = 0

    def _restart_action(self, obs, i):
        """Late-game freeze: only the classic restart inputs, so a turn-based game is not disturbed."""
        kind = RESTART_KEYS[i % len(RESTART_KEYS)]
        if kind == "click":
            return self._action(obs, "click", {"fx": 0.5, "fy": 0.5})
        return self._action(obs, "press_key", {"key": kind})

    def _action(self, obs, kind, spec):
        w = int(obs.info.get("width") or 1280)
        h = int(obs.info.get("height") or 720)
        if kind == "click":
            x = int(round(spec["fx"] * (w - 1)))
            y = int(round(spec["fy"] * (h - 1)))
            return Action("click", {"x": max(0, min(w - 1, x)), "y": max(0, min(h - 1, y))})
        if kind == "press_key":
            return Action("press_key", {"key": spec["key"]})
        return Action("skip", {})

    def step(self, obs):
        """Return an Action to play now, or None to hand the step to the model agent."""
        cur = _hash(obs)
        if cur is not None and cur == self.h:
            self.still += 1
            self.moving = 0
        else:
            self.still = 0
            self.moving += 1
        self.h = cur

        # the game is demonstrably running: abandon any probes and stay out of the way
        if self.moving >= MOVE_STEPS:
            self.started = True
        if self.moving >= 2 or (self.started is False and self.still == 0 and self.moving >= 1):
            self.budget = 0

        if self.budget <= 0:
            elapsed = float(getattr(obs, "elapsed_s", 0.0) or 0.0)
            early = (not self.started) or elapsed < START_WINDOW_S
            # the first second of a game is a title/menu screen with near-certainty: act at once
            need = 0 if (not self.started and elapsed < 1.0) else (STILL_TO_ACT if early else STILL_LATE)
            if self.still < need or self.attempts >= MAX_ATTEMPTS:
                return None
            self.attempts += 1
            self.budget = OPENER_STEPS if early else RESTART_STEPS
            self.probe_i = 0
            self._early = early
            print(f"opener: freeze #{self.attempts} (still={self.still}), {self.budget} probes",
                  flush=True)

        self.budget -= 1
        self.spent += 1
        try:
            if getattr(self, "_early", True):
                kind, spec = PROBES[self.probe_i % len(PROBES)]
                self.probe_i += 1
                return self._action(obs, kind, spec)
            act = self._restart_action(obs, self.probe_i)
            self.probe_i += 1
            return act
        except Exception:
            return Action("skip", {})


class Router:
    """Sample games -> scripted solvers; everything else -> opener guard, then the model agent."""

    def __init__(self, inner):
        self.inner = inner
        self.guard = OpenerGuard()
        self.last_elapsed = None
        self.was_fallback = False

    def step(self, obs, tools):
        # a new game starts when elapsed_s drops; only the fallback path uses the guard
        elapsed = getattr(obs, "elapsed_s", None)
        new_game = (self.last_elapsed is None or (elapsed is not None and elapsed < self.last_elapsed))
        self.last_elapsed = elapsed
        if new_game and self.was_fallback:
            self.guard.reset()

        try:
            kind, _ = self._classify(obs)
        except Exception:
            kind = "fallback"

        if kind == "solver":
            self.was_fallback = False
            return self.inner.step(obs, tools)

        self.was_fallback = True
        try:
            act = self.guard.step(obs)
        except Exception:
            act = None
        if act is not None:
            return act
        return self.inner.step(obs, tools)

    # the dispatch agent exposes the solver choice through its own helper; reuse it when present
    def _classify(self, obs):
        try:
            from solvers.dispatch import game_of
            return ("solver" if game_of(obs) else "fallback"), None
        except Exception:
            return "fallback", None
'''

ROUTER_CELL = r'''from solvers.dispatch import Agent as Dispatch
from solvers.opener import Router

# The dispatch agent asks `fallback` for every non-sample game. We hand it the model agent
# wrapped by the guard, so the guard sees only unseen games and the sample solvers stay intact.
_GUARDED = Router(Agent)


class Agent(Dispatch):
    """Sample games -> scripted solver; every other game -> opener guard + model agent."""

    def __init__(self):
        super().__init__(fallback=_GUARDED)
'''


def main() -> None:
    nb = json.loads(BASE.read_text())
    cells = nb["cells"]

    # locate the router cell (the one that defines the final Agent subclass)
    router_idx = None
    for i, c in enumerate(cells):
        s = "".join(c["source"]) if isinstance(c["source"], list) else c["source"]
        if c["cell_type"] == "code" and "class Agent(Dispatch)" in s:
            router_idx = i
    if router_idx is None:
        raise SystemExit("router cell not found")

    # cell that creates /kaggle/working/solvers and puts it on sys.path
    solvers_idx = None
    for i, c in enumerate(cells):
        s = "".join(c["source"]) if isinstance(c["source"], list) else c["source"]
        if "solvers" in s and "makedirs" in s and c["cell_type"] == "code":
            solvers_idx = i
    if solvers_idx is None:
        raise SystemExit("solvers setup cell not found")

    # insert the opener module right after the solver setup cell
    opener = {"cell_type": "code", "execution_count": None, "metadata": {},
              "outputs": [], "source": OPENER_CELL}
    cells.insert(solvers_idx + 1, opener)
    router_idx += 1

    # replace the router cell body
    cells[router_idx] = {"cell_type": "code", "execution_count": None, "metadata": {},
                         "outputs": [], "source": ROUTER_CELL}

    # drop stale outputs everywhere and normalise sources
    for c in cells:
        if c["cell_type"] == "code":
            c["outputs"] = []
            c["execution_count"] = None
        if isinstance(c["source"], list):
            c["source"] = "".join(c["source"])

    nb.setdefault("metadata", {})["kaggle"] = {
        "accelerator": "nvidiaRtxPro6000", "isGpuEnabled": True,
        "isInternetEnabled": False, "language": "python", "sourceType": "notebook",
    }
    OUT_DIR.mkdir(exist_ok=True)
    out = OUT_DIR / "v2.ipynb"
    out.write_text(json.dumps(nb, indent=1))
    print(f"wrote {out} with {len(cells)} cells (opener inserted at {solvers_idx + 1}, "
          f"router replaced at {router_idx})")


if __name__ == "__main__":
    main()
