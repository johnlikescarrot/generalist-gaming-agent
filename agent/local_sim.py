#!/usr/bin/env python3
"""Local simulator for testing the A65 Cognita agent without Kaggle.

It fabricates `obs` objects like the competition harness (image/frames/info/
last_action/elapsed_s), runs the real agent loop against a fake game, and
reports how often the agent produced a non-trivial action, how fast, and how
the tier-0 classifier behaved.

    python3 agent/local_sim.py            # paddle game
    python3 agent/local_sim.py lane       # vertical dodger
    python3 agent/local_sim.py noop       # frozen screen (tests unstick)
"""
from __future__ import annotations

import io
import os
import sys
import time
import types

import numpy as np
from PIL import Image

# ---------------------------------------------------------------- harness shim
gga = types.ModuleType("gga")
protocol = types.ModuleType("gga.protocol")


class Action:
    def __init__(self, tool, params=None):
        self.tool = tool
        self.params = params or {}

    def __repr__(self):
        return f"Action({self.tool}, {self.params})"


protocol.Action = Action
protocol.NAMED_KEYS = {"ArrowLeft", "ArrowRight", "ArrowUp", "ArrowDown", "Space",
                       "Enter", "Escape", "Tab", "Shift", "Control", "Alt"}
gga.protocol = protocol
sys.modules["gga"] = gga
sys.modules["gga.protocol"] = protocol

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import agent as A  # noqa: E402


class Tool:
    def __init__(self, name):
        self.name = name


TOOLS = [Tool(n) for n in ("click", "move", "drag", "scroll", "press_key", "hold_keys",
                           "key_down", "key_up", "wait", "sequence", "skip")]


class Obs:
    pass


def jpeg(img: Image.Image, q: int = 70) -> bytes:
    b = io.BytesIO()
    img.save(b, format="JPEG", quality=q)
    return b.getvalue()


def make_game(kind: str, t: float, state: dict) -> Image.Image:
    w, h = 480, 640
    img = Image.new("RGB", (w, h), (18, 18, 26))
    a = np.array(img)
    if kind == "paddle":
        px = state.get("px", w // 2)
        by = state.get("by", 60)
        bx = state.get("bx", w // 2)
        a[h - 60:h - 46, max(0, px - 45):min(w, px + 45)] = (240, 240, 240)
        a[by:by + 14, max(0, bx - 7):min(w, bx + 7)] = (220, 60, 60)
    elif kind == "lane":
        px = state.get("px", w // 2)
        a[h - 90:h - 50, max(0, px - 14):min(w, px + 14)] = (90, 200, 255)
        for i, oy in enumerate(state.get("obst", [])):
            ox = state.get("ox", [100, 240, 380])[i % 3]
            a[oy:oy + 30, max(0, ox - 18):min(w, ox + 18)] = (240, 200, 60)
    elif kind == "clicker":
        a[200:300, 150:330] = (200, 120, 60)
        a[420:470, 120:360] = (70, 200, 120)
        a[500:550, 120:360] = (70, 120, 200)
    elif kind == "noop":
        a[100:120, 100:120] = (200, 200, 200)
    return Image.fromarray(a)


def main() -> int:
    kind = sys.argv[1] if len(sys.argv) > 1 else "paddle"
    seconds = float(sys.argv[2]) if len(sys.argv) > 2 else 20.0
    os.environ["A65_MODEL_URL"] = "http://127.0.0.1:9"  # nothing listens: tests cold path
    ag = A.Agent()
    state = {"px": 240, "bx": 240, "by": 60, "obst": [40, 120, 200]}
    info = {"description": "Catch the falling ball with the paddle. Score points.",
            "controls": "ArrowLeft ArrowRight", "width": 480, "height": 640,
            "remaining_s": 600 - seconds}
    t = 0.0
    dt = 0.2
    last = None
    tools_seen = False
    counts: dict[str, int] = {}
    t0 = time.time()
    max_step = 0.0
    while t < seconds:
        # physics
        if kind == "paddle":
            state["by"] = int(60 + (t * 220) % 480)
            state["bx"] = int(240 + 150 * np.sin(t * 1.6))
            if last and last.tool == "hold_keys":
                k = last.params.get("keys") or []
                if "ArrowLeft" in k:
                    state["px"] -= 9
                if "ArrowRight" in k:
                    state["px"] += 9
                state["px"] = max(50, min(430, state["px"]))
        elif kind == "lane":
            for i in range(len(state["obst"])):
                state["obst"][i] = int((state["obst"][i] + 130 * dt) % 640)
            if last and last.tool == "hold_keys":
                k = last.params.get("keys") or []
                if "ArrowLeft" in k:
                    state["px"] -= 10
                if "ArrowRight" in k:
                    state["px"] += 10
                state["px"] = max(30, min(450, state["px"]))
        img = make_game(kind, t, state)
        obs = Obs()
        obs.image = jpeg(img)
        obs.frames = [jpeg(make_game(kind, max(0, t - 0.2), state))]
        obs.info = info
        obs.elapsed_s = t
        obs.last_action = {"tool": getattr(last, "tool", None), "dropped": []}
        st = time.time()
        last = ag.step(obs, TOOLS)
        max_step = max(max_step, time.time() - st)
        counts[last.tool] = counts.get(last.tool, 0) + 1
        t += dt
    el = time.time() - t0
    print(f"\n=== sim {kind}: {int(seconds/dt)} steps in {el:.1f}s "
          f"(wall {el/max(1,int(seconds/dt))*1000:.0f} ms/step, max {max_step*1000:.0f} ms)")
    print("action histogram:", counts)
    print("tier0 family:", getattr(ag.tier0, "family", None))
    print("paddle x:", state.get("px"), "score-ish:", abs(state.get("px", 0) - state.get("bx", 0)))
    print("last cmds:", list(ag.log)[-4:])
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
