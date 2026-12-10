#!/usr/bin/env python3
"""Build submissions/v6-complete from submissions/v5-synthesis + v6 hunks.

The v6 hunks are the remaining universal fixes from the top-10 delta analysis
(docs/top10-analysis-v6.md), none of which are in v4 / v5-synthesis / v5-guards:

  V5_DRAG_FIX       - native GGA drag contract (x, y, x2, y2) is answered (the 0.429 base
                      silently drops those drags), drag commit window, distance-scaled segments
  V5_TAP_GAP        - anim-safe tap spacing (140 ms) for multi-tap turn moves
  V5_LIVE_BAIL      - turns: stop waiting for a still screen while it moves on its own
  V5_ADAPTIVE_THINK - routine turns / healthy controller -> COACH_THINK_FAST=1300 budget
  V5_DEATH_LEARNED  - the coach's SCREEN says the run ended -> ask for the retry lesson

Deterministic: `python scripts/build_v6_complete.py` writes the notebook; `--check` rebuilds
in memory and byte-compares against the committed file. Every anchor must match
exactly once or the build fails loudly.
"""
from __future__ import annotations

import argparse
import ast
import hashlib
import json
import sys
import tempfile
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
BASE = ROOT / "submissions" / "v5-synthesis" / "gga-agent-v5-synthesis.ipynb"
OUT_DIR = ROOT / "submissions" / "v6-complete"
OUT_NB = OUT_DIR / "gga-agent-v6-complete.ipynb"
SLUG = "gga-agent-v6-complete"

AGENT_CELL = 14
COACH_CELL = 11


def cell_text(cell: dict) -> str:
    src = cell.get("source", "")
    return "".join(src) if isinstance(src, list) else str(src)


def set_cell_text(cell: dict, text: str) -> None:
    cell["source"] = text.splitlines(keepends=True)


def patch(text: str, old: str, new: str, name: str) -> str:
    hits = text.count(old)
    if hits != 1:
        raise SystemExit(f"anchor {name!r}: expected exactly 1 hit, found {hits}")
    return text.replace(old, new)


# --- agent cell hunks -------------------------------------------------------------------

P1_OLD = "class QwenAgent:"
P1_NEW = """# ---- v6: universal fixes from the top-10 delta analysis (docs/top10-analysis-v6.md) ----
V5_DRAG_FIX = True        # native GGA drag (x, y, x2, y2) + drag commit window + scaled segments
V5_TAP_GAP = True         # anim-safe tap spacing (140 ms) for multi-tap turns moves
V5_LIVE_BAIL = True       # turns: stop waiting for stillness while the screen moves on its own
V5_ADAPTIVE_THINK = True  # routine turns / healthy controller -> shorter coach think budget
V5_DEATH_LEARNED = True   # coach's SCREEN says the run ended -> ask for the retry lesson
DEATH_RE = _re.compile(r'game ?over|you (died|lose|lost)|try again|retry|continue\\?|restart|level failed|failed',
                       _re.I)

class QwenAgent:"""

P2_OLD = """        if o['op'] == 'drag' and t.has('drag'):
            props = t.props('drag')
            (x1, y1), (x2, y2) = self.pix(o['xy']), self.pix(o['xy2'])
            if {'x1', 'y1', 'x2', 'y2'} <= props:
                self.px, self.py = x2, y2
                return Action('drag', {'x1': x1, 'y1': y1, 'x2': x2, 'y2': y2})"""
P2_NEW = """        if o['op'] == 'drag' and t.has('drag'):
            props = t.props('drag')
            (x1, y1), (x2, y2) = self.pix(o['xy']), self.pix(o['xy2'])
            if V5_DRAG_FIX and (not props or {'x', 'y', 'x2', 'y2'} <= props):
                self.px, self.py = x2, y2
                try:
                    self.committed_ms = min(2500, int(_math.hypot(x2 - x1, y2 - y1) / 20.0 * 55 + 150))
                except Exception:
                    self.committed_ms = 0
                return Action('drag', {'x': x1, 'y': y1, 'x2': x2, 'y2': y2})
            if {'x1', 'y1', 'x2', 'y2'} <= props:
                self.px, self.py = x2, y2
                return Action('drag', {'x1': x1, 'y1': y1, 'x2': x2, 'y2': y2})"""

