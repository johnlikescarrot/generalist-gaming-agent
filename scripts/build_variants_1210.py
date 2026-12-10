#!/usr/bin/env python3
"""Build the GGA submission notebook from the newest public best (2026-12-10 collect).

Base: `top_20261210/10_zhitaozou__gga-bfix3-0-429-v22-path-5-coach-fixes` — the
score-descending #1 notebook (`ozertuu/gga-agent-0-429`, public 0.429) plus six
additive fixes (field rescue, REFLECT lessons, controller auto-resume after a hit
flash, quieter controller stop, stall second frame, score-stagnation warning).

Patches added here (each exact-match, each asserted):
  V43   turns-mode live bailout: 4 consecutive live frames hand control back to
        the fast actor (flexonatt, author-measured 0.343 -> 0.392)
  M1    end-of-game urgency in both prompts (uses obs.info['remaining_s'])
  M2    stagnation cadence: coach replans every 8 s while the score is flat
  M3    restart probes: 'tap r' / 'click 500 500; tap r' in the UNSTICK cycle
  M4    the fast actor sees the last three coach SCORE readings

Usage: python3 scripts/build_v5.py [--variant v5|v6] [--out notebook/gga_v5]
"""
from __future__ import annotations

import argparse
import ast
import json
import pathlib
import re
import sys

ROOT = pathlib.Path(__file__).resolve().parents[1]
BASE = ROOT / "top_20261210/10_zhitaozou__gga-bfix3-0-429-v22-path-5-coach-fixes/gga-bfix3-0-429-v22-path-5-coach-fixes.ipynb"

# ------------------------------------------------------------------ V43
V43_OLD = """            else:
                if self.turn_until is not None and el >= self.turn_until + TURN_QUIET_S:
                    self.turn_live = max(self.turn_live, active)
                self.mode = 'turn-wait'
                return Action('skip'), 0.0
"""
V43_NEW = """            else:
                if self.turn_until is not None and el >= self.turn_until + TURN_QUIET_S:
                    self.turn_live = max(self.turn_live, active)
                    # V5: the screen is still moving long after a turn -> this game is live, hand control
                    # back to the fast actor (flexonafft V43, author-measured 0.343 -> 0.392).
                    self.turn_live_frames = self.turn_live_frames + 1 if delta >= TURN_LIVE_EPS else 0
                    if self.turn_live_frames >= 4:
                        self.turn_hold, self.turn_ops, self.turn_until = False, None, None
                        self.turn_live_frames = 0
                else:
                    self.turn_live_frames = 0
                if self.turn_hold:
                    self.mode = 'turn-wait'
                    return Action('skip'), 0.0
"""
V43_INIT_OLD = "        self.turn_live, self.turn_live_prev, self.turn_moves, self.turn_still = 0.0, 0.0, 0, 0\n"
V43_INIT_NEW = V43_INIT_OLD + "        self.turn_live_frames = 0   # V5\n"

# ------------------------------------------------------------------ flags
FLAGS_OLD = "REFLECT_MAX = 220         # characters per lesson\n"
FLAGS_NEW = FLAGS_OLD + """
# ---- v5 flags (this notebook's additions on top of the 0.429 + 6 fixes base) --------------------------
V5_ENDGAME = True         # last two minutes: both prompts push for score, not exploration
V5_STAG_CADENCE = True    # coach replans every V5_STAG_CADENCE_S while the score has not moved
V5_STAG_CADENCE_S = 8.0
V5_RESTART_PROBES = True  # 'tap r' style restart probes in the UNSTICK cycle
V5_SCORE_TREND = True     # the fast actor sees the last three coach SCORE readings
V5_COACH_ACT = True       # relay the coach's own command to the fast actor (age-gated)
V5_COACH_ACT_MAX_AGE = 6.0
V5_STATS = {'endgame_prompts': 0, 'stag_plans': 0, 'relays': 0}
"""

