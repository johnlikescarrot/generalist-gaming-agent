# Generalist Gaming Agent

## Collect the top competition notebooks

The manually triggered **Collect top Kaggle code entries** GitHub Actions workflow fetches up to ten notebooks in Kaggle's `scoreDescending` order, their published run outputs, competition input files, declared competition/dataset sources when accessible, and per-command logs. It stores the collection as a 30-day Actions artifact instead of committing potentially large or third-party files into the repository.

Before running it, add a Kaggle API token as a repository Actions secret named `KAGGLE_API_TOKEN` (Settings → Secrets and variables → Actions). Never commit the token or paste it into a workflow. Then go to Actions → Collect top Kaggle code entries → Run workflow. The default collects ten entries. The artifact contains a `manifest.json`, the pulled notebook and metadata per entry, output files where available, and logs. Kaggle access permissions, missing outputs, and size limits can prevent some individual files from being retrieved; see the manifest and logs.

This workflow does **not** submit notebooks to the competition or run on a schedule. Kaggle submissions are intentionally kept separate from data collection so each submission can be reviewed and launched deliberately, and so the competition's submission limits and rules are respected. The contents of the top entries must be collected and inspected before a credible strategy or score can be assessed; no score threshold can be guaranteed in advance.
