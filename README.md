# generalist-gaming-agent

Research pipeline for the Kaggle **Generalist Gaming Agent** competition.

## Collect the current top ten

The GitHub Actions workflow **Collect top Kaggle code entries** is a manual `workflow_dispatch` job. It uses the Kaggle CLI's `scoreDescending` kernel ordering to collect ten entries, then downloads each source notebook/script, kernel outputs, execution logs, competition data, and direct data/model/kernel sources listed in the kernel metadata. A static inventory is generated without executing any downloaded code. The result is published as a 30-day Actions artifact; bulk datasets and third-party notebooks are deliberately not committed to Git.

Before running it, add a **rotated** Kaggle API token as the repository Actions secret `KAGGLE_API_TOKEN`. Do not put credentials in source files, workflow inputs, commits, or logs. The token provided in chat should be revoked and replaced before use.

The current Kaggle CLI returns entries sorted by score but does not include the numeric score in its kernel-list response. The artifact records the ranked order without inventing score values. The browser URL's `excludeNonAccessedDatasources=true` option has no equivalent flag in the CLI; inaccessible source downloads are listed in `manifest.json` and may make the job report incomplete.

**Artifact visibility:** this repository is public. The Actions artifact may therefore be accessible to repository readers. Confirm that Kaggle's competition and dataset terms permit storing the downloaded inputs and outputs here before running the workflow; the workflow does not commit bulk files to Git.

## Submission status

There is not yet a score-validated submission notebook in this repository. A competitive agent cannot be responsibly synthesized or submitted until the ranked notebooks and official competition inputs are collected and analyzed. No automatic or repeated Kaggle submissions are enabled: repeated submissions of an unvalidated notebook can consume the competition's submission quota without improving the score. The collected artifacts are the input for a later, evidence-based notebook and controlled submission workflow.