P3_OLD = """            elif k == 'drag':
                (x1, y1), (x2, y2) = self.pix(o['xy']), self.pix(o['xy2'])
                add([], [], 30, (x1, y1)); add([], ['left'], 60, (x1, y1))
                for j in range(1, 7):
                    add([], ['left'], 30, (x1 + (x2 - x1) * j // 6, y1 + (y2 - y1) * j // 6))
                add([], ['left'], 60, (x2, y2)); add([], [], 30)
            elif k == 'tap':
                for _ in range(o['n']):
                    add([o['key']], [], 70); add([], [], 40)"""
P3_NEW = """            elif k == 'drag':
                (x1, y1), (x2, y2) = self.pix(o['xy']), self.pix(o['xy2'])
                nseg = int(_clamp(_math.hypot(x2 - x1, y2 - y1) / 35.0, 6, 16)) if V5_DRAG_FIX else 6
                add([], [], 30, (x1, y1)); add([], ['left'], 60, (x1, y1))
                for j in range(1, nseg + 1):
                    add([], ['left'], 30, (x1 + (x2 - x1) * j // nseg, y1 + (y2 - y1) * j // nseg))
                add([], ['left'], 60, (x2, y2)); add([], [], 30)
            elif k == 'tap':
                gap_ms = 140 if (V5_TAP_GAP and getattr(self, '_v5_turn', False)) else 40
                for _ in range(o['n']):
                    add([o['key']], [], 70); add([], [], gap_ms)"""

P4_OLD = """        comp = Compiler(W, H, self.table, self.pointer, self.box)
        action = comp.compile(ops, self.use_sequence)"""
P4_NEW = """        comp = Compiler(W, H, self.table, self.pointer, self.box)
        comp._v5_turn = self.mode == 'turn'   # v6: anim-safe tap spacing for turn moves
        action = comp.compile(ops, self.use_sequence)"""

P5_OLD = """            need_plan = (self.turn_ops is None and self.turn_until is not None and el >= self.turn_until
                         and (self.turn_still >= 3 or el >= self.turn_until + TURN_SETTLE_MAX_S))"""
P5_NEW = """            need_plan = (self.turn_ops is None and self.turn_until is not None and el >= self.turn_until
                         and (self.turn_still >= 3 or el >= self.turn_until + TURN_SETTLE_MAX_S
                              or (V5_LIVE_BAIL and el >= self.turn_until + 0.5 and active >= 0.015)))"""

P6_OLD = """        bb = self.big_before
        if bb is not None and (self.plan_t is None or bb[2] > self.plan_t):"""
P6_NEW = """        # v6: the coach's SCREEN note says the run ended (game over / restart screen): record the lesson
        try:
            if V5_DEATH_LEARNED:
                _scr = next((l for l in (self.notes or '').splitlines() if l.upper().startswith('SCREEN')), '')
                if _scr and DEATH_RE.search(_scr):
                    text.append('If the run just ended (game over, lost life, reset or failed level), write in '
                                'LEARNED what ended it and the ONE concrete change you will apply on the retry.')
        except Exception:
            pass
        bb = self.big_before
        if bb is not None and (self.plan_t is None or bb[2] > self.plan_t):"""

P7_OLD = """        self._convo_trim(info, el)
        return (SYSTEM_PLAN_REFLECT if OURS_REFLECT else SYSTEM_PLAN, [im for _, im in imgs], '\\n'.join(text), 'SCREEN:', T('PLAN_MAX_TOKENS'), 'plan',
                None, self.convo)"""
