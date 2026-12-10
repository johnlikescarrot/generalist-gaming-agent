# Study of the ten score-descending Code-tab entries

Snapshot 2026-12-10. Source, metadata, outputs and logs for all ten entries are
committed under `top10/` (10/10 complete, `top10/COMPLETENESS.md`), with the code
cells flattened to plain Python under `analysis/extracted/*/code.py`. The
competition harness itself (scoring, game registry, protocol, the four sample
games' web builds) is in `top10/_competition_data_text/`.

## 1. The entries

| # | entry | public | cells | agent lines | what it actually is |
|---:|---|---:|---:|---:|---|
| 1 | `ozertuu/gga-agent-0-429` | 0.429 | 21 code | 2214 | Turn Mode v2 + controller trial/lead + fast SM120 cache + `TURN_LIVE_FRAMES` |
| 2 | `kindasomethin/…0-415…turn-mode` | 0.415 | 21 | 2088 | same stack, 64k coach context, audited opening probes |
| 3 | `shoryakumarmishra/…0-399-credited…` | 0.410 | 21 | 2088 | republish of 2 with credit changes |
| 4 | `dosjannazirbayev/notebook47bfca4f36` | 0.401 | 22 | 2706 | v34: 11-genre A/B - adaptive coach tokens, controller v2 + skills, turns v3, drag fix, start fix, score parser, cycle detector |
| 5 | `flexonafft/qwen-you-have-10-minutes-gga` | 0.392 | 17 | 2119 | turn-mode focus, "wait for the board to settle" |
| 6 | `kindasomethin/…0-388…stateful…` | 0.388 | 21 | 2028 | the stateful coach predecessor |
| 7 | `goodpjw2008/…noise-a-b…` | 0.388 | 22 | 2405 | A/B harness: scores 0.324-0.388 over variants, mean 0.365 |
| 8 | `ozertuu/gga-sglang-cache-builder` | 0.429 | 21 | 2320 | **the base used here**: entry 1 + `TURN_LIVE_FRAMES` guard + 4-aspect warmup |
| 9 | `areebbb/…ignore-its-coach` | 0.387 | 22 | 2214 | guards on reusing stale coach advice (6 controlled cases) |
| 10 | `dennis6886/…actor-and-background-coach` | 0.386 | 23 | 2295 | 4-live-frame handoff to the fast actor |

## 2. One architecture, ten forks

Every entry is the same 34-cell notebook: config -> launch SGLang in a background
subprocess -> model backends -> background coach -> `o1_*` perception/action
modules written with `%%writefile` -> five scripted sample-game solvers ->
`GGAInferenceServer().run()`.

Shared, and therefore not a source of differentiation:

* **Model** Qwen3.8-Flash-Next W4A16 AutoRound + the albucino MTP drafter, served
  by SGLang from the `dfranzen/pennyroyal-v253` wheelhouse, RTX Pro 6000,
  internet off, `SERVE_AT_S` 13-14 min.
* **Two-tier policy**: a *coach* (background thread, stateful conversation,
  2000 reasoning tokens) that writes `SCREEN/SCORE/LEARNED/REFLECT?/PLAN/MODE/ACT/CODE`
  and a *actor* (~56 output tokens, greedy, newline stop) that emits one line of
  a compact command language compiled to a `sequence`.
* **`MODE: live|turns`**: turns mode executes only the coach's ACT, once;
  live mode lets the actor follow the PLAN several times a second.
* **5 Hz controller**: the coach may emit `def control(s)` Python that runs on
  every 0.2 s grid point between model replies (`CtlState`: `s.find`, `s.moving`,
  `s.me`, `s.nearest`, `s.mem`, `s.t`, `math`, `random`).
* **Timing correctness**: `ACT_SECONDS` padding, `lat_est`, effects credited to
  the *previous* program, `COMMIT_MAX_S=1.5` commit window, `BIG_CHANGE=0.22`,
  `FROZEN_EPS=0.004`.
* **Perception**: game-area crop, 0-999 grid overlay, screen-key hashing, no-op
  memory per screen.

## 3. What the study found

### 3.1 The public scores are dominated by the four sample games

`gga/scoring.py` normalizes per game as `(raw - floor) / (reference - floor)`,
clamped, and averages **unweighted** over all games. `games.json` lists only the
four published games (asteroid_capitalist, blarglike, cavebots, off_line) - the
other 28 are hidden. Both the public and the private leaderboard average 16
games, so the four solvable sample games appear in both halves; hand-written
solvers for them lift both. Every entry ships such solvers, and their content is
byte-identical across all ten, so it is not a differentiator.

### 3.2 The 0.429 base ships a prompt its own code cannot honour

This is the one finding that changes what a candidate should do.

`CTL_COACH` (the base's controller prompt, identical in entries 1, 2, 3, 6, 8, 9,
10) tells the coach:

> `s.lead(blob, 0.2) -> predicted (x, y) ahead of moving blob`
> "Take colours from COLOURS (approximate: tol 30-60)"

but the base's `CtlState` defines only:

```
find, moving, me, nearest, dist, mem, t, _cache, _tracker, _xy
```

There is no `lead`, no colour-by-name finder, and `CtlTracker` has no velocity
estimate (`vel_of`). A coach that follows the prompt gets `AttributeError`; the
controller is rejected (`ctl_note = 'your last controller was rejected: ...'`),
and the agent falls back to the actor loop at ~0.4 s per decision. On a
shooter/dodging/racing game that is roughly blind play, and on the hidden games
there is no solver to fall back on.

The donor (entry 4, v34) implements exactly that surface (`color`, `vel`, `lead`,
`steer`, `dodge`, `rot_steer`, `box`, `row_x`, `grid`, `bfs`, `vel_of`) and
reports it as a measured win across 11 genres. It scored 0.401 because it also
carried changes that did not (menu-path cap, prompt rewrite, adaptive coach
tokens).

### 3.3 What the other deltas are worth

| delta | entry | verdict |
|---|---|---|
| `TURN_LIVE_FRAMES=3` auto-exit from turns mode | 8 | adopted by the base already |
| 64k coach context, trim at 44k | 2 | part of the 0.415 line; the base already trims |
| Stale-advice guards | 9 | conservative; no measured gain reported by its author |
| `V34_FAST_START` menu cap | 4 | donor scored below the base with it |
| Prompt rewrite (`REFLECT`, `_TB_TIP`) | 4 | global variable, not isolated |
| Adaptive `COACH_THINK_FAST` | 4 | claimed to remove 32 s blowups; unverified independently |

## 4. Consequence for the candidate

`submissions/synth-v1` = base (0.429) + the donor's `CtlState` surface, merged
dependency-closed (+262 lines, 0 removed). See `submissions/synth-v1/CHANGES.md`
for the unit table and `scripts/{build,verify,test}_synth*.py` for the
reproducible build and the two gates.

## 5. Honesty about the target

The leaderboard leader is **0.588** (Daniel Franzen, 2026-12-10). Our measured
submissions are 0.403 (best), 0.369, 0.321. Public scores move by 0.001-0.01
between reruns of the *same* version, and the private half is 16 unseen games
with no per-game feedback available. A verified single-lineage delta of this kind
cannot be assumed to reach 0.588; the honest expectation is a shift within the
0.38-0.45 band, and the score is only known ~6 h after the run completes.
