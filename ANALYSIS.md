# Top-10 analysis — Generalist Gaming Agent (165501)

Downloaded 2026-12-08 via GitHub Actions (`download-top10.yml`, run 48090181668):
notebooks + kernel-metadata (input sources) + outputs (agent logs, written
`agent.py`/`o1`/`solvers` modules) + execution logs for all 10, plus a text
extract of the competition harness (`top10/_competition_data_text/`, 65 files:
`gga/protocol.py`, `gga/game.py`, `kaggle_evaluation/gga/gga_inference_server.py`,
sample-game assets). Bundle: `top10/` (12 MB, 288 files). Per-entry index:
`top10/INDEX.md`. A parallel research snapshot lives in
`docs/top-entry-research.md` (merged from main).

## The 10 entries (public score descending)

| # | Notebook | Score | What it adds over the shared backbone |
|---|---|---|---|
| 1 | ozertuu/gga-agent-0-429 | 0.429 | Latest synthesis: `ctl_trial()` + `s.lead()` motion prediction, ctl resend fix, `_TB_TIP` turn/grid HUD routing, `TURN_SETTLE_S=0.8/3.0`, `threads=8` precache, 1024px 16:10+16:9 actor warmup, grid overlay, `FULL_COMMIT=True`, fast SGLang cache via kernel source `ozertuu/gga-sglang-cache-builder` |
| 2 | kindasomethin/gga-0-415-…-turn-mode | 0.415 | Turn Mode v2 originator (stateful 64k coach + fast actor + 5 Hz Python controller). Older ctl view, `threads=3`, 640×360 warmup, settle 1.2/4.0 |
| 3 | shoryakumarmishra/gga-rebuild-0-399-… | 0.410 | Rebuild of #2 (agent cell identical to #2 except header) |
| 4 | dosjannazirbayev/notebook47bfca4f36 | 0.401 (best = earlier V32; latest V34 unproven) | V34: adaptive think, coach cache fallback, drag fix, score-stagnation + cycle detector, strict score parser |
| 5 | flexonafft/qwen-you-have-10-minutes-gga | 0.392 | Failure-notes lessons, turn-live handoff to fast actor (V40 0.343 → V43 0.392, confounded) |
| 6 | kindasomethin/gga-0-388-… | 0.388 (reads 0.374/0.388) | Pre-turn-mode stateful coach version of #2 |
| 7 | goodpjw2008/gga-coach-agent-fixes-… | 0.388 (reads 0.340–0.388, mean 0.365) | #1 v21 + `OURS_*` fixes with noise A/B (unchanged upstream resubmit read 0.324) |
| 8 | ozertuu/gga-sglang-cache-builder | 0.387 | Coach budget plumbing, cache fallback, turn-live guard, drag fix, stale-plan replan, reload handling. **Latent bugs**: `_think_plan` references undefined `convo` and `usage` |
| 9 | areebbb/gga-0-387-… | 0.387 (V6 0.383 vs 0.358 baseline) | Guarded stall recovery with coach ACT (age/crop/screen guards) |
| 10 | dennis6886/gga-agent-qwen-actor-and-background-coach | 0.386 | #1 v21 + turn-live handoff only (28-line diff) |

## Shared backbone (all 10)

One lineage: Qwen3.8-Flash-Next (Intel W4A16 AutoRound + albucino MTP drafter,
`dfranzen` models) via SGLang from `dfranzen/pennyroyal-v253`, attached via
`ozertuu/gga-sglang-cache-builder` kernel source. Agent = scripted solvers for
the 4 sample games + start step + stateful background coach (2000 think tokens,
64k convo) + fast 1-image actor (0.25 s slot) + optional 5 Hz Python controller
the coach writes in CODE.

## Measured evidence (noise caveats apply; single reads ±0.02–0.05)

- Latency dominates: perfect scripted player 0.825 @0 s → 0.259 @0.4 s → 0.118 @1.25 s.
- Coach depth/tempo flat (#7 A/B): think 3500/2000/1200/700 → 0.349/0.365/0.364/0.360.
- Start step +0.18 local on jam games; solvers 0.138 → 0.317; coach 0.318 → 0.326.

## v1 synthesis (`submissions/v1/gga-improved-v1.ipynb`, this branch)

Base #1 + diff-verified transplants: #7 OURS fixes (fields rescue, REFLECT
lessons, ctl auto-resume, ctl quiet 15 s, start cap, stall frame, B7 guarded
stall-act); #8 extras (drag fix, stale-plan replan, routine-turn adaptive
think, robust field regex, bare-code controller extraction, on_reload, wider
warmups) with its latent NameErrors fixed; turn-live handoff (3 frames) from
#5/#8/#10; #8 reload handling merged into MODEL_AGENT cell. Skipped: #4
score-stagnation/cycle detector (false-positive risk, board-unproven).
Validated: all cells compile, pyflakes-clean, written modules import against
real `gga.protocol`.

Note: parallel sessions on main also produced `submissions/baseline-v1` and
`submissions/v2` (baseline + determinism/guard only); their publish run
48094034820 recorded no successful Kaggle submission ("No submissions found").