P7_NEW = """        self._convo_trim(info, el)
        budget = None
        try:
            if V5_ADAPTIVE_THINK:
                _turn_now = bool(getattr(self, 'turn_hold', False) and not (self.ctl is not None and self.ctl.on))
                _deep = (self.frozen >= 3 or self._looping() or bool(self.ctl_note) or bool(refused))
                if (_turn_now and getattr(self, 'turn_moves', 0) >= 1) or (not _deep and self.ctl is not None and self.ctl.on):
                    budget = COACH_THINK_FAST
                    text.append('Keep reasoning concise and decisive so you answer quickly.')
        except Exception:
            budget = None
        return (SYSTEM_PLAN_REFLECT if OURS_REFLECT else SYSTEM_PLAN, [im for _, im in imgs], '\\n'.join(text), 'SCREEN:', T('PLAN_MAX_TOKENS'), 'plan',
                budget, self.convo)"""

# --- coach cell hunks -------------------------------------------------------------------

C1_OLD = "COACH_THINK = 2000   # tokens of coach reasoning per call (0: thinking off)"
C1_NEW = """COACH_THINK = 2000   # tokens of coach reasoning per call (0: thinking off)
COACH_THINK_FAST = 1300   # v6: fast think budget for routine coach calls (adaptive think)"""

C2_OLD = """    def generate(self, system, images, text, prefill, max_new, mode, budget=None, convo=None):
        if mode == 'plan' and convo is not None:
            return self._converse(convo, system, images, text, prefill, max_new)"""
C2_NEW = """    def generate(self, system, images, text, prefill, max_new, mode, budget=None, convo=None):
        tb = int(budget) if budget is not None else int(COACH_THINK)   # v6: adaptive think budget
        if mode == 'plan' and convo is not None:
            return self._converse(convo, system, images, text, prefill, max_new, tb)"""

C3_OLD = """        if mode == 'plan' and COACH_THINK > 0:
            return self._think_plan(body, prefill, max_new)"""
C3_NEW = """        if mode == 'plan' and tb > 0:
            return self._think_plan(body, prefill, max_new, tb)"""

C4_OLD = "    def _think_plan(self, body, prefill, max_new):"
C4_NEW = "    def _think_plan(self, body, prefill, max_new, think_budget=None):"

C5_OLD = "        tb = dict(body, temperature=0.6, top_p=0.95, top_k=20, max_tokens=COACH_THINK + int(max_new),"
C5_NEW = "        tb = dict(body, temperature=0.6, top_p=0.95, top_k=20, max_tokens=(int(think_budget) if think_budget is not None else int(COACH_THINK)) + int(max_new),"

C6_OLD = "    def _converse(self, convo, system, images, text, prefill, max_new):"
C6_NEW = "    def _converse(self, convo, system, images, text, prefill, max_new, think_budget=None):"

C7_OLD = "                'temperature': 0.6, 'top_p': 0.95, 'top_k': 20, 'max_tokens': COACH_THINK + int(max_new),"
C7_NEW = "                'temperature': 0.6, 'top_p': 0.95, 'top_k': 20, 'max_tokens': (int(think_budget) if think_budget is not None else int(COACH_THINK)) + int(max_new),"

AGENT_PATCHES = [
    (P1_OLD, P1_NEW, "constants before class QwenAgent"),
    (P2_OLD, P2_NEW, "native drag contract"),
    (P3_OLD, P3_NEW, "scaled drag segments + tap gap"),
    (P4_OLD, P4_NEW, "turn flag on the compiler"),
    (P5_OLD, P5_NEW, "turn live bail"),
    (P6_OLD, P6_NEW, "death-learned prompt"),
    (P7_OLD, P7_NEW, "adaptive think budget"),
]
COACH_PATCHES = [
    (C1_OLD, C1_NEW, "COACH_THINK_FAST constant"),
    (C2_OLD, C2_NEW, "generate budget threading (converse)"),
    (C3_OLD, C3_NEW, "generate budget threading (think plan)"),
    (C4_OLD, C4_NEW, "_think_plan signature"),
    (C5_OLD, C5_NEW, "_think_plan max_tokens"),
    (C6_OLD, C6_NEW, "_converse signature"),
    (C7_OLD, C7_NEW, "_converse max_tokens"),
]

MARKERS = [
    "V5_DRAG_FIX",
    "V5_TAP_GAP",
    "V5_LIVE_BAIL",
    "V5_ADAPTIVE_THINK",
    "V5_DEATH_LEARNED",
    "COACH_THINK_FAST",
    "DEATH_RE",
]


