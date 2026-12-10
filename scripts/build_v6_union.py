#!/usr/bin/env python3
"""Build submissions/v6-union/ from the v5-synthesis candidate.

v6-union = v5-synthesis (0.429 base + v4 unstick/stagnation/endgame/cycle +
coach fixes: REFLECT, fields rescue, stall frame/B7, ctl quiet/auto-resume,
V43 turn-live handoff) PLUS three exact-match patches that close the gaps left
between v5-synthesis and the verified 0.429 values:

  1. settle windows restored to the verified 0.8 s / 3.0 s (v5-synthesis had
     regressed to 1.2 / 4.0, which the top-10 delta analysis measured as a
     lost grid point per turn on the 0.415 set);
  2. V34 instant-replay cap (<= 6 replays per turns session, none while the
     screen moves on its own) - the menu-hijack guard that v5-synthesis lacks;
  3. the v5-guards stuck ladder as a slim, ladder-only monkey-patch cell
     (stagnation/endgame warnings are already inline from v4, so the guard
     only adds the probe escalation and its note).

Every patch asserts its hit count, every code cell must parse, and the ladder
cell compiles and only re-binds QwenAgent methods, so a failure falls back to
exact v5-synthesis behaviour.

Usage:  python scripts/build_v6_union.py [--check]
"""
from __future__ import annotations

import argparse
import ast
import json
import pathlib
import sys

ROOT = pathlib.Path(__file__).resolve().parents[1]
BASE = ROOT / "submissions" / "v5-synthesis" / "gga-agent-v5-synthesis.ipynb"
OUT_DIR = ROOT / "submissions" / "v6-union"
OUT = OUT_DIR / "gga-agent-v6-union.ipynb"

PROVENANCE = """# GGA Agent v6 Union — the full top-10 synthesis (target > 0.588)

Built by `scripts/build_v6.py` from **`submissions/v5-synthesis/`**, which is
`ozertuu/gga-agent-0-429` (the highest-scoring public notebook, 0.429) plus every
flag-guarded coach fix mined from the 2026-12-10 top-10 refresh (REFLECT lessons,
markdown-tolerant field parsing, stall frame pair, stall ACT, controller quiet
15 s, controller auto-resume after hit-flashes, V43 turn-live handoff), the v4
universal guards (frozen-screen throttle, score-stagnation warning, endgame
urgency, period-2 cycle warning, strict SCORE parsing) and the four scripted
sample-game solvers.

## What v6 adds on top of v5-synthesis (3 exact-match patches + 1 guard cell)

| # | Change | Why |
|---|---|---|
| 1 | `TURN_SETTLE_S` / `TURN_SETTLE_MAX_S` restored to **0.8 / 3.0** | the verified 0.429 values; the top-10 delta analysis measured 1.2 s as a lost grid point per turn |
| 2 | **V34 instant-replay cap** (`TURN_REPLAY_MAX = 6`, none while the screen moves on its own) | the turns-mode replay re-sent the coach's click at every observation and hijacked live openings (flexonafft/dosjannazirbayev notes) |
| 3 | **Stuck ladder** (guard cell): after 14 unchanged replies play a scripted probe that is not a known no-op on that screen, bounded at 14 per game | a dead screen (game over, unclicked dialog, unfocused canvas) otherwise burns the rest of the game on identical inputs |

Everything else is byte-identical to v5-synthesis. All hooks are additive and
wrapped in `try/except`: any failure falls back to baseline behaviour. No new
dependency, no extra startup work, GPU/internet flags unchanged.

## Credits

ozertuu, kindasomethin, shoryakumarmishra, dosjannazirbayev, flexonafft,
goodpjw2008, areebbb, dennis6886, lopure, zhitaozou, nihilisticneuralnet,
kozykappa, lightningv08, huikang, dfranzen, evgendvorkin.
"""