# ------------------------------------------------------------------ UNSTICK
UNSTICK_OLD = """UNSTICK = [
    'click 500 500', 'tap Enter', 'tap Space', 'click 500 620', 'click 500 760', 'tap ArrowDown; tap Enter',
    'click 500 380', 'hold ArrowRight 600; tap ArrowUp', 'click 500 880', 'click 320 500',
]
"""
UNSTICK_NEW = """UNSTICK = [
    'click 500 500', 'tap Enter', 'tap Space', 'click 500 620', 'click 500 760', 'tap ArrowDown; tap Enter',
    'click 500 380', 'hold ArrowRight 600; tap ArrowUp', 'click 500 880', 'click 320 500',
    # v5: 'r' is the restart key in several jam builds ("Press R to restart"), and a click on the
    # middle of the page then r covers "click Play, then restart" screens. Order keeps the plain
    # probes first, so a live game still gets a movement/click probe between them.
    'tap r', 'click 500 500; tap r', 'tap Escape; click 500 500',
]
"""

# ------------------------------------------------------------------ M2 cadence
CADENCE_OLD = """        need_plan = (since is None or since >= (CTL_PLAN_EVERY_S if self.ctl is not None and self.ctl.on
                                               else T('PLAN_EVERY_S'))
"""
CADENCE_NEW = """        _every = T('PLAN_EVERY_S')
        if V5_STAG_CADENCE and self.score_flat >= STAGNANT_N:
            _every = min(_every, V5_STAG_CADENCE_S)
            V5_STATS['stag_plans'] += 1
        need_plan = (since is None or since >= (CTL_PLAN_EVERY_S if self.ctl is not None and self.ctl.on
                                               else _every)
"""

# ------------------------------------------------------------------ M1 + M4 actor prompt
ACT_OLD = """        if self.notes:
            text.append('NOTES from your coach:\\n' + self.notes)
"""
ACT_NEW = """        if self.notes:
            text.append('NOTES from your coach:\\n' + self.notes)
        if V5_SCORE_TREND and self.scores:
            text.append('Score readings so far: ' + ', '.join(f'{t:.0f}s:{s}' for t, s in self.scores[-3:]))
        if V5_ENDGAME:
            _rem = info.get('remaining_s')
            try:
                _rem = None if _rem is None else float(_rem)
            except (TypeError, ValueError):
                _rem = None
            if _rem is not None and _rem <= 120:
                V5_STATS['endgame_prompts'] += 1
                text.append(f'END OF THIS GAME: {_rem:.0f} s left and only the best value of the run counts. '
                            'Stop exploring, reading tutorials or opening menus: repeat the single action that '
                            'last raised the score and keep it going until the clock runs out.')
"""

# ------------------------------------------------------------------ M1 coach prompt
PLAN_OLD = """        if self.scores:
            text.append('Score readings so far: ' + ', '.join(f'{t:.0f}s: {s}' for t, s in self.scores))
"""
PLAN_NEW = """        if self.scores:
            text.append('Score readings so far: ' + ', '.join(f'{t:.0f}s: {s}' for t, s in self.scores))
        if V5_ENDGAME:
            _rem = info.get('remaining_s')
            try:
                _rem = None if _rem is None else float(_rem)
            except (TypeError, ValueError):
                _rem = None
            if _rem is not None and _rem <= 150:
                V5_STATS['endgame_prompts'] += 1
                text.append(f'FINAL {_rem:.0f} s of this game. The score is the best value of the run, so a '
                            'restart is free but a slow plan is not: give the highest-yield concrete action for '
                            'the remaining time (buy the best upgrade, send the next wave, take the shot, push '
                            'the level) and write it into ACT and PLAN.')
"""


# ------------------------------------------------------------------ v7 coach nudge
CTL_OLD = "a controller cycling the keys plays them fast).\\n\""
CTL_NEW = ("a controller cycling the keys plays them fast).\\n\\n"
           "  Prefer CODE over repeating yourself: whenever your PLAN is a motion you would write again and again "
           "(move toward a target, keep firing while steering, spam one button, cycle two keys, hold a direction "
           "until something changes), send it as CODE in the same reply instead of one-off ACTs. A controller "
           "plays every 0.2 s while you are thinking, an ACT only about twice a second. Send ACTs alone only when "
           "each move must be looked at.\\n\"")


