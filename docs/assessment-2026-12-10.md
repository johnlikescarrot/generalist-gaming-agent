# GGA corpus and submission assessment — 2026-12-10

## Executive result

The repository already contains a score-descending snapshot of the ten leading public Code-tab entries and their available public artifacts. The top-ten notebook/metadata coverage is 10/10. This is a source archive, not a full mirror of all dependencies: the notebooks declare external Kaggle datasets, model weights, and kernel sources that are not copied wholesale into this repository. Output and log availability is best-effort and varies by entry.

The strongest reproducible public baseline in the archive is `ozertuu/gga-agent-0-429` at 0.429. No local or recorded submission is verified above 0.588. The current evidence does not establish that a notebook scoring above 0.588 exists or has been submitted. Prior submission records include Kaggle's `competitions.participate` permission denial; competition participation and a fresh valid API secret are prerequisites to the requested live submission.

## Corpus audit

Source bundle: `top10/`; machine-readable coverage: `top10/COMPLETENESS.json`; human-readable index: `top10/INDEX.md`. Ten notebooks and ten metadata files are present. The leaderboard snapshot in the manifest is:

| Rank | Public score | Entry |
|---:|---:|---|
| 1 | 0.429 | `ozertuu/gga-agent-0-429` |
| 2 | 0.415 | `kindasomethin/gga-0-415-thinking-coach-fast-actor-turn-mode` |
| 3 | 0.410 | `shoryakumarmishra/gga-rebuild-0-399-credited-kindasomethin` |
| 4 | 0.401 | `dosjannazirbayev/notebook47bfca4f36` |
| 5 | 0.392 | `flexonafft/qwen-you-have-10-minutes-gga` |
| 6 | 0.388 | `kindasomethin/gga-0-388-stateful-thinking-coach-fast-actor` |
| 7 | 0.388 | `goodpjw2008/gga-coach-agent-fixes-noise-a-b-lb-0-388` |
| 8 | 0.387 | `ozertuu/gga-sglang-cache-builder` |
| 9 | 0.387 | `areebbb/gga-0-387-when-should-an-agent-ignore-its-coach` |
| 10 | 0.386 | `dennis6886/gga-agent-qwen-actor-and-background-coach` |

The bundle tracks available outputs and execution logs (including notebook outputs, server logs, and a game trace where Kaggle exposed them). A missing output is recorded as unavailable, not silently treated as a successful download. The archived top-ten bundle contains, by rank, 1/1/21/26/22/21/21/22/22/23 output files and 1/1/1/2/2/1/1/2/2/2 logs, respectively. See `top10/COMPLETENESS.json` for exact paths and counts.

The bundle also contains a text subset of the competition harness/assets under `top10/_competition_data_text/`. The full attached dependencies are not all mirrored. In particular, the leading entry metadata references the Pennyroyal wheelhouse, Qwen model weights, an MTP drafter, and the SGLang cache kernel. These are large external Kaggle sources (the recorded cache-preparation log reports 185.40 GB of files); neither the top-ten source archive nor this report claims that all such binary inputs, every historical run log, or access-restricted files were downloaded. Respect source access and licensing terms before mirroring or re-publishing those artifacts.

## Cross-entry analysis

The ten notebooks are largely one lineage rather than ten independent approaches. They share Qwen3.8-Flash-Next served with SGLang and the Pennyroyal environment, a background planning coach plus a fast actor, a 5 Hz controller, and hand-written solvers for the four published sample games. The #1 baseline adds measured operational improvements over #2, including larger precache parallelism, warmup shapes for common screen ratios, controller lead/rollback support, scene-change/game-epoch stale-response guards, faster turn settling, and a commit-aware controller watchdog. The #2 and #3 notebook bodies are near-identical; a much smaller #9 patch is not better than #1. These distinctions are covered in `docs/deltas.md`, `docs/top10-analysis.md`, and `docs/top10-technical-analysis.md`.

The main headroom is not another small timing constant: the four sample-game specialists already perform well, while the private games require stronger generalization. Valuable universal areas are getting out of menus quickly, detecting and restarting after game-over, and improving generic visual control on games without a specialist. Run variance is substantial in the published A/B evidence, so one-factor comparisons against a scored baseline are essential.

## Candidate and validation status

- `submissions/baseline-v1/` preserves the 0.429 public notebook and source metadata.
- `submissions/v3-unstick/` is a one-cell, three-hunk candidate that throttles repeated actor/coach work on a frozen screen while probing periodically. It has static parse/diff validation, but no verified competition score; it is not represented as an improvement.
- `solution/notebook.ipynb` and `notebook/` contain submission notebook variants. A syntactically valid notebook or successful Kaggle kernel run does not prove a competition score.
- The archived `ci_state/submit_history.jsonl` includes a rejection citing missing `competitions.participate` permission. `SUBMISSIONS.md` also records two prior pending entries as of its last refresh (2026-12-08). Neither is evidence of a score above the target.

## Submission blockers and safe next steps

1. Join the competition and accept its rules with the Kaggle account configured for Actions; ensure that account has `competitions.participate` permission.
2. The repository is public and a Kaggle API token was exposed in old workflow revisions. Those inline fallbacks and token dispatch inputs have now been removed from the current source tree, but they may remain in Git history. Revoke any exposed token and issue a fresh one; store it only as the Actions secret `KAGGLE_API_TOKEN` (and configure `KAGGLE_USERNAME` if the workflow requires it). Do not provide a token as a workflow input.
3. Only after permissions and the secret are repaired, use a manual Actions run to build/push the chosen notebook, wait for a completed kernel execution, then submit that exact version. A queued or pending Kaggle submission is not a score. Poll the competition result and compare against 0.588; do not claim the target is achieved until Kaggle returns a score greater than 0.588.

The top-entry collector in `scripts/download_top10.py` also had missing standard-library imports that prevented a fresh Actions download/import (including its ZIP path-safety checks); those imports are repaired and covered by the test suite. No Kaggle submission or score poll was run as part of this assessment: the repository's latest recorded API evidence shows an access denial, and reusing a disclosed token would be unsafe.
