# Top-10 public entries: what actually differs

Snapshot 2026-12-08. Sources pulled with `kaggle kernels pull` through GitHub Actions
(`scripts/fetch_top.py`); binaries go to an artifact, text sources are committed.

## One lineage, not ten architectures

| Entry | Score | Relationship to #1 (ozertuu 0.429) |
|---|---:|---|
| ozertuu/gga-agent-0-429 | 0.429 | reference |
| kindasomethin/gga-0-415-…turn-mode | 0.415 | same `agent.py` (identical), 6-line `dispatch.py` diff |
| shoryakumarmishra/gga-rebuild-0-399 | 0.410 | same stack + probe-list changes |
| dosjannazirbayev/notebook47bfca4f36 | 0.401 | **v34 fork**: many `V34_*` switches over the same stack |
| ozertuu/gga-sglang-cache-builder | 0.387 | the **server/cache** half of #1 (input, not an agent) |
| kindasomethin/gga-0-388-stateful… | 0.388 | same `agent.py` as #1 |
| areebbb/gga-0-387-…ignore-its-coach | 0.387 | same stack + coach staleness guard |
| dennis6886/gga-agent-qwen-actor… | 0.386 | same stack + `ctl_motion_mask` |
| goodpjw2008/gga-coach-agent-fixes | 0.388 | #1 + six `OURS_*` fixes, **with honest A/B data** |
| flexonafft/qwen-you-have-10-minutes | 0.392 | rewrite of the same idea (turn-settle + actor) |

## Architecture (what the numbers come from)

1. **Serving**: Qwen3.8-Flash-Next (125B MoE, 6B active) in the Pennyroyal SGLang fork,
   prebuilt wheelhouse (`dfranzen/pennyroyal-v253`) and an SM120 cache kernel
   (`ozertuu/gga-sglang-cache-builder`). Startup ≈ 6.5–13 min of the 15-min budget.
2. **Two tiers**: a *coach* (thinking, multi-image, ~2–4 s, every 6–15 s of game time) and
   an *actor* (one image, ~0.25–0.4 s, every step) that emits short `sequence` programs.
3. **Coach-written controllers**: the coach may emit `def control(s)` Python that runs on
   every 0.2 s grid point (colour/motion blobs, `s.color/s.vel/s.lead/s.me()`), handing back
   on a frozen screen or scene change — this is what makes shooters/racers non-zero.
4. **Turn mode**: in grid/turn games the coach takes one move, then waits for the board to
   settle (`TURN_SETTLE_S`) before the next; exits on persistent motion.
5. **Sample-game solvers**: scripted pixel solvers for `asteroid_capitalist`, `blarglike`,
   `cavebots`, `off_line` (~1.0 each locally). **Public board only** — the private board has
   none of them, so they are worth ~+0.10 on the *public* read and 0 on the final rank.

## Measured facts that constrain any plan

| Observation | Source |
|---|---|
| Same code reads 0.340 / 0.364 / 0.368 / 0.388 on four submissions | goodpjw2008 |
| Unchanged upstream notebook: 0.324 on another account | goodpjw2008 |
| "Board reads of the same code differ by about 0.01" | ozertuu |
| Coach depth 700/1200/2000/3500 tokens: 0.360 / 0.364 / 0.365 / 0.349 → flat | goodpjw2008 |
| Faster actor (no pad, 768 px): actor 318 → 287 ms, games 11/1/12 → no gain | goodpjw2008 |
| A perfect off_line player at 0/0.4/1.25 s reply delay: 0.825 / 0.259 / 0.118 | ozertuu |
| Start-step hijack fixed by capping probes: 52–153 → ~10 start decisions/run | goodpjw2008, dosjannazirbayev |
| Public LB: 1st 0.588, 2nd 0.505, median 0.313 (n=2063) | leaderboard CSV |

The latency line is the important one: **reply latency dominates score on real-time games**,
and the coach-depth line says *thinking harder does not pay*. Effort is better spent on
(a) never idling / never being stuck in a menu, (b) turning games into turn mode with cheap
settle waits, and (c) controllers for reflex games.

## Where the remaining headroom is

- The private board is 16 hidden games with no solvers. Everything in the public 0.39–0.43
  band comes from ~4–6 real-time games scoring 0.5–1.0 plus many games at ~0.2–0.4.
- Improvements that are cheap and low-risk (implemented in this repo's overlay):
  `FULL_COMMIT=False` (saves a GPU session), a deterministic brief-aware fallback instead
  of "hold right", and a baked `GGA_*` knob layer so variants are measurable.
- The rest of the plan is *empirical*: submit the reference stack, then one-knob variants,
  and keep the best reads — the noise floor means single reads cannot resolve <0.03.
