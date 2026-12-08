# Top-10 delta analysis (competition 165501, downloaded 2026-12-08)

All top public entries share one lineage (nihilisticneuralnet QwenFN agent ->
kindasomethin coach/actor -> ozertuu 0.429). They are NOT independent
architectures: #3 == #2 byte-identical, #9-latest == #1 + 1 validation cell.

Bundle: `top10/` (6/10 notebooks pulled; #4/#5/#6/#8 pulled on re-run —
their `output/` dirs with agent code, solvers, logs and traces ARE present).

## Common stack (all)

Qwen3.8-Flash-Next (W4A16 AutoRound + MTP drafter) via SGLang on RTX Pro 6000,
stateful background thinking coach (64k ctx, COACH_THINK=2000) + fast 1-image
actor + program-commit (COMMIT_MAX_S=1.5) + game-area crop + turn-mode + grid
overlay + Python closed-loop controller (`ctl`, 0.2 s cadence) + scripted
sample-game solvers (`solvers/{asteroid_capitalist,blarglike,cavebots,off_line}.py`,
dispatched by game_id; `solvers.generic` otherwise). Serving: port 8001,
`flashnext`, mem_fraction 0.94, max_running_requests 2, ~115-235 tok/s.

## #2 (0.415) -> #1 (0.429): the verified +0.014 delta

Startup/serving:
- Precache threads 8 (was 3); SERVE_AT_S 13.5 min (was 13.0); FULL_COMMIT=True
  (commit run also starts the server = full smoke test).
- Warmup pre-compiles SGLang kernels for BOTH 1024x640 (16:10) and 1024x576
  (16:9) actor frames (was one 640x360) -> faster first replies.

Agent (cell 13, ~200 changed lines):
- Controller aim prediction: `update_motion` velocity tracking + `s.lead(blob,
  seconds)` exposed to coach-written controllers + documented in CTL_COACH.
- `ctl_trial`: dry-run a newly compiled controller on the last 3 pixel views
  before live activation; reject on error/unreadable command.
- Stale-guard: `coach_reply_can_act` (replies arriving after a BIG scene change
  can observe but not act) + `game_epoch` (drop replies from a previous game).
- Faster turns: TURN_SETTLE_S 0.8 (was 1.2), TURN_SETTLE_MAX_S 3.0 (was 4.0).
- New program ops: `scroll X Y DY` (single-op + PageDown/PageUp fallback) and
  `clear` (Ctrl+A + Backspace fallback for pre-filled inputs); parser + help
  text updated.
- Turn-based/grid prompt tip (`_TB_TIP` -> SYSTEM_ACT + SYSTEM_PLAN): read HUD
  first, plan route, never repeat no-op moves.
- Robustness: new-game detection incl. reload/relaunch receipts; clamped
  coordinate mapping (`pix`, pointer init); MODE field in coach reply regex
  (case-insensitive); grid-overlay layer cache (perf).
- Controller watchdog: drop on 'no command for five seconds'; resend only
  untimed single hold/keys/move; commit-aware skip while a program plays.

## #7 (0.388): OURS_* experiment (n1-era base, net NEGATIVE vs #1)

Additive flags in the agent: OURS_FIELDS (rescue non-standard coach fields),
OURS_REFLECT (REFLECT failure-review field -> persistent reflection memory),
OURS_CTL_RESUME (stop controller on scene change, resume after pause),
OURS_CTL_QUIET (no-command timeout 15 s vs 5 s), OURS_STALL_FRAME (send a
previous + current frame pair to the actor when stuck), OURS_STALL_ACT/B7
(play the coach's fresh ACT once when frozen>=3 or looping). OURS_START_CAP is
defined but unused. n1 already has frozen counter + UNSTICK cycle + loop
detection; #7 scored 0.041 below #1, so none of these is verified helpful.

## #9 (0.387): scored version NOT in bundle

Latest version == #1 + 1 RTX-validation cell (jam-fixture harness). The
"ignore its coach" idea lives in an earlier scored version we did not pull.
Do not attribute 0.387 to the downloaded code.

## #10 (0.386), #4 (0.401), #5 (0.392), #6 (0.388)

- #10: n1-era code, different cell layout (dispatch at cell 13). No mapped edge.
- #4/#5/#6: notebooks missed by first pull (429); outputs present (solvers,
  o1 package, serve.log, and #4's game-trace.json: 62 act + 137 ctl decisions
  on asteroid_capitalist). Pending re-download analysis.
- #8 (0.387): SGLang cache builder (infra notebook, not an agent).

## Sample-game solvers (in `*/output/solvers/`)

Scripted solvers exist for all 4 sample games and are dispatched by game_id
(BRIEFS fallback when game_id is absent). Public score includes the 4 sample
games (already near cap) + 12 hidden public games; private = other 16.
Gains toward >0.588 must come from hidden-game generalisation, not sample
overfit. The private #1 (0.588, dfranzen) is not public.

## v1 strategy (this repo)

v1 = #1 verbatim + credit header: verifies push/submit pipeline and sets our
baseline (~0.429 expected, noise 0.001-0.01). v2+ = one-factor changes, e.g.:
(1) stall-coach-act guard, (2) reflect memory, (3) adaptive turn settle,
(4) controller lead tuning, (5) actor self-consistency. Max 5 submissions/day;
~6 h to score; never bundle untested ideas.