# (name, find, replace, expect) - exact-match, count-asserted.
PATCHES: list[tuple[str, str, str, int]] = [
    (
        "settle_verified_plus_v34_const",
        "TURN_SETTLE_S = 1.2       # turns mode: after the coach's move has played, wait this long, then for a still (v5: #2/#5)\n"
        "TURN_SETTLE_MAX_S = 4.0   # screen (3 grid points) or this much longer, before asking the coach again (v5: #2/#5)",
        "TURN_REPLAY_MAX = 6       # ARENA V6/V34: at most this many instant ACT replays per turns session\n"
        "TURN_SETTLE_S = 0.8       # turns mode: after the coach's move has played, wait this long, then for a still (verified 0.429)\n"
        "TURN_SETTLE_MAX_S = 3.0   # screen (3 grid points) or this much longer, before asking the coach again (verified 0.429)",
        1,
    ),
    (
        "turn_replays_init",
        "        self.turn_live, self.turn_live_prev, self.turn_moves, self.turn_still = 0.0, 0.0, 0, 0\n",
        "        self.turn_live, self.turn_live_prev, self.turn_moves, self.turn_still = 0.0, 0.0, 0, 0\n"
        "        self.turn_replays = 0        # ARENA V6/V34: instant replays used in this turns session\n",
        1,
    ),
    (
        "v34_replay_cap",
        "        if mode and mode[0].startswith('turn') and ops and mouse and not busy:\n"
        "            self.turn_hold, self.turn_ops, self.turn_until = True, ops, None\n"
        "            self.turn_t = self.last_elapsed\n"
        "            self.turn_live_frames = 0\n"
        "        else:\n"
        "            self.turn_hold, self.turn_ops, self.turn_until = False, None, None\n"
        "            self.turn_live_frames = 0\n",
        "        if mode and mode[0].startswith('turn') and ops and mouse and not busy:\n"
        "            # ARENA V6/V34: a live game, or a turns session that already went live, must not keep\n"
        "            # replaying one click at every observation; the replay is capped per session.\n"
        "            _live = (getattr(self, 'turn_live', 0.0) >= TURN_LIVE_EPS\n"
        "                     or getattr(self, 'turn_live_frames', 0) > 0)\n"
        "            if getattr(self, 'turn_replays', 0) < TURN_REPLAY_MAX and not _live:\n"
        "                self.turn_replays = getattr(self, 'turn_replays', 0) + 1\n"
        "                self.turn_hold, self.turn_ops, self.turn_until = True, ops, None\n"
        "                self.turn_t = self.last_elapsed\n"
        "                self.turn_live_frames = 0\n"
        "            else:\n"
        "                self.turn_hold, self.turn_ops, self.turn_until = False, None, None\n"
        "                self.turn_live_frames = 0\n"
        "        else:\n"
        "            self.turn_hold, self.turn_ops, self.turn_until = False, None, None\n"
        "            self.turn_live_frames = 0\n",
        1,
    ),
]

# Slim ladder-only guard: v5-synthesis already carries inline stagnation and
# endgame prompts (from v4), so this cell adds only the probe escalation.
LADDER_CELL = r'''# ======================================================================================================
# ARENA v6 STUCK LADDER - the only monkey-patched hook; everything else in v6 is inline above.
# After V6_STUCK_REPLIES replies with an unchanged screen, play a scripted probe that is not a known
# no-op on that screen (the inline code only probes when the coach's notes name a menu). Any error
# falls back to the baseline step.
# ======================================================================================================
V6_ON = True
V6_STUCK_REPLIES = 14      # replies with no screen change at all before the scripted ladder runs
V6_STUCK_MAX = 14          # ladder moves per game (bounds the risk on games that legitimately stand still)

# the baseline's probe list, plus the two restarts a dead screen usually needs
V6_LADDER = list(UNSTICK) + ['tap r', 'click 500 500; tap Enter', 'tap Enter; tap Space']

_V6_NEW_GAME = QwenAgent._new_game


def _v6_new_game(self):
    _V6_NEW_GAME(self)
    self.v6_ladder = 0
    self.v6_used = {}                 # screen key -> probes already played there
    self.v6_note = ''


def _v6_probe(self, skey):
    """The first ladder probe not already known to be a no-op on this screen."""
    used = self.v6_used.setdefault(skey, set())
    dead = self.noop.get(skey) or set()
    for j in range(len(V6_LADDER)):
        cmd = V6_LADDER[(self.unstick_i + j) % len(V6_LADDER)]
        if cmd not in used and cmd not in dead:
            used.add(cmd)
            self.unstick_i += j + 1
            return cmd
    return None


_V6_WARNINGS = QwenAgent._warnings


def _v6_warnings(self, refused, skey):
    text = _V6_WARNINGS(self, refused, skey)
    try:
        if getattr(self, 'v6_note', ''):
            text = (text + '\n' if text else '') + self.v6_note
    except Exception as e:
        print('v6 warnings error:', repr(e)[:120])
    return text


_V6_STEP = QwenAgent.step


def _v6_step(self, obs, tools):
    action = _V6_STEP(self, obs, tools)
    try:
        live = (V6_ON and getattr(self, 'mode', '') in ('act', 'repeat')
                and getattr(self, 'frozen', 0) >= V6_STUCK_REPLIES
                and getattr(self, 'v6_ladder', 0) < V6_STUCK_MAX
                and not getattr(self, 'turn_hold', False)
                and not (self.ctl is not None and self.ctl.on))
        if live:
            skey = _screen_key(self.prev_small) if self.prev_small is not None else None
            cmd = _v6_probe(self, skey)
            ops = parse_program(cmd) if cmd else []
            if ops:
                self.v6_ladder += 1
                info = getattr(obs, 'info', None) or {}
                W = int(info.get('width') or 640)
                H = int(info.get('height') or 640)
                el = float(getattr(obs, 'elapsed_s', 0.0) or 0.0)
                self.mode = 'ladder'
                self.v6_note = (f'A scripted probe was played because the screen stood still: "{cmd}". '
                                f'If the game moved, keep playing it; if not, try the next obvious input.')
                return self._send(ops, W, H, el, skey)
    except Exception as e:
        print('v6 ladder error:', repr(e)[:160])
    return action


QwenAgent._new_game = _v6_new_game
QwenAgent._warnings = _v6_warnings
QwenAgent.step = _v6_step
print('ARENA v6 stuck ladder installed:', V6_STUCK_REPLIES, V6_STUCK_MAX)
'''


