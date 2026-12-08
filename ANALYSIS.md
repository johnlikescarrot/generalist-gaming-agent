# Top-10 analysis — Generalist Gaming Agent (165501)

Downloaded 2026-12-08 via GitHub Actions (`download-top10.yml`, run 48090181668):
notebooks + kernel-metadata (input sources) + outputs (agent logs, written
`agent.py`/`o1`/`solvers` modules) + execution logs for all 10, plus a text
extract of the competition harness (`top10/_competition_data_text/`, 65 files:
`gga/protocol.py`, `gga/game.py`, `kaggle_evaluation/gga/gga_inference_server.py`,
sample-game assets). Bundle: `top10/` (12 MB, 288 files). Per-entry index:
`top10/INDEX.md`.

## The 10 entries (public score descending)

| # | Notebook | Score | What it adds over the shared backbone |
|---|---|---|---|
| 1 | ozertuu/gga-agent-0-429 | 0.429 | Latest synthesis: `ctl_trial()` + `s.lead()` motion prediction, ctl resend fix, `_TB_TIP` turn/grid HUD routing, `TURN_SETTLE_S=0.8/3.0`, `threads=8` precache, 1024px 16:10+16:9 actor warmup, grid overlay, `FULL_COMMIT=True`, fast SGLang cache via kernel source `ozertuu/gga-sglang-cache-builder` |
| 2 | kindasomethin/gga-0-415-…-turn-mode | 0.415 | Turn Mode v2 originator (stateful 64k coach + fast actor + 5 Hz Python controller). Older ctl view (no block-max shrink), `threads=3`, 640×360 warmup, settle 1.2/4.0 |
| 3 | shoryakumarmishra/gga-rebuild-0-399-… | 0.410 | Rebuild of #2 (code-identical agent cell to #2 except header) |
| 4 | dosjannazirbayev/notebook47bfca4f36 | 0.401 (best = earlier V32; latest V34 unproven on board) | V34: adaptive think (1300 fast on turns), coach cache fallback, drag fix, fast start, score-stagnation + cycle detector, turns v3, strict score parser, death-reflect |
| 5 | flexonafft/qwen-you-have-10-minutes-gga | 0.392 | Older restructure + failure-notes lessons retained after failed attempts, turn-live handoff to fast actor (V40 0.343 → V43 0.392, confounded) |
| 6 | kindasomethin/gga-0-388-… | 0.388 (two reads 0.374/0.388) | Pre-turn-mode stateful coach version of #2 |
| 7 | goodpjw2008/gga-coach-agent-fixes-… | 0.388 (reads 0.340–0.388, mean 0.365) | #1 v21 + `OURS_*` fixes (below) with a proper noise A/B: upstream resubmitted unchanged read 0.324, their B2 fixes averaged 0.365 |
| 8 | ozertuu/gga-sglang-cache-builder | 0.387 | #1-family + coach budget plumbing (`COACH_THINK_FAST=1300` routine turns), cache-keeping coach fallback, turn-live guard (3 frames), drag fix, stale-plan replan, reload handling, robust field regex, bare-code controller extraction, wider warmup shapes. **Latent bugs**: `_think_plan` references undefined `convo` and `usage` (dormant — plan calls always pass a convo, warmup is try/except) |
| 9 | areebbb/gga-0-387-when-should-an-agent-ignore-its-coach | 0.387 (V6 documented run 0.383 vs 0.358 baseline reproduction) | Guarded stall recovery: play the coach's fresh ACT only if age ≤12 s, same crop, mean abs pixel diff < 0.008, not a known no-op. Plus local jam-game test harness |
| 10 | dennis6886/gga-agent-qwen-actor-and-background-coach | 0.386 | #1 v21 + turn-live handoff only (28-line diff) + `ctl_motion_mask` credit |

## Shared backbone (all 10)