def build() -> bytes:
    nb = json.loads(BASE.read_text(encoding="utf-8"))
    cells = nb["cells"]
    if len(cells) != 35:
        raise SystemExit(f"unexpected cell count: {len(cells)}")

    agent = cell_text(cells[AGENT_CELL])
    for old, new, name in AGENT_PATCHES:
        agent = patch(agent, old, new, name)
    set_cell_text(cells[AGENT_CELL], agent)

    coach = cell_text(cells[COACH_CELL])
    for old, new, name in COACH_PATCHES:
        coach = patch(coach, old, new, name)
    set_cell_text(cells[COACH_CELL], coach)

    code = ""
    for index, cell in enumerate(cells):
        if cell.get("cell_type") != "code":
            continue
        src = cell_text(cell)
        lines = src.splitlines(keepends=True)
        if lines and lines[0].startswith("%%"):
            src = "".join(lines[1:])
        try:
            ast.parse(src)
        except SyntaxError as exc:
            raise SystemExit(f"code cell {index} does not parse: {exc}")
        code += "\n" + src
    for marker in MARKERS:
        if marker not in code:
            raise SystemExit(f"marker missing after build: {marker}")
    if "KGAT_" in code:
        raise SystemExit("credential literal found in built notebook")

    header = cells[0]
    head_src = cell_text(header)
    set_cell_text(header, head_src.replace(
        "## GGA v4 synthesis",
        "## GGA v6 complete — v5 synthesis + drag contract fix + adaptive think + turn live-bail + death-learned\n\n"
        "> v6 = v5-synthesis plus the five remaining universal fixes from the top-10 delta analysis.\n"
        "> Base: submissions/v5-synthesis (0.429 backbone + v4 + v5 reflection/stall/turn guards).\n\n## GGA v4 synthesis",
        1))

    return json.dumps(nb, indent=1, ensure_ascii=False).encode("utf-8")


KERNEL_METADATA = {
    "id": f"sonnguyen10/{SLUG}",
    "title": "GGA Agent v6 Complete",
    "code_file": "gga-agent-v6-complete.ipynb",
    "language": "python",
    "kernel_type": "notebook",
    "is_private": True,
    "enable_gpu": True,
    "enable_tpu": False,
    "enable_internet": False,
    "machine_shape": "NvidiaRtxPro6000",
    "competition_sources": ["generalist-gaming-agent"],
    "dataset_sources": ["dfranzen/pennyroyal-v253"],
    "model_sources": [
        "dfranzen/intel-qwen3.8-flash-next-w4a16-autoround/Transformers/default/1",
        "dfranzen/albucino-qwen3-8-flash-next-drafter/Transformers/default/1",
    ],
    "kernel_sources": ["ozertuu/gga-sglang-cache-builder"],
}

