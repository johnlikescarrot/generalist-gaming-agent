# generalist-gaming-agent

## Kaggle notebook research

The **Kaggle top-10 notebook research** workflow is a one-shot GitHub Actions workflow. Run it from **Actions → Kaggle top-10 notebook research → Run workflow** after adding a repository Actions secret named `KAGGLE_API_TOKEN`.

It asks the Kaggle API for the competition's first 10 kernels sorted by `scoreDescending`, pulls each kernel's source and metadata, downloads published kernel outputs/logs when available, and creates a static inventory (`manifest.json` and `analysis.md`). The exact score is not included in the Kaggle CLI list response, so the report records the API ordering rather than claiming numeric scores. Kaggle's browser-only `excludeNonAccessedDatasources` filter is not available through the CLI list command and is not replicated.

The downloaded code is **never executed**. The inventory captures each notebook's structure, a lightweight import scan, file hashes, and the input source references declared in Kaggle metadata. It does not download or redistribute raw competition/dataset input archives: those may be restricted by competition terms, access settings, or third-party dataset licenses. The bundle is uploaded as a 14-day Actions artifact, not committed to Git. Treat the artifact as accessible to people with repository/Actions read access; the workflow is intended only for publicly accessible Kaggle kernels and their published outputs.

### Credential and submission safeguards

- Add the token through **Settings → Secrets and variables → Actions → New repository secret** (`KAGGLE_API_TOKEN`). Do not place it in source, workflow inputs, or command-line arguments.
- The Kaggle API token pasted into the request should be treated as exposed. Revoke/rotate it in Kaggle, then save the replacement as the GitHub Actions secret.
- This workflow is manually dispatched and has no schedule or automatic submission step. It will not continuously submit to Kaggle or consume submission attempts.
- This repository currently contains no competition runtime, starter agent, or validated solution notebook. The research workflow alone cannot produce or guarantee a score (including a score above `0.588`).
