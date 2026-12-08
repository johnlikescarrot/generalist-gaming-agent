# Analysis of the ten top-scoring public entries

Snapshot: `collection/` (see `collection/INDEX.md`), collected 2026-12-08 through the
Kaggle JSON API (`/kernels/list?competition=…&sort_by=scoreDescending` and
`/kernels/pull/<ref>`). Notebook outputs were stripped; `code.py` in each entry
directory is the concatenated cell source.

> Note on score labels: the Code page sorts by each notebook's **best** public score.
> The listing does not return those scores through the API, so the numbers below are
> the ones each entry advertises in its own title/body, cross-checked against the
> public leaderboard (leader 0.588).

| Rank | Entry | Advertised public score | Version pulled | Cells / lines | Notes |
|---:|---|---|---:|---|---|
| 1 | `ozertuu/gga-agent-0-429` | 0.429 | v22 | 34 / 5 766 | turn-mode v2 + controller trial/lead + fast cache |
| 2 | `kindasomethin/gga-0-415-thinking-coach-fast-actor-turn-mode` | 0.415 | v2 | 34 / 5 584 | upstream of #1 |
| 3 | `shoryakumarmishra/gga-rebuild-0-399-credited-kindasomethin` | 0.410 (rebuild of 0.399) | v1 | 34 / 5 584 | near-verbatim copy of #2 |
| 4 | `dosjannazirbayev/notebook47bfca4f36` | 0.401 | v33 | 35 / 6 582 | most feature-rich branch (`V34_*` flags) |
| 5 | `flexonafft/qwen-you-have-10-minutes-gga` | 0.392 | v45 | 30 / 5 521 | stale-coach / motion levers |
| 6 | `kindasomethin/gga-0-388-stateful-thinking-coach-fast-actor` | 0.388 | v2 | 34 / 5 542 | earlier upstream |
| 7 | `goodpjw2008/gga-coach-agent-fixes-noise-a-b-lb-0-388` | 0.388 | v9 | 36 / 5 997 | A/B of coach "noise" |
| 8 | `ozertuu/gga-sglang-cache-builder` | 0.387 | v7 | 34 / 5 907 | also the **cache dependency** used by every entry |
| 9 | `areebbb/gga-0-387-when-should-an-agent-ignore-its-coach` | 0.387 | v37 | 36 / 5 896 | coach-freshness experiments |
| 10 | `dennis6886/gga-agent-qwen-actor-and-background-coach` | 0.386 | v50 | 24 / 5 656 | `ctl_motion_mask` origin |

## 1. There are not ten architectures — there is one lineage

Pairwise diffs of `code.py` show that nine of the ten are the same notebook:

* #2 and #3 are byte-identical apart from the header (0 changed code lines).
* #1 vs #2: 344 changed lines, essentially the header, `FULL_COMMIT`, the weight
  precache thread count, the ViT warmup resolution, and the `MODE:` field regex.
* #1 vs #10: 160 changed lines.
* #1 vs #4/#5: ~1 400 lines, because those add whole new feature branches.

So all ten share one skeleton, inherited from
`nihilisticneuralnet/gga-qwenfn-agent` + `dfranzen`'s Pennyroyal serving stack, and
the public "top 10" is really a single stack with five or six independent edits. This
is important for strategy: **copying the top entry gets you the stack; the remaining
headroom is in the edits that are only present in the lower-ranked branches**, plus
whatever the private leaderboard rewards that the public one does not.

## 2. The shared architecture

1. **Serving**: Qwen3.8-Flash-Next (125B MoE, ~6B active, W4A16 AutoRound) on a
   Pennyroyal v2.5.3 SGLang fork, MTP drafter for speculative decoding, 64k context,
   `MEMFRAC=0.94`, `MAXREQ=2`, CUDA-graph batch 2, FP8 KV cache.
   Installed from `dfranzen/pennyroyal-v253` (CPython 3.12 wheelhouse — the notebook
   spawns a 3.12 interpreter for the server) with a prebuilt SM120 kernel cache from
   `ozertuu/gga-sglang-cache-builder`, giving ~6.5 min startup against a 15 min budget.
