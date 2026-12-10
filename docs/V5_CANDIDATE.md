# v5-guards — the top-10 synthesis candidate and its live Kaggle channel

Status board for the candidate built on the highest-scoring public code entry
(`ozertuu/gga-agent-0-429`, 0.429) out of the ten score-descending entries collected in `top10/`.

## What is submitted

| | |
|---|---|
| Kaggle kernel | `sonnguyen10/gga-agent-v5-guards` (private, GPU, internet off, RTX Pro 6000) |
| Notebook | `submissions/v5-guards/gga-agent-v5-guards.ipynb` |
| Builder | `scripts/build_v5.py` (`--check` in CI via `tests/test_build_v5.py`) |
| Channel | `.github/workflows/v5-submit.yml` -> `scripts/v5_submit.py` (push → wait → submit → record) |
| Score ledger | `submissions/v5-guards/SCORES.md` (refreshed by the `status` run every 6 h) |

## Study of the ten entries (source-level)

All ten are one lineage (character similarity 0.66-1.00 to entry #1): Qwen3.8-Flash-Next
125B/6B-active W4A16 + MTP drafter on Pennyroyal SGLang v2.5.3 with a prebuilt SM120 cache, a
stateful 64k thinking coach in a background thread (SCREEN/SCORE/LEARNED/PLAN/MODE/ACT + an
optional 5 Hz Python controller), a 0.25 s single-image actor compiled to a `sequence` program
with a 1.5 s commit window, and scripted pixel solvers for the four public sample games.

The measured deltas between them are small and all about *not wasting the game*:

| delta | entries | what it is |
|---|---|---|
| 0.388 -> 0.415 | #6 -> #2 | 64k coach memory (trim at 44k) + the game-over frame handed to the coach |
| 0.415 -> 0.429 | #2 -> #1 | serve-earlier timing, 8 precache threads, `s.lead()` prediction, `ctl_trial()` dry-run, `coach_reply_can_act` staleness guard, `TURN_SETTLE_S` 0.8/3.0, `scroll`/`clear` ops |
| 0.343 -> 0.392 | flexonafft V43 | a turn-mode game that keeps animating is handed back to the fast actor |
| (negative) | #7 | `OURS_*` experiment: reflection + stall-frame + ctl-resume scored 0.041 **below** #1 |

Two facts fix the strategy:

1. The public LB (16 games) **includes** the four sample games, which the scripted solvers already
   take to the cap; the private LB is the other 16. Sample-game work cannot move the rank.
2. The score is the **best value reached**, normalized by `(value - floor) / (reference - floor)`
   (`gga/scoring.py`, `Game.best_value` in the harness shipped with the competition data). A dead
   screen that repeats inputs, or a plateau that repeats a loop, is pure loss.

## The five changes in v5 (one agent cell + one guard cell)

1. **V43 turn-live bailout** — 4 live frames after a coach move release `MODE: turns` to the actor.
2. **V34 instant-replay cap** — 6 replays per turns session, none while the screen moves on its own.
3. **Stuck ladder** — after 14 unchanged replies, play a probe that is not a known no-op on that
   screen (the baseline only probes when the coach's notes name a menu).
4. **Score-stagnation advice** — best score flat 45 s → the prompts demand a different strategy.
5. **Endgame note** — last 60 s: raise the peak, take the risk.

Every hook is `try/except`-guarded and only re-binds `QwenAgent` methods, so a runtime failure is
exactly baseline behaviour.

## Run history (honest record)

| when | what | outcome |
|---|---|---|
| 2026-12-10 14:00Z | dispatch 48562130926, `mode=full` | notebook validated, kernel pushed and **ran**, then ERRORed on the documented transient worker fault (`AssertionError: CUDA unavailable`); nothing submitted (a version that did not run is never submitted) |
| 2026-12-10 14:20Z | driver hardening (PR #161) | transient-signature detection + worker re-roll (4 attempts), and a 10-min wait for a busy submission slot |
| 2026-12-10 14:23Z | re-dispatch, `mode=full` | pending |

Account best public score so far: **0.403** (submission 59568506). Leader: 0.588.
Scores land ~6 h after a submission clears the queue; `ops/v5_status.json` and
`submissions/v5-guards/SCORES.md` are the machine-readable record.

## Reproducing

```bash
python scripts/build_v5.py            # rebuild the notebook from the 0.429 baseline
python scripts/build_v5.py --check    # CI: committed notebook is byte-identical
python -m unittest tests.test_build_v5 tests.test_v5_submit
gh workflow run v5-submit.yml --ref main -f mode=full   # push -> wait -> submit
gh workflow run v5-submit.yml --ref main -f mode=status # report only, no quota
```
