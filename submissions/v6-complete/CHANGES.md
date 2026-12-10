# v6-complete — the last universal fixes from the top-10 delta analysis (target > 0.588)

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