2. **Two-tier agent**
   * a **fast actor** (`QwenAgent`, greedy, ≤56 tokens, one downscaled frame, ~0.25 s
     slot) that emits one line of commands;
   * a **background coach** (`CoachConvo`, 2 000 thinking tokens, 64k conversation with
     images, trimmed at 44k tokens, one request in flight, replies older than 75 s of
     game time dropped) that maintains `SCREEN / SCORE / LEARNED / PLAN / MODE / ACT /
     CODE` and can write a Python **closed-loop controller** (`CODE:`) executed every
     0.2 s by a 5 Hz driver thread.
3. **Controller runtime** (`ctl_*`): a 256-px view of the game area, colour-blob
   detection (`s.find`, `s.moving`, `s.me`, `s.nearest`, `s.lead`), static-blob
   marking, error/slow-call guards, resend of open-ended holds.
4. **Turn-mode** (`MODE: turns`): in turn-based games only the coach's `ACT` runs,
   once, and nothing else touches the game until the screen settles
   (`TURN_SETTLE_S=0.8`, max 3.0 s).
5. **Program commit window** (`COMMIT_MAX_S=1.5`): the timed part of a program runs to
   its end instead of being replaced by the next 0.4 s reply; the agent replies `skip`
   meanwhile.
6. **Start step**: cheap pixel perception + the inputs named in the brief until the
   game leaves its opening screen, plus menu/`_TB_TIP` routing (turn/grid HUD).
7. **Sample-game solvers**: scripted pixel solvers for `asteroid_capitalist`,
   `blarglike`, `cavebots`, `off_line` (near 1.0 each).
8. **Crop**: send the model only the game area when the page around the canvas is a
   flat colour, mapping the 0-999 grid back onto it.

## 3. Per-entry delta inventory (what only some entries have)

| Lever | Where it appears | What it does |
|---|---|---|
| `TURN_SETTLE_S=0.8 / TURN_SETTLE_MAX_S=3.0` + `_TB_TIP` | #1 | turn/grid HUD routing and settle-before-replan |
| `ctl_trial()`, `s.lead()`, ctl resend fix | #1 (from lightningv08) | 3-frame motion trial, lead prediction, hold resend |
| `_GRID_CACHE`, `Point`/`Blob` helpers, `scroll`/`clear` schema | #1 (from dosjannazirbayev) | cheaper blob sweeps, extra action verbs |
| `threads=8` weight precache, 1024 px 16:10 **and** 16:9 warmup | #1 | cuts first-frame latency after startup |
| `COACH_THINK_FAST=1300` + adaptive thinking | #4, #8 | fewer coach tokens on routine turns (latency) |
| `V34_CTL_V2` (motion mask, moving-colour palette, skills) | #4 | faster controller view + colour palette of what actually moves |
| `V34_SCORE_STAGNATION`, strict numeric score parser, 45 s stagnation warning | #4 | keeps the coach oriented when the score stalls |
| `V34_COACH_CACHE_FB` structured fallback | #4 | recovers the coach's format without mutating the image turn |
| `SYSTEM_PLAN_V34` / `CTL_COACH_V34` prompt rewrite | #4 | clearer live-vs-turns rule, one-move-per-turn for physics/aiming |
| `MODE: turn-wait`, `repeat`, `unstick`, `frozen` counters | #4 | explicit state machine for turns/live handover |
| `TURN_SETTLE` relaxation via `el - self.turn_t > COACH_STALE_S + 15` | #4 | keeps turns mode alive when the coach is slow |
| stale-coach guards / "when should an agent ignore its coach" | #5, #9 | drops or overrides stale coach plans |
| `ctl_motion_mask()` | #10 (origin), #4 | motion-only view for the controller |
| noise A/B on coach writes | #7 | mutes coach churn on `LEARNED`/`SCREEN` |
| SGLang cache builder | #8 | the startup enabler for all of the above |

## 4. Published measurements inside the entries (evidence, not folklore)

From entry #1's own "what we measured" table and the #4/#9 write-ups:

* **Reply latency is the dominant cost**: a perfect scripted `off_line` player scores
  0.825 at 0 s delay, 0.259 at 0.4 s, 0.118 at 1.25 s → most of the headroom on
  real-time games is response time, not reasoning quality.
* A **smaller/faster model is not better**: Gemma 4 26B-A4B at 0.46 s/reply scored
  0.036 vs 0.091 for the 31B at 0.87 s.
* **Start step works** off the sample games: +0.18 capped mean over 11 jam games.
* Several plausible ideas measured **null**: score-from-crop guessing, a game-over
  restart handler, a "think mode" detector (37 % of real-time games misclassified), a
  learned "game not running" classifier (0.785 < 0.90 bar), re-aiming click targets.
