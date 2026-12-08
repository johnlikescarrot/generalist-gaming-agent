# Generalist Gaming Agent research

This repository contains a bounded Kaggle notebook research workflow for the Generalist Gaming Agent competition.

- [Public leaderboard snapshot and initial strategy analysis](docs/top-entry-research.md)
- [Collect the current top ten notebooks and downloadable run outputs](.github/workflows/collect-kaggle-top-entries.yml)

## Run the research collector

1. Rotate any Kaggle API token that has been pasted into chat or otherwise exposed. Add the fresh token in the GitHub repository's **Settings → Secrets and variables → Actions** as `KAGGLE_API_TOKEN`; never put the token in a workflow, notebook, commit, or issue.
2. In GitHub, open **Actions → Collect top GGA notebook entries → Run workflow**.
3. Download the `gga-top-10-entries-*` artifact from that run. It contains source notebooks, Kaggle metadata, latest downloadable outputs, collection logs, and a SHA-256 manifest.

The collector is manually triggered, reads a live score-descending listing, and retains its archive for seven days. Kaggle's CLI does not expose a complete copy of all attached input datasets or private run logs. The workflow records source references rather than mirroring potentially huge or restricted inputs. It does not automatically upload or submit notebook versions to the competition.

## Important limits

A public score is not a verified private score. Kaggle's competition rerun needs its hosted GPU/runtime and a notebook submitted through Kaggle's notebook flow. This repository has not yet produced a Kaggle-evaluated candidate and does not claim the >0.588 goal has been met. The public notebook's license, competition rules, linked model/dataset terms, and Kaggle submission limits apply to all reuse.