CHANGES = """# v6-complete — the last universal fixes from the top-10 delta analysis (target > 0.588)

Base: `submissions/v5-synthesis/` (0.429 backbone + v4 guards + v5 reflection/stall/turn guards).
Built reproducibly by `scripts/build_v6_complete.py`; every anchor asserts exactly one hit.

## Diff (two code cells: the agent cell and the model-backend cell)

| # | Hunk | Where | Source | Why it should raise the private score |
|---|------|-------|--------|----------------------------------------|
| 1 | **Native drag contract** (`V5_DRAG_FIX`) | agent `Compiler.single` | dosjannazirbayev #4 `V34_DRAG_FIX` | The 0.429 base answers only the `x1,y1,x2,y2` drag schema; for the native GGA schema `x,y,x2,y2` (or an unlisted schema) it returns `None` and the drag is **silently dropped**. Every drag-based hidden game scores 0 on those moves. The fix answers the native contract, sizes a drag commit window and scales drag segments 6-16 by distance. |
| 2 | **Anim-safe tap gap** (`V5_TAP_GAP`) | agent `Compiler.sequence` | #4 `V34_TURNS_V3` | In turns mode, multi-tap programs with 40 ms gaps lose taps to input animations; #4 measured 140 ms as the safe spacing (0.343 -> 0.392 lineage). |
| 3 | **Turn live-bail** (`V5_LIVE_BAIL`) | agent `step` need_plan | #4 `V34_TURNS_V3` hard live bailout | Turns mode must not sit out a still-wait while the game moves on its own; ask the coach again once the screen is clearly live. |
| 4 | **Adaptive think budget** (`V5_ADAPTIVE_THINK`, `COACH_THINK_FAST=1300`) | model-backend `generate/_think_plan/_converse` + agent `_plan_request` | #4 `V34_ADAPTIVE_THINK` | Routine turns and healthy-controller stretches get a shorter coach think budget -> more coach cycles per game minute; deep-live states keep the full 2000. |
| 5 | **Death-learned prompt** (`V5_DEATH_LEARNED`, `DEATH_RE`) | agent `_plan_request` | #4 `V34` REFLECT trigger | When the coach's own SCREEN note names a game-over/retry screen, ask for the one concrete change to carry into the restart; restart quality is universal score on the 28 unseen games. |

Prompts, model server sizing, coach cadence, controller, crop, sample-game solvers and the serve
cell are byte-identical to v5-synthesis except the hunks above.

## Verification

* `python scripts/build_v6_complete.py --check` — the committed notebook is byte-identical to a fresh build;
* every patch anchor must match exactly once (a base update cannot silently no-op);
* every code cell passes `ast.parse`; markers `V5_*`, `DEATH_RE`, `COACH_THINK_FAST` present;
* no credential literal; GPU/internet flags and pinned sources unchanged.
"""

PROVENANCE = {
    "base": "submissions/v5-synthesis/gga-agent-v5-synthesis.ipynb",
    "base_lineage": [
        "ozertuu/gga-agent-0-429 (public 0.429)",
        "v3-unstick throttle (this repo)",
        "v4 synthesis: score-stagnation + endgame + cycle warning (this repo)",
        "v5 synthesis: reflection/stall-guards/ctl-resume/turn-handoff (this repo)",
    ],
    "builder": "scripts/build_v6_complete.py",
    "hunks": [
        "V5_DRAG_FIX native drag contract + commit window + scaled segments",
        "V5_TAP_GAP anim-safe tap spacing in turns",
        "V5_LIVE_BAIL turn live bailout",
        "V5_ADAPTIVE_THINK / COACH_THINK_FAST routine-turn think budget",
        "V5_DEATH_LEARNED game-over lesson prompt",
    ],
    "evidence": "docs/top10-analysis-v6.md (entries 04/05/06 delta analysis; V34 flags)",
    "competition": "generalist-gaming-agent",
}


def main() -> None:
    ap = argparse.ArgumentParser(description=__doc__)
    ap.add_argument("--check", action="store_true", help="verify the committed notebook matches a fresh build")
    args = ap.parse_args()

    data = build()
    if args.check:
        if not OUT_NB.exists():
            raise SystemExit(f"missing {OUT_NB}")
        if OUT_NB.read_bytes() != data:
            raise SystemExit("committed v6 notebook is NOT reproducible from scripts/build_v6_complete.py")
        print(f"[ok] {OUT_NB} is reproducible ({len(data)} bytes, sha256={hashlib.sha256(data).hexdigest()[:12]})")
        return

    OUT_DIR.mkdir(parents=True, exist_ok=True)
    OUT_NB.write_bytes(data)
    (OUT_DIR / "kernel-metadata.json").write_text(json.dumps(KERNEL_METADATA, indent=2) + "\n", encoding="utf-8")
    (OUT_DIR / "CHANGES.md").write_text(CHANGES, encoding="utf-8")
    (OUT_DIR / "provenance.json").write_text(json.dumps(PROVENANCE, indent=2) + "\n", encoding="utf-8")
    (OUT_DIR / "PRIORITY").write_text("0\n", encoding="utf-8")
    print(f"[built] {OUT_NB} sha256={hashlib.sha256(data).hexdigest()[:12]}")


if __name__ == "__main__":
    main()
