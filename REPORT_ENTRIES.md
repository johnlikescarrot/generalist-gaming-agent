# Top 10 public GGA code entries — source and artifact audit

Snapshot bundled in this repository: 2026-12-08 UTC. The source corpus lives in `top10/`; the machine-readable coverage record is `top10/COMPLETENESS.json`. Entries are ordered by the public Code-tab score at collection time. This is a frozen snapshot, not a live leaderboard query.

## Coverage and ranking

| # | Public score | Kaggle entry | Cells (code) | Python lines | Output files | Logs | Assessment |
|---:|---:|---|---:|---:|---:|---:|---|
| 1 | 0.429 | [ozertuu/gga-agent-0-429](https://www.kaggle.com/code/ozertuu/gga-agent-0-429) | 34 (21) | 5,566 | 1 | 1 | strongest public agent snapshot; Qwen coach/actor/controller + sample solvers |
| 2 | 0.415 | [kindasomethin/gga-0-415-thinking-coach-fast-actor-turn-mode](https://www.kaggle.com/code/kindasomethin/gga-0-415-thinking-coach-fast-actor-turn-mode) | 34 (21) | 5,384 | 1 | 1 | earlier turn-mode baseline in the same lineage |
| 3 | 0.410 | [shoryakumarmishra/gga-rebuild-0-399-credited-kindasomethin](https://www.kaggle.com/code/shoryakumarmishra/gga-rebuild-0-399-credited-kindasomethin) | 34 (21) | 5,384 | 21 | 1 | close rebuild/fork; outputs include solver and agent files |
| 4 | 0.401 | [dosjannazirbayev/notebook47bfca4f36](https://www.kaggle.com/code/dosjannazirbayev/notebook47bfca4f36) | 35 (22) | 6,376 | 26 | 2 | broad multi-genre patch set; adds `carsonrodrigues/py312-portable` |
| 5 | 0.392 | [flexonafft/qwen-you-have-10-minutes-gga](https://www.kaggle.com/code/flexonafft/qwen-you-have-10-minutes-gga) | 30 (22) | 5,414 | 22 | 2 | turn-based settling and mouse-control adaptations |
| 6 | 0.388 | [kindasomethin/gga-0-388-stateful-thinking-coach-fast-actor](https://www.kaggle.com/code/kindasomethin/gga-0-388-stateful-thinking-coach-fast-actor) | 34 (21) | 5,325 | 21 | 1 | persistent coach journal / stateful planning |
| 7 | 0.388 | [goodpjw2008/gga-coach-agent-fixes-noise-a-b-lb-0-388](https://www.kaggle.com/code/goodpjw2008/gga-coach-agent-fixes-noise-a-b-lb-0-388) | 36 (21) | 5,696 | 21 | 1 | useful ablation record; its own A/B discussion shows substantial score noise |
| 8 | 0.387 | [ozertuu/gga-sglang-cache-builder](https://www.kaggle.com/code/ozertuu/gga-sglang-cache-builder) | 34 (21) | 5,707 | 22 | 2 | primarily serving/cache infrastructure, not an independent agent policy |
| 9 | 0.387 | [areebbb/gga-0-387-when-should-an-agent-ignore-its-coach](https://www.kaggle.com/code/areebbb/gga-0-387-when-should-an-agent-ignore-its-coach) | 36 (22) | 5,661 | 22 | 2 | gates stale or context-mismatched coach advice; also references an extra test-set dataset |
| 10 | 0.386 | [dennis6886/gga-agent-qwen-actor-and-background-coach](https://www.kaggle.com/code/dennis6886/gga-agent-qwen-actor-and-background-coach) | 24 (22) | 5,583 | 23 | 2 | actor/coach handoff variant in the shared lineage |

Coverage check: **10/10 notebook sources and 10/10 metadata files** are present, with public output/log artifacts where the API exposed them. Output counts are collected files, not a claim that every historical run artifact was available. “Source complete” in the manifest means notebook + metadata were obtained; it does **not** mean all attached model weights, all dataset payloads, every historical version/log, or restricted input assets were mirrored. The four published practice-game assets and harness text are present under `downloads/competition_data/` and `top10/_competition_data_text/`; large model/dataset inputs remain dependencies, not part of the source-completeness guarantee.

## Cross-entry conclusions

1. **The top ten are mostly one family, not ten independent algorithms.** Entries 1–10 repeatedly fork a Qwen3.8-Flash-Next W4A16 model served locally by SGLang, using a stateful slower coach, a faster image/action actor, a coach-written closed-loop controller, and the same offline model/cache dependencies. Similar lineage means the scores are correlated evidence.
2. **The #1 public-code baseline is the soundest starting point.** Its important engineering ideas are delayed action/effect attribution, a bounded program-commit window (let timed actions finish), game-area cropping and coordinate grounding, stale-plan rejection, asynchronous coach planning, turn-mode settling, recovery/opening probes, and hand-written solvers for the four visible sample games.
3. **Ablations are noisy.** The entries' own reports show run-to-run movement and experiments that failed their expected bar. Do not infer causality from a single leaderboard delta; preserve a baseline, vary one behavior at a time, and compare repeated runs on the hidden-game distribution.
4. **The >0.588 goal is not evidenced by the public corpus.** The best source here reports 0.429. The private #1 of 0.588 does not disclose its policy in this repository. Sample-game solvers cannot establish private generalization; the key remaining problem is stronger generic play across unfamiliar games, especially starting games promptly, maintaining a positive score, and sustaining good closed-loop control.

## Candidate and evaluation state in this checkout

- `submissions/baseline-v1/` is the 0.429 public notebook baseline.
- `submissions/v1/gga-improved-v1.ipynb` is the top-10 synthesis candidate; its sibling notebook is historical material. The directory's `kernel-metadata.json` selects `gga-improved-v1.ipynb` as `code_file`. Candidate validation and submission helpers now honor that explicit selection rather than failing on multiple notebooks.
- `submissions/v2/gga-high-performance.ipynb` is another unscored candidate.
- `submissions/v3-unstick/` documents an additive, one-cell throttle for repeatedly frozen screens, but no official score for it is recorded.
- Candidate notebooks compile and satisfy the static Kaggle metadata/server checks. That is **not** a runtime or score result. No notebook in this checkout has a verified score above 0.588.

The checked-in Kaggle attempt logs from 2026-12-08 include a 403 `competitions.participate` permission denial, and the recorded account state also reported pending-submission/GPU-session limits at that time. Kaggle must authorize the account for the competition before a notebook can be submitted. There is no submission-success receipt in this branch's validated candidate ledger, so successful competition submission is not claimed.

## Files for reproducibility

- `top10/COMPLETENESS.md` and `.json`: per-entry notebooks, metadata, outputs, logs, and retrieval errors.
- `top10/INDEX.md` and `top10/index.json`: extracted notebook summaries, dependency metadata, and the local harness inventory.
- `docs/top-entry-research.md`, `docs/top10-technical-analysis.md`, and `docs/deltas.md`: architecture and code-level comparative findings.
- `submissions/` and `research/candidates.json`: candidate notebook variants and their submission configuration.

Downloaded notebooks and run outputs were inspected statically; the repository does not execute arbitrary downloaded notebook code during collection.