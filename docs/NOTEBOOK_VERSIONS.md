# Submission notebook versions (ordered by expected score)

Every version is a **general** agent — no game ids, no per-title branches — because the ranking is decided on
16 hidden games. Only mechanisms with a measured or mechanically clear gain are kept, and each one is small
enough to audit in the diff.

## Version ladder

| # | Version | Base | Change | Expected | Public LB |
|---|---|---|---|---|---|
| 1 | `v3` (in `notebook/gga_submission.ipynb`) | ozertuu `gga-agent-0-429` (best public notebook, 0.429) | **V43 turn-live bailout** + **V34 instant-replay guard** | highest of the ladder | pending |
| 2 | `v2-turnlive` | same | V43 turn-live bailout only: in `MODE: turns`, 4 consecutive live frames after a coach move release the turns hold and hand the game back to the 0.25 s actor (author-measured 0.343 → 0.392 on the same backbone) | close second | pending |
| 3 | `v1-base` | same | none (reference point) | 0.43-0.45 | pending |

Patch 2 (**V34 guard**): the turns-mode "instant replay" re-sent the coach's click on every observation of a turn
game. V34's notes call this a menu hijack that wastes the opening seconds of live games, so the replay is now
capped at 6 per turns session and is skipped entirely while the screen moves on its own or after a live bailout.

## Why this order
* The backbone (Qwen3.8-Flash-Next 125B/6B-active W4A16 + MTP drafter on SGLang + pre-built SM120 cache,
  0.25 s fast actor, background thinking coach, 5 Hz coach-written controllers) is shared by **all ten**
  top public entries; the differences between them are small measured deltas, and the turn-live bailout is
  the largest one on record (matches the pipeline finding that latency/never-idling dominates the metric).
* `SERVE_AT_S` (13.0 vs 13.5 min) is left at the base value: the observed startup is 792 s with ~4 min of
  headroom, and a later serve deadline only matters if the SM120 cache is slower, which it is not.

## Planned next versions (kept only if they score better)
1. `v3-guards`: coach-advice freshness guard (drop advice whose frame changed beyond `TURN_LIVE_EPS`,
   plus the existing `COACH_STALE_S` age check) — protects against acting on stale instructions.
2. `v4-faststart`: cap the opening-screen "start step" so it can never hijack live gameplay after ~10 s
   (menu vs live classification by screen-change rate), from the V34 notes.
3. `v5-cycle`: period-2/3 screen+command cycle detector that forces a different action instead of looping.
4. `v6-ctl2`: richer reflex helpers (`s.dodge`, `s.steer`, `s.rot_steer`, `s.bfs`) so the 5 Hz layer covers
   shooters/racers/pacers better while the coach keeps thinking.

## Submission mechanics
* Codes, datasets and models are all **public** Kaggle inputs (pennyroyal-v253 wheelhouse, the two Qwen models,
  `ozertuu/gga-sglang-cache-builder`), GPU = RTX Pro 6000, internet off, private kernel.
* `ci/campaign.py` publishes a version, waits for the run, then submits the exact version that ran, retrying
  through Kaggle's quotas (2 concurrent batch GPU sessions, 2 pending submissions).
