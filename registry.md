# Notebook submission registry

PRs are organized by the public score of the notebook they delivered.
Candidate notebooks live in `submissions/` (see `research/candidates.json` for the
priority order used by the submit pipelines).

| public score | submission ref | kernel / notebook | submitted (UTC) | status | message |
|---|---|---|---|---|---|
| **0.403** | `59568506` | "GGA variant" | 2026-12-08 22:25 | scored | best scored submission so far |
| **0.369** | `59555397` | `ozertuu/gga-agent-0-429` (public kernel, probe) | 2026-12-08 16:11 | scored | same notebook that badges 0.429 — rerun variance is ±0.03-0.06 |
| **0.321** | `59556479` | s10 v2 opener/restart guard + 0.429 stack | 2026-12-08 16:35 | scored | guard-only edits can hurt badly |
| pending | `59656882` | GGA v6: v5 stack + coach every 10 s, 1400 coach tokens | 2026-12-10 14:16 | PENDING | in the Kaggle queue |
| pending | `59657905` | c2 hybrid: 0.429 core + anti-hijack start step + static menu gate | 2026-12-10 14:46 | PENDING | in the Kaggle queue |

Concurrency limit is **2 pending**, so no new submission can be accepted until one of these
clears; the daily quota is 5 and 2 are used.

Leader (private): **0.588** — target **> 0.588**. Best public notebook: 0.429.

## Submission queue (measured result first)

`scripts/auto_next.py` (workflow **Auto-submit next candidate**, every 30 min) submits the
highest-priority unsubmitted candidate in `research/candidates.json` the moment a pending slot
clears, with `kaggle kernels push --no-run` + `competitions submit -k/-v` — no GPU batch session is
spent, so a saturated GPU pool cannot block it. Each run opens a PR titled
`[score: <best>] …`, which is the merge order below.

| priority | candidate | notebook | expected |
|---|---|---|---|
| 0 | `v7` | `submissions/v7-synthesis/gga-v7-synthesis.ipynb` | **highest**: synth-v1 controller surface (`s.lead/s.color/s.dodge/s.bfs`) that the 0.429 prompt advertises but never defined, plus 27/27 guarded v5 hunks |
| 1 | `v5` | `submissions/v5-synthesis/gga-agent-v5-synthesis.ipynb` | reflection lessons, guarded stall recovery, ctl quiet timeout/resume, turn handoff |
| 2 | `v4` | `submissions/v4-synthesis/gga-agent-v4-synthesis.ipynb` | frozen-screen throttle, score stagnation, endgame urgency, cycle warning |
| 3 | `v4_turn_live_bailout` | `submissions/v4_turn_live_bailout/…` | isolated single-factor A/B |
| 4-7 | `v1`, `v2`, `v6-complete`, `v6-union` | see `research/candidates.json` | fallbacks |

## What the 0.429 -> 0.588 gap is made of

Measured facts: our best is **0.403**; rerunning the identical 0.429 kernel scored **0.369**, so
rerun variance is ±0.03-0.06 and single-guard edits (`0.321`) can lose more than they gain. The
private LB is 16 unseen games, and the public sample games are already near the solver cap, so only
*universal* behaviour moves the score:

1. **Controller surface** — the 0.429 coach prompt names `s.lead`, `s.color`, `s.dodge`, `s.bfs`,
   but the base never defines them; every use raised `AttributeError`, the controller was rejected
   and the game fell back to the blind actor. Declaring that surface is the single largest change
   (`synth-v1` / `v7`).
2. **Input contract** — the base answers only one drag schema; on the native `x,y,x2,y2` contract it
   returns `None` and the drag is silently dropped (all drag-based games score 0 on those moves).
3. **Turn vs live** — turns mode must release the game once it animates on its own (V43), and
   multi-tap programs need a ~140 ms gap so animation cannot swallow taps.
4. **Coach throughput** — stale/frozen screens should not burn coach cycles; routine turns can use a
   shorter think budget (1300 vs 2000), which buys more coach cycles per game minute.
5. **Recovery** — stuck ladder, stall recovery with freshness guards, controller quiet timeout and
   auto-resume, reflection of the failure that ended the previous run.

_last run: 2026-12-10 — top-10 refresh merged, v7 validated, submission queue gated on 2 pending._
