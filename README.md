# Generalist Gaming Agent research

## Collect the current top 10 public code entries

Run **Actions → Collect public notebook snapshot → Run workflow** on a branch containing the workflow. It queries Kaggle's score-descending competition code listing at run time and attempts to collect the top 10 source/metadata bundles, available outputs and execution logs. It also attempts to download competition inputs and any attached dataset/competition sources named by notebook metadata. The workflow produces a static report and manifest; it never executes competitor code. Its output is uploaded as an expiring Actions artifact, not committed to Git.

Configure a fresh Kaggle API token as the repository Actions secret `KAGGLE_API_TOKEN`. The account must have accepted the competition rules and must be allowed to access each notebook and data source. Kaggle can restrict access or output availability, and large sources may exceed runner/artifact limits. Review each artifact's report and logs; a failed or partial collection is not complete. The workflow is manual-only and does not submit any notebook.

**Security:** a Kaggle API token was exposed in the original request. Revoke it immediately, generate a replacement in Kaggle Settings → API, and store the replacement only as the GitHub Actions secret. Never put credentials in source, notebooks, or logs.

## Initial public snapshot and findings

[`research/notebooks.json`](research/notebooks.json) and [`docs/initial-research.md`](docs/initial-research.md) record a public-page snapshot observed on 2026-12-08. These scores and versions can change; the page's public score is not a private leaderboard score. The initial survey noted families of Qwen/agent-coach approaches and potential gains from actor/coach orchestration and stateful game handling, but these are hypotheses, not verified improvements. See the research note for sources, constraints, and attribution context.

No candidate notebook has been developed, evaluated, or submitted by this repository. A score above 0.588 cannot be guaranteed. Repeated submissions are not automated: Kaggle's rules and daily limits apply, and unvalidated continuous submissions risk exhausting quota or violating competition terms. Create a candidate only after reviewing the downloaded entries and current rules, evaluate it through the permitted process, and submit deliberately.
