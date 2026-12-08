# Analysis of the top public GGA code entries

Snapshot: 2026-12-08. Sources pulled through the Kaggle code API
(`/api/v1/kernels/pull`) from GitHub Actions by `ops/download.py`; per-entry
metadata and flattened notebooks live in `entries/`.

## What the competition actually rewards

From `competition_data/games.json` and the data page:

* 32 games, 10 genres, 10 minutes each, 20 fps, a decision every 200 ms.
* Each game: `score = clamp((value - floor) / (human - floor), 0, 1)`.
* Public LB = mean over 16 games **including the 4 shipped sample games**
  (`asteroid_capitalist`, `blarglike`, `cavebots`, `off_line`).
* Private LB = mean over the other 16 games, **none of which are sample
  games**. Final rank uses the private score.

Two consequences drive every design decision below:

1. Scripted solvers for the four sample games can add up to
   `4 * 1.0 / 16 = +0.25` on the **public** board and **exactly 0** on the
   private board. That is why a public 0.429 can coexist with a much lower
   private score. Chasing the public board by over-fitting the sample games
   is the single most common trap in this competition.
2. The score is an average of per-game scores, most of which are 0 when an
   agent never gets past a title screen. Getting *some* progress in every
   hidden game (menu clearing, "press any key", click Play, start moving) is
   worth much more than perfecting one genre.

## The ten downloaded entries

| # | Entry | Public | Architecture |
|---|-------|--------|--------------|
| 1 | `ozertuu/gga-agent-0-429` | 0.429 | Qwen3.8-Flash-Next (125B MoE) on SGLang + scripted sample solvers + stateful thinking "coach" + fast actor + Python closed-loop controllers |
| 2 | `kindasomethin/gga-0-415-...` | 0.415 | same family, "Turn Mode" variant |
| 3 | `shoryakumarmishra/gga-rebuild-0-399-...` | 0.410 | copy of #2 |
| 4 | `dosjannazirbayev/notebook47bfca4f36` | 0.401 | same family with grid/cache helpers |
| 5 | `flexonafft/qwen-you-have-10-minutes-gga` | 0.392 | Qwen actor + coach, motion/yield logic |
| 6 | `kindasomethin/gga-0-388-...` | 0.388 | earlier stateful coach |
| 7 | `goodpjw2008/gga-coach-agent-fixes-noise-a-b-lb-0-388` | 0.388 | coach fixes + noise A/B |
| 8 | `ozertuu/gga-sglang-cache-builder` | 0.387 | utility notebook: builds the SGLang + SM120 weight cache |
| 9 | `areebbb/gga-0-387-when-should-an-agent-ignore-its-coach` | 0.387 | stale-coach guard |
| 10 | `dennis6886/gga-agent-qwen-actor-and-background-coach` | 0.386 | Qwen actor + background coach |

They are **one architecture with variations**, not ten independent ideas:
all depend on the same external model (`dfranzen/intel-qwen3.8-flash-next-w4a16-autoround`,
plus `dfranzen/albucino-qwen3-8-flash-next-drafter` and the
`dfranzen/pennyroyal-v253` SGLang wheelhouse) and on `ozertuu/gga-sglang-cache-builder`
for a fast start.

### Architecture of the top entry (and therefore of the family)

Cell layout of `entries/01_ozertuu-gga-agent-0-429` (5.7k lines):

1. **Setup** — locate the competition harness (`gga/protocol.py`) and `kit/`
   under `/kaggle/input`, install Playwright from the offline wheelhouse,
   unpack Chromium+debs, start Xvfb, seed RNGs.
2. **Model server** — a separate CPython 3.12 venv from the Pennyroyal
   wheelhouse, SGLang with `CTX=64k`, fp8 KV, Mamba radix cache, MTP
   speculative decoding, CUDA graphs; `launch_flash()` +
   `BackendManager` that polls `/health`, warms up on 1024x640 and 1024x576,
   and relaunches on crash (twice).
3. **Coach conversation** (`CoachConvo`, `FlashNextBackend._converse`) — one
   persistent conversation per game, thinking enabled (`COACH_THINK=2000`),
   trimmed back to the last 3 exchanges past 44k tokens so the SGLang prefix
   cache still hits. Reply format: `SCREEN / SCORE / LEARNED / PLAN / MODE /
   ACT / CODE`.
