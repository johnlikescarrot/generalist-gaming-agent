# v4-synthesis — top-10 synthesis on the 0.429 backbone (target > 0.588)

Base: `ozertuu/gga-agent-0-429` (public 0.429). Verbatim copy: `../baseline-v1/`.

## Diff (additive hunks, one code cell + provenance header)

| # | Where | Change | Source |
|---|---|---|---|
| 1 | after `COACH_STALE_S` | `GAME_OVER_AFTER_S=20.0`, `GAME_OVER_PROBE_EVERY_S=8.0` + frozen-screen throttle (`skip` unless probe due) | v3-unstick (this repo) |
| 2 | `_time()` | endgame note when `remaining_s <= 60`: maximise peak, take risks | roadmap + scoring (`raw_best` is max) |
| 3 | `_warnings()` | score-stagnation warning after 45 s live without peak rise | dosjannazirbayev #4 `V34_SCORE_STAGNATION` |
| 4 | SCORE parse | strict numeric parser + peak-score memory (`_peak_score`, `_peak_score_el`) | #4 |
| 5 | step loop | `self._cur_el = el` tracking for stagnation/endgame | new (safe) |
| 6 | constants | `SCORE_STAGNANT_S=45.0`, `SCORE_STAGNANT_TURNS=3`, `ENDGAME_S=60.0`, `PROBE_OPEN_S=15.0`, `_v4_scroll_guard` helper | #4 `V34_DRAG_FIX` / `V34_FAST_START` |
| 7 | `_warnings()` | period-2 cycle warning (two screens alternating) | #4 `V34_CYCLE_LOOP` |

Prompts, model server sizing, coach cadence, controller, crop, sample-game solvers and serve cell are byte-identical to baseline except the hunks above. Only one code cell differs; all code cells parse.

## Rationale

Public top is 0.429, leader is 0.588 (private). The gap is carried by the 28 unseen games, not the 4 sample games (already near cap). Universal levers: (a) never idle on a dead screen (v3 throttle frees the shared model server), (b) force a strategy change when the score stops rising (stagnation), (c) in the last 60 s switch from survival to peak-raising because `raw_best` is the max reading. All hunks are additive and guarded by `try/except` so a failure falls back to baseline behaviour.

## Verification

* target code cell parses (`ast.parse`);
* all code cells parse after stripping magics;
* `diff` against baseline touches only the hunks above + provenance header;
* no new dependency, no extra startup work, GPU/internet flags unchanged.
