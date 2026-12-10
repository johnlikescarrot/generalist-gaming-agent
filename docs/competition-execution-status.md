# Competition execution status (2026-12-10)

## Source review and corpus coverage

The tracked public-source bundle is `top10/`, with corroborating downloads in `entries/` and `downloads/`. `top10/COMPLETENESS.json` records 10/10 score-ranked notebooks and metadata files, 180 available run-output files, and 15 execution logs. The bundle also includes the available competition-harness files and public game assets listed in its inventory. The detailed source-level comparison is in [`ANALYSIS.md`](ANALYSIS.md), [`deltas.md`](deltas.md), and [`top10-technical-analysis.md`](top10-technical-analysis.md).

The ten entries are not ten independent strategies. They share the same Qwen3.8-Flash-Next/SGLang/Pennyroyal stack, fast actor plus background coach, and sample-game solvers. The most defensible broadly applicable mechanisms found in the source are lower idle latency, returning control to the fast actor when a turn-mode game is live, avoiding repeated actions on unchanged scenes, and rejecting stale advice. The V43 bailout was author-reported at 0.343 → 0.392 on a different baseline; it is not a measurement of this repository's combined candidate.

**Coverage caveat:** “complete” in the manifest means notebook/source and metadata coverage, plus best-effort public outputs/logs. Kaggle's API does not expose every historical run artifact or every private/access-restricted input, and the browser's `excludeNonAccessedDatasources=true` filter has no direct CLI equivalent. The tracked harness snapshot is not a mirror of every referenced dataset, model weight, or kernel dependency. Do not interpret this bundle as a license or access grant for upstream data.

## Candidate notebook

`notebook/gga_submission.ipynb` is generated from the top public 0.429 source with V43 and V34. The repository also tracks static-validated `v4` and `v5` synthesis candidates. These remain unscored experiments; they do not establish an improvement. The current candidate registry prioritizes `v5-synthesis`. The baseline-derived notebook can be rebuilt byte-for-byte with:

```bash
python ci/build_candidate.py
python ci/build_candidate.py --check
```

The static check covers code-cell syntax, the GGA server entry point, required model/dependency references, and both added guards. It does **not** run the proprietary GPU/model stack or establish a competition score. The latest tracked Kaggle ops snapshot (`ops/summary.json`, 2026-12-10 13:53:36 UTC) records three completed scores—0.403, 0.369, and 0.321—so the best recorded result is 0.403. No result above 0.588 is established.

## Submission blocker

`submissions/state.json` preserves an older HTTP 403 `competitions.participate` denial. Later ops snapshots record three completed submissions, so that historical denial is not evidence of the current permission state. A subsequent `ops/last_submit.json` at 14:01 UTC records a V2 submission attempt while its kernel status was still `RUNNING`; Kaggle returned HTTP 400 and no submission reference was created. The full API response body is not present, so the exact rejection reason is unknown. Wait for a completed kernel version and respect any in-flight submission workflow before retrying.

A fresh Kaggle token must be stored as the repository Actions secret `KAGGLE_API_TOKEN`; secret rotation/availability was not verified in this assessment. The formerly hard-coded credential was removed from current workflow files but remains in public Git history and must be considered revoked. The submission limit and asynchronous scoring delay also mean a public score cannot be promised synchronously.
