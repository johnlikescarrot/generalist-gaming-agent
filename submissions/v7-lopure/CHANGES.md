# v7-lopure — 0.429 backbone + the rank-4 entry's perception/turn deltas

## Provenance

* Notebook: verbatim copy of the **rank-4** score-descending Code-tab entry
  `lopure/gga-agent-research`, downloaded by the `refresh-top10.yml` GitHub
  Action on 2026-12-10 13:55 UTC (`downloads/top10/04_lopure_gga-agent-research/`,
  manifest `downloads/manifest.json`).
* Lineage: `kindasomethin 0.415 -> ozertuu 0.429 -> lopure` — a verified
  insert-style fork of `ozertuu/gga-agent-0-429` (diff vs the archived #1:
  3 code cells + prompts; every #1 line preserved in order).
* Metadata: `kernel-metadata.json` re-targeted to `sonnguyen10/gga-agent-v7-lopure`
  with the **proven docker image of the 0.429 backbone**
  (`gcr.io/kaggle-images/python@sha256:17b2fc...`, same as `baseline-v1` and
  `v5-guards`) and the required `kernel_sources: [ozertuu/gga-sglang-cache-builder]`.
  `id_no` (lopure's kernel id) removed.

## Why this candidate (rank-4 > every other untested entry)

The 2026-12-10 code-tab order is score-descending. Ranks 1-3 are ozertuu
(0.429, submitted by us: 0.369/0.321 fresh), kindasomethin (0.415, our v1
fork scored **0.403**) and the byte-identical shoryakumarmishra rebuild
(0.410). **Rank 4 (lopure) sits above dosjannazirbayev's measured 0.401** and
is the highest-scoring entry we had not yet submitted. It is one coherent,
author-run combination rather than an untested merge of many experiments.

## Deltas vs `ozertuu/gga-agent-0-429` (all inside the agent cell + prompts)

| Area | Change |
|---|---|
| Turn-mode liveness | world moves during `MODE: turns` for 3 live frames (or 2 idle-live streaks) -> `turn-abort`, hand back to the 0.25 s actor; turn-settle live check tightened from `TURN_QUIET_S=3.0` to `+0.6 s` |
| Keyboard turn games | `MODE: turns` now allowed for discrete-tap **keyboard** turn games (Sokoban/roguelike/turn-grid cues, >=3 calm samples, never 2048/action) — previously mouse-only |
| Prompt | "Never use turns for 2048/merge or real-time action games"; turn-based genre list widened (grid/Sokoban/roguelike) |
| Perception | `s.template(x,y,w,h)` FFT normalized patch-correlation sprite tracker; `s.projectiles()` small fast movers excluding the player; `s.lane_center(y)` road/track centre for racers |
| Controller debug | `ctl_debug_overlay` draws colour-coded detection boxes on the coach's NOW frame only when the controller errors/stalls/misses queries |
| Controller learning | softer `CTL_ME` thresholds on short histories (keys correlate after ~4 obs instead of `CTL_ME_N`); motion histogram also correlates **acceleration** (inertia/thrust physics) |
| Trial safety | a controller that returns `DONE` on every trial frame is rejected |
| Coach view | `_plan_view` handed to `s.mem['_plan_view']` so template snapshots come from plan-time pixels |
| Perf | coordinate grid tile/repeat cached per `(h, w)` |

## Honest scoring status

* Leaderboard #1 is **0.588**; our best measured submission is **0.403**.
* No score above 0.588 is claimed. The rank-4 position implies a current
  public score in (0.401, 0.410], measured by Kaggle on the author's kernel —
  this candidate still needs its own competition rerun (~6 h) to be scored.
* Variance is real: our reruns of ozertuu's own notebook returned 0.369 and
  0.321 against its claimed 0.429.

## Validation

* 34 cells / 21 code cells; every code cell parses (`ast.parse`, magics and
  shell lines stripped).
* Contains `GGAInferenceServer().run()` and `class QwenAgent` (the
  `v5-submit.yml` pre-push gate).
* Built by copying the Action-downloaded entry; no code was hand-edited, so
  the notebook is exactly what rank 4 runs.
