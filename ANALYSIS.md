# Generalist Gaming Agent: preliminary top-entry analysis

**Snapshot date:** 2026-12-08 UTC

**Evidence:** `docs/initial-research.md`, `research/notebooks.json`, and public notebook-page descriptions captured in the repository. This is a preliminary architecture review, **not** a source-code audit of all ten entries: the current `collection/` tree contains listing/auth logs and a small report, not the ten downloaded notebooks. Use the manual Actions research workflows to retrieve notebook sources, metadata, and available outputs/logs before treating any implementation detail below as verified.

## Public score snapshot

The recorded public-page snapshot was sorted by best displayed public score. Scores are noisy and may change; several notebooks' displayed latest versions did not match their best-scoring versions.

| Rank | Notebook | Best public score | Initial page-level note |
|---:|---|---:|---|
| 1 | `ozertuu/gga-agent-0-429` | 0.429 | Best public reference; page describes a Qwen/SGLang coach + actor stack. |
| 2 | `kindasomethin/gga-0-415-thinking-coach-fast-actor-turn-mode` | 0.415 | Related coach/actor lineage; turn-mode handling. |
| 3 | `shoryakumarmishra/gga-rebuild-0-399-credited-kindasomethin` | 0.410 | Rebuild/credit-attribution changes based on the same lineage. |
| 4 | `dosjannazirbayev/notebook47bfca4f36` | 0.401 | Best score was attached to an earlier version than the latest displayed one. |
| 5 | `flexonafft/qwen-you-have-10-minutes-gga` | 0.392 | Related Qwen stack; page describes actor yielding and retained lessons. |
| 6 | `kindasomethin/gga-0-388-stateful-thinking-coach-fast-actor` | 0.388 | Stateful coach + fast actor. |
| 7 | `goodpjw2008/gga-coach-agent-fixes-noise-a-b-lb-0-388` | 0.388 | Coach/fix/noise iteration in the shared lineage. |
| 8 | `ozertuu/gga-sglang-cache-builder` | 0.387 | Model-server/cache infrastructure rather than an independent agent family. |
| 9 | `areebbb/gga-0-387-when-should-an-agent-ignore-its-coach` | 0.387 | Coach/actor arbitration. |
| 10 | `dennis6886/gga-agent-qwen-actor-and-background-coach` | 0.386 | Background coach + actor. |

The recorded top public score is 0.429, while 0.588 is the private-leaderboard target noted in the snapshot. **No solution in this repository has been shown to exceed 0.588.** A leaderboard result is not inferred from notebook titles or local tests.

## What the page descriptions suggest (not yet code-verified)

The ten entries are not ten independent approaches. Most of the leading entries appear to share a Qwen 3.8 Flash Next family served through SGLang, with W4A16 AutoRound weights and an MTP drafter/cache dataset. The associated agent pattern is:

1. A **fast actor** makes frequent, low-latency actions from a recent frame.
2. A **slower stateful coach** maintains game context, proposes a plan, and is consulted on a less frequent cadence.
3. A **closed-loop controller** continues acting between model replies (the page descriptions mention roughly 0.2-second control steps), with action-program commitment and feedback attribution.
4. **Turn/mode guards and image cropping** reduce invalid actions and focus model input on the game area.
5. **Game-specific helpers** and compact memory/lesson mechanisms may complement the general policy.

The score deltas attributed to individual changes are author claims until the best-scoring notebook version, source, logs, and output metadata are downloaded and compared. In particular, do not attribute an entry's best score to its latest version without checking the version IDs.

## Current repository baseline

`notebook/agent.py` is an exploration-first, model-free fallback. It uses coarse frame differencing as a reward signal, a per-game UCB-style macro selector, action-schema adaptation, timed-program commitment, and a static-screen unstick ladder. Its offline tests establish basic robustness and control diversity only; they do not measure game progress or Kaggle score. The current baseline is architecturally different from the model-backed public leaders and should not be described as a validated high-scoring submission.

## Recommended experiment sequence

1. **Collect exact evidence.** Run the manual top-entry workflow with a rotated `KAGGLE_API_TOKEN` repository secret. Compare each notebook's best-scoring and latest versions; save metadata, declared input-source references, available outputs/logs, and numeric public scores where available. Never execute a downloaded notebook merely to inspect it.
2. **Reconstruct the leading control loop.** First reproduce the legal, attribution-preserving public baseline with its declared model/dataset dependencies. Verify startup time, memory/GPU use, action schema, crop geometry, actor cadence, coach cadence, timeout behavior, and public-vs-private game coverage.
3. **Ablate one factor at a time.** Compare actor-only, coach-only, and coach+actor; test cadence, crop, program commitment, action-feedback attribution, turn-mode guard, and memory separately. Keep a fixed notebook version for every attempt.
4. **Evaluate robustly.** Public score is noisy and only covers a subset of games. Use repeated public runs where permitted, inspect per-game failures, and avoid tuning to one lucky score. Keep local tests for protocol correctness separate from score claims.
5. **Submit deliberately.** Kaggle's recorded limit is five submissions per day and scoring can take hours. Submissions remain manually dispatched and opt-in; do not run an unbounded retry or continuous-submit loop.

## Data, credentials, and status

The public repository is not an appropriate place to commit competition inputs, private datasets, or large notebook outputs. Actions artifacts are short-lived and should be treated as readable by repository collaborators; the default collection paths therefore retain notebook metadata/input references but do not commit raw competition archives. Confirm competition rules and source licenses before sharing any fetched material.

The token supplied in the request is treated as exposed. Revoke/rotate it in Kaggle and add the replacement only as the repository Actions secret `KAGGLE_API_TOKEN`; current workflows no longer accept it as a dispatch input or hard-code it. A token previously appeared in a workflow revision, so removing it from the current tree does not erase it from Git history.