4. **Controller language** — the coach may emit `CODE:`: a small Python
   `control(s)` function that runs on *every* observation (5 Hz) between
   model replies. `s` exposes `me()`, `find(rgb, tol)`, `moving()`,
   `nearest()`, `lead()`, `dist()`, `mem`, `t`. It is sandboxed by an AST
   whitelist and a line budget, gets a 256 px downscaled view with blobs, and
   hands back to the actor on frozen screens, scene changes, refusals, or
   after 75 s. This is what makes shooters/dodgers/racers playable at 5 Hz
   with a ~1 s model.
5. **Actor** — every step, one image + brief + notes + input/effect log ->
   one line of a compact command language (`click X Y`, `hold KEYS+Mouse X Y`,
   `tap KEY N`, `clicks X Y N`, `scroll`, `drag`, `type`, chained with `;`),
   compiled to a `sequence` action of up to 1.5 s. Padded to fixed wall-time
   slots (`ACT_SECONDS=0.25`) for determinism.
6. **Program commit + input attribution** — a reply only takes effect at the
   next grid point, so the visible change belongs to the *previous* program.
   The agent credits feedback to the right command, and replies `skip` while
   a program's timed part is still running (the "commit window") so multi-step
   programs actually finish.
7. **Perception helpers** — game-area crop (flat-colour page border
   detection), 0-999 axis grid overlay, frame-diff change score, screen
   hashing for loop/no-op detection, scripted `UNSTICK` probes.
8. **Sample-game solvers** — pixel-perfect scripted agents for the four
   shipped games (HUD glyph OCR, map parsing, expectimax over random enemy
   moves, Core-pocket sealing, physics simulation for the shooter).
9. **Serve** — write `/kaggle/working/agent.py`, wait for the model until
   13.5 min (hard 15 min startup budget), then
   `GGAInferenceServer().run()`.

### Measured facts reported by the authors (useful, not verified by us)

* Reply latency dominates real-time score: a perfect scripted `off_line`
  player scores 0.825 at 0 delay, 0.259 at 0.4 s, 0.118 at 1.25 s.
* Bigger model, not faster: Gemma 4 31B 0.091 vs Gemma 4 26B-A4B 0.036.
* A learned "is the game running" classifier failed its 90% bar (0.785).
* "Thinking mode when the game waits for input" failed: 37% of real-time
  games were misclassified.
* Board noise between reruns of the same code: 0.001-0.01. Anything below
  ~0.01 is not a measured improvement; the public board can be moved by
  +-0.25 purely with sample-game solvers.

## Strategy this repository follows

Ranked by expected **private** score per unit of risk:

1. **Never score 0 on a game.** Deterministic multi-modal opening
   (`click centre`, `Space`, `Enter`, arrow keys, WASD, `R`, `Escape`,
   mouse sweep) driven by pixel change feedback, repeated on reloads and
   whenever the screen freezes. Cheap, model-free, and it converts
   "stuck on title screen" games from 0 into something.
2. **Play every game with a fast, deterministic policy between model calls.**
   The `sequence` tool lets one reply cover 1-2 s of game time; a scripted
   probe ladder (hold each direction, tap each key, click a grid) plus the
   model's compact commands keeps inputs flowing while the model thinks.
3. **Use the model where it pays**: reading the brief and the HUD, deciding
   *what* to do (which button starts the game, which key the tutorial wants,
   where the goal is), not per-frame control.
4. **Sample-game solvers as a bonus**: they raise the public board (and thus
   visible progress) but are *excluded* from private-score reasoning. Keep
   them behind the `game_id` dispatch, keep them cheap.
5. **Determinism**: greedy decoding, fixed padding, no thread races, stable
   per-game reset. Repeat submissions of the same code should score the same.

## Constraints that shape the notebook

* Startup < 15 min (installs + model load + `Agent.__init__`).
  A 125B MoE on SGLang needs 6-13 min; a 4B model needs well under 1 min.
* Each decision < 90 s (in practice keep < 1 s; latency is score).
* Internet off; everything must come from the competition dataset, attached
  models/datasets, or Kaggle's preinstalled wheels.
* 9 h max runtime for the rerun: 32 games x 10 min = 5.3 h of game time plus
  startup, so the full episode fits, but there is no room for a second pass.
