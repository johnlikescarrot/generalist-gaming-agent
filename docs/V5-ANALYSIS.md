# 2026-12-10 refresh: top-10 collection, delta analysis, and the v5-v8 ladder

This note records what the GitHub-Actions command channel (`ops.yml` + `ci/ops.py`) collected and
built on 2026-12-10, and why each notebook variant exists. Everything here is reproducible from the
repository: `ci/ops.py collect` writes `top_20261210/`, `scripts/build_variants_1210.py` writes `notebook/gga_v5`
through `gga_v8`.

## 1. Collection (all ten score-descending code entries)

`kaggle kernels list --competition generalist-gaming-agent --sort-by scoreDescending` (two pages of
50, deduplicated) then, per entry: `kernels pull` (notebook + `kernel-metadata.json`), the current
version's declared inputs (`api_metadata.json`), the latest `kernels output` (execution log + every
exposed output file) and a per-entry manifest. Ten entries, 4.1 MB, `top_20261210/MANIFEST.json`.

| # | Kernel | Votes | Notebook cells | Distinct code? |
|---|---|---:|---:|---|
| 1 | `ozertuu/gga-agent-0-429` | 230 | 21 | reference (public 0.429) |
| 2 | `kindasomethin/gga-0-415-thinking-coach-fast-actor-turn-mode` | 95 | 21 | byte-identical to #1 |
| 3 | `shoryakumarmishra/gga-rebuild-0-399-credited-kindasomethin` | 15 | 21 | byte-identical to #1 |
| 4 | `lopure/gga-agent-research` | 8 | 21 | byte-identical to #1 |
| 5 | `sonnguyen10/gga-agent-v1-64k-replay-coach-faster-turns` | 7 | 21 | byte-identical to #1 |
| 6 | `dosjannazirbayev/notebook47bfca4f36` | 31 | 21 | byte-identical to #1 |
| 7 | `ozertuu/gga-sglang-cache-builder` | 29 | 21 | byte-identical to #1 |
| 8 | `dennis6886/gga-agent-qwen-actor-and-background-coach` | 70 | 21 | byte-identical to #1 |
| 9 | `flexonafft/qwen-you-have-10-minutes-gga` | 74 | 21 | byte-identical to #1 |
| 10 | `zhitaozou/gga-bfix3-0-429-v22-path-5-coach-fixes` | 0 | 21 | **#1 + six fixes** |

Two findings that change the plan:

1. **No public notebook scores above 0.429.** Two days after the previous sweep the field is still
   one notebook, reforked. There is no higher-scoring public artifact to copy; any gain has to be
   built.
2. **Nine of ten entries are the same code.** The score printed in a fork's title tracks the best
   version ever run on that kernel, not its latest code, so titles are not evidence of deltas. The
   only entry with new code is #10, and its diff is exactly six additive fixes — it is the natural
   base for a new candidate.

All ten declare the same inputs (`dfranzen/pennyroyal-v253`, the two Qwen models,
`ozertuu/gga-sglang-cache-builder`, RTX Pro 6000, internet off). Measured startup in the collected
logs is 437-792 s, i.e. inside the 15-minute serve budget with 3-9 minutes to spare.

## 2. What entry #10 adds to 0.429 (the diff that matters)

| Fix | Mechanism |
|---|---|
| field rescue | re-reads `SCREEN/SCORE/LEARNED/PLAN/MODE/ACT` even when the coach wraps them in markdown (`**PLAN:**`, fences) |
| REFLECT lessons | a `REFLECT:` line after a death is kept (3 per game) and re-shown in both prompts |
| controller auto-resume | a hit flash / shake that stopped the 5 Hz controller as a "scene change" is resumed when the game area returns |
| quieter controller stop | an empty controller reply is only fatal after 15 s instead of 5 s |
| stall second frame | after 3 frozen replies the actor also sees a 384 px frame from 1.5-5 s ago |
| score stagnation | the coach's `SCORE:` line is parsed; a flat score for 3 readings / 60 s adds an explicit "your plan is not working" warning |

## 3. The v5-v8 ladder (built by `scripts/build_variants_1210.py`)

All four are `#10` plus the same three additive patches, then differ in one axis each so a score
difference can be attributed:

| Patch | Mechanism | Why it should help |
|---|---|---|
| **V43 turns-live bailout** | 4 consecutive live frames after a coach move release `MODE: turns` back to the 0.25 s actor | the largest author-measured delta in the family (0.343 -> 0.392); a live game misread as turn-based otherwise stalls for a settle window per move |
| **M1 endgame urgency** | in the last 150 s (coach) / 120 s (actor) both prompts stop exploring and repeat the action that last raised the score | the metric is the **best value** of the 10 minutes, so the last minute is worth as much as any other and is often spent on tutorials |
| **M2 stagnation cadence** | while the coach's own `SCORE:` line is flat for 3 readings, replan every 8 s instead of 15 s | more thinking exactly where the score is stuck, no extra load on healthy games |
| **M3 restart probes** | `tap r`, `click 500 500; tap r`, `tap Escape; click 500 500` appended to the frozen-screen `UNSTICK` cycle | "Press R to restart" is a common jam pattern; the old cycle had no `r` |
| **M4 actor score trend** | the fast actor sees the last three coach `SCORE:` readings | a flat score is visible to the 0.25 s loop, not only to the coach |

| Variant | Kernel | Adds |
|---|---|---|
| `v5` | `sonnguyen10/gga-v5-union-fixes` | the five patches above |
| `v6` | `sonnguyen10/gga-v6-union-cadence` | + coach every 10 s and 1400 coach tokens |
| `v7` | `sonnguyen10/gga-v7-controller-nudge` | + controller-first nudge in the coach prompt (write a 5 Hz `CODE:` controller instead of repeating one-off ACTs) |
| `v8` | `sonnguyen10/gga-v8-full-stack` | v6 + v7 |

Every variant is validated at build time: every code cell parses with `ast`, the notebook passes
`nbformat.validate`, and each patch asserts its anchor matched exactly once.

## 4. Why the sample games matter for the *visible* score

The brief and the collected `games.json` confirm the metric: per game, progress is normalised
between "do nothing" (0) and a human reference (1). The public board's 16 games include the four
sample games (`asteroid_capitalist`, `blarglike`, `cavebots`, `off_line`), which are played by Tong
Hui Kang's scripted solvers and score near 1.0 — up to 0.25 of the public score. The remaining
twelve public games are unseen, so the agent's hidden-game average is
`(public_score - 0.25 * solver_quality) / 0.75`. At 0.429 that is roughly 0.24, at the private #1
(0.588) roughly 0.45. The gap is agent quality on unseen games, not solver quality — which is why
every patch above targets universal behaviour and never a game id.

## 5. Submission ledger

See `SUBMISSIONS.md` (rendered from `ci_state/submissions.json`); PR titles carry the resulting
score.
