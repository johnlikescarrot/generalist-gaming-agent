# Generalist Gaming Agent research

Research and tooling for the [Kaggle Generalist Gaming Agent competition](https://www.kaggle.com/competitions/generalist-gaming-agent) (competition 165501). The public leaderboard snapshot in [docs/top-entry-research.md](docs/top-entry-research.md) showed a best public score of **0.429** on 2026-12-08. The requested **>0.588** target is not achieved or verified by this repository.

## GitHub Actions workflows

- **Collect top GGA notebook entries** (`.github/workflows/collect-kaggle-top-entries.yml`): manually collects the live score-sorted top ten source notebooks, Kaggle metadata, latest downloadable run outputs and API logs; generates a notebook inventory/keyword report. Results are a seven-day Actions artifact.
- **Download top-10 Kaggle notebooks** (`.github/workflows/download-top10.yml`): manually runs the additional collector in `scripts/download_top10.py`, including its notebook/output/log collection and optional bounded text-only competition-harness extract. Results are also stored as an artifact, not committed back to this branch.
- **Collect public notebook snapshot** (`.github/workflows/collect.yml`): legacy, manually triggered snapshot collector.
- **GGA job runner** (`.github/workflows/gga.yml`): manual-only doctor/collect/analyze/push/submit task runner. It now reads credentials only from Actions secrets and publishes artifacts rather than committing results or credentials to a branch.
- **Push Kaggle notebook and optionally submit** (`.github/workflows/push-submit.yml`): manually pushes a notebook from the repository and can submit its completed Kaggle version only when the dispatch input `submit` is explicitly enabled. This has not been validated against Kaggle in this repository.

## Authentication and safety

Rotate any Kaggle API token pasted into chat or otherwise exposed. Store a fresh token only in the repository's **Settings → Secrets and variables → Actions** as `KAGGLE_API_TOKEN`. Workflows do not accept the token as a dispatch input, log it, or commit it. Do not place it in a notebook, source file, issue, or commit.

The workflows are manual and bounded: there is no schedule or submission loop. The standard API/CLI cannot guarantee downloading every historical log, notebook input, external dataset, model weight, or access-restricted dependency. Collection artifacts expire after seven days. Metadata keeps source references; datasets and model weights are not mirrored by default because they may be large or have separate access/license terms.

## Current research and status

See [the public top-entry snapshot and findings](docs/top-entry-research.md), and [the generated-analysis method](scripts/analyze_notebooks.py). A successful Kaggle-hosted GPU rerun is required to assess an agent; GitHub Actions does not provide Kaggle's RTX Pro 6000 notebook runtime or the leaderboard score. Notebook reuse remains subject to Kaggle rules and each notebook/model/dataset's license and access terms.
