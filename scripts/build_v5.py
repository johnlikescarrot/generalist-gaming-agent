#!/usr/bin/env python3
"""Build submissions/v5-guards/ from the verified 0.429 baseline.

Every change is an exact-match textual patch, so a base update can never slip a
silent no-op through: a patch that does not match exactly `expect` times raises.

Changes (all additive, one code cell + one guard cell):

  V43 turn-live bailout      four live frames while a turn move settles hand the
                             game back to the 0.25 s actor (flexonafft V43)
  V34 replay cap             the turns-mode instant replay is capped per session
  V5  stuck ladder           after 14 replies with an unchanged screen, play a
                             scripted probe that is not a known no-op on that
                             screen (the baseline only probes when the coach's
                             own notes name a menu)
  V5  stagnation advice      the best score read by the coach has not risen for
                             45 s -> the prompts demand a different strategy
  V5  endgame note           in the last 60 s the prompts say the score is the
                             best value reached, so take risks

Usage:  python scripts/build_v5.py [--check]
"""
from __future__ import annotations

import argparse
import ast
import json
import pathlib
import sys

ROOT = pathlib.Path(__file__).resolve().parents[1]
BASE = ROOT / "submissions" / "baseline-v1" / "gga-agent-0-429.ipynb"
OUT_DIR = ROOT / "submissions" / "v5-guards"
OUT = OUT_DIR / "gga-agent-v5-guards.ipynb"

PROVENANCE = """# GGA Agent v5 Guards — synthesis of the ten top-scoring public entries

Built by the arena pipeline from **`ozertuu/gga-agent-0-429`** (the highest-scoring public
notebook, 0.429), which is itself the union of the ten score-descending code entries in
`top10/` of this repository. The backbone is shared by all ten:

* Qwen3.8-Flash-Next (125B MoE / 6B active, W4A16 AutoRound) + albucino MTP drafter on
  Pennyroyal SGLang v2.5.3, prebuilt SM120 cache (`ozertuu/gga-sglang-cache-builder`),
  RTX Pro 6000, internet off — model ready in ~790 s of the 15-min startup budget;
* a stateful 64k **thinking coach** in a background thread that writes SCREEN/SCORE/
  LEARNED/PLAN notes, a `MODE: live|turns` verdict, an `ACT` line and (for fast games) a
  5 Hz **Python controller** (`CODE:`), and a fast single-image **actor** (0.25 s, one line
  of a compact command language, compiled to a `sequence` program with a 1.5 s commit
  window);
* hand-written pixel solvers for the four public sample games.

## What v5 adds (one code cell + one guard cell, everything else byte-identical)

| # | Change | Why it should help the 28 unseen games |
|---|---|---|
| 1 | **V43 turn-live bailout** — in `MODE: turns`, four live frames after a coach move release the turns hold and hand the game back to the 0.25 s actor | turns mode is only correct on games that wait for input; on a game that keeps animating it wastes the whole game waiting. Measured by the upstream author at 0.343 -> 0.392 on the same backbone |
| 2 | **V34 instant-replay cap** — at most 6 ACT replays per turns session, none while the screen moves on its own | the replay re-sent the coach's click on every observation, which in live games hijacks the opening seconds |
| 3 | **Stuck ladder** — after 14 replies with an unchanged screen, play a scripted probe that is *not* a known no-op on that screen | the baseline only probes when the coach's own notes happen to name a menu; a dead screen (game over, unclicked dialog, unfocused canvas) otherwise burns the game with repeated identical inputs |
| 4 | **Score-stagnation advice** — best score unrisen for 45 s of game time | the metric is the *best* value reached, so a run that keeps repeating a non-scoring loop is pure loss; the prompts now demand a strategy change |
| 5 | **Endgame note** — in the last 60 s | same reason: after a plateau the only way up is a risk that raises the peak |

All hooks are additive and wrapped in `try/except`: any failure falls back to exact
baseline behaviour. No new dependency, no extra startup work, GPU/internet flags unchanged.

## Credits

ozertuu, kindasomethin, shoryakumarmishra, dosjannazirbayev, flexonafft, goodpjw2008,
areebbb, dennis6886, nihilisticneuralnet, kozykappa, lightningv08, huikang, dfranzen,
evgendvorkin, b05204047elias, alexchilton.
"""

