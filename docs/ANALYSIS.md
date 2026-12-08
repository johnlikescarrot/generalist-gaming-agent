# GGA — Analysis of the top-10 public entries

Competition: **Generalist Gaming Agent** (`generalist-gaming-agent`, id `165501`).
Metric: per game, progress mapped to `[0,1]` between "do nothing" (0) and a human baseline (1),
mean over 16 public games (public LB, includes the 4 sample games) / 16 hidden games (private LB).
32 games × 10 minutes each, real-time (20 fps, decision every 200 ms), **no internet**, RTX Pro 6000.

## 1. The ten entries as downloaded

`entries/index.json` holds the machine-readable list; `entries/NN_owner__slug/notebook.py` is the
full notebook JSON pulled through `GET /api/v1/kernels/pull`.

| # | Kernel | Public LB | Lineage / distinctive idea |
|---|--------|-----------|----------------------------|
| 1 | `ozertuu/gga-agent-0-429` | **0.429** | Turn Mode v2 + controller trial/lead + fast SGLang cache; the current public SOTA |
| 2 | `kindasomethin/gga-0-415-thinking-coach-fast-actor-turn-mode` | 0.415 | The "thinking coach + fast actor + turn mode" backbone that #1 builds on |
| 3 | `shoryakumarmishra/gga-rebuild-0-399-credited-kindasomethin` | 0.410 | Rebuild of #2 (near-identical source) |
| 4 | `dosjannazirbayev/notebook47bfca4f36` | 0.401 | Same stack, different knob mix (`MODE` variants) |
| 5 | `flexonafft/qwen-you-have-10-minutes-gga` | 0.392 | Uses a *kernel source* (#2's version) instead of a copy |
| 6 | `kindasomethin/gga-0-388-stateful-thinking-coach-fast-actor` | 0.388 | The original stateful-coach notebook |
| 7 | `goodpjw2008/gga-coach-agent-fixes-noise-a-b-lb-0-388` | 0.388 | Coach fixes + noise A/B testing |
| 8 | `ozertuu/gga-sglang-cache-builder` | 0.387 | Produces the SM120 SGLang cache (cuts startup to ~6.5 min) |
| 9 | `areebbb/gga-0-387-when-should-an-agent-ignore-its-coach` | 0.387 | Explores when the actor should ignore stale coach advice |
| 10 | `dennis6886/gga-agent-qwen-actor-and-background-coach` | 0.386 | Qwen actor + background coach |

All ten share **one ancestor**: `nihilisticneuralnet/gga-qwenfn-agent` (v4) →
`kindasomethin` (stateful coach, turn mode) → `ozertuu` (cache + trial/lead). So they are one
architecture at different tuning points, not ten independent ideas.

## 2. The shared architecture

```
obs.image (JPEG) + obs.info brief
        │
        ├─ scripted solvers (4 sample games only)  ── pure PIL/numpy, ms latency, ~1.0 each
        │
        └─ generic path (28 hidden games)
              ├─ START STEP           : code clicks through title/menu screens
              ├─ ACTOR  (every step)  : Qwen3.8-Flash-Next, greedy, 1 image, ~0.25 s budget,
              │                         emits ONE line of a compact command language that is
              │                         compiled to a `sequence` (a 1–5 s timed input program)
              ├─ COACH  (background)  : same model, thinking on (≤2000 tokens), runs while the
              │                         actor plays; stateful 64k prefix-cached conversation per
              │                         game; writes SCREEN / SCORE / LEARNED / PLAN notes plus
              │                         an optional MODE / ACT / CODE line
              ├─ CONTROLLER           : the coach may emit `CODE:` defining `control(s)`, a
              │                         sandboxed Python function executed on EVERY 0.2 s frame
              │                         (find-by-colour, lead the target, steer, dodge) — this is
              │                         what makes real-time games playable at all
              └─ GUARDS               : frame-diff effect attribution, no-op memory, loop and
                                        stall detection, refusal fallback, unstick cycle
```

Model stack (identical in all ten): **Qwen3.8-Flash-Next W4A16 AutoRound** (125B MoE, 6B active)
served by the *Pennyroyal* SGLang fork v2.5.3 with the **albucino MTP drafter** for speculative
decoding. Kaggle inputs: `dfranzen/pennyroyal-v253` (dataset), model instances `1007009`
(intel-qwen3.8-flash-next-w4a16-autoround) and `1007514` (albucino drafter). Startup is the
binding constraint (15 min), which is why #1 and #8 use a prebuilt cache.

Key constants (v1 of the base notebook we started from):

| Knob | Value | Meaning |
|------|-------|---------|
| `ACT_SECONDS` | 0.25 | fixed wall-time slot for each actor reply (determinism) |
| `PLAN_SECONDS` | 2.5 | slot for a coach reply |
| `IMG_SIDE` | 1024 | screenshot long side given to the model |
| `COMMIT_MAX_S` | 1.5 | timed part of a program runs to completion |
| `CROP` | True | send only the game area when the page border is flat |
| `CTL_MAX_S` | 75 | a controller keeps playing for 75 s without renewal |
| `GRID_OVERLAY` | True | faint 0–999 axis grid burned into the screenshot |
| `SERVE_AT_S` | 13.5 min | start the inference server regardless of model state |

## 3. Where the score actually comes from

With the public LB = mean over 16 games including 4 sample games, and the sample-game solvers
scoring ≈0.95–1.0:

```
public ≈ (4·0.97 + 12·x) / 16
```

* base 0.429 → hidden-game mean `x ≈ 0.25`
* **0.588 (current #1) → x ≈ 0.46**

So the sample games are only `4/32 = 0.125` of the ceiling. Everything above ~0.30 is decided by
the 28 unseen games, and the gap to 0.588 is almost entirely "hidden-game play quality", not
sample-game polish. This is the single most important structural fact for planning.

The 0.12 gap between `kindasomethin` (0.388 → 0.415) and `ozertuu` (0.429) came from
*infrastructure* (fast SM120 cache ⇒ more warm model time, no relaunch stalls) plus turn-mode and
controller trial/lead tuning — i.e. the remaining public head-room is in the harness, not the model.

## 4. What the discussions say

* Host (Matin Urdu): the benchmark's human baseline is a *strong* baseline (humans scored ~70% of
  it); the intended signal is **online adaptation from the brief + pixels**, not per-game knowledge.
* `hengck23`: results are unstable; a full scoring run is slow (≈6 h to appear on the LB), so
  public-LB feedback is expensive — **5 submissions/day**, so every experiment must be chosen well.
* Community consensus on models: Lumine2 requires post-training to be useful (action lag), NitroGen
  is gamepad-only and non-commercial; **no public evidence of anything beating the
  Qwen3.8-Flash-Next + SGLang stack**, so switching models is the riskiest possible move.
* Rule check: 5 submissions/day, up to 2 final submissions, external data must be publicly
  available, winner license MIT.

## 5. Improvement plan (what we will actually do)

Ordered by expected value per submission (see `docs/PLAN.md` for the live queue):

1. **Ship the 0.429 base first** — a real entry on the board beats a theoretically better draft.
2. **Harness reliability** (highest EV, lowest risk): startup fit inside 15 min with margin,
   server relaunch, warm-up before game 1, no-per-game state leaks (`obs.elapsed_s` reset),
   and a guaranteed reply for every decision (`skip` fallback) — silent 0s are pure loss.
3. **Sample games → 4 × ~1.0** (worth 0.125 of the mean): keep dispatch by title with a
   pixel-signature fallback, add a "nothing is happening" detector to swap solver → generic.
4. **Controller coverage** for live games: let the coach emit `CODE:` more aggressively, renew it
   before `CTL_MAX_S`, and add deterministic fallback controllers (dodge / aim / hold-right) when
   the coach is slow. Public evidence (`evgendvorkin` Terraform 0→0.831 local) says this is where
   real-time score is won.
5. **Turn mode vs concurrent mode** A/B — the two best public notebooks disagree; run both.
6. **Menu/start-step memory**: replay the exact click that left the menu last time; on game-over,
   the same. Prevents the most common 0-score failure.

Each step is one submission; results are recorded in `reports/` and the leaderboard ordering in
`docs/LEADERBOARD.md`.
