# 2. The agent (written to /kaggle/working/agent.py, executed by the inference server)
%%writefile /kaggle/working/agent.py
"""GGA Arena Agent — deterministic motion-seeking baseline (v0 pipeline build).

One Agent instance plays all 32 games back to back. `step()` must reply fast
(game runs at 20 fps; decision points every 200 ms; hard cap 90 s).
"""
import io
import random
import time

import numpy as np
from PIL import Image

from gga.protocol import Action, Observation, ToolSpec  # noqa: F401


class Agent:
    def __init__(self):
        # Deterministic: identical replies + delays => repeatable scores.
        self.rng = random.Random(20261208)
        self.prev = None
        self.last_elapsed = None
        self.game_no = 0
        self.tick = 0

    def step(self, obs: Observation, tools) -> Action:
        try:
            return self._step(obs, tools)
        except Exception:
            # Errors play as skip server-side; reply a harmless wait instead.
            try:
                return Action(tool="wait", params={"duration_ms": 100, "release_inputs": True})
            except Exception:
                return Action(tool="skip", params={})

    def _step(self, obs, tools):
        t0 = time.time()
        self.tick += 1

        # New game detection: elapsed time drops back near 0.
        elapsed = float(getattr(obs, "elapsed_s", 0.0) or 0.0)
        if self.last_elapsed is not None and elapsed + 5.0 < self.last_elapsed:
            self.game_no += 1
            self.prev = None
        self.last_elapsed = elapsed

        img = Image.open(io.BytesIO(obs.image)).convert("L")
        w, h = img.size
        arr = np.asarray(img.resize((128, 72)), dtype=np.float32)

        target = None
        if self.prev is not None:
            diff = np.abs(arr - self.prev)
            d = diff[:72, :128].reshape(36, 2, 64, 2).mean(axis=(1, 3))
            idx = int(np.argmax(d))
            if float(d.flat[idx]) > 6.0:
                cy, cx = divmod(idx, 64)
                target = (int((cx + 0.5) / 64 * (w - 1)), int((cy + 0.5) / 36 * (h - 1)))
        self.prev = arr

        phase = self.tick % 16
        if target is not None and phase in (0, 1, 2, 3, 8, 9):
            return Action(tool="click", params={"x": target[0], "y": target[1]})
        if phase == 4:
            key = self.rng.choice(["ArrowLeft", "ArrowRight", "ArrowUp", "ArrowDown"])
            return Action(
                tool="sequence",
                params={"steps": [{"keys": [], "duration_ms": 40}, {"keys": [key], "duration_ms": 0}]},
            )
        if phase == 5:
            return Action(
                tool="sequence",
                params={"steps": [{"keys": [], "duration_ms": 40}, {"keys": ["Space"], "duration_ms": 0}]},
            )
        if phase in (6, 7) and target is not None:
            return Action(tool="click", params={"x": target[0], "y": target[1]})
        if phase == 12:
            key = self.rng.choice(["a", "d", "w", "s"])
            return Action(
                tool="sequence",
                params={"steps": [{"keys": [], "duration_ms": 40}, {"keys": [key], "duration_ms": 0}]},
            )
        # Never stall the decision loop.
        budget = 0.45 - (time.time() - t0)
        return Action(tool="wait", params={"duration_ms": max(20, int(budget * 1000)), "release_inputs": False})