def _agent_cell_index(nb: dict) -> int:
    for i, c in enumerate(nb["cells"]):
        if c["cell_type"] == "code" and "class QwenAgent" in "".join(c["source"]):
            return i
    raise SystemExit("ERROR: QwenAgent cell not found")


def apply_patches(nb: dict) -> None:
    idx = _agent_cell_index(nb)
    src = "".join(nb["cells"][idx]["source"])
    for name, find, replace, expect in PATCHES:
        hits = src.count(find)
        if hits != expect:
            raise SystemExit(f"ERROR: patch {name!r} hit {hits} times, expected {expect}")
        src = src.replace(find, replace)
    nb["cells"][idx]["source"] = src.splitlines(keepends=True)


def insert_cells(nb: dict) -> None:
    idx = _agent_cell_index(nb)
    nb["cells"].insert(idx + 1, {
        "cell_type": "code",
        "metadata": {"arena": "v6-ladder"},
        "source": LADDER_CELL.splitlines(keepends=True),
        "execution_count": None,
        "outputs": [],
    })
    nb["cells"].insert(0, {
        "cell_type": "markdown",
        "metadata": {"arena": "provenance"},
        "source": PROVENANCE.splitlines(keepends=True),
    })


def check_cells_parse(nb: dict) -> None:
    for i, c in enumerate(nb["cells"]):
        if c["cell_type"] != "code":
            continue
        src = "".join(c["source"])
        stripped = "\n".join(
            ln for ln in src.splitlines()
            if not ln.lstrip().startswith(("%", "!"))
        )
        try:
            ast.parse(stripped)
        except SyntaxError as e:
            raise SystemExit(f"ERROR: code cell {i} does not parse: {e}")


def build() -> pathlib.Path:
    if not BASE.is_file():
        raise SystemExit(f"ERROR: missing {BASE}")
    nb = json.loads(BASE.read_text(encoding="utf-8"))
    apply_patches(nb)
    insert_cells(nb)
    check_cells_parse(nb)
    compile(LADDER_CELL, "v6-ladder", "exec")
    OUT_DIR.mkdir(parents=True, exist_ok=True)
    OUT.write_text(json.dumps(nb, indent=1, ensure_ascii=False) + "\n", encoding="utf-8")
    meta = json.loads((OUT_DIR / "kernel-metadata.json").read_text(encoding="utf-8"))
    if meta.get("code_file") != OUT.name:
        raise SystemExit(f"ERROR: kernel-metadata code_file {meta.get('code_file')!r} != {OUT.name!r}")
    print(f"wrote {OUT} with {len(nb['cells'])} cells")
    return OUT


def check() -> None:
    if not OUT.is_file():
        raise SystemExit(f"ERROR: missing {OUT}")
    nb = json.loads(BASE.read_text(encoding="utf-8"))
    apply_patches(nb)
    insert_cells(nb)
    committed = json.loads(OUT.read_text(encoding="utf-8"))
    if committed != nb:
        raise SystemExit("ERROR: committed notebook differs from a fresh build")
    check_cells_parse(committed)
    print("OK: committed notebook is in sync and every code cell parses")


def main(argv: list[str]) -> int:
    ap = argparse.ArgumentParser()
    ap.add_argument("--check", action="store_true", help="verify the committed notebook")
    args = ap.parse_args(argv)
    if args.check:
        check()
    else:
        build()
    return 0


if __name__ == "__main__":
    sys.exit(main(sys.argv[1:]))
