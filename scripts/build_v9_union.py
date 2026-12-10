#!/usr/bin/env python3
"""Build submissions/v9-union: v7-synthesis + the three v6-complete-only fixes.

Why this shape
--------------
The two strongest candidates on the 0.429 public backbone disagree on three
hunks, and nothing forces a choice:

* v7-synthesis (priority 0) = synth-v1 controller surface + 27/27 guarded v5
  hunks.  It is missing V5_TAP_GAP, V5_ADAPTIVE_THINK and V5_DEATH_LEARNED.
* v6-complete = v5-synthesis + exactly those three (plus the drag-contract fix,
  which v7 already carries through the synth-v1 surface).

So v9 is v7 with the v6 agent/coach hunks applied -- a deterministic superset,
verified by asserting every marker of both parents is present afterwards.

Hunks are reused verbatim from ``scripts/build_v6_complete.py`` (single source of
truth: the anchors there are asserted to match exactly once in v7's agent cell
and coach cell).  No line of v7 is deleted or rewritten; the v6 hunks are
insertions or flag-gated branches.

Usage
-----
    python scripts/build_v9_union.py            # write submissions/v9-union/
    python scripts/build_v9_union.py --check    # rebuild in memory, byte-compare
"""
from __future__ import annotations

import argparse
import ast
import hashlib
import importlib.util
import json
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
BASE_NB = ROOT / "submissions" / "v7-synthesis" / "gga-v7-synthesis.ipynb"
OUT_DIR = ROOT / "submissions" / "v9-union"
OUT_NB = OUT_DIR / "gga-agent-v9-union.ipynb"
SLUG = "gga-agent-v9-union"

AGENT_CELL = 15
COACH_CELL = 12


def load_v6_hunks():
    spec = importlib.util.spec_from_file_location(
        "build_v6_complete", ROOT / "scripts" / "build_v6_complete.py"
    )
    if spec is None or spec.loader is None:  # pragma: no cover
        raise SystemExit("cannot load scripts/build_v6_complete.py")
    module = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(module)
    return module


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


MARKERS = [
    # v7 / synth-v1 surface (attribute names as the coach prompt spells them)
    "ctl_color_mask",
    "def bfs",
    ".lead",
    "def row_x",
    "def grid",
    # v5 guarded set
    "REFLECT",
    "SCORE_STAGNANT",
    "ENDGAME_S",
    "UNSTICK",
    # v6 additions
    "V5_DRAG_FIX",
    "V5_TAP_GAP",
    "V5_ADAPTIVE_THINK",
    "V5_DEATH_LEARNED",
    "COACH_THINK_FAST",
    "DEATH_RE",
]


def build() -> bytes:
    v6 = load_v6_hunks()
    nb = json.loads(BASE_NB.read_text(encoding="utf-8"))
    cells = nb["cells"]
    if len(cells) != 36:
        raise SystemExit(f"unexpected cell count: {len(cells)}")

    agent = cell_text(cells[AGENT_CELL])
    for old, new, name in v6.AGENT_PATCHES:
        agent = patch(agent, old, new, f"agent: {name}")
    set_cell_text(cells[AGENT_CELL], agent)

    coach = cell_text(cells[COACH_CELL])
    for old, new, name in v6.COACH_PATCHES:
        coach = patch(coach, old, new, f"coach: {name}")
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
    if "GGAInferenceServer().run()" not in code:
        raise SystemExit("serve cell missing")

    header = cells[0]
    text = cell_text(header)
    set_cell_text(header, (
        "# GGA v9 union — v7 synthesis + the v6-only universal fixes\n\n"
        "> Superset of the two strongest candidates on the 0.429 public backbone:\n"
        "> `submissions/v7-synthesis` (synth-v1 controller surface + 27/27 guarded v5 hunks)\n"
        "> plus the three hunks only `submissions/v6-complete` had — anim-safe tap gap,\n"
        "> adaptive coach think budget (`COACH_THINK_FAST=1300`), death-learned retry lesson.\n"
        "> Built by `scripts/build_v9_union.py`; every v6 anchor must match exactly once.\n\n"
        + text
    ))

    return (json.dumps(nb, indent=1, ensure_ascii=False) + "\n").encode("utf-8")


KERNEL_METADATA = {
    "id": f"sonnguyen10/{SLUG}",
    "title": "GGA Agent v9 Union",
    "code_file": OUT_NB.name,
    "language": "python",
    "kernel_type": "notebook",
    "is_private": True,
    "enable_gpu": True,
    "enable_tpu": False,
    "enable_internet": False,
    "keywords": ["gpu"],
    "machine_shape": "NvidiaRtxPro6000",
    "competition_sources": ["generalist-gaming-agent"],
    "dataset_sources": ["dfranzen/pennyroyal-v253"],
    "model_sources": [
        "dfranzen/intel-qwen3.8-flash-next-w4a16-autoround/Transformers/default/1",
        "dfranzen/albucino-qwen3-8-flash-next-drafter/Transformers/default/1",
    ],
    "kernel_sources": ["ozertuu/gga-sglang-cache-builder"],
}

