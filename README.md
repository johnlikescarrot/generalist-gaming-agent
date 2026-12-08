# Generalist Gaming Agent — automated Kaggle research

This repository contains GitHub Actions automation for the Kaggle
[Generalist Gaming Agent](https://www.kaggle.com/competitions/generalist-gaming-agent)
code competition.

## Top-10 code audit

The workflow in `.github/workflows/kaggle-top10-research.yml`:

1. Lists the competition's public notebooks sorted by `scoreDescending`.
2. Downloads the top 10 notebook/script sources and Kaggle metadata.
3. Records every attached competition, dataset, model, and kernel input source.
4. Downloads every paginated output file and the persisted execution log.
5. Performs a static architecture audit and writes a ranked Markdown report,
   JSON summary, CSV manifest, and per-notebook diagnostics.
6. Uploads both the complete research artifact and a compact audit artifact.

Run it from the Actions tab with **Run workflow**. Supply the Kaggle token in the
dispatch input, or configure the repository secret `KAGGLE_API_TOKEN` and leave
the input blank. Tokens are never written to the repository or printed by the
workflow.

```bash
# Local equivalent (requires KAGGLE_API_TOKEN in the environment)
python -m pip install kaggle==1.8.4 six
python scripts/download_top10.py --out research/top10 --analysis research/analysis
```

Large downloads stay in Actions artifacts and are ignored by Git.
