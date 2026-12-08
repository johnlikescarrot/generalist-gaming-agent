#!/usr/bin/env python3
"""Build submissions/v3 from the verified 0.429 backbone notebook.

The backbone cells are copied verbatim (upstream attribution preserved) and three
guarded layers are appended to the agent class. Everything is wrapped so a failure
degrades to exactly the 0.429 behaviour.
"""
from __future__ import annotations

import json
import re
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
BASE = ROOT / "submissions/baseline-v1/gga-agent-0-429.ipynb"
OUT = ROOT / "submissions/v3/gga-v3.ipynb"

HEADER = """# GGA v3 — 0.429 Turn-Mode backbone + adaptive turn mode, merge-grid controller, exploration guard

Backbone (unchanged cells): **ozertuu/gga-agent-0-429** — Qwen3.8-Flash-Next (W4A16 AutoRound + MTP drafter)
served by the Pennyroyal SGLang fork from `ozertuu/gga-sglang-cache-builder`, a stateful 64k thinking coach,
a fast 1-image actor, a 5 Hz pixel controller VM and the sample-game solvers of `huikang/gga-public-solver`.
Upstream credits and licenses are kept in the copied cells.

## What this fork adds (one cell, after the agent class)

All three layers are wrapped in `try/except`; any failure leaves the 0.429 policy untouched.

| Layer | Why | Expected effect |
|---|---|---|
| **Adaptive turn mode** | Upstream decides turn-mode once from the brief. Turn games score on single deliberate moves, real-time games on the 200 ms grid. Here the per-game decision is confirmed from pixels: if the screen keeps changing while we send nothing, the turn hold is released; if the brief names grid movement, it is engaged. | Stops "waiting for input" in live games that query the coach every few seconds. |
| **Merge-grid controller** | 2048-like puzzles are played near-optimally by a deterministic cycling fan (Down, Left, Right, Up) and are the one family where a scripted controller beats a VLM per move. Installed only when the brief matches. | Removes model latency from merge puzzles. |
| **Exploration guard** | The known failure mode is holding one direction forever. When the screen has been frozen for a long stretch with no controller, the actor is told to change modality. | Unsticks frozen games without touching the prompt in normal play. |

No model, dataset or kernel inputs are added, so the notebook runs on the same RTX Pro 6000 with internet off.
"""


def code_cell(src: str) -> dict:
    lines = src.split("\n")
    return {"cell_type": "code", "execution_count": None, "metadata": {}, "outputs": [],
            "source": [l + "\n" for l in lines[:-1]] + ([lines[-1]] if lines[-1] else [])}


def md_cell(src: str) -> dict:
    lines = src.split("\n")
    return {"cell_type": "markdown", "metadata": {},
            "source": [l + "\n" for l in lines[:-1]] + ([lines[-1]] if lines[-1] else [])}


PATCH = '''# =====================================================================================================
# GGA v3 layers. Each hook is guarded: an exception restores the 0.429 behaviour for that game.
# =====================================================================================================
import re as _re

MERGE_RE = _re.compile(r'2048|\\bmerge\\b|slide|combine (?:the )?tiles|match[- ]?3|collapse', _re.I)
GRID_RE = _re.compile(r'\\bgrid\\b|turn[- ]based|tile|swipe|one tap = one move', _re.I)
MODALITY_TIP = ('\\nEXPLORATION: the last inputs changed nothing for several seconds. Change modality now: '
                'if you were holding keys, click or drag on the screen; if you were clicking, hold movement keys.')

_MERGE_SRC = """
def control(s):
    cyc = s.mem.get('cyc') or ['Down', 'Left', 'Right', 'Up']
    i = int(s.mem.get('i', 0)) % len(cyc)
    s.mem['i'] = i + 1
    return 'tap ' + cyc[i]
"""


def _v3_install_merge(agent):
    """Deterministic cycling controller for 2048-like briefs (installed once per game)."""
    if getattr(agent, '_v3_merge', False):
        return
    brief = agent.desc or ''
    if not MERGE_RE.search(brief):
        return
    try:
        ns = {}
        exec(compile(_MERGE_SRC, '<merge>', 'exec'), ns)
        agent.ctl = Controller(ns['control'], _MERGE_SRC, 0.0)
        agent.ctl_events.append('v3: merge controller installed')
        agent._v3_merge = True
    except Exception as e:              # never cost a game for a convenience layer
        print('v3 merge hook failed:', repr(e)[:200])


_orig_new_game_v3 = QwenAgent._new_game


def _new_game_v3(self):
    _orig_new_game_v3(self)
    self._v3_merge = False
    self._v3_decided = False


QwenAgent._new_game = _new_game_v3

_orig_step_v3 = QwenAgent._step


def _step_v3(self, obs, tools):
    try:
        info = getattr(obs, 'info', None) or {}
        brief = str(info.get('description', '') or '')
        controls = str(info.get('controls', '') or '')
        if not getattr(self, '_v3_decided', False):
            if MERGE_RE.search(brief) or (GRID_RE.search(brief) and GRID_RE.search(controls)):
                self.turn_hold = True                     # deliberate single moves are the whole game
                self.ctl_events.append('v3: turn mode on (grid brief)')
            self._v3_decided = True
        elif self.turn_hold and getattr(self, 'turn_live_prev', 0.0) >= TURN_LIVE_EPS:
            self.turn_hold = False                        # it moves on its own: a live game
            self.ctl_events.append(f'v3: turn mode off at {float(getattr(obs, "elapsed_s", 0.0)):.0f}s')
        _v3_install_merge(self)
    except Exception as e:
        print('v3 hooks failed:', repr(e)[:200])
    return _orig_step_v3(self, obs, tools)


QwenAgent._step = _step_v3

# Exploration guard: appended to the actor prompt only while the screen is frozen and nothing is running.
_orig_act_prompt_v3 = QwenAgent._act_prompt


def _act_prompt_v3(self, info, el, refused, skey):
    text = _orig_act_prompt_v3(self, info, el, refused, skey)
    try:
        frozen = getattr(self, 'frozen', 0)
        idle = not (self.ctl is not None and getattr(self.ctl, 'on', False))
        if idle and frozen >= 8:
            text = text + MODALITY_TIP
    except Exception:
        pass
    return text


QwenAgent._act_prompt = _act_prompt_v3

print('v3 layers active: adaptive turn mode, merge controller, exploration guard')
'''


def main():
    nb = json.loads(BASE.read_text())
    cells = nb["cells"]
    # locate the engineering cell that defines QwenAgent (largest code cell)
    sizes = [(len("".join(c.get("source", []))), i) for i, c in enumerate(cells) if c["cell_type"] == "code"]
    biggest = max(sizes)[1]
    new = []
    new.append(md_cell(HEADER))
    for i, c in enumerate(cells):
        if i == 0:
            continue  # replaced by our header
        new.append(c)
        if i == biggest:
            new.append(md_cell("## v3 layers (this fork)\n\nGuarded patches applied to `QwenAgent`. The backbone "
                               "cells above are unchanged."))
            new.append(code_cell(PATCH))
    nb["cells"] = new
    nb["metadata"]["kernelspec"] = nb.get("metadata", {}).get("kernelspec", {"name": "python3", "display_name": "Python 3"})
    OUT.parent.mkdir(parents=True, exist_ok=True)
    OUT.write_text(json.dumps(nb, indent=1))
    print(f"wrote {OUT} with {len(new)} cells (patch after cell {biggest})")


if __name__ == "__main__":
    main()
