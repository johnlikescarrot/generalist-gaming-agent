# Generalist Gaming Agent — research, candidates and submission pipeline

Everything that touches Kaggle runs inside GitHub Actions (the dev sandbox has no route to
kaggle.com). Requests are queued either as a JSON file in `jobs/pending/` (works on any branch) or with
**Actions → GGA run → Run workflow**. Outputs are committed back onto the run's branch under
`out/`, `entries/`, `entries_top/`, `competition/`, `artifacts/` and `submissions/`.

## What is here

| Path | Contents |
|---|---|
| `entries_top/` | all ten top-scoring competition code entries: notebook source, kernel metadata, kernel outputs, logs |
| `entries_top/*/source_cells.json` | the notebook's code cells, flattened for diffing |
| `competition/` | competition data text: `gga/protocol.py`, `gga/scoring.py`, `games.json`, the submission template |
| `analysis/` | our own diffs/feature matrix of the ten entries (nothing downloaded is executed) |
| `ANALYSIS.md`, `docs/top10-analysis.md` | the analysis: the ten entries are one lineage with six independent ideas |
| `SUBMISSIONS.md` | score-ordered ledger of candidates and their Kaggle status |
| `submissions/` | candidate notebooks: `baseline-v1` (0.429 reproduction), `v3`, `v4` |
| `scripts/harvest.py` | download top entries + competition data (never executes them) |
| `scripts/build_v3.py`, `scripts/build_v4.py` | regenerate the candidate notebooks from the upstream ones |
| `scripts/gga_publish.py` | `whoami` / `push` / `wait` / `submit` / `status` against Kaggle |
| `scripts/pipeline.py` | push → poll → submit each candidate, retrying while the GPU-session cap is full |
| `scripts/gga_publish.sh`, `scripts/long_run.sh` | commit job outputs back to the branch, heartbeat for long jobs |

## Candidates

* **v3** — the 0.429 backbone plus three guarded layers: adaptive turn mode, a merge-grid controller,
  and an exploration guard. Any failure falls back to the 0.429 policy.
* **v4** — the 0.388 "fixes" entry (REFLECT lessons, guarded stall recovery, controller auto-resume,
  start-step cap, field rescue) plus the same three layers. Strict superset of verified fixes.

Both use the same inputs as the public notebooks (competition data, `dfranzen/pennyroyal-v253`, the
Qwen3.8-Flash-Next weights and the `ozertuu/gga-sglang-cache-builder` kernel), RTX Pro 6000, internet off.

## Submitting

```
# in GitHub Actions (Actions → GGA run) or as a jobs/pending/*.json file:
python scripts/pipeline.py            # all candidates, priority order
ONLY_SLUG=gga-v4-fixes-plus python scripts/pipeline.py
```

Kaggle caps concurrent GPU sessions per account (shared with any other session using the same token),
so pushes retry with backoff; scores land ~6 h after a submission and are read back with
`python scripts/gga_publish.py status`.

## Honesty notes

No score above 0.588 has been produced by this repository. Public readings of identical code vary by
~0.01 and the public board includes the four sample games while the private board has none of them, so a
single public score is weak evidence. `SUBMISSIONS.md` rows are written only from Kaggle's own records.
Upstream authors keep their attribution and licences; see `submissions/*/NOTICE.md`.
