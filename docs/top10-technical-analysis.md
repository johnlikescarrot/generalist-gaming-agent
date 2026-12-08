# Top-10 technical analysis — Generalist Gaming Agent (competition 165501)

Session `arena/53846258`. Sources: all 10 top-scoring Code-tab entries (notebook
sources, kernel metadata, run outputs/logs), the competition harness source
shipped in the dataset (`gga/`, `kaggle_evaluation/`, `submission/`,
`games.json`), and the entries' own run traces. Scores are the public Code-tab
bests observed on 2026-12-08; run-to-run variance is ±0.001–0.01 per the
competition data page.

## 1. How the competition actually scores (from `gga/scoring.py`)

* Each game's raw metric (the game's own `get_score` reading, best value seen
  during the run — `raw_best`) is normalized:
  `score = clamp((raw - floor) / (reference - floor), 0, 1)` for maximize
  metrics, `reference / raw` for minimize metrics (lap-time style).
* `floor = max(organizer floor, idle floor)` — **an idle agent scores exactly 0**
  on every game, so doing nothing is the worst possible strategy.
* Leaderboard = **unweighted mean over games**. Public = 16 public games,
  private = 16 hidden games. A game that never runs counts as 0.
* References are human-grade baselines (e.g. cavebots `reference=600` s of
  survival, and the shipped solver's sealed-pocket strategy can actually reach
  ~599–600 ≈ 0.998; off_line `reference=781`; asteroid `reference=5760` dollars;
  blarglike `reference=902`, floor 1).

Consequences for strategy:

1. **Peak value matters, not sustain** — `raw_best` is the max reading; a run
   may die after peaking and keep the peak.
2. **Time-in-game matters** — longer alive = more chances to raise the peak;
   early death caps it. Restart immediately after game-over (prompted).
3. **Never idle** — floor guarantees 0 for inaction.
4. Per-game near-perfect scripted play on the 4 published samples is possible;
   the gap to >0.588 is carried by the **12 other public + 16 private games**.

## 2. The ten entries (Code tab, score descending)

| # | Score | Entry | Δ code vs #1 | Notes |
|---|------:|-------|-------------:|-------|
| 1 | 0.429 | ozertuu/gga-agent-0-429 | — | Turn Mode v2 + Controller Trial/Lead + Fast Cache & Grid; most evolved |
| 2 | 0.415 | kindasomethin/…-turn-mode | 97.0% | turn-mode v2 backbone |
| 3 | 0.410 | shoryakumarmishra/gga-rebuild… | 97.0% | verbatim rebuild of #2 (+ outputs: solvers, o1 stack) |
| 4 | 0.401 | dosjannazirbayev/notebook47bfca4f36 | 88.2% | "multi-genre upgrade" (1 263 changed lines) |
| 5 | 0.392 | flexonafft/qwen-you-have-10-minutes-gga | 88.3% | turn-based mouse play, motion handoff |
| 6 | 0.388 | kindasomethin/…-stateful-… | 96.4% | stateful coach journal |
| 7 | 0.388 | goodpjw2008/…-noise-a-b-lb-0-388 | 98.6% | coach fixes; A/B: variants 0.340–0.388 (mean 0.365) — noise is real |
| 8 | 0.387 | ozertuu/gga-sglang-cache-builder | 98.1% | infrastructure (prebuilt SGLang cache) |
| 9 | 0.387 | areebbb/…-ignore-its-coach | 99.1% | single 96-line block: coach-advice gating |
| 10 | 0.386 | dennis6886/…-background-coach | 99.8% | 20-line fast-actor handoff |

**Lineage**: they are one fork chain, not ten algorithms — Qwen3.8-Flash-Next
(W4A16) + SGLang (pennyroyal wheelhouse, SM120 prebuilt cache) + a slow
background "coach" (planner, `SYSTEM_PLAN`) + a fast "actor" (`SYSTEM_ACT`,
one-line command replies) + a coach-written 5 Hz closed-loop controller that
runs between model replies + scripted solvers for the four published sample
games. Entry #1 is the most-evolved member; #9/#10's small deltas score lower,
so #1 likely already supersedes their ideas.

## 3. Entry #1 architecture (the baseline we submit)

Extracted to `analysis_src/entry01_code.py` (5 654 lines, 34 cells).

* **Config (cell 6)**: 13.5 min server deadline (hard limit 15 min); attaches
  `dfranzen/pennyroyal-v253` (wheelhouse), `dfranzen/intel-qwen3.8-flash-next-
  w4a16-autoround` (model), `dfranzen/albucino-qwen3-8-flash-next-drafter`
  (MTP draft), `ozertuu/gga-sglang-cache-builder` kernel; Chromium + Playwright +
  Xvfb from the competition kit; offline wheels only.
* **Backend (cell 8/10)**: SGLang server on :8001, Python 3.12, one request at
  a time; `BackendManager` with health checks and relaunch; `CoachConvo`
  maintains the coach's conversation per game.
* **Timing knobs**: `ACT_SECONDS=0.25` (padded decision cadence),
  `PLAN_SECONDS=2.5`, `PLAN_EVERY_S=15`, `PLAN_MIN_GAP_S=6`,
  `ACT_MAX_TOKENS=56`, `PLAN_MAX_TOKENS=1000`, `CTL_PLAN_EVERY_S=6` (coach
  period while a controller plays), `COACH_STALE_S=75`, `COMMIT_MAX_S=1.5`,
  `TURN_SETTLE_S=0.8`, `UNSTICK_AFTER=6` frozen frames, `FROZEN_EPS=0.004`,
  `BIG_CHANGE=0.22`.