GUARD_CELL = r'''# ======================================================================================================
# ARENA v5 GUARDS - additive, self-contained hooks on QwenAgent (see the notebook header).
#   1. stuck ladder: after V5_STUCK_REPLIES replies with an unchanged screen, play a scripted probe that
#      is not a known no-op on that screen (the baseline only probes when the coach names a menu);
#   2. score stagnation: the best score the coach has read not rising for V5_STAGNATION_S -> the actor
#      and the coach are told to change strategy;
#   3. endgame: in the last V5_ENDGAME_S seconds the prompts say the score is the best value reached.
# If any hook raises, the baseline behaviour is kept.
# ======================================================================================================
V5_ON = True
V5_STUCK_REPLIES = 14      # replies with no screen change at all before the scripted ladder runs
V5_STUCK_MAX = 14          # ladder moves per game (bounds the risk on games that legitimately stand still)
V5_STAGNATION_S = 45.0     # seconds without a new best score before the prompts ask for a new strategy
V5_ENDGAME_S = 60.0        # seconds left when the prompts switch to peak-raising advice

# the baseline's probe list, plus the two restarts a dead screen usually needs
V5_LADDER = list(UNSTICK) + ['tap r', 'click 500 500; tap Enter', 'tap Enter; tap Space']


def _v5_num(text):
    """First number in a score reading ('1,234 pts' -> 1234.0), or None."""
    if text is None:
        return None
    cleaned = str(text).replace(',', '')
    token = ''
    for ch in cleaned:
        if ch.isdigit() or (ch == '.' and token and '.' not in token):
            token += ch
        elif token:
            break
    try:
        return float(token) if token else None
    except ValueError:
        return None


_V5_NEW_GAME = QwenAgent._new_game


def _v5_new_game(self):
    _V5_NEW_GAME(self)
    self.v5_ladder = 0
    self.v5_used = {}                 # screen key -> probes already played there
    self.v5_peak, self.v5_peak_at = None, 0.0
    self.v5_note = ''


def _v5_probe(self, skey):
    """The first ladder probe not already known to be a no-op on this screen."""
    used = self.v5_used.setdefault(skey, set())
    dead = self.noop.get(skey) or set()
    for j in range(len(V5_LADDER)):
        cmd = V5_LADDER[(self.unstick_i + j) % len(V5_LADDER)]
        if cmd not in used and cmd not in dead:
            used.add(cmd)
            self.unstick_i += j + 1
            return cmd
    return None


_V5_WARNINGS = QwenAgent._warnings


def _v5_warnings(self, refused, skey):
    text = _V5_WARNINGS(self, refused, skey)
    try:
        extra = []
        el = float(getattr(self, 'last_elapsed', 0.0) or 0.0)
        if self.v5_peak is not None and el - self.v5_peak_at >= V5_STAGNATION_S:
            extra.append(f'Your best score has not risen for {el - self.v5_peak_at:.0f} s '
                         f'(best {self.v5_peak:g} at {self.v5_peak_at:.0f} s). Do something you have not '
                         'tried yet in this game: a different button, panel, upgrade, or a restart for a '
                         'faster run. Repeating the same loop cannot raise the score.')
        if getattr(self, 'frozen', 0) >= 8:
            extra.append(f'The screen has been identical for {self.frozen} replies, so your last inputs did '
                         'nothing at all: do not repeat them. Click a button you can see, press Enter or '
                         'Space, or use a key the brief names.')
        if self.v5_note:
            extra.append(self.v5_note)
        if extra:
            text = (text + '\n' if text else '') + '\n'.join(extra)
    except Exception as e:
        print('v5 warnings error:', repr(e)[:120])
    return text


_V5_TIME = QwenAgent._time


def _v5_time(self, info, el):
    text = _V5_TIME(self, info, el)
    try:
        rem = info.get('remaining_s')
        if rem is not None and float(rem) <= V5_ENDGAME_S:
            text += (f' Only {float(rem):.0f} s left, and the score is the best value you reached: stop slow '
                     'planning and take the risk that can raise it now (next level, bigger combo, or a '
                     'restart if this run can no longer improve).')
    except Exception as e:
        print('v5 time error:', repr(e)[:120])
    return text


_V5_STEP = QwenAgent.step


def _v5_step(self, obs, tools):
    try:
        for t, s in list(getattr(self, 'scores', ()))[-3:]:
            v = _v5_num(s)
            if v is not None and (self.v5_peak is None or v > self.v5_peak):
                self.v5_peak, self.v5_peak_at = v, float(t)
    except Exception:
        pass
    action = _V5_STEP(self, obs, tools)
    try:
        live = (V5_ON and getattr(self, 'mode', '') in ('act', 'repeat')
                and getattr(self, 'frozen', 0) >= V5_STUCK_REPLIES
                and getattr(self, 'v5_ladder', 0) < V5_STUCK_MAX
                and not getattr(self, 'turn_hold', False)
                and not (self.ctl is not None and self.ctl.on))
        if live:
            skey = _screen_key(self.prev_small) if self.prev_small is not None else None
            cmd = _v5_probe(self, skey)
            ops = parse_program(cmd) if cmd else []
            if ops:
                self.v5_ladder += 1
                info = getattr(obs, 'info', None) or {}
                W = int(info.get('width') or 640)
                H = int(info.get('height') or 640)
                el = float(getattr(obs, 'elapsed_s', 0.0) or 0.0)
                self.mode = 'ladder'
                self.v5_note = (f'A scripted probe was played because the screen stood still: "{cmd}". '
                                f'If the game moved, keep playing it; if not, try the next obvious input.')
                return self._send(ops, W, H, el, skey)
    except Exception as e:
        print('v5 ladder error:', repr(e)[:160])
    return action


QwenAgent._new_game = _v5_new_game
QwenAgent._warnings = _v5_warnings
QwenAgent._time = _v5_time
QwenAgent.step = _v5_step
print('ARENA v5 guards installed:', V5_STUCK_REPLIES, V5_STAGNATION_S, V5_ENDGAME_S)
'''

