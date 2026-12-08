"""Fallback for unseen games: probe the controls, then never idle on a frozen screen."""
import io

import numpy as np
from PIL import Image

from gga.protocol import Action

OPENING = ("Space", "Enter", "click")
# probes cycled when the screen stops changing (menus, unknown control schemes)
PROBES = (
    ("press_key", {"key": "Enter"}),
    ("press_key", {"key": "Space"}),
    ("click", {"x": 0.5, "y": 0.5}),
    ("click", {"x": 0.5, "y": 0.25}),
    ("press_key", {"key": "ArrowUp"}),
    ("press_key", {"key": "ArrowLeft"}),
    ("press_key", {"key": "ArrowRight"}),
    ("press_key", {"key": "ArrowDown"}),
    ("press_key", {"key": "w"}),
    ("press_key", {"key": "a"}),
    ("press_key", {"key": "d"}),
    ("press_key", {"key": "z"}),
    ("press_key", {"key": "x"}),
)
STATIC_EPS = 0.004


def _signature(jpeg):
    try:
        im = Image.open(io.BytesIO(jpeg)).convert("L").resize((16, 16))
        return np.asarray(im, dtype=np.float32) / 255.0
    except Exception:
        return None


class Solver:
    def __init__(self):
        self.turn = 0
        self.prev = None
        self.probe = 0
        self.still = 0

    def reset_game(self):
        self.__init__()

    def _mk(self, tool, params, width, height):
        p = dict(params)
        if "x" in p and isinstance(p["x"], float):
            p["x"] = int(round(p["x"] * (width - 1)))
        if "y" in p and isinstance(p["y"], float):
            p["y"] = int(round(p["y"] * (height - 1)))
        return Action(tool, p)

    def step(self, obs, tools):
        width = int(obs.info.get("width") or 640)
        height = int(obs.info.get("height") or 480)
        sig = _signature(getattr(obs, "image", None) or b"")
        if sig is not None and self.prev is not None and self.prev.shape == sig.shape:
            self.still = self.still + 1 if float(np.abs(sig - self.prev).mean()) < STATIC_EPS else 0
        self.prev = sig
        self.turn += 1
        if self.turn <= len(OPENING):
            opener = OPENING[self.turn - 1]
            if opener == "click":
                return Action("click", {"x": width // 2, "y": height // 2})
            return Action("press_key", {"key": opener})
        if self.still >= 2:                      # frozen: cycle probes instead of holding one key
            tool, params = PROBES[self.probe % len(PROBES)]
            self.probe += 1
            self.still = 0
            return self._mk(tool, params, width, height)
        return Action("sequence", {"steps": [{"keys": ["ArrowRight"], "duration_ms": 0}]})
