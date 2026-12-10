# v9-union — v7 synthesis + the three v6-only universal fixes (target > 0.588)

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
