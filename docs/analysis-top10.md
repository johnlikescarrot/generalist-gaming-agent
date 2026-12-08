# Top-10 Kaggle code entries — collected and analysed

Source: <https://www.kaggle.com/competitions/generalist-gaming-agent/code?competitionId=165501&sortBy=scoreDescending&excludeNonAccessedDatasources=true>
Collected: 2026-12-08 UTC, via `.github/workflows/gga.yml` (`mode=collect`) running the Kaggle CLI in GitHub Actions.

What was downloaded per entry (see `entries/NN_<owner>__<slug>/`):

| Artifact | Where | Notes |
|---|---|---|
| Notebook source (`.ipynb`) | `entries/*/` | full cells, including `%%writefile` payloads |
| Kernel metadata | `kernel-metadata.json` | datasets, models, kernel sources, docker image, accelerator |
| Run log | `log.txt` | `kaggle kernels logs` output for the latest version |
| Output files | `output/` | small files only; >10 MB pruned with a note in `status.json` |
| Collection status | `status.json` | per-step exit codes, file inventory |

A wider sweep (`--top-n 60`) is also captured in `out/collected_index.json`.

## The ten entries

| # | Notebook | Public | Votes | Cells | Class |
|---:|---|---:|---:|---:|---|
| 1 | `ozertuu/gga-agent-0-429` | 0.429 | 177 | 21 | Qwen coach/actor + scripted solvers, turn mode v2, controller trial/lead, fast cache |
| 2 | `kindasomethin/gga-0-415-thinking-coach-fast-actor-turn-mode` | 0.415 | 84 | 21 | same lineage, C15 coach, 64k coach memory |
| 3 | `shoryakumarmishra/gga-rebuild-0-399-credited-kindasomethin` | 0.410 | 13 | 21 | byte-identical rebuild of #2 |
| 4 | `dosjannazirbayev/notebook47bfca4f36` | 0.401 | 28 | 22 | v34 on the v32 backbone + py312-portable dataset + self-test cell |
| 5 | `flexonafft/qwen-you-have-10-minutes-gga` | 0.392 | 70 | 22 | independent config layer, same agent core |
| 6 | `kindasomethin/gga-0-388-stateful-thinking-coach-fast-actor` | 0.388 | 140 | 21 | earlier coach revision |
| 7 | `goodpjw2008/gga-coach-agent-fixes-noise-a-b-lb-0-388` | 0.388 | 1 | 21 | fork of #6, fixes + noise A/B |
| 8 | `ozertuu/gga-sglang-cache-builder` | 0.387 | 10 | 21 | cache builder + turn-live guard |
| 9 | `areebbb/gga-0-387-when-should-an-agent-ignore-its-coach` | 0.387 | 69 | 22 | fork of #6 + coach-ignore policy + RTX validation fixtures |
| 10 | `dennis6886/gga-agent-qwen-actor-and-background-coach` | 0.386 | 66 | 22 | fast-actor handoff after 4 live frames |

## Architecture (common to all ten)

Every entry is a fork of `nihilisticneuralnet/gga-qwen3-8-flash-next-agent`; character-level similarity to
entry #1 is 0.66–1.00 (mean ≈0.87). The stack is:

1. **Model** — Qwen3.8-Flash-Next (125B MoE, 6B active, W4A16 AutoRound) served by SGLang v2.5.3
   (`dfranzen/pennyroyal-v253` wheelhouse) with the `albucino` MTP drafter for speculative decoding, plus a
   prebuilt SGLang cache kernel (`ozertuu/gga-sglang-cache-builder`).
2. **Two-tier agent**
   - **actor** — every decision point (~0.5 s of game time): screenshot + brief + coach notes + input/effect log →
     one line of a compact command language, compiled into a `sequence` program of 1–2 s.
   - **coach/planner** — in a background thread: at game start, every ~20 s, on stagnation or scene change:
     SCREEN / SCORE / LEARNED / PLAN notes (a persistent world model) plus an immediate action.
3. **Closed-loop controllers** — the coach may emit `CODE:` a small `control(s)` Python function that runs every
   0.2 s between model replies (blob finding by colour/motion, `s.me()`, `s.lead()`, aiming/steering/dodging).
   This is what makes shooters/racers playable at all; it is the single biggest lever in the lineage.
4. **Scripted solvers** — the four public sample games (`asteroid_capitalist`, `blarglike`, `cavebots`,
   `off_line`) are solved by hand-written pixel solvers from `huikang/gga-public-solver`, scoring at or near 1.0.
   Since the public LB is 16 games including the four sample games, these alone are worth a large fixed share.
5. **Guards** — frame-diff feedback per input, no-op memory, loop detection, refusal tracking, scripted unstick.

### What separates the top scores

* **0.429 vs 0.415** — `serve-earlier` timing, kernel warm-up, a `Point/Blob` helper, motion-velocity tracking
  (`update_motion`, `lead`) and a controller dry-run (`ctl_trial`) added on top of C15.
* **0.415 vs 0.388** — bigger coach memory (64k context, trim at 44k) and a game-over frame handed to the coach.
* **0.388 vs 0.360** — the coach writing controllers at all ("thinking coach, fast actor").
* Entries 3, 5, 6 are re-uploads/rebuilds of an earlier revision; their displayed score tracks the *best* version,
  not the latest one, so a fork's headline number is not evidence that its newest code is better.

## Constraints that shape any improvement

* 15-minute startup budget; 90 s per decision; offline notebook (no internet).
* Submission needs an explicit kernel **version**; each version runs only if a GPU session slot is free
  (account-wide cap — pushes fail with *"Maximum batch GPU session count of 2 reached"* while another
  notebook runs).
* Five submissions per day, ~6 h scoring latency, run-to-run noise 0.001–0.01.
* Public LB = 16 games *including* the 4 sample games; private LB = the other 16. Sample-game solvers flatter the
  public score, so public gains from solver tweaks are not evidence of private-LB gains.

## Our derived notebook

`notebooks/gga-v1/` is built reproducibly by `scripts/build_notebook.py` from entry #1 with four patches:

| Patch | Change | Rationale |
|---|---|---|
| `serve-earlier` | `SERVE_AT_S` 13.5 min → 12.0 min | a slow model start must not breach the 15-minute cap |
| `full-commit-off` | `FULL_COMMIT = False` | commit runs skip launching the 125B model: faster iteration, rerun path unchanged |
| `solver-selfcheck` | import every solver module once, print verdict | a broken solver silently costs a whole sample game (half the public LB) |
| `generic-fallback` | unseen-game fallback cycles a probe set when the screen is frozen | upstream holds one key forever after a dead `ArrowRight` hold; frozen screens score 0 |
