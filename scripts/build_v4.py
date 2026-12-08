#!/usr/bin/env python3
"""Build submissions/v4 = entry #7 (0.388 'fixes' notebook) + the v3 guarded layers.

Entry #7 is the only public notebook that ships its improvements as switchable blocks
(REFLECT lessons, guarded stall recovery, controller auto-resume, start-step cap, field
rescue). We take it verbatim and add the three v3 layers on top, all guarded, so the
result is a strict superset of verified fixes on the 0.429 backbone.
"""
from __future__ import annotations

import json
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
SRC = ROOT / "entries_top/07_goodpjw2008__gga-coach-agent-fixes-noise-a-b-lb-0-388/gga-coach-agent-fixes-noise-a-b-lb-0-388.ipynb"
OUT = ROOT / "submissions/v4/gga-v4.ipynb"

PATCH = '''# =====================================================================================================
# v4 layers on top of the #7 fixes. Every hook is guarded: on any exception the #7 policy plays.
# =====================================================================================================
import re as _re

GGA_MERGE_RE = _re.compile(r'2048|\\bmerge\\b|slide|combine (?:the )?tiles|match[- ]?3|collapse', _re.I)
GGA_GRID_RE = _re.compile(r'\\bgrid\\b|turn[- ]based|tile|swipe|one tap = one move', _re.I)
GGA_MODALITY_TIP = ('\\nEXPLORATION: nothing has changed the screen for several seconds. Change modality now: '
                    'if you were holding keys, click or drag on the screen; if you were clicking, hold movement '
                    'keys. One new thing per reply, then look at what changed.')

_GGA_MERGE_SRC = """
def control(s):
    cyc = s.mem.get('cyc') or ['Down', 'Left', 'Right', 'Up']
    i = int(s.mem.get('i', 0)) % len(cyc)
    s.mem['i'] = i + 1
    return 'tap ' + cyc[i]
"""


def _gga_install_merge(agent):
    if getattr(agent, '_gga_merge', False):
        return
    if not GGA_MERGE_RE.search(agent.desc or ''):
        return
    try:
        ns = {}
        exec(compile(_GGA_MERGE_SRC, '<merge>', 'exec'), ns)
        agent.ctl = Controller(ns['control'], _GGA_MERGE_SRC, 0.0)
        agent.ctl_events.append('v4: merge controller installed')
        agent._gga_merge = True
    except Exception as e:
        print('v4 merge hook failed:', repr(e)[:200])


_gga_new_game = QwenAgent._new_game


def _gga_new_game_patched(self):
    _gga_new_game(self)
    self._gga_merge = False
    self._gga_decided = False


QwenAgent._new_game = _gga_new_game_patched

_gga_step = QwenAgent._step


def _gga_step_patched(self, obs, tools):
    try:
        info = getattr(obs, 'info', None) or {}
        brief = str(info.get('description', '') or '')
        controls = str(info.get('controls', '') or '')
        if not getattr(self, '_gga_decided', False):
            if GGA_MERGE_RE.search(brief) or (GGA_GRID_RE.search(brief) and GGA_GRID_RE.search(controls)):
                self.turn_hold = True
                self.ctl_events.append('v4: turn mode on (grid brief)')
            self._gga_decided = True
        elif self.turn_hold and getattr(self, 'turn_live_prev', 0.0) >= TURN_LIVE_EPS:
            self.turn_hold = False
            self.ctl_events.append(f'v4: turn mode off at {float(getattr(obs, "elapsed_s", 0.0)):.0f}s')
        _gga_install_merge(self)
    except Exception as e:
        print('v4 hooks failed:', repr(e)[:200])
    return _gga_step(self, obs, tools)


QwenAgent._step = _gga_step_patched

_gga_prompt = QwenAgent._act_prompt


def _gga_prompt_patched(self, info, el, refused, skey):
    text = _gga_prompt(self, info, el, refused, skey)
    try:
        idle = not (self.ctl is not None and getattr(self.ctl, 'on', False))
        if idle and getattr(self, 'frozen', 0) >= 8:
            text = text + GGA_MODALITY_TIP
    except Exception:
        pass
    return text


QwenAgent._act_prompt = _gga_prompt_patched
print('v4 layers active: adaptive turn mode, merge controller, exploration guard (on #7 fixes)')
'''

HEADER = """# GGA v4 — 0.429 backbone + #7 verified fixes + adaptive turn mode, merge controller, exploration guard

**Base cells**: `goodpjw2008/gga-coach-agent-fixes-noise-a-b-lb-0-388` (public 0.388) which is
`ozertuu/gga-agent-0-429` (public 0.429) plus switchable fixes: REFLECT lessons after a failed run,
guarded stall recovery with an earlier comparison frame, controller auto-resume after a hit flash,
a start-step cap, and case-insensitive coach-field rescue. Upstream credits and licences stay in place.

**This fork adds** (one cell after the agent class, all guarded):

1. *Adaptive turn mode* — engage turn mode on grid/turn briefs, release it as soon as the screen keeps
   changing with no input we sent (the #5/#10 delta, absent from #7).
2. *Merge-grid controller* — a deterministic cycling controller for 2048-like briefs, which the coach
   prompt already recommends as the fast way to play them.
3. *Exploration guard* — a modality-change line appended to the actor prompt only while the screen has
   been frozen for 8+ replies and no controller is running.

No extra model, dataset or kernel inputs: same RTX Pro 6000, internet off.
"""


def as_cell(src: str, kind: str = "code") -> dict:
    lines = src.split("\n")
    cell = {"cell_type": kind, "metadata": {},
            "source": [l + "\n" for l in lines[:-1]] + ([lines[-1]] if lines[-1] else [])}
    if kind == "code":
        cell.update({"execution_count": None, "outputs": []})
    return cell


def main():
    nb = json.loads(SRC.read_text())
    cells = nb["cells"]
    sizes = [(len("".join(c.get("source", []))), i) for i, c in enumerate(cells) if c["cell_type"] == "code"]
    biggest = max(sizes)[1]
    new = []
    for i, c in enumerate(cells):
        if i == 0:
            continue
        new.append(c)
        if i == biggest:
            new.append(as_cell("## v4 layers (this fork)\n\nGuarded hooks on `QwenAgent`; the #7 cells above are "
                               "unchanged.", "markdown"))
            new.append(as_cell(PATCH))
    nb["cells"] = [as_cell(HEADER, "markdown")] + new
    OUT.parent.mkdir(parents=True, exist_ok=True)
    OUT.write_text(json.dumps(nb, indent=1))
    print(f"wrote {OUT} ({len(nb['cells'])} cells, patch after code cell {biggest})")


if __name__ == "__main__":
    main()
