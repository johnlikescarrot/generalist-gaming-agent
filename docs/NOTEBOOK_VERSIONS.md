# Submission notebook versions (ordered by expected score)

Every version is a **general** agent — no game ids, no per-title branches — because the ranking is decided on
16 hidden games. Candidate ordering reflects test priority, not a promised score: changes are kept small enough
to audit, and only an official Kaggle run can establish whether a candidate helped.

## Version ladder

| # | Version | Base | Change | Expected | Public LB |
|---|---|---|---|---|---|
| 1 | `v4_turn_live_bailout` (generated from `submissions/variants/v4_turn_live_bailout.json`) | ozertuu `gga-agent-0-429` (best public source in the 2026-12-08 snapshot, 0.429) | Isolated V43-style four-frame autonomous-motion handoff after the existing quiet window; counter resets in `_new_game` | **unscored experiment; no gain claimed** | not submitted |
| 2 | `v3` (in `notebook/gga_submission.ipynb`) | same | V43-style turn-live bailout + V34 instant-replay guard | unscored; confounded multi-change candidate | pending in the 2026-12-08 local snapshot |
| 3 | `v2-turnlive` | same | turn-live bailout only; the cited 0.343 → 0.392 is not an isolated, reproducible A/B test on this baseline | unscored in this repository | pending in the 2026-12-08 local snapshot |
| 4 | `v1-base` | same | none (reference point) | 0.429 source score is not an account-specific run | baseline only |

Patch 2 (**V34 guard**): the turns-mode "instant replay" re-sent the coach's click on every observation of a turn
game. V34's notes call this a menu hijack that wastes the opening seconds of live games, so the replay is now
capped at 6 per turns session and is skipped entirely while the screen moves on its own or after a live bailout.

The v4 hypothesis is informed by the public top-10 corpus in `top10/`. Entry #10 describes a four-observation
handoff, and entry #5 contains a related turn-live mechanism; their public scores include other changes and do
not validate the isolated patch on the 0.429 baseline. The generated v4 notebook is in
`submissions/v4_turn_live_bailout/`; it has not been run or scored on Kaggle.

## Why this order
* V4 is the only reviewed one-variable candidate here that is both based on the top public notebook and
  explicitly guarded against leaking its frame counter across games. It is first to test, **not** an expected
  score win. The top-10 code-cell comparison shows a shared model/server lineage, not ten independently
  validated policy gains.
* The 0.588 target is still unverified; v1/v2/v3 pending labels are historical local snapshots, not live Kaggle
  status. A score must be fetched from Kaggle and tied to the exact submitted notebook hash before promotion.

## Planned next versions (kept only if they score better)
1. `v5-guards`: coach-advice freshness guard (drop advice whose frame changed beyond `TURN_LIVE_EPS`,
   plus the existing `COACH_STALE_S` age check) — protects against acting on stale instructions.
2. `v6-faststart`: cap the opening-screen "start step" so it can never hijack live gameplay after ~10 s
   (menu vs live classification by screen-change rate), from the V34 notes.
3. `v7-cycle`: period-2/3 screen+command cycle detector that forces a different action instead of looping.
4. `v8-ctl2`: richer reflex helpers (`s.dodge`, `s.steer`, `s.rot_steer`, `s.bfs`) so the 5 Hz layer covers
   shooters/racers/pacers better while the coach keeps thinking.

## Submission mechanics
* Codes, datasets and models are all **public** Kaggle inputs (pennyroyal-v253 wheelhouse, the two Qwen models,
  `ozertuu/gga-sglang-cache-builder`), GPU = RTX Pro 6000, internet off, private kernel.
* `ci/campaign.py` publishes a version, waits for the run, then submits the exact version that ran, retrying
  through Kaggle's quotas (2 concurrent batch GPU sessions, 2 pending submissions).
