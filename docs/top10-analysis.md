# Top-10 analysis: Generalist Gaming Agent (competition 165501)

Snapshot: 2026-12-08 UTC. Sources are the ten score-sorted public Code entries
(downloaded into `research/top10/`, 9 of 10 successful) plus the competition
harness itself (`research/harness/harness/`).

---

## 0. The game we are actually playing

From the harness (`gga/protocol.py`, `games.json`, competition data page):

| Fact | Value | Consequence for design |
|---|---|---|
| Games | 32, across 10 genres, 10 min game time each | one submission plays ~5.3 GPU-hours of game |
| Frame rate / decision grid | 20 fps, a decision point every 4 frames (200 ms) | a reply lands at the *next* grid point |
| Decision deadline | 90 s per decision, else the game ends at its best score | never block |
| Startup budget | 15 min wall clock for everything before `server.run()` | model server must boot inside 13–14 min |
| Leaderboard | public = 16 games **including the 4 sample games**; private = the other 16 | sample-game solvers are public-board-only gain |
| Scoring | per game, `clamp((value − floor)/(human − floor))`, then unweighted mean | one dead game costs 1/32 = 0.031 |
| Run-to-run noise | 0.001–0.01 on a re-submission | never trust a single read |
| Action space | 11 tools, universal keyboard+pointer, viewport-bounded | no per-game code needed |

The most important sentence on the data page:

> **A perfect scripted off_line player with every action delayed after its frame:
> local 0.825 at 0 s, 0.259 at 0.4 s, 0.118 at 1.25 s.**

Latency is the dominant term. The whole architecture below is a latency
management strategy, not a "which model" question.

---

## 1. The ten entries are one lineage, not ten designs

Byte-level comparison of the extracted code cells
(`analysis/extracted/*/code.py`) shows:

| Pair | Difference |
|---|---|
| #2 vs #3 | **byte-identical** body (271,154 chars); only the title/header markdown differs. #3 is a re-upload that scored 0.410 vs #2's 0.415 — that 0.005 is pure noise |
| #2 vs #1 | 330 changed lines, of which **4 are knob values**; the rest is comments, a `_make_point` helper, `ctl_motion_mask` (a numpy micro-opt), a `lead()` method, and `threads=3→8` + a second warmup shape |
| #6 vs #2 | 81 changed lines, **4 knob values**: `TURN_SETTLE_S` 0.8→1.2, `TURN_SETTLE_MAX_S` 3.0→4.0, plus new `TURN_QUIET_S`/`TURN_LIVE_EPS` |
| #5 | ~30 cells instead of 34, 1,866 chars of markdown instead of 10k: the same agent with the diary removed |

So the lineage is:

```
dfranzen: Qwen3.8-Flash-Next 125B-A6B W4A16 AutoRound + Pennyroyal v2.5.3 SGLang fork
          + albucino MTP drafter        (the serving stack, from ARG-AGI-3 m2)
  └─ nihilisticneuralnet: planner/actor over that server
       └─ lightningv08: background coach thread (+0.008 reported)
            └─ huikang: 4 scripted sample-game pixel solvers (+0.031 measured, public only)
                 └─ kozykappa: 0.327 v2 stack — game-area crop, 1.5 s program commit,
                    off-by-one input-attribution fix, ACT_SECONDS 0.25
                      └─ kindasomethin: 0.388 → 0.415 — stateful 64k coach, turn mode v2
                           └─ ozertuu: 0.429 — ctl_trial/lead, motion mask, cache builder
```

**Nothing in the top ten is a different idea.** Every point above 0.386 came from
tuning one of six mechanisms. That is the search space.

---

## 2. The six mechanisms that actually move the number

### 2.1 The two-tier split: slow coach, fast actor

```
step(obs, tools):
  ├── background thread: coach (Qwen 125B, ~2.5 s, 2000 thinking tokens)
  │      writes: SCREEN / SCORE / LEARNED / PLAN / MODE / ACT / CODE
  ├── every step, immediately: actor (same server, 1 image, ~0.25 s slot)
  │      picks one of the coach's ≤12 options, or acts on its own
  └── every 0.2 s: optional Python controller the coach wrote (CODE: block)
```

`step()` **never waits for the coach**. Until the first coach reply the actor
plays `default_options(controls)` built from the brief's control text.

Knobs (values across the top 10 are otherwise identical):

