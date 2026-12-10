# v8-lopure-skills — rank-4 entry + the full `CtlState` skill surface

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
