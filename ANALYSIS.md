# Candidate analysis and evidence limits

## Public-entry survey

`docs/top-entry-research.md` records a public-page snapshot from 2026-12-08, not an independent source-code audit. Its best public notebook score was 0.429; 0.588 is a leaderboard reference, not a result for this repository. The public descriptions indicate a related Qwen/SGLang family using a stateful coach, fast actor, timing-correct action latch/commit handling, closed-loop control, game-mode routing, and game-specific helpers. These are author claims, not controlled ablations. Run the manual archive workflow and compare best-scoring and latest versions before making implementation claims.

## Current local baseline

`notebook/agent.py` is a low-latency, model-free exploration policy. It builds generic action macros from the controls brief, selects them with a UCB-style bandit, and uses coarse luminance changes as a proxy reward. It also has a saliency click heuristic, schema-aware action rendering, per-game reset, and an escalating unstick sequence.

Its main limitation is objective mismatch: visual change is not game progress. Animations, scrolling, or failure screens can receive positive reward; useful moves in a static scene can be penalized. The policy has no semantic game-state understanding, no objective/score parser, no model-based coach, and no game-specific solvers. Passing the offline interface tests only shows that the agent produces structurally valid actions on synthetic cases; it says nothing about competition score. This baseline should not be described as high-performing or expected to exceed 0.588.

## Archive analysis and candidate generation

`scripts/archive_top10.py` records the score-ranked public entries, best/current source versions, metadata sources, available outputs, and file hashes. `scripts/process_archive.py` statically compares the archived notebooks, summarizes model/controller features and constants, and can assemble a baseline-derived candidate with an action-safety guard. It never executes archived notebook code. The generated candidate is still unscored and is not evidence of improvement; attribution, licensing, data-sharing rules, and offline Kaggle dependencies must be checked before any push.

The separate `scripts/collect.py` attempts to retrieve the latest sources, outputs, execution logs, competition files, and dataset/competition inputs named in metadata. Kaggle may withhold private logs, large outputs, model payloads, or inaccessible resources; report failures rather than treating them as absent.

## Experiments required before claiming a score

1. Compare the exact best-scoring and latest versions, record source hashes and all data/model references, and inspect saved run logs/outputs.
2. Establish a baseline through Kaggle's permitted evaluation environment and repeat it to estimate run variance.
3. Change one factor at a time—action timing/commit semantics, coach/actor cadence, perception/cropping, controller, or game-specific solvers—and record per-run results.
4. Prioritize improvements that generalize to hidden games, not only the public practice games. A public score does not establish private leaderboard performance.
5. Record an actual Kaggle version and score in `SUBMISSIONS.md` only after a completed competition run. Continuous submissions are not automated because submission limits and competition rules apply.
