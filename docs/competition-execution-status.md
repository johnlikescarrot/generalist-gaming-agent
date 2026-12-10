# Competition execution status (2026-12-10)

## Source review and corpus coverage

The tracked public-source bundle is `top10/`, with corroborating downloads in `entries/` and the newer Actions refresh in `downloads/`. `top10/COMPLETENESS.json` is the 2026-12-08 snapshot (10/10 score-ranked notebooks and metadata, 180 available run-output files, 15 execution logs). `downloads/manifest.json` was regenerated 2026-12-10 13:55:42 UTC and records the refreshed ten ranked entries, two starters, and public harness; rank changes and new entries are summarized in [`top10-refresh-2026-12-10.md`](top10-refresh-2026-12-10.md). Both collections have best-effort outputs/logs; large model weights and all dataset payloads are not mirrored. The detailed source-level comparison is in [`ANALYSIS.md`](ANALYSIS.md), [`deltas.md`](deltas.md), and [`top10-technical-analysis.md`](top10-technical-analysis.md).

The ten entries are not ten independent strategies. They share the same Qwen3.8-Flash-Next/SGLang/Pennyroyal stack, fast actor plus background coach, and sample-game solvers. The most defensible broadly applicable mechanisms found in the source are lower idle latency, returning control to the fast actor when a turn-mode game is live, avoiding repeated actions on unchanged scenes, and rejecting stale advice. The V43 bailout was author-reported at 0.343 → 0.392 on a different baseline; it is not a measurement of this repository's combined candidate.

**Coverage caveat:** “complete” in the manifest means notebook/source and metadata coverage, plus best-effort public outputs/logs. Kaggle's API does not expose every historical run artifact or every private/access-restricted input, and the browser's `excludeNonAccessedDatasources=true` filter has no direct CLI equivalent. The tracked harness snapshot is not a mirror of every referenced dataset, model weight, or kernel dependency. Do not interpret this bundle as a license or access grant for upstream data.

## Candidate notebook

`notebook/gga_submission.ipynb` is generated from the top public 0.429 source with V43 and V34. The repository also tracks static-validated `v4` and `v5` synthesis candidates, plus `submissions/synth-v1/`, a separate 0.429-baseline + donor controller-skill experiment whose synthetic feature checks pass. These remain unscored experiments; they do not establish an improvement. The current candidate registry prioritizes `v5-synthesis`. The baseline-derived notebook can be rebuilt byte-for-byte with:

```bash
python ci/build_candidate.py
python ci/build_candidate.py --check
```

The static check covers code-cell syntax, the GGA server entry point, required model/dependency references, and both added guards. It does **not** run the proprietary GPU/model stack or establish a competition score. The latest Kaggle status record (`ops/v5_status.json`, 2026-12-10 14:19:17 UTC) has three completed scores—0.403, 0.369, and 0.321—and a new accepted submission `59656882` pending score; the best completed result is still 0.403. No result above 0.588 is established.

## Submission blocker

`submissions/state.json` preserves an older HTTP 403 `competitions.participate` denial. Later ops records include accepted, completed submissions and pending reference `59656882`, so that historical denial is not evidence of the current permission state. A separate V5 status-only run at 14:19 UTC reported the `gga-agent-v5-guards` kernel as `ERROR`; it did not push or submit it. The 14:01 C2 V2 attempt also failed after its kernel was still `RUNNING` at the status check (HTTP 400, no reference). Wait for the pending score and do not submit a kernel version until its Kaggle run is complete; the stored log does not include the full HTTP 400 body.

A fresh Kaggle token must be stored as the repository Actions secret `KAGGLE_API_TOKEN`; secret rotation/availability was not verified in this assessment. The formerly hard-coded credential was removed from current workflow files but remains in public Git history and must be considered revoked. The submission limit and asynchronous scoring delay also mean a public score cannot be promised synchronously.
