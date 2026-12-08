# Top-10 code entries: analysis and the v3 design

All ten entries named on the competition's score-descending code page were downloaded through GitHub
Actions (`scripts/harvest.py`, artifact + committed corpus in `entries_top/`): notebook source, kernel
metadata, kernel outputs (the agent files the notebook wrote at run time, logs, traces) and the
competition's own protocol/scoring data (`competition/`). Nothing downloaded from Kaggle is executed;
`analysis/` holds only diffs computed by us.

Snapshot: 2026-12-08. Live account state at that time: leaderboard #1 = **0.588** (Daniel Franzen),
public best open notebook = **0.429**.

## 1. The entries are one lineage, not ten designs

| # | Entry | Public best | Relationship to the 0.429 backbone |
|---:|---|---:|---|
| 1 | `ozertuu/gga-agent-0-429` | 0.429 | the backbone itself (what we build on) |
| 2 | `kindasomethin/gga-0-415-…-turn-mode` | 0.415 | same cells; removes `lead`, `ctl_trial`, `ctl_motion_mask`, sets `FULL_COMMIT=False` |
| 3 | `shoryakumarmishra/gga-rebuild-0-399-…` | 0.410 | byte-identical policy to #2 |
| 4 | `dosjannazirbayev/notebook47bfca4f36` | 0.401 | #2 + REFLECT field, stall recovery, start-step cap, score parser |
| 5 | `flexonafft/qwen-you-have-10-minutes-gga` | 0.392 | #4 + `turn_live_frames` adaptive turn release + prompt trimming |
| 6 | `kindasomethin/gga-0-388-stateful-…` | 0.388 | #2 without turn-settle tuning |
| 7 | `goodpjw2008/gga-coach-agent-fixes-noise` | 0.388 | #2 + REFLECT, controller auto-resume, stall frame, start cap |
| 8 | `ozertuu/gga-sglang-cache-builder` | 0.387 | the prebuilt SGLang+SM120 cache we already depend on |
| 9 | `areebbb/gga-0-387-when-should-an-agent-ignore-its-coach` | 0.387 | a *leaner* controller VM: fenced-reply recovery, no speculative helpers |
| 10 | `dennis6886/gga-agent-qwen-actor-and-background-coach` | 0.386 | #1 + `turn_live_frames` turn release (plus a submission-proof cell) |

Line-level diffs (`analysis/entries/`, `entries_top/*/source_cells.json`) reduce the whole public top
ten to **six independent ideas**, all on the same Qwen3.8-Flash-Next / SGLang / Pennyroyal stack:

1. **Adaptive turn release** (#5, #10): while in turn mode, if the screen keeps changing with no input
   we sent, leave turn mode. Turn-based games get single deliberate moves, live games get the 200 ms grid.
2. **Reflection after failure** (#4, #5, #7): a `REFLECT` field ("cause; change") is kept per game and fed
   back to both coach and actor, so a lost run is not repeated blindly.
3. **Stall recovery** (#4, #7): when the screen is frozen or looping, inject a fresh coach `ACT` or an
   earlier frame so the actor can compare before/after instead of guessing from one still.
4. **Controller lifecycle** (#7, #9): auto-resume a controller stopped by a hit flash ("scene change"),
   tolerate a quiet controller for longer, and recover a controller reply whose code arrived fenced
   without a `CODE:` header.
5. **Start-step cap** (#4, #7): the menu probe must not lock the model out — cap tries per menu screen.
6. **Leaner controller VM** (#2, #3, #9): drop `lead`/`ctl_trial`/`ctl_motion_mask`. #9 measures 0.387
   *without* them, #1 measures 0.429 *with* them: within noise, probably neutral.

Everything else (stateful 64k thinking coach, 1-image fast actor, 5 Hz controller VM, game-area crop,
program commit, turn settle, grid overlay, sample-game solvers) is common ancestor code.

## 2. What the scoring actually rewards

From the competition's own scoring module and the host registry (`competition/text/gga/scoring.py`,
`games.json`):

* per game `score = clamp((best_raw - floor) / (reference - floor))`, then **unweighted mean** over games;
* `reference` is a human baseline per game; `cavebots` is normalized by episode length, so *surviving*
  is the score; `blarglike` has floor 1;
* the public leaderboard is 16 games including the four public sample games; the private board is the
  other 16 and contains none of them.

Consequence: **the four scripted solvers lift the public board only.** On the private board every game is
an unseen game played by the general path. Any plan that targets >0.588 must improve the general path,
not the solvers.

## 3. Why the general path scores ~0.35–0.43 offline of a human

The backbone's per-reply budget is the binding constraint: `ACT_SECONDS=0.25` with a first-token latency
of roughly 0.3–1.0 s on a 125B MoE with MTP drafting, so a 10-minute episode gets on the order of a few
hundred model decisions, spread over 16 games. The measured notes in #1's header are consistent with
this: scripted solvers reach ~1.0 on sample games, model-driven play on unseen games lands far lower,
and latency alone costs most of the score on real-time games.

## 4. The v3 candidate (`submissions/v3`, built by `scripts/build_v3.py`)

Backbone copied verbatim from the 0.429 notebook; three guarded layers added in one cell after
`QwenAgent`, each wrapped so a failure leaves the 0.429 behaviour exactly as it was:

| Layer | Taken from | Change |
|---|---|---|
| Adaptive turn mode | #5, #10 | grid/turn briefs engage turn mode; a live screen (`turn_live_prev ≥ TURN_LIVE_EPS`) releases it |
| Merge-grid controller | #1's `CTL_COACH` hint ("a controller cycling the keys plays them fast") | a deterministic cycling controller is installed for 2048-like briefs |
| Exploration guard | the documented "hold one direction forever" failure | one line appended to the actor prompt only while the screen has been frozen for ≥8 replies |

Because GPU sessions are capped at two per account and shared with concurrent work, the notebook is
submitted through `scripts/pipeline.py` (push → poll → `competitions submit -k/-v`), which retries while
the cap is full and records the outcome in `out/publish/`.

## 5. Measurement discipline

* Public scores of the same code vary by ~0.01 (competition data page) and the public board includes the
  four sample games, so a public score is only a weak signal for the private one.
* Ranking claim for this fork: **no score is claimed until Kaggle returns one**. Rows are added to
  `SUBMISSIONS.md` only from `out/publish/status.json` / `submitted.json`.
* Attribution: every copied cell keeps its upstream comment; `submissions/v3/NOTICE.md` lists the
  upstream authors.
