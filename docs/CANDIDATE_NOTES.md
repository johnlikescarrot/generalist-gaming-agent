# Candidate notes — what the corpus says, what we submit, and why

Snapshot: 2026-12-10. Competition: `generalist-gaming-agent` (165501).
Kaggle account: `sonnguyen10`. Public leaderboard #1: **0.588** (Daniel Franzen,
the author of the model and the wheelhouse dataset).

## 1. What the corpus actually contains

`top10/` holds all ten score-descending Code-tab entries in full (notebook,
`kernel-metadata.json`, downloadable outputs and run logs; 10/10, see
`top10/COMPLETENESS.md`). They are **one fork chain, not ten algorithms**:

| entry | public score | project | note |
|---|---:|---|---|
| 1 | 0.429 | `ozertuu/gga-agent-0-429` | most evolved fork (turn mode v2, controller trial/lead, fast cache) |
| 2 | 0.415 | `kindasomethin/…turn-mode` | the backbone entry 1 reports restoring |
| 3 | 0.410 | `shoryakumarmishra/…credited` | verbatim rebuild of entry 2 |
| 4 | 0.401 | `dosjannazirbayev/notebook47bfca4f36` | largest real delta: 11-genre A/B upgrade (v34) |
| 5 | 0.392 | `flexonafft/…10-minutes` | turn-based mouse play, motion handoff |
| 6 | 0.388 | `kindasomethin/…stateful-coach` | coach journal |
| 7 | 0.388 | `goodpjw2008/…noise-a-b` | publishes its own A/B: 0.340–0.388, mean 0.365 |
| 8 | 0.387 | `ozertuu/gga-sglang-cache-builder` | infrastructure: prebuilt SGLang + SM120 cache |
| 9 | 0.387 | `areebbb/…ignore-its-coach` | one 96-line coach-advice gate |
| 10 | 0.386 | `dennis6886/…background-coach` | 20-line fast-actor handoff |

Every entry shares one configuration skeleton — the constants are identical
across all ten: `COACH_THINK=2000`, `PLAN_EVERY_S=15`, `ACT_SECONDS=0.25`,
`ACT_MAX_TOKENS=56`, `PLAN_MAX_TOKENS=1000`, `COMMIT_MAX_S=1.5`,
`CTL_PLAN_EVERY_S=6`, `IMG_SIDE=1024`, `UNSTICK_AFTER=6`, `COACH_STALE_S=75`.
So the 0.386–0.429 spread is **engineering inside the same design**, and entry
#7's own repeats (0.340–0.388 for one variant family) show that a good part of
that spread is run noise (±0.03).

## 2. What our own submissions measured

The Code-tab number is a **historical best**, not what the current version of a
notebook scores today. Our three scored submissions:

| our ref | what was submitted | public score |
|---|---|---:|
| 59555397 | `ozertuu/gga-agent-0-429` **public version** 374126166 | **0.369** |
| 59556479 | entry 1 + opener/restart guard (v3-unstick) | **0.321** |
| 59568506 | GGA variant (entry 1 lineage, apex stack) | **0.403** |

Two readings matter:

* The public notebook that *claims* 0.429 scores **0.369** when we submit its
  current version. Everything we produce lives in a **0.37–0.41** band unless a
  change is large enough to move three games.
* A one-factor edit (opener/restart guard) scored **0.321** — outside the band
  in the *wrong* direction. With 5 submissions/day and ~6 h to a score, a
  single small edit cannot be distinguished from noise; only changes with a
  mechanism that applies to many games are worth a slot.

## 3. Why 0.588 is not reachable by forking this corpus

Scoring is the unweighted mean of per-game normalized `raw_best`
(`gga/scoring.py`), public = 16 games, private = 16 unseen games, and an idle
agent scores exactly 0 on every game.

* Four published sample games have scripted solvers that reach ~0.95–0.998, so
  they contribute ≈3.8 of the 16-game sum for any entrant.
* At the leader's **0.588** the other twelve games must average **≈0.47**.
* At our **0.403** they average **≈0.235**.

The gap is therefore *not* in the samples (everyone has them) but in generic
play on unseen games: reading a one-paragraph brief plus pixels, and acting at
the game's own speed. A 125B-class model at a 4 Hz decision cadence with a
coach-written 5 Hz controller is the state of the public art; the leader holds
the model *and* the serving stack and has had weeks on the same problem. A
session that assembles public work cannot close a 0.19 gap, and claiming
otherwise would be dishonest. What it *can* do is submit the strongest
available stacks, measure them, and leave a pipeline that keeps measuring.

Measured facts from the corpus that bound what is worth trying:

* **Latency dominates real-time games** (entry 1's own measurement: a perfect
  scripted `off_line` player scores 0.825 at 0 s of delay, 0.259 at 0.4 s and
  0.118 at 1.25 s). Every decision must therefore be carried by the local 5 Hz
  controller, not the model.
* **The start step works** on non-sample games (+0.18 capped mean locally,
  entry 1's measurement) — but it also caused real hidden-game failures:
  a 90-step Pause-click loop on `progress_knight` and a 328-step loop on
  `pulsegrid` (entry 4's fix notes).
* **A restart handler** that learns game-over screens measured as *null*
  (0.547 vs 0.547), and a "game is waiting for input" detector failed its bar
  (37% of real-time games misclassified). Both are traps worth not re-running.

## 4. The candidates

| id | base | change | why it might move the score |
|---|---|---|---|
| `c1-v34-multigenre` | entry 4 (0.401) | verbatim | the only fork with a documented 11-genre A/B pass: adaptive coach budget, controller v2 skills (`s.dodge`, `s.steer`, `s.rot_steer`, `s.bfs`), turn-mode v3 tap spacing, native drag contract fix, strict score parser, cycle detector |
| `c2-hybrid-antihijack` | entry 1 (0.429) | 3 code cells | newest core + entry 4's start-step anti-hijack (no menu probing after 10 s unless the coach calls the screen a menu; capped initial/repeat tries; opening screen must stand still for 2 steps before it is learned as a menu) + `SERVE_AT_S` 13.5→13.0 min |
| `c3-turnmode-0415` | entry 2 (0.415) | verbatim | lineage diversity: the turn-mode backbone with `TURN_SETTLE_S=1.2` that entry 1 later reduced to 0.8 |
| `c4-entry1-control` | entry 1 (0.429) | verbatim | anchors the band; needed to attribute any movement in c2 |

Each is verified before it is shipped: every code cell parses
(`scripts/verify_candidates.py`), and c2's diff against c4 is exactly three
code cells (config, `o1_agent._menu_state`, the `Agent` wrapper).

## 5. How a submission actually happens

`kaggle kernels push` **with execution** → Kaggle runs the notebook → the run
writes `submission.parquet` → `CreateCodeSubmission` accepts *that version*.
Pushing with `--no-run` is not enough: Kaggle marks the version `COMPLETE`
within seconds, and the submit API answers
`400 … Did not find provided Notebook Output File`. The account holds **two**
concurrent batch GPU sessions, so a push is refused — *with exit code 0* — while
both are busy; `scripts/ops_task.py` waits for a slot rather than failing.

Quota: 5 submissions/day, ~6 h from submission to public score.
