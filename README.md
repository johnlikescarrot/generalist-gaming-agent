# Generalist Gaming Agent

A Kaggle competition research repo for [Generalist Gaming Agent (165501)](https://www.kaggle.com/competitions/generalist-gaming-agent).

## Candidate status

`notebook/agent.py` and `notebook/gga_agent.ipynb` are an offline exploration-first baseline. It uses generic action macros, coarse frame changes as a heuristic reward, and an unstick sequence. Offline contract tests pass; the notebook has not been run by Kaggle and has no measured competition score. It is not a validated >0.588 solution. See `ANALYSIS.md` and `docs/top-entry-research.md` for the initial public-entry survey and candidate limitations.

## GitHub Actions research workflow

1. **Archive top 10 GGA notebooks** ranks the live public code listing and attempts to download each entry's best/current source versions and outputs into an expiring artifact. It records version, score, source metadata, file inventory, and hashes.
2. **Collect public notebook snapshot** pulls up to 10 sources/metadata, available outputs and execution logs, competition data, and attached dataset/competition inputs. It generates a static report/manifest; downloaded code is never executed.
3. **Analyze top-10 archive and build candidate** takes an archive artifact by run ID and creates a ranked static comparison plus a baseline-derived candidate artifact. It does not run notebook code, commit raw data, or submit to Kaggle. Review the candidate, its provenance/license, and measured results before deciding to publish it.

All are manual-only; no scheduled data collection or repeated submission is configured. Collection can be partial due to Kaggle permissions, API throttling, unavailable logs, or runner/artifact size limits. Review each manifest and log. To run collection, configure a fresh Kaggle API token as the repository Actions secret `KAGGLE_API_TOKEN`; the account must have accepted the competition rules.

## Credential and submission safety

A Kaggle API token was exposed in the request and was also present in an earlier workflow commit. Revoke it immediately, create a replacement through Kaggle Settings → API, and store the replacement only as the repository Actions secret. Current workflows do not accept tokens as dispatch inputs. The optional push/submit workflow is manual and defaults to **no submission**; use it only after reviewing the candidate, evaluation, rules, and remaining daily quota. No repeated or scheduled submissions are configured.

Downloaded notebooks, scripts, outputs, and datasets are untrusted. Review licensing and source before adaptation. The public score snapshot in `research/notebooks.json` had a best public notebook score of 0.429; public scores fluctuate and do not establish private leaderboard performance.