# ------------------------------------------------------------------ v9 coach ACT relay
RELAY_OLD = """        text.append('Recent inputs (oldest first):\\n' + self._log_text(4))
"""
RELAY_NEW = """        if V5_COACH_ACT and self.journal:
            _t, _k = self.journal[-1]
            _act = (_k.get('ACT') or '').strip()
            _age = el - _t
            if (_act and 0.0 <= _age <= V5_COACH_ACT_MAX_AGE
                    and not re.match(r'(?i)^(none|n/?a|-|no|skip|wait)\\b', _act)):
                V5_STATS['relays'] = V5_STATS.get('relays', 0) + 1
                text.append(f'Your coach commanded {_age:.0f} s ago: {_act[:120]} - if the screen still matches '
                            'its SCREEN line, carry that command out or continue it; otherwise adapt it to NOW.')
        text.append('Recent inputs (oldest first):\\n' + self._log_text(4))
"""


def patch(src: str, old: str, new: str, what: str, expect: int = 1) -> str:
    n = src.count(old)
    assert n == expect, f"{what}: anchor count {n} != {expect}"
    return src.replace(old, new)


def apply_all(nb: dict, variant: str) -> list[str]:
    applied = []
    for cell in nb["cells"]:
        if cell["cell_type"] != "code":
            continue
        s = "".join(cell["source"]) if isinstance(cell["source"], list) else cell["source"]
        orig = s
        # V43 (only the agent cell has these anchors)
        if V43_OLD in s:
            s = patch(s, V43_OLD, V43_NEW, "V43 turn block")
            s = patch(s, V43_INIT_OLD, V43_INIT_NEW, "V43 init")
            applied.append("V43")
        if FLAGS_OLD in s:
            s = patch(s, FLAGS_OLD, FLAGS_NEW, "v5 flags")
            applied.append("flags")
        if UNSTICK_OLD in s:
            s = patch(s, UNSTICK_OLD, UNSTICK_NEW, "UNSTICK restart probes")
            applied.append("M3")
        if CADENCE_OLD in s:
            s = patch(s, CADENCE_OLD, CADENCE_NEW, "stagnation cadence")
            applied.append("M2")
        if ACT_OLD in s:
            s = patch(s, ACT_OLD, ACT_NEW, "actor endgame + score trend")
            applied.append("M1a")
        if PLAN_OLD in s:
            s = patch(s, PLAN_OLD, PLAN_NEW, "coach endgame")
            applied.append("M1b")
        if variant in ("v9",) and RELAY_OLD in s:
            s = patch(s, RELAY_OLD, RELAY_NEW, "coach ACT relay")
            applied.append("M6")
        if variant in ("v7", "v8", "v9") and CTL_OLD in s:
            s = patch(s, CTL_OLD, CTL_NEW, "coach controller-first nudge")
            applied.append("M5")
        if s != orig:
            cell["source"] = s
    # v6: more thinking per game (coach every 10 s, 1400 coach tokens) --- optional variant
    if variant in ("v6", "v8", "v9"):
        for cell in nb["cells"]:
            if cell["cell_type"] != "code":
                continue
            s = "".join(cell["source"]) if isinstance(cell["source"], list) else cell["source"]
            if "PLAN_EVERY_S=15.0" in s and "ACT_SECONDS=0.25" in s:
                s = s.replace("PLAN_EVERY_S=15.0", "PLAN_EVERY_S=10.0").replace(
                    "PLAN_MAX_TOKENS=1000", "PLAN_MAX_TOKENS=1400")
                cell["source"] = s
                applied.append("v6-cadence")
    return applied


