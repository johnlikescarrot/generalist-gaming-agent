#!/usr/bin/env python3
"""Exercise the merged CtlState skills on a synthetic frame.

This is the check CI runs before a candidate is allowed to be pushed: the
merged methods must actually work, not merely parse.  It imports the agent cell
of a candidate notebook with the Kaggle-only modules stubbed out, builds a
CtlState over a fake "game" image, and calls every skill the coach is told to
use.  Any AttributeError / NameError / TypeError is a hard failure.
"""
from __future__ import annotations

import json
import sys
import types
from pathlib import Path

import numpy as np

AGENT_CELL = 15


def load_namespace(nb_path: Path) -> dict:
    cells = json.loads(nb_path.read_text())["cells"]
    text = "".join(cells[AGENT_CELL]["source"])
    # keep only what we need: everything before the class that needs the model server
    cut = text.index("def _font(size):")
    head = text[:cut]
    # the agent cell imports `gga.protocol` (the competition harness, not on PyPI);
    # stub the one name it needs so the perception/controller code can be exercised.
    if "gga.protocol" not in sys.modules:
        gga = types.ModuleType("gga")
        proto = types.ModuleType("gga.protocol")

        class Action:                                    # noqa: D401 - minimal stand-in
            def __init__(self, tool, params=None, meta=None):
                self.tool, self.params, self.meta = tool, params or {}, meta or {}

        proto.Action = Action
        proto.NAMED_KEYS = {"ArrowLeft", "ArrowRight", "ArrowUp", "ArrowDown", "Space", "Enter",
                            "Escape", "Shift", "Tab", "Backspace", "F5"}
        sys.modules["gga"] = gga
        sys.modules["gga.protocol"] = proto
    ns: dict = {"__name__": "synth_under_test"}
    exec(compile(head, str(nb_path) + ":head", "exec"), ns)
    return ns


def fake_scene(h=180, w=240):
    """A plausible tiny game frame: dark background, a white player sprite on the
    left, a red enemy on the right, a static HUD bar at the top."""
    img = np.zeros((h, w, 3), dtype=np.uint8)
    img[:, :] = (24, 28, 34)
    img[0:14, :] = (60, 60, 60)                  # HUD
    img[70:86, 30:46] = (240, 240, 240)          # player
    img[70:86, 190:206] = (210, 40, 40)          # enemy
    img[140:150, 100:140] = (40, 160, 90)        # pickup
    return img


def main() -> int:
    nb = Path(sys.argv[1])
    ns = load_namespace(nb)
    CtlState = ns["CtlState"]
    Blob = ns["Blob"]
    ctl_blobs = ns["ctl_blobs"]
    CtlTracker = ns["CtlTracker"]

    cur = fake_scene().astype(np.int16)
    prev = fake_scene(180, 240).astype(np.int16)
    prev[70:86, 34:50] = (240, 240, 240)         # the player moved 4 px right
    prev[70:86, 30:46] = (24, 28, 34)

    # a tracker that has actually seen a frame: without one, s.vel_of has no context
    tracker = CtlTracker()
    tracker.view, tracker.prev, tracker.t = cur, prev, 0.4
    sprite = ctl_blobs((np.abs(cur - prev).max(-1) > 30).astype(bool), img=cur)[0]
    tracker.tracks = [{"x": sprite.x, "y": sprite.y, "vx": 12.0, "vy": -4.0, "rgb": sprite.rgb,
                       "seen": 0.4, "n": sprite.n, "blob": sprite, "hist": [], "known": False,
                       "mt": -1e9}]
    mem: dict = {}
    s = CtlState(cur, prev, mem, 0.4, 2, "", tracker)

    checks = []

    def run(name, fn):
        try:
            out = fn()
            checks.append((name, True, repr(out)[:90]))
        except Exception as e:                                   # noqa: BLE001
            checks.append((name, False, f"{type(e).__name__}: {e}"))

    run("s.t", lambda: s.t)
    run("s.find", lambda: s.find((240, 240, 240), tol=40))
    run("s.color('red')", lambda: s.color('red'))
    run("s.color('white')", lambda: s.color('white'))
    run("s.moving", lambda: s.moving())
    run("s.me", lambda: s.me())
    run("s.nearest", lambda: s.nearest(s.find((210, 40, 40), tol=60), 100, 100))
    run("s.dist", lambda: s.dist((10, 10), (20, 20)))
    run("s.lead", lambda: s.lead((200, 80), (40, 80)))
    run("s.vel", lambda: s.vel((200, 80)))
    run("s.vel_of(tracker)", lambda: s._tracker.vel_of(200, 80))
    run("s.vel(moving blob)", lambda: s.vel((196, 78)))
    run("s.steer", lambda: s.steer((40, 80), (200, 80), keys='wasd'))
    run("s.steer arrows", lambda: s.steer((40, 80), (200, 80), keys='arrows'))
    run("s.dodge", lambda: s.dodge([(200, 80), (60, 90)], (40, 80)))
    run("s.rot_steer", lambda: s.rot_steer((100, 500), (60, 0), (900, 300)))
    run("s.box", lambda: s.box(10, 10, 100, 100))
    run("s.row_x", lambda: s.row_x(80, (255, 255, 255), tol=60))
    run("s.grid", lambda: s.grid(0, 0, 240, 180, 3, 4))
    walkable = [[True] * 6 for _ in range(4)]
    walkable[1][2] = False
    run("s.bfs", lambda: s.bfs(walkable, (0, 0), (2, 3)))
    run("_parse_score_num", lambda: ns["_parse_score_num"]('Score: 1,250') == 1250.0)
    run("_parse_score_num noise", lambda: ns["_parse_score_num"]('Hole 1 of 10, 0 strokes') is None)

    width = max(len(n) for n, _, _ in checks)
    failed = 0
    for name, ok, detail in checks:
        print(f"  {'ok  ' if ok else 'FAIL'} {name:<{width}}  {detail}")
        failed += (not ok)
    print(f"{len(checks) - failed}/{len(checks)} merged-feature checks passed")
    return 1 if failed else 0


if __name__ == "__main__":
    sys.exit(main())
