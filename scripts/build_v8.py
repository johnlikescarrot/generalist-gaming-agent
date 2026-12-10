#!/usr/bin/env python3
"""Build submissions/v8-lopure-skills: rank-4 `lopure` notebook + the
dependency-closed `CtlState` skill surface from `dosjannazirbayev` (v34).

Why this shape (see docs/top10-refresh-2026-12-10.md)
------------------------------------------------------
* v7 = `lopure/gga-agent-research` verbatim (rank 4, score band (0.401, 0.410]):
  turn-abort liveness, keyboard turn games, s.template / s.projectiles /
  s.lane_center, controller debug overlay, faster controller learning.
* synth-v1 (already submitted) tests the skill surface on the plain 0.429 base.
* v8 compounds the two: the rank-4 deltas *plus* `s.color`, `s.vel`, `s.steer`,
  `s.dodge`, `s.rot_steer`, `s.box`, `s.row_x`, `s.grid`, `s.bfs`,
  `ctl_color_mask`, `CtlTracker.vel_of` and the strict score parser — so a
  coach that reaches for a colour finder or a steering helper on an unseen
  game gets a real method instead of AttributeError.

Insert-only: `build_synth.build_agent` never deletes or rewrites a base line;
every unit it adds is a verbatim donor block with its dependency closure
resolved against the base. Anchors (`class <Ctl...>`, `def ctl_still(`,
`def _clamp(`) must exist in lopure's agent cell or the build fails loudly.

Usage
-----
    python scripts/build_v8.py            # write submissions/v8-lopure-skills/
    python scripts/build_v8.py --check    # rebuild in memory, byte-compare
"""
from __future__ import annotations

import argparse
import hashlib
import json
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT / "scripts"))

import build_synth  # noqa: E402  (reuses units_of / resolve / build_agent)

BASE_NB = ROOT / "submissions" / "v7-lopure" / "gga-agent-v7-lopure.ipynb"
DONOR_ENTRY = "04_dosjannazirbayev_notebook47bfca4f36"
OUT_DIR = ROOT / "submissions" / "v8-lopure-skills"
OUT_NB = OUT_DIR / "gga-agent-v8-lopure-skills.ipynb"
CELL_AGENT = 13  # lopure's agent cell (same index as the 0.429 base)

PROVENANCE_MD = """# v8-lopure-skills — rank-4 entry + the full `CtlState` skill surface

**Base:** `submissions/v7-lopure/` = `lopure/gga-agent-research` verbatim
(rank 4 of the 2026-12-10 score-descending Code tab; band (0.401, 0.410]).

**Donor:** `dosjannazirbayev/notebook47bfca4f36` (v34, public 0.401) — the
feature-complete `CtlState` surface: `color`, `vel`, `steer`, `dodge`,
`rot_steer`, `box`, `row_x`, `grid`, `bfs` (+ `_kset`, `ctl_motion_mask`,
`ctl_color_mask`, `CtlTracker.vel_of`, strict `_parse_score_num`).

**Change:** insert-only merge into the agent cell (built by
`scripts/build_v8.py`, which reuses `build_synth`'s dependency-closed unit
merger). Prompts, model server, coach cadence, turn liveness, the rank-4
perception helpers and the four sample-game solvers are byte-identical to v7.

**Honest status:** unscored. Leader 0.588; best measured account score 0.403.
"""


def build() -> Path:
    if not BASE_NB.is_file():
        sys.exit(f"missing base notebook {BASE_NB}")
    base_cells = json.loads(BASE_NB.read_text())["cells"]
    donor_cells = build_synth.load_cells(DONOR_ENTRY)
    base_text = build_synth.src(base_cells[CELL_AGENT])
    donor_text = build_synth.src(donor_cells[CELL_AGENT])
    merged, notes = build_synth.build_agent(base_text, donor_text)
    print(f"  agent cell: {len(base_text.splitlines())} -> {len(merged.splitlines())} lines")

    cells = [dict(c) for c in base_cells]
    build_synth.set_src(cells[CELL_AGENT], merged)
    cells.insert(0, {
        "cell_type": "markdown",
        "metadata": {},
        "source": ["# GGA v8 · lopure rank-4 deltas + v34 CtlState skills\n",
                   "\n",
                   "Built by `scripts/build_v8.py` from `submissions/v7-lopure` (rank-4 "
                   "Code-tab entry, verbatim) plus the dependency-closed skill surface of "
                   "`dosjannazirbayev/notebook47bfca4f36` (0.401). Insert-only: no base line "
                   "is deleted or rewritten.\n"],
    })
    nb = {
        "cells": cells,
        "metadata": json.loads(BASE_NB.read_text())["metadata"],
        "nbformat": 4,
        "nbformat_minor": 5,
    }
    OUT_DIR.mkdir(parents=True, exist_ok=True)
    OUT_NB.write_text(json.dumps(nb, indent=1, ensure_ascii=False) + "\n")
    (OUT_DIR / "CHANGES.md").write_text(PROVENANCE_MD)

    meta = json.loads((ROOT / "submissions" / "v7-lopure" / "kernel-metadata.json").read_text())
    meta["id"] = "sonnguyen10/gga-agent-v8-lopure-skills"
    meta["title"] = "GGA v8 lopure+skills - rank-4 deltas + v34 CtlState surface"
    meta["code_file"] = "gga-agent-v8-lopure-skills.ipynb"
    (OUT_DIR / "kernel-metadata.json").write_text(json.dumps(meta, indent=2) + "\n")
    print(f"  wrote {OUT_NB} sha256={hashlib.sha256(OUT_NB.read_bytes()).hexdigest()[:16]}")
    for n in notes:
        print("  " + n)
    return OUT_NB


def check() -> int:
    global OUT_NB
    if not OUT_NB.is_file():
        print("no committed notebook to check")
        return 1
    committed = OUT_NB.read_bytes()
    tmp = OUT_NB.with_suffix(".ipynb.tmp")
    # rebuild to a temp path by monkey-patching the output
    real = OUT_NB
    OUT_NB = tmp
    try:
        build()
    finally:
        OUT_NB = real
    fresh = tmp.read_bytes()
    tmp.unlink()
    if fresh == committed:
        print(f"[ok] {real} is reproducible ({len(committed)} bytes)")
        return 0
    print(f"[fail] {real} is NOT reproducible")
    return 1


if __name__ == "__main__":
    ap = argparse.ArgumentParser()
    ap.add_argument("--check", action="store_true")
    args = ap.parse_args()
    sys.exit(check() if args.check else 0 if build() else 1)