* Public scores of the same code vary by ~0.01 between runs; the 16 public games
  include the four sample games, the 16 private games include none of them.

## 5. Why 0.588 is far above the public top-10 (and what that implies)

The leader (0.588) is ~37 % above the best public notebook (0.429). The gap cannot be
explained by the sample-game solvers, which only lift the public half. Structural
explanations, in descending plausibility:

1. **Latency engineering far beyond the public stack** — a faster or smaller served
   model, aggressive speculative decoding, pre-warmed CUDA graphs, shorter prompts,
   and an actor that answers in tens of milliseconds. The published latency curve
   (0.825 → 0.118 between 0 s and 1.25 s) says this is worth a lot.
2. **A learned low-level policy** (behaviour-cloned or RL-trained from the public jam
   games / `alexchilton/gga-open-jam-games-test-set`) driving real-time titles, with
   the LLM only planning. Nothing in the public top ten does this.
3. **Game-family routing with specialised heuristics** — the solvers generalised
   beyond the four sample games by genre (platformer, shooter, racing, puzzle, idle).
4. **Long-horizon memory/planning** outside the 64k coach conversation.

Given the competition's constraints (offline, 15 min startup, 90 s per decision, 9 h
run, GPU 2-session cap) and that we can only *push and score* through Kaggle (no local
score on hidden games), the rational path is: take the strongest public stack, fold in
the edits that only exist in the lower-ranked branches, add latency reductions that
are safe, and then measure with real submissions.

## 6. Concrete improvement plan for the notebook in this repo

Ranked by expected value per unit of risk. Every item is either measured in an entry
or is a pure latency/robustness win.

1. **Adaptive coach thinking** (#4/#8): `COACH_THINK_FAST=1300` on routine turns and
   healthy-controller checks. Cuts coach latency without touching the actor.
2. **`V34_CTL_V2` controller view** (#4): motion mask + moving-colour palette + skills.
   More reliable `CODE:` controllers at lower CPU cost on the 5 Hz thread.
3. **Structured coach fallback (`V34_COACH_CACHE_FB`)** (#4): prevents a malformed
   coach reply from poisoning the cached prefix (a silent, whole-game loss).
4. **`MODE` state machine** (#4): explicit `turn-wait`/`repeat`/`unstick`/`frozen`
   paths instead of implicit fall-through.
5. **Prompt rewrite** (`SYSTEM_PLAN_V34`, `CTL_COACH_V34`): one move per turn for
   physics/aiming games, live-by-default for slide-merge puzzles.
6. **Score-stagnation watchdog** (#4) so the coach re-plans when the score is flat.
7. **Stale-coach drop** (#9) tightened: never let a coach plan older than the current
   attempt drive the actor.
8. **Latency floor work** (our own): keep `threads=8` precache, warm both 16:10 and
   16:9 at 1024 px, keep one request in flight for the actor, and never block the
   actor behind the coach.
9. **Sample-game solvers** kept (they only help the public half but they are free).
10. **Do not** add the unproven ideas that the entries themselves measured as null
    (restart handlers, think-mode detectors, crop-based score readers).

### Where this can realistically land

Folding 1-7 into the 0.429 stack targets the 0.44-0.47 band on the public board. A
score above 0.588 is **not** reachable by recombining public notebooks alone; it would
need one of the structural wins in §5 (most likely a much lower-latency actor or a
learned low-level policy trained on the public jam games), which cannot be validated
locally and costs GPU sessions that are rate-limited on this account.

## 7. Operational facts learned while doing this

* The Kaggle JSON API is the reliable interface: `/kernels/list?competition=…&
  sort_by=scoreDescending` and `/kernels/pull/<ref>` (which returns metadata **and**
  the notebook JSON). Output-file and log endpoints are not exposed (`404`).
* The token is throttled hard: bursts of calls return `429`; every call needs
  exponential backoff and a single-flight discipline.
* `kaggle` 2.2.5 forgets to depend on `six`, so the CLI must be installed with it.
* Pushing a kernel needs a **free GPU session slot**; the account allows two
  concurrent sessions, and queued kernels from other sessions count. The push helper
  therefore retries, then deletes its own stale queued kernels to free a slot.
* The Arena sandbox cannot reach `kaggle.com`, Actions artifacts or Actions logs, so
  all remote work is driven by committing `ops/job.json`; results are committed back
  to the branch by the workflow.
