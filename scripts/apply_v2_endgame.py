#!/usr/bin/env python3
"""Apply the v2 "endgame urgency" experiment to solution/notebook.ipynb.

Single-factor change (per the analysis doc's A/B discipline): when less than
60 s of game time remain, (1) both actor and coach prompts switch to
peak-raising urgency, and (2) the coach is asked to replan twice as often.
No other logic changes.

Idempotent: re-running is safe (detects already-applied state and exits 0).
"""
from __future__ import annotations

import json
import sys
from pathlib import Path

NB = Path(__file__).resolve().parents[1] / "solution" / "notebook.ipynb"
MARK = "ENDGAME_URGENCY_V2"

OLD_TIME = """    def _time(self, info, el):
        rem = info.get('remaining_s')
        return f'Game time: {el:.0f} s played' + (f', {float(rem):.0f} s left.' if rem is not None else '.')"""

NEW_TIME = """    def _time(self, info, el):
        rem = info.get('remaining_s')
        out = f'Game time: {el:.0f} s played' + (f', {float(rem):.0f} s left.' if rem is not None else '.')
        try:
            if rem is not None and float(rem) < 60:
                out += (' ENDGAME: under a minute of game time remains - raise the PEAK score now: '
                        'farm points, take risks, push for the highest reading before time runs out.')
        except Exception:
            pass
        return out"""

OLD_NEED_PLAN = """        since = None if self.plan_t is None else el - self.plan_t
        need_plan = (since is None or since >= (CTL_PLAN_EVERY_S if self.ctl is not None and self.ctl.on
                                               else T('PLAN_EVERY_S'))
                     or (self.frozen >= 3 and since >= T('PLAN_MIN_GAP_S'))
                     or (delta > BIG_CHANGE and since >= T('PLAN_MIN_GAP_S'))
                     or (self._looping() and since >= T('PLAN_MIN_GAP_S')))"""

NEW_NEED_PLAN = """        since = None if self.plan_t is None else el - self.plan_t
        rem_s = info.get('remaining_s')
        try:
            rem_f = float(rem_s) if rem_s is not None else None
        except Exception:
            rem_f = None
        plan_gap = T('PLAN_EVERY_S')
        if rem_f is not None and rem_f < 60:
            plan_gap = min(plan_gap, 6.0)   # ENDGAME_URGENCY_V2: coach replans twice as often
        need_plan = (since is None or since >= (CTL_PLAN_EVERY_S if self.ctl is not None and self.ctl.on
                                               else plan_gap)
                     or (self.frozen >= 3 and since >= T('PLAN_MIN_GAP_S'))
                     or (delta > BIG_CHANGE and since >= T('PLAN_MIN_GAP_S'))
                     or (self._looping() and since >= T('PLAN_MIN_GAP_S')))"""


def main() -> int:
    nb = json.loads(NB.read_text())
    joined = "\n".join("".join(c.get("source", [])) for c in nb["cells"] if c["cell_type"] == "code")
    if MARK in joined:
        print("already applied")
        return 0
    hits = 0
    for cell in nb["cells"]:
        if cell["cell_type"] != "code":
            continue
        src = "".join(cell.get("source", []))
        new = src
        if OLD_TIME in new:
            new = new.replace(OLD_TIME, NEW_TIME)
            hits += 1
        if OLD_NEED_PLAN in new:
            new = new.replace(OLD_NEED_PLAN, NEW_NEED_PLAN)
            hits += 1
        if new != src:
            cell["source"] = new.splitlines(keepends=True)
    if hits < 2:
        print(f"FATAL: expected 2 replacement sites, found {hits}", file=sys.stderr)
        return 1
    # marker in a code comment so it is visible in the raw notebook text too
    for cell in nb["cells"]:
        if cell["cell_type"] == "code" and "NOTEBOOK_START_TIME = time.time()" in "".join(cell.get("source", [])):
            src = "".join(cell.get("source", []))
            if MARK not in src:
                src = src.replace("NOTEBOOK_START_TIME = time.time()",
                                  f"NOTEBOOK_START_TIME = time.time()  # {MARK}", 1)
                cell["source"] = src.splitlines(keepends=True)
            break
    NB.write_text(json.dumps(nb, indent=1, ensure_ascii=False))
    print(f"applied {hits} replacements ({MARK})")
    return 0


if __name__ == "__main__":
    sys.exit(main())
