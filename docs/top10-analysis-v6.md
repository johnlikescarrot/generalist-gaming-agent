# Top-10 delta analysis, second pass (2026-12-10) — what v6 adds

Second-pass analysis of the downloaded top-10 corpus (`top10/` — 10/10 notebooks,
metadata, outputs and logs — refreshed by the Actions runs
`collect-kaggle-top-entries` + `refresh-top10` on this branch), focused on the three
entries the first pass left "pending re-download analysis": **#4 dosjannazirbayev
(0.401)**, **#5 flexonafft (0.392)** and **#6 kindasomethin stateful (0.388)**.
This pass produced `submissions/v6-complete/` (built by `scripts/build_v6_complete.py`).

## What has since scored (competition submissions, 2026-12-08 batch)

| submission | description | public score |
|---|---|---:|
| `59568506` | "GGA variant" | **0.403** |
| `59555397` | probe: public `ozertuu/gga-agent-0-429` kernel | **0.369** |
| `59556479` | s10 v2: opener/restart guard + 0.429 stack | **0.321** |

Two facts that change how to evaluate every candidate:

1. **Rerun variance is much larger than the documented 0.001-0.01.** The probe
   submission runs the *same public notebook* that holds the 0.429 Code-tab badge and
   scored **0.369**; s10 v2 (0.429 stack + guards) scored **0.321**. One submission
   cannot separate a bad idea from a bad 32-game draw; candidates must be judged on
   mechanism evidence (trace-backed deltas), not on one number.
2. **Guard-only edits can hurt badly.** s10 v2's opener/restart guards cost ~0.05+
   against the expected 0.429. Every v6 hunk is therefore either a *contract bug fix*
   (drag), a *timing fix* measured in #4's traces (tap gap, live-bail), or a
   *strictly-gated prompt/budget* change (death-learned, adaptive think).

## Entry #4 dosjannazirbayev/notebook47bfca4f36 (0.401) — the V34 feature map

The richest entry (6,397 code lines + `game-trace.json`: 62 act + 137 ctl decisions on
asteroid_capitalist, A/B-driven across 11 genres). It exposes eight `V34_*` flags:

| flag | what it does | status in our lineage |
|---|---|---|
| `V34_DRAG_FIX` | **native GGA drag contract `(x, y, x2, y2)`**, drag commit window `min(2500, dist/20*55+150)` ms, distance-scaled drag segments (6-16), `scroll(dy=0)` no-op drop | scroll guard in v4; **contract fix + commit + segments only in v6** |
| `V34_TURNS_V3` | anim-safe tap spacing 140 ms in turns, hard live bailout (`active >= 0.015`), half-token turn images, safe kb turns | **tap gap + live-bail in v6** (settle values deliberately not copied, see below) |
| `V34_ADAPTIVE_THINK` | `COACH_THINK_FAST=1300` on routine turns / healthy controller states, full 2000 only when deep-live | **in v6** |
| `V34_SCORE_STAGNATION` | strict numeric SCORE parser, peak memory, 45 s stagnation warning | in v4 |
| `V34_CYCLE_LOOP` | period-2/3 screen and alternating-command cycle detection | in v4 |
| `V34_FAST_START` | static opening check + strict StartStep cap | cap in v4 (`PROBE_OPEN_S`) |
| `V34_COACH_CACHE_FB` | structured fallback that preserves the conversation prefix cache | not ported (fallback-path only, high blast radius) |
| `V34_CTL_V2` | motion mask, moving-colour palette, 3-frame `trial()` | `ctl_trial` already landed in the 0.429 base |

### The drag-contract bug (why this is hunk #1)

The 0.429 base compiles `drag x1 y1 x2 y2` into `Action('drag', ...)` **only** when the
game's tool schema lists `{'x1','y1','x2','y2'}`. Games that expose the native contract
`{'x','y','x2','y2'}` (or an unlisted schema) fall through and the drag is **dropped
silently** — the model thinks it dragged and nothing happened. #4's fix answers the
native contract first (with a commit window sized to drag distance) and keeps the
legacy shape as fallback. Any hidden drag/swap/slide game currently scores 0 on its
core mechanic with every 0.429-lineage notebook, ours included. v6 ports the fix
verbatim (guarded by `V5_DRAG_FIX`).

## Entry #5 flexonafft (0.392) and #6 kindasomethin stateful (0.388)

* **#5** (turn-based mouse play, board settle, failure lessons; its author reports
  0.343 -> 0.392 from "turn-live" behavior) is the source of the **V43 live-frame
  handoff** already ported in `submissions/v5-guards/`. Its "wait for the board to
  settle, but hand back to the fast actor while it moves" idea is exactly the v6
  **live-bail** rule on the request side: never sit in a still-wait while the screen
  moves on its own.
* **#6** is #2 (0.415) minus turn-mode plus per-game journal state; its deltas are
  subsumed by the 0.429 base + v5 reflection. Nothing new to port.
* **#7 goodpjw2008** flags (`OURS_*`) were measured **net negative** on the older base
  (-0.041 vs #1). v5-synthesis ported a guarded subset anyway (stall B7, reflection,
  ctl resume). v6 adds nothing further from #7.

## v6 design (`submissions/v6-complete/`)

v6 = **v5-synthesis** (v4 guards + v5 reflection/stall/turn guards) **+ five hunks**,
all additive and flag-guarded:

1. `V5_DRAG_FIX` — native drag contract + drag commit window + 6-16 scaled segments.
2. `V5_TAP_GAP` — 140 ms anim-safe tap spacing for turn moves (40 ms elsewhere).
3. `V5_LIVE_BAIL` — turns: re-ask the coach while the screen is still moving.
4. `V5_ADAPTIVE_THINK` / `COACH_THINK_FAST=1300` — shorter coach think budget on
   routine turns and healthy-controller stretches (`budget` slot of
   `FlashNextBackend.generate`, which the base accepts but ignored).
5. `V5_DEATH_LEARNED` / `DEATH_RE` — when the coach's SCREEN note names a
   game-over/retry screen, request the one concrete change to apply on the restart.

Deliberately **not** copied from #4: its faster turn settle (0.6/2.5 vs our 1.2/4.0) —
v5-synthesis moved the other way on #2/#5 evidence and rerun noise can't adjudicate;
`V34_COACH_CACHE_FB` — fallback-path rewrite with wide blast radius.

## How to read the next scores

With variance of ±0.03-0.06 per run and 5 submissions/day, compare **mechanisms**:
v6 fixes a dropped-input bug (drag), two turn-timing losses, and adds two gated
prompts. If v6 lands anywhere near 0.40+ it confirms the synthesis route; the >0.588
target still needs a fundamentally stronger unseen-game policy than any public
notebook offers. Submission status and PR order stay in `SUBMISSIONS.md`/`registry.md`.
