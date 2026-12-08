# Candidate analysis (pre-evaluation)

## Evidence available

`docs/initial-research.md` is a public-page snapshot from 2026-12-08, not a source-code audit. The listed best public notebook score was 0.429; the often-mentioned 0.588 is a leaderboard reference, not a result for this repository. Public pages describe a shared family of Qwen/SGLang notebooks with a stateful background coach, fast actor, controller timing/commit windows, turn-mode guards, and game-specific helpers. Those descriptions are author claims; the ten current code entries, versions, output files, attached data, and runtime logs still need to be collected and compared before attributing score gains.

Run one of the manual collection workflows and inspect its artifact. The scripts only inventory and statically inspect downloaded code; they do not execute it. Access failures or missing output/log pages must be treated as gaps, not as evidence that a notebook has no such assets.

## Our candidate: `notebook/agent.py`

The current policy is an offline exploration baseline: it creates generic action macros from the controls text, uses UCB-style selection, estimates reward from coarse luminance changes, tries saliency-based pointer actions, and escalates inputs after static screens. Its main strengths are near-zero model startup, deterministic operation, schema-aware action construction, and graceful handling of missing observations.

Its largest weakness is objective mismatch: pixel change is not game progress. Animations, camera motion, or failure screens can receive positive reward, while a useful action in a visually static state can be penalized. Generic macros also lack semantic state, game-specific goals, object/score understanding, and the coach/actor or cached model stack described by the leading public notebooks. The design is therefore a testable fallback, not a basis for claiming >0.588.

## Required next experiments

1. Compare source and metadata for the top ten entries, including the best-scoring versus latest notebook versions, model/dataset sources, action protocol, timeout behavior, and saved outputs/logs.
2. Establish repeatable local smoke tests for the harness contract and per-game state reset; test each controller change independently.
3. Measure completion/progress per game against repeated seeds where available. Do not use raw frame-change count as the sole objective.
4. Only after validating the candidate in Kaggle's permitted environment, submit manually and record the resulting public score and version in `SUBMISSIONS.md`. Do not automate repeated submissions or infer a private score from a public one.