CHANGES = """# v9-union — v7 synthesis + the three v6-only universal fixes (target > 0.588)

Base: `submissions/v7-synthesis/gga-v7-synthesis.ipynb` (synth-v1 controller surface +
27/27 guarded v5 hunks on the 0.429 public backbone).
Hunks: reused verbatim from `scripts/build_v6_complete.py`.

| # | Hunk | Where | Source | Why it should raise the private score |
|---|------|-------|--------|----------------------------------------|
| 1 | **Anim-safe tap gap** (`V5_TAP_GAP`, 140 ms) | agent `Compiler.sequence` | dosjannazirbayev #4 `V34_TURNS_V3` | 40 ms gaps lose taps to input animation in turns mode; #4 measured 140 ms as safe (0.343 -> 0.392 lineage). |
| 2 | **Adaptive think budget** (`V5_ADAPTIVE_THINK`, `COACH_THINK_FAST=1300`) | model-backend `generate/_think_plan/_converse` + agent `_plan_request` | #4 `V34_ADAPTIVE_THINK` | Routine turns and healthy-controller stretches get a shorter coach budget -> more coach cycles per game minute; deep-live states keep the full 2000. |
| 3 | **Death-learned retry lesson** (`V5_DEATH_LEARNED`, `DEATH_RE`) | agent `_plan_request` | #4 `V34` REFLECT trigger | When the coach's SCREEN note names a game-over/retry screen, ask for the one concrete change to carry into the restart; restart quality is score on the 28 unseen games. |

The drag-contract fix (`V5_DRAG_FIX`) is part of the same hunk set and was already
present in v7 through the synth-v1 surface; applying the set keeps one code path.

## Why a union and not another single-factor edit

Measured on this account: the identical 0.429 kernel reran at 0.369 (variance
+/-0.03-0.06) and a guard-only build scored 0.321.  Single-factor noise therefore
cannot be distinguished from a 0.02 gain.  A union of changes that are each
justified by an upstream author's measurement (tap gap, think budget, retry
lesson) moves several games at once and is the only shape that can plausibly
close a 0.19 gap.

## Verification

* every v6 anchor matches exactly once in v7's agent/coach cell (the build aborts otherwise);
* every code cell passes `ast.parse`; serve cell and `GGAInferenceServer().run()` present;
* all v7 markers (`ctl_color_mask`, `def bfs`, `.lead`, `def row_x`, `def grid`, `REFLECT`, `SCORE_STAGNANT`, `ENDGAME_S`, `UNSTICK`)
  and all v6 markers are present in the built notebook;
* no credential literal; GPU/internet flags and pinned sources unchanged.
"""


def main() -> int:
    ap = argparse.ArgumentParser()
    ap.add_argument("--check", action="store_true", help="rebuild in memory and byte-compare")
    args = ap.parse_args()
    data = build()
    digest = hashlib.sha256(data).hexdigest()
    if args.check:
        if not OUT_NB.is_file():
            raise SystemExit(f"missing {OUT_NB}; run without --check first")
        current = OUT_NB.read_bytes()
        if current != data:
            raise SystemExit("committed notebook differs from a fresh build")
        print(f"v9-union is reproducible: {OUT_NB.relative_to(ROOT)} sha256={digest[:12]}")
        return 0
    OUT_DIR.mkdir(parents=True, exist_ok=True)
    OUT_NB.write_bytes(data)
    (OUT_DIR / "kernel-metadata.json").write_text(json.dumps(KERNEL_METADATA, indent=2) + "\n", encoding="utf-8")
    (OUT_DIR / "CHANGES.md").write_text(CHANGES, encoding="utf-8")
    (OUT_DIR / "PRIORITY").write_text("0\n", encoding="utf-8")
    provenance = {
        "candidate": "v9-union",
        "built_by": "scripts/build_v9_union.py",
        "base_notebook": str(BASE_NB.relative_to(ROOT)),
        "hunks_from": "scripts/build_v6_complete.py",
        "notebook_sha256": digest,
        "credits": [
            "ozertuu (0.429 backbone)",
            "dosjannazirbayev (v34 turn/perception/adaptive think)",
            "kindasomethin", "shoryakumarmishra", "flexonafft", "goodpjw2008",
            "areebbb", "dennis6886", "lopure", "zhitaozou",
        ],
    }
    (OUT_DIR / "provenance.json").write_text(json.dumps(provenance, indent=2) + "\n", encoding="utf-8")
    print(f"wrote {OUT_NB.relative_to(ROOT)} sha256={digest[:12]} bytes={len(data)}")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
