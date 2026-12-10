# synth-v1 — change set

**Base:** `ozertuu/gga-agent-0-429` (public **0.429**, highest-scoring public notebook in the
tracked refresh). Built as a copy of that notebook with a provenance banner and the additions below.

**Donor:** `dosjannazirbayev/notebook47bfca4f36` (v34, public **0.401**).

## Why this change

The base's coach prompt (`CTL_COACH`) already tells the coach to write a `control(s)`
controller that uses:

| prompt line | base support |
|---|---|
| `s.find((r,g,b), tol)` | present |
| `s.moving()` | present |
| `s.me()` | present |
| `s.nearest(blobs, x, y)` | present |
| `s.lead(blob, 0.2)` -> **predicted (x, y)** | **absent in the base** (`CtlState` has no `lead`) |
| "Take colours from COLOURS (approximate: tol 30-60)" | base finds colours only through `s.find(rgb)` |

So a coach that follows the base's own controller instructions gets an `AttributeError`
the moment it calls `s.lead`, the controller is rejected, and the game falls back to the
~0.4 s actor loop — which on a shooter/dodging/racing game is roughly blind play. That is
exactly the failure mode that costs points on the 16 **hidden** games (the private score),
where no hand-written solver exists.

The donor implements the missing surface. This notebook merges it **dependency-closed**.

## Exact merged units (verbatim from the donor, 262 added lines, 0 removed)

Module level, inserted before `def ctl_still`:

| unit | purpose |
|---|---|
| `ctl_color_mask(img, name)` | vectorised hue/saturation mask — finds `red/orange/yellow/green/cyan/blue/purple/pink/white/gray/black` without confusing grey with a colour |

`CtlTracker`, appended at the end of the class body:

| unit | purpose |
|---|---|
| `vel_of(x, y, rgb)` | velocity of the nearest live track — the base tracker has no velocity estimate |

`CtlState`, appended at the end of the class body:

| unit | purpose |
|---|---|
| `color(name, min_n)` | `s.color('red')` — the colour finder the prompt advertises |
| `vel(b)` | `(vx, vy)` in 0-999 grid units/s |
| `lead(target, shooter, speed)` | interception point — the documented `s.lead` |
| `steer(src, dst, keys, dead)` | movement-key string toward a target (`'a+w'`, `''`) |
| `dodge(hazards, p, r, keys, margin)` | repulsive keys away from hazards **and screen walls** (the "pinned in a corner" failure the prompt warns about) |
| `rot_steer(pos, heading, target, …)` | rotate-then-accelerate steering for top-down racers |
| `box`, `row_x`, `grid` | ROI cropping / row scanning / coarse grid sampling of the game area |
| `bfs(walkable, start, goal)` | 4-neighbour shortest path on a <=64x64 walkability grid (turn-based genres) |
| `_kset(keys)` | key-set selector, added as `@staticmethod` because its first parameter is not `self` |

Module level, inserted before `def _clamp`:

| unit | purpose |
|---|---|
| `_SCORE_KW_RE`, `_SCORE_DOLLAR_RE`, `_SCORE_LEAD_RE`, `_SCORE_NOISE_RE`, `_parse_score_num` | strict numeric score parsing (`$1,250` -> 1250.0, `Floor: 300` and `Hole 1 of 10` rejected) — the building block for noticing a run that has stopped scoring |

## Deliberately **not** merged

* The donor's prompt rewrites (`REFLECT` field, `_TB_TIP` phrasing) — prompts are the
  measured-best part of the base and a prompt change is a global variable.
* The donor's SGLang/backend changes (`_think_plan` signature, adaptive `COACH_THINK_FAST`,
  warmup set) — the base's backend is the one that produced 0.429.
* `V34_FAST_START` (menu/start-probing cap) and the donor's `StartStepAgent` changes — the
  donor scored 0.401 with them.
* Any change to the four practice-game solvers: they are byte-identical, so no part of a
  score difference can come from public-only specialists.

## Verification (run in CI before push)

```
scripts/verify_synth.py  -> 22 code cells parse; all 2461 base agent lines present in order
scripts/test_synth_features.py -> 22/22 merged-feature checks pass on a synthetic frame
```

`test_synth_features.py` instantiates the real `CtlState`/`CtlTracker` from the notebook with
only `gga.protocol` stubbed, then calls every merged skill (`s.color('red')`, `s.lead`,
`s.steer`, `s.dodge`, `s.rot_steer`, `s.box`, `s.row_x`, `s.grid`, `s.bfs`, `s.vel_of`,
`_parse_score_num`) and fails the build on any exception. A previous iteration of this
builder shipped a misplaced `_kset` and undefined `_SCORE_*` constants; both were caught by
these checks and are the reason they exist.