def provenance(nb: dict, variant: str, applied: list[str]) -> None:
    note = (
        "## v5 build (2026-12-10) — newest public best + union of measured fixes\n\n"
        "Base: `zhitaozou/gga-bfix3-0-429-v22-path-5-coach-fixes` — the score-descending #1 code entry on "
        "2026-12-10 (0.429 backbone + field rescue, REFLECT lessons, controller auto-resume, quieter "
        "controller stop, stall second frame, score-stagnation warning).\n\n"
        "Added here (each an exact-match patch, asserted at build time):\n"
        "- **V43 turns-live bailout** — four consecutive live frames after a coach move hand control back to "
        "the 0.25 s actor (author-measured 0.343 -> 0.392 in the family).\n"
        "- **M1 end-of-game urgency** — in the last 2 minutes both prompts stop exploring and repeat the "
        "action that last raised the score (the metric is the best value of the run).\n"
        "- **M2 stagnation cadence** — while the coach's own SCORE line has not moved for 3 readings, the "
        "coach replans every 8 s instead of 15 s.\n"
        "- **M3 restart probes** — `tap r` / `click 500 500; tap r` in the frozen-screen UNSTICK cycle "
        "('Press R to restart' is common in jam builds).\n"
        "- **M4 score trend for the actor** — the fast actor sees the last three coach SCORE readings so a "
        "flat score pushes it to change inputs.\n"
        f"\nApplied: {', '.join(sorted(set(applied)))}. Variant: {variant}.\n"
    )
    nb["cells"].insert(0, {"cell_type": "markdown", "metadata": {}, "source": note})


def validate(nb: dict) -> None:
    bad = []
    for i, cell in enumerate(nb["cells"]):
        if cell["cell_type"] != "code":
            continue
        s = "".join(cell["source"]) if isinstance(cell["source"], list) else cell["source"]
        lines = [ln for ln in s.splitlines() if not ln.lstrip().startswith(("%", "!", "?"))]
        try:
            ast.parse("\n".join(lines))
        except SyntaxError as e:
            bad.append((i, str(e)))
    assert not bad, f"syntax errors: {bad}"
    # nbformat round-trip
    import nbformat

    nbformat.validate(nbformat.reads(json.dumps(nb), as_version=4))
    print("validate: all code cells parse, nbformat valid")


def main() -> int:
    ap = argparse.ArgumentParser()
    ap.add_argument("--variant", default="v5")
    ap.add_argument("--out", default="")
    ap.add_argument("--title", default="")
    ap.add_argument("--slug", default="")
    args = ap.parse_args()
    out = ROOT / (args.out or f"notebook/gga_{args.variant}")
    titles = {"v5": "GGA v5 union fixes", "v6": "GGA v6 union cadence",
              "v7": "GGA v7 controller nudge", "v8": "GGA v8 full stack",
              "v9": "GGA v9 coach act relay"}
    slugs = {"v5": "gga-v5-union-fixes", "v6": "gga-v6-union-cadence",
             "v7": "gga-v7-controller-nudge", "v8": "gga-v8-full-stack",
             "v9": "gga-v9-coach-act-relay"}
    title = args.title or titles.get(args.variant, f"GGA {args.variant}")
    slug = args.slug or slugs.get(args.variant, f"gga-{args.variant}")

    nb = json.loads(BASE.read_text())
    applied = apply_all(nb, args.variant)
    provenance(nb, args.variant, applied)
    validate(nb)

    out.mkdir(parents=True, exist_ok=True)
    nb_name = f"{slug}.ipynb"
    (out / nb_name).write_text(json.dumps(nb, indent=1))
    meta = {
        "id": f"sonnguyen10/{slug}",
        "title": title,
        "code_file": nb_name,
        "language": "python",
        "kernel_type": "notebook",
        "is_private": True,
        "enable_gpu": True,
        "enable_tpu": False,
        "enable_internet": False,
        "dataset_sources": ["dfranzen/pennyroyal-v253"],
        "kernel_sources": ["ozertuu/gga-sglang-cache-builder"],
        "competition_sources": ["generalist-gaming-agent"],
        "model_sources": ["dfranzen/albucino-qwen3-8-flash-next-drafter/Transformers/default/1",
                          "dfranzen/intel-qwen3.8-flash-next-w4a16-autoround/Transformers/default/1"],
        "docker_image": "gcr.io/kaggle-private-byod/python@sha256:fc720c15545eb096a510e1f085b17fc118387a007599424d953a4f327b71cacf",
        "machine_shape": "NvidiaRtxPro6000",
    }
    (out / "kernel-metadata.json").write_text(json.dumps(meta, indent=2))
    print(f"wrote {out}/{nb_name} ({len(json.dumps(nb))} bytes), applied {sorted(set(applied))}")
    return 0


if __name__ == "__main__":
    sys.exit(main())
