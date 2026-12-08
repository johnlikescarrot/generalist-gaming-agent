#!/usr/bin/env python3
"""Apply the v3 "opening urgency" experiment to notebook_cells/ (my pipeline).

Single-factor change (analysis roadmap item 2a — time-to-first-score): during
the first 12 seconds of a game, both the actor prompt and the first coach
plan request carry an instruction to skip title/menu screens immediately.

NOT applied by default — apply only when the v2 (endgame) submission has
landed, so each submission changes exactly one factor.

Idempotent: re-running detects the OPENING_URGENCY_V3 marker and exits 0.
"""
from __future__ import annotations

import pathlib
import sys

MARK = "OPENING_URGENCY_V3"

OLD_ACT = """    def _act_prompt(self, info, el, refused, skey):
        text = [self._brief(info), self._time(info, el)]"""

NEW_ACT = """    def _act_prompt(self, info, el, refused, skey):
        text = [self._brief(info), self._time(info, el)]
        if el < 12.0 and not self.convo.turns:   # OPENING_URGENCY_V3
            text.insert(0, 'THE GAME JUST STARTED: if this is a title, menu or intro screen, '
                           'press Space or Enter, or click the obvious Start/Play/OK button '
                           'immediately, then keep playing.')"""

OLD_PLAN = """        text = ([] if self.convo.turns else [self._brief(info)]) + [self._time(info, el)]"""

NEW_PLAN = """        text = ([] if self.convo.turns else [self._brief(info)]) + [self._time(info, el)]
        if el < 12.0:   # OPENING_URGENCY_V3
            text.append('OPENING: if the screen is a title/menu/intro, get into gameplay NOW '
                        '(Space/Enter or click Start/Play), then plan from the real game.')"""


def main() -> int:
    cells = pathlib.Path(__file__).resolve().parents[1] / "notebook_cells"
    hits = 0
    already = False
    for f in sorted(cells.glob("*.py")):
        src = f.read_text()
        if MARK in src:
            already = True
            continue
        new = src
        if OLD_ACT in new:
            new = new.replace(OLD_ACT, NEW_ACT, 1)
            hits += 1
        if OLD_PLAN in new:
            new = new.replace(OLD_PLAN, NEW_PLAN, 1)
            hits += 1
        if new != src:
            f.write_text(new)
            print(f"patched {f.name}")
    if already and hits == 0:
        print("already applied")
        return 0
    if hits < 2:
        print(f"FATAL: expected 2 replacement sites, found {hits}", file=sys.stderr)
        return 1
    print(f"applied {hits} replacements ({MARK})")
    return 0


if __name__ == "__main__":
    sys.exit(main())
