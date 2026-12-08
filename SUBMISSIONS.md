# Submission ledger

Ordered by public score, descending. Rows above the divider are **our** pushed
and submitted notebooks; rows below are the public baselines we are chasing.

Public-score noise on this competition is 0.001–0.01 per re-run. The public
board's 16 games include the 4 sample games that carry scripted solvers — those
solvers lift the public board only and are worth nothing on the private board
(the final rank). Do not read a single re-run as a measurement.

## Our submissions

| # | Public score | Variant | Kernel ref | Change vs base | PR |
|---:|---:|---|---|---|---|
| 1 | *awaiting score* | `v1_coach_memory_turn_cadence` | `sonnguyen10/gga-agent-v1-64k-replay-coach-faster-turns` | coach journal 44k→60k, keep-pairs 3→4, `TURN_SETTLE_S` 1.2→0.8, `TURN_SETTLE_MAX_S` 4.0→3.0 | #55 |
| 2 | not yet pushed | `v2_commit_window` | `sonnguyen10/gga-agent-v2-longer-program-commit` | on top of v1: `COMMIT_MAX_S` 1.5→2.5, `TRAIL_HOLD_MS` 1600→2600 | #55 |
| 3 | not yet pushed | `v3_coach_cadence` | `sonnguyen10/gga-agent-v3-tighter-coach-cadence` | on top of v1: `PLAN_EVERY_S` 15→10, `PLAN_MIN_GAP_S` 6→4 | #55 |

Variant ladder reasoning is in `docs/top10-analysis.md` §5. Each variant is a
`submissions/variants/*.json` spec: a base entry plus patches that **must match**
or the build fails, so a silent no-op can never ship.

## Public reference scores (upstream)

| Rank | Entry | Public score | Note |
|---:|---|---:|---|
| — | Daniel Franzen (private LB #1) | **0.588** | the number to beat |
| 1 | `ozertuu/gga-agent-0-429` | 0.429 | most-decorated public stack |
| 2 | `kindasomethin/gga-0-415-thinking-coach-fast-actor-turn-mode` | 0.415 | **our base**: 64k coach ctx, turn mode v2 |
| 3 | `shoryakumarmishra/gga-rebuild-0-399-credited-kindasomethin` | 0.410 | byte-identical body to #2 |
| 4 | `dosjannazirbayev/notebook47bfca4f36` | 0.401 | largest body (6.4k lines) |
| 5 | `flexonafft/qwen-you-have-10-minutes-gga` | 0.392 | simplest memo; settle after motion |
| 6 | `kindasomethin/gga-0-388-stateful-thinking-coach-fast-actor` | 0.388 | predecessor of #2 |
| 7 | `goodpjw2008/gga-coach-agent-fixes-noise-a-b-lb-0-388` | 0.388 | coach noise A/B |
| 8 | `ozertuu/gga-sglang-cache-builder` | 0.387 | supplies the model weight cache |
| 9 | `areebbb/gga-0-387-when-should-an-agent-ignore-its-coach` | 0.387 | coach-command staleness guard |
| 10 | `dennis6886/gga-agent-qwen-actor-and-background-coach` | 0.386 | `ctl_motion_mask` micro-opt |

### Parentage

The top 10 are **not ten independent designs**; they are one stack with
incremental deltas.

```
dfranzen (Qwen3.8-Flash-Next W4A16 + Pennyroyal v2.5.3 SGLang + MTP drafter)
  └─ nihilisticneuralnet/gga-qwenfn-agent          (planner/actor)
       └─ lightningv08 background coach            (+0.008 reported)
            └─ huikang scripted sample-game solvers (+0.031 measured, public-only)
                 └─ kozykappa 0.327 v2 stack: crop, 1.5 s commit, input-attribution fix
                      └─ kindasomethin 0.388/0.415: stateful coach, turn mode v2
                           └─ ozertuu 0.429: ctl_trial/lead, motion mask, cache builder
```

Consequence: a fork of #2 with a *measured* one-factor change is the cheapest
legitimate path to a different number; combining two independently measured
changes is the cheapest path to a higher one.

## Hard operational limits

Discovered the hard way; each one cost a run.

| Limit | Detail |
|---|---|
| GPU sessions | **max 2 concurrent batch GPU kernels** on this account. A 32-game run is ~1 GPU-hour, so queueing is the real bottleneck |
| Submissions | at most **5 per day** per competition |
| Score latency | ~6 h from submit to public score (Kaggle reruns the notebook) |
| Submit requires `-v` | `-f submission.parquet` **and** `-v <version>`; the version is not visible in the public API (`currentVersionNumber` is masked for everyone), so it is read from `kaggle kernels history`, else from the push output |
| Kernel title must resolve to the id | the builder slugifies the title and overwrites the spec slug |
| Workflow cap | this repo hit GitHub's workflow limit; everything was auto-disabled. Only `20-build-submit.yml` is kept enabled |
| Rate limits | the shared token 429s constantly under concurrent sessions; all callers use exponential backoff |
