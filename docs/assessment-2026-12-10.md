# GGA corpus and submission assessment — 2026-12-10

## Executive result

The repository already contains a score-descending snapshot of the ten leading public Code-tab entries and their available public artifacts. The top-ten notebook/metadata coverage is 10/10. This is a source archive, not a full mirror of all dependencies: the notebooks declare external Kaggle datasets, model weights, and kernel sources that are not copied wholesale into this repository. Output and log availability is best-effort and varies by entry.

The strongest reproducible public baseline in the archive is `ozertuu/gga-agent-0-429` at 0.429. The latest Kaggle status record (`ops/v5_status.json`, 2026-12-10 14:19:17 UTC) lists three completed scores—submission `59568506` at 0.403, `59555397` at 0.369, and `59556479` at 0.321—and a newly accepted but pending submission `59656882` (`GGA v6: v5 stack + coach every 10s and 1400 coach tokens`). The best completed result remains 0.403; no result above 0.588 is verified. The historical `competitions.participate` denial predates the completed submissions and is not evidence of a current permission failure. The status-only run `48566242755` recorded the separate `gga-agent-v5-guards` kernel as `ERROR`, did not push or submit it, and found one pending competition submission. Do not launch a duplicate submission while that result is pending. A prior C2 V2 attempt (14:01:29 UTC) was rejected with HTTP 400 after its kernel was observed as `RUNNING`; the stored log lacks the full response body, so its exact cause is unconfirmed. This assessment did not dispatch a new Kaggle job or claim a new score.

## Corpus audit

Source bundle: `top10/`; machine-readable coverage: `top10/COMPLETENESS.json`; human-readable index: `top10/INDEX.md`. This tracked archive is the 2026-12-08 snapshot with ten notebooks and ten metadata files. A later GitHub Actions refresh is tracked separately in `downloads/manifest.json` (generated 2026-12-10 14:00:07 UTC): ten ranked code entries with source pulls, best-effort outputs/logs, the two official starters, and the public competition harness. Its rank changes and new entries (`lopure/gga-agent-research` at #4 and `zhitaozou/...` at #10) are analyzed in [`docs/top10-refresh-2026-12-10.md`](top10-refresh-2026-12-10.md). The table below describes only the older `top10/` snapshot:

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
- `submissions/v3-unstick/` is a one-cell, three-hunk candidate that throttles repeated actor/coach work on a frozen screen while probing periodically. It has static parse/diff validation, but no verified score.
- The current registry prioritizes `submissions/v5-synthesis/` and `submissions/v4-synthesis/` ahead of older `v1`/`v2` candidates. `v5-synthesis` now has a hash-pinned deterministic builder; all registry candidates pass static validation. These remain hypotheses, not measured improvements.
- `submissions/synth-v1/` is a separate controller-skill experiment that adds dependency-closed `CtlState` helpers from the 0.401 donor to the **0.429** top public baseline. Its synthetic feature suite passes 22/22 checks, but it is unscored and is not in `research/candidates.json`.
- `solution/notebook.ipynb` and `notebook/` contain additional submission variants. A syntactically valid notebook or successful Kaggle kernel run does not prove a competition score.
- `SUBMISSIONS.md` is a historical ledger rendered 2026-12-08. For newer results, use `ops/summary.json` and `ops/state.json`; the latest tracked ops snapshot records a 0.403 best, still well below 0.588.

## Submission blockers and safe next steps

1. The older `competitions.participate` 403 is historical; later completed competition scores are evidence that submissions succeeded under a subsequent account/configuration. Re-check the current account's permissions only if a fresh attempt returns a permission denial.
2. The repository is public and a Kaggle API token was exposed in old workflow revisions. Inline fallbacks and token dispatch inputs have been removed from the current source tree, but values may remain in Git history. Revoke exposed tokens and store a newly generated token only as the repository Actions secret `KAGGLE_API_TOKEN` (and configure `KAGGLE_USERNAME` if required). Secret rotation/availability was not verified in this assessment.
3. Do not submit a kernel version while its Kaggle status is `RUNNING`. The 14:01 UTC V2 attempt was not accepted; wait for a completed version, then submit that exact version and verify Kaggle returns a submission reference. Respect the account's daily submission quota and any already-running Actions/Kaggle jobs.
4. Poll the official result before comparing against 0.588. The last recorded best is 0.403; no candidate is verified above the target.

The top-entry collector in `scripts/download_top10.py` had missing standard-library imports that prevented a fresh Actions download/import (including ZIP path-safety checks); those imports are repaired and covered by the test suite. No new Kaggle submission or score poll was performed for this assessment.
