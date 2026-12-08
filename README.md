# Generalist Gaming Agent research

Work toward the Kaggle [Generalist Gaming Agent (165501)](https://www.kaggle.com/competitions/generalist-gaming-agent). The initial public-code snapshot and observations are recorded in [`research/notebooks.json`](research/notebooks.json) and [`docs/initial-research.md`](docs/initial-research.md). The public top score at that snapshot was 0.429; it is not a private leaderboard score and does not establish a >0.588 result.

## Collect and inspect the top 10 code entries

Use **Actions → Collect public notebook snapshot → Run workflow**. It queries the live score-descending competition code listing, attempts to retrieve up to 10 notebooks and metadata, output files, and execution logs, and attempts to download competition inputs plus attached dataset/competition sources. It creates a static report and manifest; downloaded code is never executed. The result is an expiring GitHub Actions artifact, not committed data.

Configure a fresh Kaggle token as the repository Actions secret `KAGGLE_API_TOKEN`; the Kaggle account must have accepted the competition rules and have access to the requested resources. Access restrictions, missing outputs, or artifact/runner size limits can yield partial results, so inspect the report and logs. The workflow is manual-only.

The separate **Download top-10 Kaggle notebooks** workflow creates a more competition-specific summary (scores, notebook constants, available outputs/logs, and a text-only harness extract). It is also manual-only and best-effort; use the collector above when you specifically need attached dataset/competition inputs.

**Credential safety:** a Kaggle API token was exposed in the original request. Revoke it now and create a replacement in Kaggle Settings → API. Store it only as the Actions secret. Workflows must not accept the token as a dispatch input, and the token must never be committed or placed in notebook files.

## Candidate and submission status

No candidate notebook has been created, evaluated, or submitted by this repository, so a score above 0.588 cannot be promised. The optional push/submit workflow is manual and must only be used after a candidate has been reviewed, evaluated, and checked against the current competition rules and daily quota. It is not scheduled or continuously submitting; repeated unvalidated submissions can exhaust Kaggle's limit or violate competition terms.

Downloaded notebooks and their outputs are untrusted; review code and licensing before reusing ideas. The themes noted in the initial research are hypotheses, not verified score improvements. Preserve attribution and competition compliance.
