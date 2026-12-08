# Submission ledger

Ordered by public score, descending. Every row is a **notebook we pushed and
submitted from this repository**, plus the public baseline rows we are chasing.

Public-score noise on this competition is 0.001–0.01 per re-run, and the public
board's 16 games include the 4 sample games that carry scripted solvers — those
solvers lift the public board only and are worth nothing on the private board.

## Our submissions

| # | Score | Variant | Kernel | Changes vs base | PR | Status |
|---:|---:|---|---|---|---|---|
| — | — | `v1_coach_memory_turn_cadence` | see `submissions/variants/v1_coach_memory_turn_cadence.json` | coach journal 44k→60k, keep 3→4 pairs, `TURN_SETTLE_S` 1.2→0.8, `TURN_SETTLE_MAX_S` 4.0→3.0 | — | building |

## Public reference scores (upstream, for target context)

| Rank | Entry | Public score | Note |
|---:|---|---:|---|
| — | Daniel Franzen (private LB #1) | 0.588 | the number to beat |
| 1 | `ozertuu/gga-agent-0-429` | 0.429 | most-decorated public stack |
| 2 | `kindasomethin/gga-0-415-thinking-coach-fast-actor-turn-mode` | 0.415 | our base: 64k coach ctx, turn mode v2 |
| 3 | `shoryakumarmishra/gga-rebuild-0-399-credited-kindasomethin` | 0.410 | byte-identical body to #2 (different header) |
| 4 | `dosjannazirbayev/notebook47bfca4f36` | 0.401 | largest body (6.4k lines) |
| 5 | `flexonafft/qwen-you-have-10-minutes-gga` | 0.392 | simplest memo; turn settle after motion |
| 6 | `kindasomethin/gga-0-388-stateful-thinking-coach-fast-actor` | 0.388 | predecessor of #2 |
| 7 | `goodpjw2008/gga-coach-agent-fixes-noise-a-b-lb-0-388` | 0.388 | coach **noise A/B** |
| 8 | `ozertuu/gga-sglang-cache-builder` | 0.387 | supplies the model weight cache |
| 9 | `areebbb/gga-0-387-when-should-an-agent-ignore-its-coach` | 0.387 | coach-command staleness guard |
| 10 | `dennis6886/gga-agent-qwen-actor-and-background-coach` | 0.386 | `ctl_motion_mask` micro-opt |

### Parentage of the top entries

The top 10 are **not ten independent designs**; they are one stack with
incremental deltas:

```
dfranzen (Qwen3.8-Flash-Next W4A16 + Pennyroyal v2.5.3 SGLang + MTP drafter)
  └─ nihilisticneuralnet/gga-qwenfn-agent          (planner/actor)
       └─ lightningv08 background coach            (+0.008 reported)
            └─ huikang scripted sample-game solvers (+0.031 measured on the public board)
                 └─ kozykappa 0.327 v2 stack: crop, 1.5 s commit, input-attribution fix
                      └─ kindasomethin 0.388/0.415: stateful coach, turn mode v2
                           └─ ozertuu 0.429: ctl_trial/lead, motion mask, cache builder
```

Consequence: a fork of #2 with a *measured* one-factor change is the cheapest
legitimate path to a different number, and combining two independently measured
changes is the cheapest path to a **higher** one.