* **Command language**: 0–999 coordinate grid over a magenta overlay; verbs
  `click rclick clicks move drag scroll tap hold wait clear type` chainable
  with `;` into ≤1.5 s programs; replies are a single line (`ACT_MAX_TOKENS=56`).
* **The step loop** (the real product):
  * latency-tracked **commit** state — `lat_est` (0.2–1.5 s) and
    `commit_until` make the agent `skip` until the running program's timed part
    finishes (the "let timed programs finish" lesson; without it only ~0.4 s of
    every program ever runs);
  * **delayed credit** — the screen change seen at a grid point is attributed
    to the program that was running *before* it, not the reply just sent;
  * **background coach** — async `pending_plan` futures, dropped when older
    than `COACH_STALE_S` or after `BIG_CHANGE` (`coach_reply_can_act`);
  * **controller (variant C)** — coach-written Python, compiled under a line
    budget (`_limited`), executed at *every* grid point between model replies;
    trial/lead fitting against tracked blobs;
  * **turn mode** — for turn-based games the coach's ACT plays once, then
    `skip` until the screen settles (`turn_still >= 3`);
  * **unstick ladder** — frozen-screen probes (click centre, Enter, Space,
    arrows, scroll, salient, Escape), menu-aware via coach notes;
  * **refusal handling** — 3× sequence refusals ⇒ degrade to single tools;
    refusals also demote the macro;
  * **no-model mode** — while the server loads, only scripted unstick probes;
  * **repeat fallback** — empty actor reply ⇒ replay `_last_good` (the last
    program that actually moved the screen); `noop` memory prevents repeating
    dead inputs;
  * `step()` wraps everything: any exception ⇒ `skip` (never crash a game).

### Scripted solvers (cell 20, full copies in `top10/03/…/output/solvers/`)

* `dispatch.py` keys off `obs.info["game_id"]` (published samples only) with
  brief-text fallback; broken solver ⇒ generic fallback (never fatal).
* `off_line.py` (361 lines): full physics model (fall speed `4·1.0001^tick`,
  re-anchored from measurements), DP over a position lattice, health/score
  trade-offs — near-reference play.
* `cavebots.py` (433 lines): **exploits the game rules** — digs a pocket for
  the Core, seals it with a barricade so A* mutants can never reach it ⇒ full
  600 s survival ≈ 0.998.
* `asteroid_capitalist.py` (397), `blarglike.py` (369): comparably deep.
* `generic.py` (18): template opener + hold-right — the *entire* fallback for
  unknown games when solvers are active; entry #1 instead routes unknown games
  through the Qwen agent (better).

## 4. Run evidence from the entries' outputs

* `top10/04/…/output/game-trace.json`: a real asteroid run — 199 decisions
  (62 act, 137 controller), 2 coach replies, 134 executed controller actions.
  Controller dominance confirms the "fast loop carries the game, coach
  occasional" design.
* `serve.log`s (37–103 KB) show SGLang warmup/health patterns; notebook logs
  confirm the 15-minute startup discipline.
* Entry #7's published A/B (0.340–0.388, mean 0.365 for one variant family)
  shows ±0.03 run noise — single submissions must not be over-interpreted.

## 5. What >0.588 requires (roadmap, ordered by expected value)

Public top is 0.429 ⇒ +0.159 is a **capability** jump, not a prompt tweak.
Per-game math: near-perfect scripted play on 4 samples (~0.95 avg) + generic
play at ~0.35 on the remaining 28 ⇒ ≈0.48. To reach 0.588 the generic policy
must average ≈0.55+ on unseen games. Priority list:

1. **Ship the scored baseline first** (done: `solution/notebook.ipynb` =
   entry #1 verbatim + `SOLUTION_READY`). Every later experiment is measured
   against it; submissions are limited to 5/day with ~6 h scoring delay.
2. **Generic-policy hardening** (the 28 unseen games): the biggest levers are
   (a) time-to-first-score (menus/openers — `not playing %` is a measured
   caveat in `scoring.caveats`), (b) survival time (peak-raising windows),
   (c) controller coverage — 137:62 ctl:act in the trace means every ms of
   controller uptime is score; widen what controllers can be generated for
   (movement masks, HUD readers, per-genre controllers).
3. **Coach throughput**: `PLAN_EVERY_S=15` with `COACH_STALE_S=75` means a
   game can run 75 s on stale advice after scene changes; tightening stale
   gates on `BIG_CHANGE` (already partly done) and adding a cheap
   "score-stopped-rising" trigger are candidate v2 changes.
4. **Score-directed endgame**: `obs.info["remaining_s"]` is available — in the
   last ~60 s switch from survival to peak-raising (aggressive farming, risky
   routes). `raw_best` makes this strictly beneficial when the peak is
   reachable only by risk.
5. **One-factor A/B discipline**: entry #7's noise data says bundle nothing;
   each submission = one change, compared against the baseline's score with
   the ±0.01 variance in mind.
6. **Do not chase** cache/infra variants (#8) or re-derivations of #2/#3 —
   they are strictly dominated by #1 in this snapshot.

## 6. Pipeline notes (this session)

* Kaggle access only via GitHub Actions (sandbox cannot reach kaggle.com);
  logs/artifacts hosts are unreachable from the sandbox, so diagnostics flow
  back **through git** (`logs/`, `scores/`, `intel/`, `top_entries/` PRs).
* The Kaggle account is shared by many concurrent automation runs ⇒ HTTP 429
  is the dominant failure mode; all calls now retry with capped exponential
  backoff (30 s → 300 s, 7 attempts) and the username is cached in
  `intel/me.json`.
* Submission flow: `kernels push` → `competitions submit -k … -v N` (300 s
  bounded wait) → score polled by later runs (~6 h scoring) → score-labelled,
  auto-merged PR per distinct score/version (`scores/submissions.jsonl`).
