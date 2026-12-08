# Generalist Gaming Agent

A Kaggle competition research repo for [Generalist Gaming Agent (165501)](https://www.kaggle.com/competitions/generalist-gaming-agent).

## Current candidate

`notebook/agent.py` contains an offline exploration-first policy and `scripts/build_notebook.py` assembles `notebook/gga_agent.ipynb`. The policy explores generic action macros, tracks coarse frame changes as a heuristic reward, and tries an unstick sequence. This is an experimental baseline—not a validated high-scoring solution. The notebook has not been run by Kaggle, and no score above 0.588 (or any score for this candidate) is established. See `ANALYSIS.md` and `docs/initial-research.md` for the evidence and limitations.

## Research collection

Use **Actions → Collect public notebook snapshot → Run workflow** to query the live score-descending code listing and collect up to 10 notebook sources/metadata, available outputs and execution logs, competition inputs, and attached dataset/competition sources. It generates a static report and manifest; downloaded code is never executed. The bundle is an expiring Actions artifact rather than committed data.

The separate **Download top-10 Kaggle notebooks** workflow creates a competition-specific summary of scores, notebook constants and available outputs/logs, plus a text-only competition harness extract. It is also manual-only and best-effort. Check each artifact's report: access restrictions, unavailable logs, and runner/artifact limits can result in partial downloads. Neither workflow submits anything.

For either collection workflow, configure a fresh Kaggle API token as the repository Actions secret `KAGGLE_API_TOKEN`. The account must have accepted the competition rules and have access to the notebooks and data sources.

## Credential and submission safety

A Kaggle API token was exposed in the request and was also present in an earlier workflow commit. Revoke it immediately, generate a replacement through Kaggle Settings → API, and store the replacement only as the repository Actions secret. The current workflows do not accept a token as a dispatch input. The optional push/submit workflow is manual and defaults to **no submission**; use it only after reviewing the candidate, evaluation, competition rules, and remaining daily quota. No repeated or scheduled submissions are configured.

Downloaded notebooks, scripts, outputs, and datasets are untrusted. Review licensing and source code before adapting them. Public scores fluctuate and are not evidence of private leaderboard performance.
