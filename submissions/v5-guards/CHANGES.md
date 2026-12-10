# v5-guards — top-10 synthesis on the 0.429 backbone (target > 0.588)

Base: `ozertuu/gga-agent-0-429` (public 0.429, the highest-scoring public code entry and the
union of the ten score-descending entries collected in `top10/`).
Built reproducibly by `scripts/build_v5.py`; the notebook is
`gga-agent-v5-guards.ipynb` and its Kaggle identity is `sonnguyen10/gga-agent-v5-guards`.

## Diff (one code cell + one guard cell + a provenance header)

| # | Where | Change |
|---|---|---|
| 1 | `_new_game`, after `turn_still` | `turn_live_frames`, `turn_replays` state |
| 2 | after `TURN_SETTLE_S` | `TURN_REPLAY_MAX = 6` |
| 3 | turn-wait branch | **V43**: four live frames after a coach move (screen still changing with no input) release `MODE: turns` and hand the game back to the 0.25 s actor |
| 4 | `_turn_advice` | **V34**: at most 6 instant ACT replays per turns session, none while the screen moves on its own |
| 5 | new cell after the agent | **v5 guards** (monkey-patched, additive, each hook in `try/except`): stuck ladder, score-stagnation advice, endgame note |

Prompts, model server sizing, coach cadence, controller, crop, sample-game solvers and the serve
cell are byte-identical to the baseline.

## Why each change should raise the private score

The public LB (16 games) includes the four sample games, which the scripted solvers already take to
the cap; the private LB is the other 16 unseen games. So only universal behaviour counts.

* **V43 / V34** (from flexonafft's V43 note and dosjannazirbayev's V34 note, both in `top10/`):
  turns mode is correct only for games that wait for input. On a game that keeps animating, waiting
  for the coach is pure loss; the upstream author measured 0.343 -> 0.392 on the same backbone.
  The replay cap stops one coach click being re-sent at every observation.
* **Stuck ladder**: the baseline probes a frozen screen only when the coach's own notes happen to
  name a menu (`coach_reads_menu(notes)`). A game-over screen, an unclicked dialog or an unfocused
  canvas otherwise burns the rest of the game on identical inputs. After 14 unchanged replies the
  guard now plays a probe from the baseline's `UNSTICK` list **plus** `tap r` / `click 500 500; tap
  Enter`, skipping any command already recorded as a no-op on that exact screen — bounded at 14
  probes per game, disabled while a controller or turns hold is active.
* **Score stagnation**: the metric is the best value reached. If the coach's best score reading has
  not risen for 45 s, both prompts now carry a warning that repeating the loop cannot help and to
  change strategy (new panel, upgrade, or a restart for a faster run).
* **Endgame**: in the last 60 s the prompts say the score is the peak, so take the risk that can
  raise it (next level, bigger combo, restart) instead of slow planning.

## Verification (CI-testable, no GPU)

* `python scripts/build_v5.py --check` — the committed notebook is byte-identical to a fresh build.
* every exact-match patch asserts its hit count (a base update cannot silently no-op);
* every code cell parses (`ast.parse` after stripping magics), the serve cell and `QwenAgent`
  class are present, and the fourth patch is the only change to the agent cell;
* the guard cell compiles and only re-binds `QwenAgent` methods, so a runtime failure falls back
  to exact baseline behaviour.

## Submission

`.github/workflows/v5-submit.yml` (manual dispatch or push to `v5-submit.yml`) runs
`scripts/v5_submit.py`: validate -> `kaggle kernels push` (GPU-slot retries) -> wait for the run ->
`kaggle competitions submit -k sonnguyen10/gga-agent-v5-guards -v <version that ran>` and commits
`ops/` records back to the branch. Scores appear ~6 h after submission and are appended to
`SUBMISSIONS.md` by the score poll.
