# Generalist Gaming Agent

A Kaggle competition research repo for [Generalist Gaming Agent (165501)](https://www.kaggle.com/competitions/generalist-gaming-agent).

## Current candidate

`notebook/agent.py` contains an offline exploration-first policy; `scripts/build_notebook.py` assembles `notebook/gga_agent.ipynb`. It explores generic action macros, uses coarse frame changes as a heuristic reward, and attempts an unstick sequence. This is an experimental baseline—not a validated high-scoring solution. It has passed offline contract tests but has not been run by Kaggle; no score above 0.588 (or any score for this candidate) is established. See `ANALYSIS.md` and `docs/initial-research.md` for evidence and limitations.

## Collect the top 10 code entries

Two manual GitHub Actions workflows are available:

- **Archive top 10 GGA notebooks** ranks the live score-descending listing and downloads each entry's best/current source version and available outputs. It stores raw files and a manifest in an expiring artifact, not Git.
- **Collect public notebook snapshot** fetches the current top 10 sources/metadata, available outputs and execution logs, competition inputs, and attached dataset/competition sources. It creates a static report and manifest. Downloaded code is never executed.

Both are best-effort: Kaggle access restrictions, unavailable logs, API throttling, and runner/artifact size limits can make a collection partial. Inspect the manifest and logs. Neither workflow submits a notebook or runs on a schedule. Configure a fresh Kaggle API token as the repository Actions secret `KAGGLE_API_TOKEN`; the account must have accepted the competition rules and have access to the resources.

## Credential and submission safety

A Kaggle API token was exposed in the request and was also present in an earlier workflow commit. Revoke it immediately, generate a replacement through Kaggle Settings → API, and store the replacement only as the repository Actions secret. The current workflows do not accept tokens as dispatch inputs. The optional push/submit workflow is manual and defaults to **no submission**; use it only after reviewing the candidate, evaluation, competition rules, and remaining daily quota. No repeated or scheduled submissions are configured.

Downloaded notebooks, scripts, outputs, and datasets are untrusted. Review licensing and source code before adapting them. The public score snapshot in `research/notebooks.json` had a best public notebook score of 0.429; public scores fluctuate and do not establish private leaderboard performance.