# ----------------------------------------------------------------------------- patches
# (name, anchor, replacement, expected occurrences)
PATCHES = [
    (
        "v43_v34_state",
        "        self.turn_live, self.turn_live_prev, self.turn_moves, self.turn_still = 0.0, 0.0, 0, 0\n",
        "        self.turn_live, self.turn_live_prev, self.turn_moves, self.turn_still = 0.0, 0.0, 0, 0\n"
        "        self.turn_live_frames = 0    # ARENA V43: consecutive live frames while a turn move settles\n"
        "        self.turn_replays = 0        # ARENA V34: instant replays used in this turns session\n",
        1,
    ),
    (
        "turn_constants",
        "TURN_SETTLE_S = 0.8       # turns mode: after the coach's move has played, wait this long, then for a still\n",
        "TURN_REPLAY_MAX = 6       # ARENA V34: at most this many instant ACT replays per turns session\n"
        "TURN_SETTLE_S = 0.8       # turns mode: after the coach's move has played, wait this long, then for a still\n",
        1,
    ),
    (
        "v43_live_bailout",
        "            else:\n"
        "                if self.turn_until is not None and el >= self.turn_until + TURN_QUIET_S:\n"
        "                    self.turn_live = max(self.turn_live, active)\n"
        "                self.mode = 'turn-wait'\n"
        "                return Action('skip'), 0.0\n",
        "            else:\n"
        "                if self.turn_until is not None and el >= self.turn_until + TURN_QUIET_S:\n"
        "                    self.turn_live = max(self.turn_live, active)\n"
        "                    # ARENA V43: the screen keeps moving with no input -> this game is live, not\n"
        "                    # turn-based; hand it back to the 0.25 s actor instead of waiting for the coach.\n"
        "                    self.turn_live_frames = self.turn_live_frames + 1 if delta >= TURN_LIVE_EPS else 0\n"
        "                    if self.turn_live_frames >= 4:\n"
        "                        self.turn_hold, self.turn_ops, self.turn_until = False, None, None\n"
        "                        self.turn_live_frames = 0\n"
        "                else:\n"
        "                    self.turn_live_frames = 0\n"
        "                if self.turn_hold:\n"
        "                    self.mode = 'turn-wait'\n"
        "                    return Action('skip'), 0.0\n",
        1,
    ),
    (
        "v34_replay_cap",
        "        if mode and mode[0].startswith('turn') and ops and mouse and not busy:\n"
        "            self.turn_hold, self.turn_ops, self.turn_until = True, ops, None\n"
        "            self.turn_t = self.last_elapsed\n",
        "        if mode and mode[0].startswith('turn') and ops and mouse and not busy:\n"
        "            # ARENA V34: a live game, or a turns session that already went live, must not keep\n"
        "            # replaying one click at every observation; the replay is capped per session.\n"
        "            live = (getattr(self, 'turn_live', 0.0) >= TURN_LIVE_EPS\n"
        "                    or getattr(self, 'turn_live_frames', 0) > 0)\n"
        "            if getattr(self, 'turn_replays', 0) < TURN_REPLAY_MAX and not live:\n"
        "                self.turn_replays = getattr(self, 'turn_replays', 0) + 1\n"
        "                self.turn_hold, self.turn_ops, self.turn_until = True, ops, None\n"
        "                self.turn_t = self.last_elapsed\n"
        "            else:\n"
        "                self.turn_hold, self.turn_ops, self.turn_until = False, None, None\n",
        1,
    ),
]


