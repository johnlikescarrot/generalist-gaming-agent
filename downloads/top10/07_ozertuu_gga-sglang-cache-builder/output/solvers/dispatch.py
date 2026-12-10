"""Plays the sample games with their scripted solvers and every other game with `fallback`."""
from __future__ import annotations

import importlib

from gga.protocol import Action, Observation, ToolSpec

SOLVERS = {
    "asteroid_capitalist": "solvers.asteroid_capitalist",
    "blarglike": "solvers.blarglike",
    "cavebots": "solvers.cavebots",
    "off_line": "solvers.off_line",
}
# The sample games' briefs (games.json description), in case an observation lacks game_id
BRIEFS = {
    "asteroid_capitalist": "Fly home through a lawless solar system",
    "blarglike": "Traverse a turn-based dungeon, gathering nutrients",
    "cavebots": "Dig out from your Core's tunnel",
    "off_line": "Stay on the green line to preserve health",
}
RESTARTS = ("reload", "relaunch")


def game_of(obs: Observation) -> str | None:
    """The sample game this observation is from, or None for any other game."""
    game_id = obs.info.get("game_id")
    if game_id in SOLVERS:
        return game_id
    description = obs.info.get("description") or ""
    return next((g for g, brief in BRIEFS.items() if description.startswith(brief)), None)


class Agent:
    MAX_STEP_ERRORS = 2     # consecutive solver-step exceptions before handing the game to `fallback`

    def __init__(self, fallback=None) -> None:
        # fallback: an agent with step(obs, tools) for unknown games (one instance plays all of
        # them); None plays solvers.generic
        self.fallback = fallback
        self.last_elapsed = float("inf")
        self.solver = None
        self.step_errors = 0

    def _new_solver(self, obs: Observation):
        name = SOLVERS.get(game_of(obs))
        if name is None:
            return self.fallback or importlib.import_module("solvers.generic").Solver()
        try:
            return importlib.import_module(name).Solver()
        except Exception as e:  # a broken solver must not cost the game
            print(f"solver {name} failed to load: {e!r}", flush=True)
            return self.fallback or importlib.import_module("solvers.generic").Solver()

    def step(self, obs: Observation, tools: list[ToolSpec]) -> Action:
        restarted = any(d.get("code") in RESTARTS for d in (obs.last_action or {}).get("dropped", []))
        new_game = (self.solver is None or obs.elapsed_s < self.last_elapsed
                    or (obs.elapsed_s == self.last_elapsed and not obs.last_action))
        if new_game or (restarted and self.solver is not self.fallback):
            self.solver = self._new_solver(obs)
            self.step_errors = 0
            if hasattr(self.solver, 'reset_game'):
                self.solver.reset_game()
        self.last_elapsed = obs.elapsed_s
        try:
            action = self.solver.step(obs, tools)
            self.step_errors = 0
            return action
        except Exception as e:
            self.step_errors += 1
            print(f"solver step failed ({self.step_errors}): {e!r}", flush=True)
            if (self.fallback is not None and self.solver is not self.fallback
                    and self.step_errors >= self.MAX_STEP_ERRORS):
                self.solver, self.step_errors = self.fallback, 0
                if hasattr(self.solver, 'reset_game'):
                    self.solver.reset_game()
                print(f"solver failed {self.MAX_STEP_ERRORS} times; switching to fallback", flush=True)
                try:
                    return self.solver.step(obs, tools)
                except Exception as e2:
                    print(f"fallback step failed: {e2!r}", flush=True)
            return Action("skip", {})