| Knob | Value | Meaning |
|---|---|---|
| `ACT_SECONDS` / actor slot | 0.25 s | how long the actor may think per reply |
| `ACT_MAX_TOKENS` | 56 | the actor emits one short ACT line |
| `PLAN_EVERY_S` / `COACH_EVERY` | 15 s | coach cadence |
| `PLAN_MIN_GAP_S` | 6 s | floor between coach calls |
| `COACH_THINK` | 2000 | reasoning tokens per coach call |
| `COACH_STALE_S` | 75 s | drop a coach reply older than this |
| `CONVO_TRIM_AT` | 44000 (#2) | trim the coach conversation past this many tokens |
| `CONVO_KEEP_PAIRS` | 3 | exchanges kept after a trim |
| `JOURNAL_N` / `JOURNAL_MAX_CHARS` | 8 / 4000 | cross-turn journal |

### 2.2 Turn mode: the settle window

For turn-based games the coach's `ACT` becomes the only input, and the agent
waits for the board to settle before asking again:

```python
self.turn_until = el + self.lat_est + self.last_prog_s + TURN_SETTLE_S
# re-ask when:  el >= turn_until  AND  (turn_still >= 3  OR  el >= turn_until + TURN_SETTLE_MAX_S)
# if no reply for COACH_STALE_S + 15 s -> hand control back to the actor
```

`TURN_SETTLE_S` = 0.8 in the 0.429 stack and 1.2 in the 0.415 stack;
`TURN_SETTLE_MAX_S` = 3.0 vs 4.0. **Grid points are 0.2 s**, so every 0.2 s of
settle is a full decision slot, and on a 10-minute turn-based game a 0.4 s
difference is ~2 turns lost per exchange. This is the single largest
*deliberate* knob difference between the two best public entries.

### 2.3 Program commit: let the plan finish

Replies arrive every ~0.4 s; each one **replaces what is left of the running
program**. Without a guard, only the first ~0.4 s of every multi-step plan
("move, then jump") ever runs. The fix:

```python
if (self.run_entry is not None and el + self.lat_est < self.commit_until - 0.05
        and delta <= BIG_CHANGE and not refused):
    return Action('skip')        # let the timed part finish
```

`COMMIT_MAX_S = 1.5` is identical across all ten entries — it was measured
(`0.360` stack) and nobody has re-opened it. A big screen change
(`BIG_CHANGE = 0.22`) or a refused action cuts the wait.

### 2.4 Game-area crop

3 of 4 sample games (and many jam games) draw a fixed canvas on a flat page.

```python
CROP = True; CROP_TOL = 20; CROP_MIN_CUT = 0.15; CROP_MIN_SIDE = 0.2
CROP_MARGIN = 0.03; UPSCALE_TO = 448
```

The model sees the game area at native size or upscaled by an integer ≤3×, and
its 0–999 coordinates are mapped back onto that area. Fewer image tokens, more
pixels per game object, and 0-999 grounding stays honest.

### 2.5 The controller: the coach writes code that runs at 5 Hz

This is the only mechanism that beats the 200 ms decision grid with a 2.5 s
model. The coach emits a `CODE:` block:

```python
def control(s):
    p = s.me() or s.nearest(s.find((240, 240, 240)), 500, 500)
    foes = [f for f in s.find((200, 40, 40), tol=50) if not f.static]
    if not p or not foes:
        return 'hold Mouse 500 500'
    f = s.nearest(foes, p.x, p.y)
    away = 'a' if f.x > p.x else 'd'
    return f'hold {away}+Mouse {f.x} {f.y}'
```

with an API of `s.me()`, `s.find(rgb, tol)`, `s.moving()`, `s.nearest()`,
`s.dist()`, `s.lead()`, `s.mem`, `s.t`, plus blob fields
`.x .y .w .h .n .rgb .static`.

Guard rails: `CTL_MAX_S = 75`, `CTL_MAX_ERR = 3`, `CTL_SLOW_S = 0.12`,
`CTL_SRC_MAX = 3000` chars, `CTL_STILL = 8` calls without change → hand back,
`CTL_PLAN_EVERY_S = 6.0` coach refresh while it plays. Source is *executed*, so
it is fenced (`CTL_MAX_LINES`), stripped of imports/while/comments by prompt.

### 2.6 Coach memory

`JOURNAL_N = 8` replies, `JOURNAL_FIELD_MAX = 400` chars/field,
`JOURNAL_MAX_CHARS = 4000` total, `CONVO_TRIM_AT = 44000`,
`CONVO_KEEP_PAIRS = 3`. #2's header claims "bigger coach memory (64k context,
trim at 44k)" as one of its two deltas over #6.

**This is the cheapest knob to test and the one with the least evidence behind
it.** Trim-at-44k on a 64k-context model leaves a third of the window unused;
keep-3-pairs throws away the plan being executed at exactly the wrong moment.

---

## 3. What has been *measured*, and what has only been claimed

From #1's own write-up — this is the most valuable table in the ten entries:

| Change | Result |
|---|---|
| Gemma 4 31B + start step | board 0.138, 0.142 |
| + huikang sample-game solvers | board 0.317 (**+0.17, public-only**) |
| Start step + QwenFN + solvers | board 0.318 |
| + background coach | board **0.326** |
| Perfect scripted player, replies delayed 0 s / 0.4 s / 1.25 s | local 0.825 / 0.259 / 0.118 |
| Smaller/faster model (26B-A4B, 0.46 s vs 0.87 s) | board 0.036 vs 0.091 → **faster is not better** |
| Reading score from a model-chosen crop | 54% vs 62% exact → null |
| Restart handler replaying start input | 0.547 vs 0.547 → null |
| "Think mode" when the game waits | detector 37% wrong → fails |
| "Game not running" classifier from frame features | 0.785 vs 0.739 → fails the 90% bar |
| Re-aiming click on newest frame at 1.25 s latency | 0.156 vs 0.177 → null |
| RULES examples with X,Y instead of 500,500 | board 0.097 → **null** |

