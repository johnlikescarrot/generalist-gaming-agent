# Notebook and agent analysis

## Evidence status

The only successful top-code snapshot is the preliminary page-level inventory in [`docs/initial-research.md`](docs/initial-research.md) and [`research/notebooks.json`](research/notebooks.json). It is not a cell-by-cell source audit. The latest Actions collection attempt recorded zero entries: the Kaggle API returned HTTP 429 (rate limit) despite the CLI starting successfully; see `collection/report.json` and `top10/ERROR.txt`. Other recent requests also hit rate limits. Do not keep retrying in a loop. The collection workflows now install the missing Kaggle CLI dependency, but a later run should wait for the limit to clear and use a newly rotated `KAGGLE_API_TOKEN` secret. No top notebook source has been successfully analyzed or Kaggle-scored by this branch.

The ranking snapshot (score shown on the Kaggle code page) is:

| Rank | Public notebook | Score |
|---:|---|---:|
| 1 | `ozertuu/gga-agent-0-429` | 0.429 |
| 2 | `kindasomethin/gga-0-415-thinking-coach-fast-actor-turn-mode` | 0.415 |
| 3 | `shoryakumarmishra/gga-rebuild-0-399-credited-kindasomethin` | 0.410 |
| 4 | `dosjannazirbayev/notebook47bfca4f36` | 0.401 |
| 5 | `flexonafft/qwen-you-have-10-minutes-gga` | 0.392 |
| 6 | `kindasomethin/gga-0-388-stateful-thinking-coach-fast-actor` | 0.388 |
| 7 | `goodpjw2008/gga-coach-agent-fixes-noise-a-b-lb-0-388` | 0.388 |
| 8 | `ozertuu/gga-sglang-cache-builder` | 0.387 |
| 9 | `areebbb/gga-0-387-when-should-an-agent-ignore-its-coach` | 0.387 |
| 10 | `dennis6886/gga-agent-qwen-actor-and-background-coach` | 0.386 |

Scores and versions can change. In particular, the displayed best score may belong to an earlier version than the notebook's latest run; do not credit a code change with an earlier version's score without verifying the corresponding source/version.

## Preliminary cross-entry findings

These points summarize public notebook descriptions and the existing preliminary research, not independently verified source implementations:

- Most leading public entries cluster around a Qwen3.8-Flash-Next model served with SGLang and a Pennyroyal cache. They are a related lineage, not ten independent replications.
- A recurring division of labor is a slow, stateful background "coach" for planning and a fast, image-grounded actor for frequent actions. The stated aim is to keep acting while deliberation runs, rather than let every game decision wait on a long model response.
- Repeated engineering themes include short program-commit windows (allowing timed holds/sequences to finish), explicit turn-mode handling, game-area crops, motion/grid helpers, and a Python closed-loop controller that can act between model replies.
- Several descriptions emphasize attribution/recovery: use the observed result of the *previous* action, retain useful lessons after failed attempts, and let the fast actor take over when motion or progress stalls. These claims require source inspection and controlled tests before reuse.
- The public-only baseline is materially below the requested 0.588 target. A repeated submission loop is not an optimization strategy: runs are noisy, take hours to score, and competition submissions are limited.

## Current repository agent

`notebook/agent.py` is a different, model-free exploration policy. It measures image changes, uses per-game action statistics to explore generic action macros, tracks commitment windows, and escalates an unstick sequence on static screens. The offline tests exercise resets, schema adaptation, refusal handling, variety, and stalling. These are useful robustness checks, but image novelty is only a proxy reward: a rapidly changing screen can still represent failure, and a generic bandit does not yet exploit game-specific objectives or the strongest public model/controller stack. Passing offline policy tests is not evidence of a competitive Kaggle score.

## Next experiments after source collection

1. Download all ten source notebooks/metadata/available outputs and the competition archive with the corrected workflow. Preserve the per-entry logs and versions; the collector records declared dataset/competition references, but large model weights and restricted assets may remain unavailable.
2. Compare actual source cells, model/dataset refs, inference-server settings, prompts, actor cadence, coach state, tool/action schemas, frame history, controller timing, and per-game solvers. Separate the best-scoring version from the latest version for each notebook.
3. Build a reproducible baseline before changing policy. Test one factor at a time (for example, prior-action attribution, actor latency, commit duration, progress detector, and stagnation recovery); retain an experiment ledger with run IDs and public scores.
4. Evaluate the existing exploration agent against a task-aware/controller baseline. Use objective-aligned progress where the environment exposes it; do not optimize raw screen change alone. Verify runtime/startup limits, offline dependencies, output schema, and all 32-game behavior.
5. Only after a candidate is validated should it be pushed/submitted. Submit deliberately, stay within Kaggle's five-submissions-per-day limit, and record the returned score and version.

There is no evidence in the repository today that any candidate exceeds 0.588. The score goal is an aspiration, not a guarantee.
