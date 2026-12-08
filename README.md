# Generalist Gaming Agent

Research utilities for the Kaggle **Generalist Gaming Agent** competition.

## Download and inspect the current top 10 code entries

1. Revoke any Kaggle API token that has been pasted into chat, issues, logs, or source control. Create a replacement at Kaggle **Settings → API** and add it to this GitHub repository as an Actions secret named `KAGGLE_API_TOKEN`. Never commit the token or place it in a notebook.
2. Ensure the Kaggle account associated with the secret has accepted the competition rules and can access the entries.
3. Run **Actions → Kaggle top-entry research → Run workflow**. The workflow fetches the score-descending competition code listing, pulls up to 10 source/metadata bundles and available outputs, downloads the competition inputs plus any attached datasets named in kernel metadata, performs static (non-executing) inspection, and uploads an artifact. It deliberately does not run downloaded code.

Artifacts are retained for 14 days and are not committed to Git. Kaggle may restrict access to private/unshared inputs or outputs; the run report records those failures.

## Submission policy

There is no validated competition notebook or score in this starter repository. A score above 0.588 cannot be promised or claimed without a successful Kaggle run and leaderboard result. Do not repeatedly submit: Kaggle competitions can impose submission limits, and repeated unvalidated submissions may violate competition rules or consume the account's quota. Build and test a candidate against the competition's permitted evaluation process, check the current rules and submission limits, then submit deliberately through Kaggle.

The research workflow is manual-only and does not submit anything. It also does not accept or use credentials embedded in source files. The user must rotate the token previously exposed in the request and configure the replacement as a repository Actions secret before running it.
