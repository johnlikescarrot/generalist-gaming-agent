# Generalist Gaming Agent research

Research and tooling for the [Kaggle Generalist Gaming Agent competition](https://www.kaggle.com/competitions/generalist-gaming-agent) (competition 165501). The public Code-tab snapshot in [docs/top-entry-research.md](docs/top-entry-research.md) showed a best public score of **0.429** on 2026-12-08. The requested **>0.588** target has not been achieved or verified here.

The repository includes an experimental exploration-first policy in `notebook/agent.py` and generated submission notebook `notebook/gga_agent.ipynb`. Neither has a verified competition score. Run CI before use; local tests cannot reproduce the official hidden-game score.

## GitHub Actions

- **Collect top GGA notebook entries** (`collect-kaggle-top-entries.yml`), **Collect top Kaggle code entries** (`collect-entries.yml`), **Kaggle top-entry research** (`kaggle-top-entry-research.yml`), **Archive top 10 GGA notebooks** (`archive-top10.yml`), and **Download top-10 Kaggle notebooks** (`download-top10.yml`) are manual collection variants. They save source/metadata, published outputs/logs, and input-source references to Actions artifacts. The download workflow also attempts to fetch declared dataset and competition inputs. Model weights, inaccessible sources, historical versions, and files exceeding platform artifact limits may not be included.
- **Analyze top-10 and build candidate** (`process-top10.yml`) consumes an archive artifact, writes a static comparison, and can create a private baseline candidate with provenance and an action guard. It is not a score-improving claim; any candidate still needs a Kaggle run.
- **GGA job runner** (`gga.yml`) and **Publish and submit notebook** (`publish-submit.yml`) provide manually dispatched Kaggle operations. Submitting is an explicit mode; results are uploaded as artifacts, not pushed into Git.
- **Push Kaggle notebook and optionally submit** (`push-submit.yml`) is an additional manual path. Kaggle-side submission through this CLI interface has not been validated here.
- **CI** (`ci.yml`) runs policy tests and validates that the notebook is in sync with the source.

No Kaggle workflow is scheduled or runs an unbounded submission loop. CI runs on pushes and pull requests; Kaggle-hosted execution and reruns are required to evaluate a score.

## Authentication and safety

A Kaggle API token was exposed in a public workflow revision. **Revoke it in Kaggle immediately and generate a fresh token.** Store the fresh token only as the repository Actions secret `KAGGLE_API_TOKEN`. Current workflows do not accept credentials as dispatch inputs or hardcode credentials. The exposed token may remain in public Git history; deleting a workflow line does not make that token safe to reuse.

The standard API/CLI cannot guarantee a complete copy of every historical run log, attached input, external dataset, model weight, or access-restricted dependency. Research bundles expire after seven to fourteen days. Kaggle rules and each notebook/model/dataset's license and access terms apply.

See [the leaderboard snapshot and entry findings](docs/top-entry-research.md), [the analysis/collection notes](ANALYSIS.md), and [the submission ledger](SUBMISSIONS.md).