One lineage, not 10 architectures: Qwen3.8-Flash-Next (Intel W4A16 AutoRound +
albucino MTP drafter, both `dfranzen` models) served by SGLang from the
`dfranzen/pennyroyal-v253` wheel/cache dataset, attached via the
`ozertuu/gga-sglang-cache-builder` kernel source. Agent = scripted solvers for
the 4 sample games (near cap) + start step (menu probing) in front of a
stateful background "thinking coach" (2000 think tokens, 64k convo, journal
memory) + fast 1-image actor (0.25 s slot) + optional closed-loop Python
controller (`ctl`, 5 Hz) the coach writes in CODE. Key constants are identical
across entries unless noted in the table above (`COMMIT_MAX_S=1.5`, crop,
`COACH_STALE_S=75`, `CTL_*` suite, `GRID_OVERLAY`, solvers).

## Measured evidence inside the notebooks (with noise caveats)

- Same-code board reads vary widely: #7's unchanged upstream resubmit read
  0.324 vs ozertuu's 0.429 claim for v21; #6 reads 0.374/0.388. Treat single
  reads as ±0.02–0.05; the data page's "0.001–0.01" is optimistic for this
  stochastic/timing-sensitive stack.
- Latency dominates real-time games: perfect scripted player 0.825 @0 s delay
  → 0.259 @0.4 s → 0.118 @1.25 s (#1 measured table). Anything that frees the
  actor/coach sooner or acts between replies (controller, commit windows,
  cache-keeping fallback) is worth real points.
- Coach depth/tempo is flat (#7 A/B): think 3500/2000/1200/700 → 0.349/0.365/
  0.364/0.360. So `COACH_THINK_FAST=1300` on routine calls is low-risk.
- Cache-keeping coach fallback: #7 measured a variant slower (5.5 s vs 4.7 s)
  and losing jam games, and removed it; #8's version (ozertuu) differs
  (budget-headroom gated, old fallback retained on exception). Included in v1
  only on the already-failing truncated-reply path, so downside is bounded.
- Start step: +0.18 local capped mean on 11 jam games (small Gemma). Solvers:
  Gemma+start 0.138 → +solvers 0.317. Coach: 0.318 → 0.326 (within noise).

## v1 synthesis (`submissions/v1/gga-improved-v1.ipynb`)

Base = #1 latest. Diff-verified transplants (asserted single-anchor edits):
#7 `OURS_*` fixes (fields rescue, REFLECT lessons, ctl auto-resume, ctl quiet
15 s, start cap, stall frame, B7 guarded stall-act) + #7 start-cap in the
MODEL_AGENT cell; #8 extras (drag fix, plan-stale replan, routine-turn
adaptive think with `budget_headroom`, robust field regex, bare-code
controller extraction, `on_reload`, wider warmups) merged with #7's cell;
#8 backend cell with its two latent NameErrors fixed (`_post_full` for
`usage`, convo guard) and `_converse` setting `budget_headroom`; turn-live
handoff (3 frames, with reset) from #5/#8/#10; #8 reload handling merged into
the MODEL_AGENT cell. Skipped for v1: #4's score-stagnation/cycle detector
(false-positive risk, V34 board-unproven) and #4's turns-v3 rewrite (large,
confounded). Validated locally: every cell compiles, concatenated notebook
code is pyflakes-clean (no undefined names), written `o1/*` + `solvers/*`
modules compile and import against the real `gga.protocol` from the
competition extract.

## Path to >0.588 (leaderboard #1, private notebook, 343 entries)

Public best is 0.429; #1 is 0.588. Closing a 0.16 gap needs more than these
knobs: likely finer controller policies, per-genre prompting tuned on the
hidden 28 games via the public-16 split, and many scored iterations (max
5 submissions/day, ~6 h per scoring run). v1 is the first synthesis submission;
iterate on its board reads (expect ±0.02 noise — prefer mean-of-reads for
decisions), then port #4's stagnation/cycle work as v2 behind flags if v1
lands ≥0.40.
