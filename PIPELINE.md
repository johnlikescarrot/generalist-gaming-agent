# GGA (Generalist Gaming Agent) — pipeline & analysis

Automation for the Kaggle **Generalist Gaming Agent** competition, driven entirely
from GitHub Actions (the agent sandbox has no Kaggle network access).

```
requests/<variant>.json   ->  .github/workflows/gga_hpa_run.yml  ->  kernels/<variant>  ->  Kaggle kernel
                                        |                              ^
                                        |                              |
                              scripts/kaggle_hpa.py  <---  patches/<variant>.py + base notebook
                                        |
                                        +--> competition submission --> reports/
```

## What the competition is

* 32 unseen browser games, 10 minutes each, 20 fps, a decision point every 200 ms.
* The agent only sees `obs.image` (JPEG frames) plus a text brief
  (`obs.info['description']`, `obs.info['controls']`) and answers
  `Action(tool=..., params=...)` with one of 11 tools
  (`click, move, drag, scroll, press_key, hold_keys, key_down, key_up, wait, sequence, skip`).
* Score per game = progress mapped to `[0, 1]` between "do nothing" (0) and a human
  baseline (1). Public LB = mean of 16 games **including the 4 sample games**;
  private LB = mean of the other 16.
* Submission = a notebook that writes `/kaggle/working/agent.py` and then runs
  `GGAInferenceServer().run()`; internet off, RTX Pro 6000 (96 GB), 9 h, 15 min startup.

## Where the scores are

| source | score |
| --- | --- |
| public LB leader (Daniel Franzen) | **0.588** |
| best public notebook (`ozertuu/gga-agent-0-429`) | 0.429 |
| 2nd..10th public notebooks | 0.415 … 0.386 |

> **The 0.588 configuration is not public.** No public notebook exceeds 0.43, so a
> >0.588 submission has to be built, not copied. What *is* public gives us the
> whole architecture plus the per-sample-game scripted solvers.

## Architecture of the best public stack (0.429)

1. **Model server**: Qwen3.8-Flash-Next (125B MoE / 6B active, W4A16 AutoRound) on
   the Pennyroyal SGLang fork with an MTP drafter and a prebuilt SM120 kernel cache
   (`ozertuu/gga-sglang-cache-builder`). Greedy, context 64k, ~6.5 min startup.
2. **Two tiers**: a slow *coach* (planner, one background request at a time,
   ~15 s cadence, stateful 64k conversation, replies `SCREEN/SCORE/LEARNED/PLAN/MODE/ACT/CODE`)
   and a fast *actor* (~0.25 s slot, one screenshot → one line of a compact command
   language → compiled to a timed `sequence` program).
3. **Python controllers**: the coach may write `control(s)` code that runs at every
   200 ms grid point between model replies (closed-loop play for shooters/racers).
4. **Turns mode** for grid/turn-based games: the coach's ACT is played once, the
   actor stays silent until the screen settles.
5. **Determinism aids**: program commit window (1.5 s), right-command input
   attribution, game-area crop, 0-999 magenta overlay grid, unstick probes,
   loop/frozen-screen detection.
6. **Sample-game solvers**: hand-written pixel solvers for the 4 sample games,
   each ≈1.0 locally, routed by `obs.info['game_id']`.

## Repository layout

| path | what |
| --- | --- |
| `entries/` | the **top-10 public code entries** downloaded with the Kaggle API: notebook source, output bundles, run logs, and per-cell dumps (`entries/<n>/cells/`) |
| `REPORT_ENTRIES.md` | generated analysis of those entries |
| `patches/<variant>.py` | declarative notebook patches (`apply(cells, kinds)` + `SELFTEST`/`FORBID` guards) |
| `kernels/<variant>/` | built Kaggle kernel (notebook + metadata) |
| `requests/<variant>.json` | push-triggered run request (`variant`, `submit`, `wait_minutes`, ...) |
| `scripts/kaggle_hpa.py` | build / push / status / submit / submissions, with GPU-session-quota retry |
| `scripts/fetch_top_entries.py` | downloads the top-N public entries |
| `scripts/gga_analytics.py` | CPU analytics kernel: dumps `gga/protocol.py`, `games.json`, harness files, a local sample-game run, and the placeholder `submission.parquet` schema |
| `reports/` | every run log, kernel status, submission log and leaderboard snapshot the workflows produce |

## Running it

```bash
# one-off: download the entries and analyse them
gh workflow run fetch_entries.yml -f top=10
gh workflow run analyze_entries.yml

# build + push + submit a variant (push a request file, dispatch is unreliable here)
echo '{"variant":"v1","submit":true,"wait_minutes":200}' > requests/v1.json
git add requests/v1.json && git commit -m "run v1" && git push
```

## Known constraints

* **GPU session quota**: the Kaggle account allows 2 concurrent GPU notebook
  sessions; pushes are refused with *"Maximum batch GPU session count of 2 reached"*
  while they are busy. `scripts/kaggle_hpa.py push` retries with backoff.
* **Score latency**: a competition submission is rerun by Kaggle over all 32 games
  and appears on the LB after ~6 h.
* **Dispatch registration** of new workflow files in this repo is flaky; push-based
  request files are used instead.
