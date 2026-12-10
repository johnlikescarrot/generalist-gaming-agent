# v4-turn-live-bailout — unscored controlled candidate

## Provenance

This candidate starts from the unmodified notebook source for the highest-scoring public Code-tab entry in the repository snapshot: `ozertuu/gga-agent-0-429` (0.429, snapshot dated 2026-12-08). It retains the upstream attribution in the source notebook and the generated provenance cell.

## Single behavioral change

The baseline holds `MODE: turns` and returns `skip` after a coach action. This variant monitors autonomous screen motion after the existing `TURN_QUIET_S` window. Four consecutive observations with motion at or above `TURN_LIVE_EPS` release the turn hold so the existing fast actor can take over. A non-moving observation resets the counter.

The counter is initialized from `_new_game`, not only the agent constructor: the competition inference server reuses one `Agent` instance across the 32 games, so per-game state must be reset explicitly.

The model/server stack, prompts, action parser, controller, sample-game solvers, startup settings, and Kaggle input sources are otherwise unchanged. No V34 replay cap or additional tuning knobs are bundled.

## Evidence and limitations

Top-entry #5 describes a turn-live handoff in a 0.392 submission, and #10 documents a four-frame handoff against a 0.343 observation. Those are not controlled measurements of this isolated patch on the 0.429 baseline, so this is an experiment—not a score claim. The highest confirmed public source in the collected corpus remains 0.429. The 0.588 leaderboard target has not been reached or independently verified.

The notebook has been generated from the versioned patch spec and is statically validated. It has **not** been run on Kaggle or scored; local validation cannot reproduce the private GPU/model stack or hidden games.