def cell_source(cell) -> str:
    src = cell.get("source", "")
    return src if isinstance(src, str) else "".join(src)


def set_source(cell, text: str) -> None:
    cell["source"] = text.splitlines(keepends=True)


def apply_patches(nb: dict) -> list[str]:
    applied = []
    for name, anchor, replacement, expect in PATCHES:
        hits = 0
        for cell in nb["cells"]:
            if cell.get("cell_type") != "code":
                continue
            src = cell_source(cell)
            n = src.count(anchor)
            if not n:
                continue
            hits += n
            if hits > expect:                      # never patch past the declared count
                raise SystemExit(f"patch {name}: anchor matched more than {expect} times")
            set_source(cell, src.replace(anchor, replacement, 1))
        if hits != expect:
            raise SystemExit(f"patch {name}: matched {hits} code cells, expected {expect}")
        applied.append(name)
    return applied


def insert_guard_cell(nb: dict) -> int:
    """Insert the guard cell right after the cell that defines QwenAgent."""
    target = None
    for i, cell in enumerate(nb["cells"]):
        if cell.get("cell_type") == "code" and "class QwenAgent:" in cell_source(cell):
            target = i
    if target is None:
        raise SystemExit("could not find the QwenAgent cell")
    guard = {
        "cell_type": "code",
        "execution_count": None,
        "metadata": {"arena": "v5-guards"},
        "outputs": [],
        "source": GUARD_CELL.splitlines(keepends=True),
    }
    nb["cells"].insert(target + 1, guard)
    return target + 1


def strip_magics(src: str) -> str:
    lines = src.splitlines()
    if lines and lines[0].lstrip().startswith(("%%", "!")):
        first = lines[0].strip()
        if first.startswith("%%writefile"):
            lines = lines[1:]
        elif first.startswith("%%"):
            return ""
    return "\n".join(l for l in lines if not l.lstrip().startswith(("%", "!")))


def validate(nb: dict) -> dict:
    code_cells = 0
    for i, cell in enumerate(nb["cells"]):
        if cell.get("cell_type") != "code":
            continue
        code_cells += 1
        body = strip_magics(cell_source(cell))
        if not body.strip():
            continue
        try:
            ast.parse(body)
        except SyntaxError as e:
            raise SystemExit(f"code cell {i} does not parse: {e}")
    text = json.dumps(nb)
    if "GGAInferenceServer().run()" not in text:
        raise SystemExit("serve cell missing")
    return {"cells": len(nb["cells"]), "code_cells": code_cells}


def main() -> int:
    ap = argparse.ArgumentParser()
    ap.add_argument("--check", action="store_true", help="build then compare with the committed file")
    args = ap.parse_args()

    nb = json.loads(BASE.read_text(encoding="utf-8"))
    original = [cell_source(c) for c in nb["cells"]]
    applied = apply_patches(nb)
    patched = [cell_source(c) for c in nb["cells"]]
    guard_at = insert_guard_cell(nb)
    nb["cells"].insert(0, {
        "cell_type": "markdown",
        "metadata": {"arena": "provenance"},
        "source": PROVENANCE.splitlines(keepends=True),
    })
    stats = validate(nb)

    changed = [i for i in range(len(original)) if patched[i] != original[i]]
    if changed != [13]:
        raise SystemExit(f"expected exactly the agent cell (13) to change, got {changed}")
    OUT_DIR.mkdir(parents=True, exist_ok=True)
    text = json.dumps(nb, indent=1, ensure_ascii=False) + "\n"
    if args.check:
        if not OUT.exists() or OUT.read_text(encoding="utf-8") != text:
            raise SystemExit("submissions/v5-guards/gga-agent-v5-guards.ipynb is stale; rebuild it")
        print("v5 notebook is up to date")
        return 0
    OUT.write_text(text, encoding="utf-8")
    summary = {"patches": applied, "guard_cell": guard_at, "changed_code_cells": changed, **stats}
    (OUT_DIR / "build.json").write_text(json.dumps(summary, indent=2) + "\n", encoding="utf-8")
    print(json.dumps(summary, indent=2))
    return 0


if __name__ == "__main__":
    sys.exit(main())
