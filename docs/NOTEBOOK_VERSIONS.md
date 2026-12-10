# Candidate notebook ladder (status snapshot: 2026-12-10)

The best public notebook in the collected Code-tab snapshot is `ozertuu/gga-agent-0-429` at **0.429**. The private leaderboard target of **>0.588** remains unverified for every local candidate. No candidate below is described as scored or improved unless Kaggle returns a score for its exact notebook hash.

The `research/candidates.json` queue is ordered by test priority, not by an observed score: the candidates have not been scored yet. Once results arrive, promote and order notebooks by their verified Kaggle public scores, preserving the exact notebook hash, kernel version, and submission reference.

## Manual candidate queue

| Queue priority | Candidate | Base / change | Kaggle score status |
|---:|---|---|---|
| 0 | `v5` (`submissions/v5-synthesis/`) | Public 0.429 baseline plus the v4 synthesis, reflection/failure notes, guarded stall recovery, controller quiet/resume changes, and the turn-live handoff. See its `CHANGES.md`. | Unscored; no gain claimed. |
| 1 | `v4` (`submissions/v4-synthesis/`) | Public 0.429 baseline plus v3-unstick frozen-screen throttle, score-stagnation/endgame advice, and bounded cycle/scroll guards. See its `CHANGES.md` and provenance. | Unscored; no gain claimed. |
| 2 | `v4_turn_live_bailout` (`submissions/v4_turn_live_bailout/`) | One-factor V43-style ablation on the same baseline: four consecutive autonomous-motion frames after `TURN_QUIET_S` release turn hold and return control to the existing fast actor. The per-game counter resets in `_new_game`. | Unscored; not submitted. This isolates the handoff from the other v4/v5 changes. |
| 3 | `v1` (`submissions/v1/gga-improved-v1.ipynb`) | Earlier top-10 synthesis candidate. `notebook_file` explicitly selects the intended notebook in a directory that also contains a historical notebook. | Unscored in the latest local snapshot. |
| 4 | `v2` (`submissions/v2/gga-high-performance.ipynb`) | Public-baseline candidate with deterministic environment and action guards. | Unscored in the latest local snapshot. |

`submissions/v5-guards/` is a separate generated candidate with a V43 live-turn bailout, V34 replay cap, and additive stuck/score/endgame hooks. It is handled by `scripts/build_v5.py` and `.github/workflows/v5-submit.yml`, not by the manual candidate queue above. `notebook/gga_submission.ipynb` is another reproducible V43/V34 candidate. These variants have no verified score either.

## Evidence and interpretation

The ten collected public notebooks largely share a Qwen/SGLang/Pennyroyal lineage; they are not ten independent policy benchmarks. The entry notes mention turn-live handoff variants, and one author reports a 0.343-to-0.392 change alongside other changes. That is not an isolated A/B score for the v4 ablation here and must not be used as its expected result.

The 0.429 score belongs to the public source entry, not to an account-specific run of the baseline or any local variant. Local syntax, notebook, metadata, and diff checks do not reproduce the GPU/model stack or hidden games. A completed kernel run is not proof of a competition submission, and a pending submission is not a score.

## Submission order and safeguards

- Use the explicit candidate queue and one controlled run at a time; record the exact notebook hash and Kaggle kernel version.
- Do not launch authenticated Actions until all exposed Kaggle credentials have been revoked, a fresh token has been configured as the repository Actions secret, and the Kaggle account has `competitions.participate` access.
- Poll Kaggle for the returned public score, then reorder/promote candidates by verified score. Do not claim the >0.588 target until Kaggle reports a value above it.
