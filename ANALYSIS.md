# Analysis of the top public entries (source-level)

Snapshot: 2026-12-08. Public leaderboard #1 is **0.588** (Daniel Franzen); the best *public
notebook* is **0.429** (`ozertuu/gga-agent-0-429`). Full sources of entries 1 and 2 are committed
verbatim under `snapshots/top10-*/` (the remaining eight were fetched by other runs of this repo;
see `top10/`, `snapshots/` and `collection/`).

## The one architecture everyone uses

All top entries are the same stack, forked repeatedly:

1. **Model** Qwen3.8-Flash-Next (125B MoE, ~6B active) served by SGLang from a Pennyroyal v2.5.3
   wheelhouse (CPython 3.12, so the notebook runs a second interpreter for the server), with the
   albucino MTP drafter for ~2-3x decode. Pinned inputs, from the kernel metadata:
   `dfranzen/intel-qwen3.8-flash-next-w4a16-autoround`, `dfranzen/albucino-qwen3-8-flash-next-drafter`,
   dataset `dfranzen/pennyroyal-v253`, kernel source `ozertuu/gga-sglang-cache-builder`
   (prebuilt SGLang + SM120 cache, ~6.5 min startup), `NvidiaRtxPro6000`, internet off.
2. **Two-tier policy.** A *coach* (background thread, ~64k context, 2000 reasoning tokens,
   stateful per-game conversation with trims at 44k tokens) writes notes/plans; an *actor* (one
   image, ~56 output tokens, greedy, newline stop) emits one line of a compact command language
   per decision, compiled to a `sequence`. The coach's own ACT line is not executed.
3. **5 Hz controller.** The coach can emit Python (`ctl_*` helpers: `ctl_view`, `ctl_blobs`,
   `ctl_scene_shift`, `ctl_palette`, motion masks, trial + rollback) that runs between model
   replies so the game does not idle during a coach call.
4. **Timing correctness.** `ACT_SECONDS=0.25` reply padding, `lat_est` tracking of the reply→effect
   delay, effect credited to the *previous* program (off-by-one fix), `COMMIT_MAX_S=1.5` program
   commit window with `skip` replies while a timed program plays out, `BIG_CHANGE=0.22` scene-change
   replanning, `FROZEN_EPS=0.004` freeze detection.
5. **Perception.** Game-area crop (`content_box`, `CROP_MIN_CUT`), 0-999 axis grid overlay,
   screen-key hashing, a "no-op" memory of inputs that changed nothing on a given screen.
6. **Guard-rails.** `UNSTICK_AFTER=6` frozen replies before scripted probes (`UNSTICK` list of
   clicks/taps), turn-mode settle windows (`TURN_SETTLE_S=0.8`, `TURN_SETTLE_MAX_S=3.0`,
   `TURN_QUIET_S=3.0`), staleness guards on coach advice (`COACH_STALE_S=75`), refusal tracking
   with a fallback from `sequence` to single tools after 3 refusals.
7. **Sample games.** Hand-written pixel solvers for the four known games
   (`asteroid_capitalist`, `blarglike`, `cavebots`, `off_line`), routed by `game_id`/brief prefix.

Consequence: the public half of the leaderboard (which includes the four solvable sample games)
is largely saturated, and the differences among 0.38-0.43 entries are the engineering fixes above,
not different algorithms. Any change that only helps the sample games is worthless on the private
half.

## Where the remaining headroom is

* **Hidden-game adaptivity** — the 28 unseen games are the private score. The universal levers are
  (a) not wasting model/coach calls on screens that cannot change, (b) faster menu handling,
  (c) better restart detection after game over (a dead game scores 0 for the remaining minutes).
* **Startup budget** — 15 minutes, of which the model server takes ~6.5 min with the prebuilt cache.
  Anything that shortens it buys play time in game 1.
* **Decision budget** — 90 s per decision is far above the ~0.3-2 s the stack needs; the real risk is
  a dead model server, which the manager handles by relaunching twice and by scripted probes.

## What this repository does about it

* `submissions/baseline-v1/` — the 0.429 notebook **verbatim** plus its pinned environment
  (`kernel-metadata.json`), so a scored baseline exists before any change is claimed.
* `submissions/v3-unstick/` — the first candidate: three additive hunks that throttle actor/coach
  work on a screen that has stopped moving (probe every 8 s of game time, never a full stop).
  Verified by diff (one code cell) and by parsing every cell.
* `notebook/agent.py` — an independent, model-free exploration policy (frame-delta reward + UCB
  macros). It is cheap and never late, but it cannot read the brief as well as a VLM; it is kept as
  a fallback/ablation, not as the main line.

## Open blockers (recorded, not hidden)

* The Kaggle account (`sonnguyen10`) may hold only **2 concurrent batch GPU sessions**; while both
  are busy, `kernels push` fails with `Maximum batch GPU session count of 2 reached` (and the CLI
  still exits 0). The publisher now waits for a slot instead of failing.
* The API token is shared with other automation, and Kaggle answers **429** when several callers
  poll at once; every call in `scripts/` is paced and backs off.
* A submission scores only ~6 h after it is created (32 games x 10 min + queue), so scores trail the
  work by most of a day. Quota: 5/day (1 used at the time of writing, probe submission 59555397).