Claimed but unverified by anyone but the author: the coach's +0.008, the crop,
`ctl_trial`/`lead`, `ctl_motion_mask`, the staleness guard in #9, and "coach
noise A/B" in #7.

**Two conclusions that shape our strategy:**

1. Public noise is ±0.01, so single point comparisons of one knob are meaningless
   unless the delta is ≳0.02. Bundle only changes with a mechanism-level reason.
2. The 0.429 → 0.588 gap (0.159) is far larger than any single knob listed above.
   It is almost certainly an **architecture** difference, not a tuning
   difference: 0.588 × 32 games ≈ the #1 private entry scores well on *most*
   games, whereas a model-only agent that dies on ~a third of them caps near
   0.45. The plausible gap-closers, in order of expected value:

   | Rank | Idea | Why it should beat a tuning knob |
   |---|---|---|
   | 1 | **Deterministic perception agents per genre** (not per game): paddle/catcher, lane runner, shooter with lead, grid-stepper — the same idea as huikang's solvers but for *unseen* games, selected by cheap frame statistics | the 4 sample solvers prove scripted pixel agents reach ≈1.0 on their genre; the private board is 16 unseen games that still fall into those genres |
   | 2 | **Turn-mode state machine with a real settle detector** (pixel-diff convergence instead of a fixed timer) | removes the trade-off between "wait too long" and "ask too early" on the ~⅓ of games that are turn-based |
   | 3 | **Deterministic replay of a discovered opening** (start step → verify → cache) | the opening screen is the one moment where you can be slow with zero cost |
   | 4 | Coach temperature 0 + fixed actor token budget | removes 0.001–0.01 of run-to-run noise, which *raises the expected value of every other measurement* |

---

## 4. Operational facts that cost real runs

Collected from the repo's own failure logs (`.gga/state.json`,
`submissions/*/run_result.json`):

| Symptom | Cause | Fix now in the pipeline |
|---|---|---|
| `Maximum batch GPU session count of 2 reached` | account cap: 2 concurrent batch GPU kernels; a 32-game run is ~1 GPU-hour | push retries every 5 min up to `--push-wait-min` |
| `Code competition submissions require both the output file name and the version label` | must pass `-f submission.parquet` **and** `-v N` | `-v` is resolved before submit and is mandatory |
| `Your kernel title does not resolve to the specified id` | Kaggle derives the slug from the title | builder slugifies the title and overwrites the spec slug |
| `OSError: Could not find kaggle.json` | `KAGGLE_API_TOKEN` not exported into the CLI step | token via env in every step |
| `kaggle kernels status` 404 on a fresh kernel | status endpoint needs the kernel to exist | HTTP `/kernels/status?username=&kernelslug=` |
| 429 on nearly every endpoint | this token is shared by many concurrent workflows in this repo | exponential backoff everywhere; username passed in, never probed |
| All workflows `disabled_manually` | GitHub disables workflows past the repo limit | enable the one pipeline you need, dispatch it directly |

---

## 5. Our variant ladder

Each row is a `submissions/variants/*.json` spec: base entry + declared patches
that must match. One factor per submission wherever the mechanism allows, so a
delta is attributable.

| Order | Variant | Base | Change | Hypothesis | Public noise floor |
|---:|---|---|---|---|---|
| 1 | `v1_coach_memory_turn_cadence` | #2 (0.415) | journal 44k→60k, keep 3→4 pairs, `TURN_SETTLE_S` 1.2→0.8, `TURN_SETTLE_MAX_S` 4.0→3.0 | adopt the 0.429 stack's verified settle cadence and give the 64k coach its full window | ±0.01 |
| 2 | `v2_commit_window_sweep` | v1 | `COMMIT_MAX_S` 1.5→2.5 | 1.5 s was set for a 0.45 s actor slot; with 0.25 s replies the plan can be longer | ±0.01 |
| 3 | `v3_coach_cadence` | best of 1–2 | `PLAN_EVERY_S` 15→10, `PLAN_MIN_GAP_S` 6→4, `COACH_THINK` 2000→3000 | more coach turns on the long tail of games where the actor loops | ±0.01 |
| 4 | `v4_deterministic_actor` | v1 | `ACT_SECONDS` 0.25→0.45, `ACT_MAX_TOKENS` 56→72 | the actor is already greedy (temperature 0.0, top_k 1); its remaining variance is *latency jitter* deciding which grid point a reply lands on, plus ACT lines truncated at 56 tokens becoming unusable replies (=skip). Both are pure loss | ±0.002 |
| 5 | `v5_genre_perception_agents` | best | add genre-classified scripted controllers in front of the model for {paddle/catcher, lane runner, shooter} | the mechanism that closed 0.138→0.317 on the public board, applied to unseen games | ±0.02 |

Ordering rule: cheapest, lowest-risk knob first; the variance reduction (4) is
promoted ahead of (5) because it makes (5) measurable.
