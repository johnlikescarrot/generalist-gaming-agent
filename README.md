# Generalist Gaming Agent

Research and agents for Kaggle's [Generalist Gaming Agent competition](https://www.kaggle.com/competitions/generalist-gaming-agent). The goal is a public score above 0.588; no candidate in this repository has yet demonstrated that score.

## Research and collection

`docs/initial-research.md` and `research/notebooks.json` record a preliminary public-page snapshot of top code entries. `.github/workflows/download-top10.yml` and `scripts/download_top10.py` collect score-sorted notebook sources, metadata, declared dataset/competition inputs, published outputs, and available logs. The competition archive and a safe text-only extract are retained. The workflow stores results as an Actions artifact; downloaded notebooks are not executed during collection. Dataset/model access and artifact-size limits can prevent complete collection.

The public notebook descriptions suggest a leading family built around Qwen3.8-Flash-Next/SGLang, a fast actor with a slower stateful coach, short action-commit windows, turn-mode handling, image crops, and closed-loop control. See `ANALYSIS.md` for the evidence limits and proposed tests. This is a preliminary description, not an independently verified source audit or evidence of causality.

## Current agent

- `notebook/agent.py` contains an experimental model-free policy using image-difference feedback, per-game action statistics, macro actions, a commitment window, and an unstick ladder.
- `notebook/gga_agent.ipynb` is generated from that Python source by `scripts/build_notebook.py`.
- `tests/test_agent.py` contains offline checks for robustness and policy behavior.

This is not a proven improvement over the public leaders. Image novelty is only a proxy for game progress, and a generic bandit may miss game-specific objectives. Passing offline tests does not establish a competitive Kaggle score.

## GitHub Actions

- **Download top-10**: manually trigger `.github/workflows/download-top10.yml`; inspect the `top10-bundle` artifact, manifest and logs.
- **Collect entries**: `.github/workflows/collect-entries.yml` offers another collection flow.
- **Archive top-10**: `.github/workflows/archive-top10.yml` refreshes a download-only artifact daily and can also be triggered manually.
- **Publish and submit**: `.github/workflows/publish-submit.yml` is manually dispatched; select a mode intentionally and respect Kaggle's five-submissions-per-day limit.

There is no scheduled or unbounded submission loop. A candidate should be reviewed and validated before submission; Kaggle scoring can take hours and is noisy. Record each official result in the score ledger.

## Credentials and incident response

Configure a **newly rotated** Kaggle token only as the repository Actions secret `KAGGLE_API_TOKEN` (Settings → Secrets and variables → Actions). Do not pass API tokens in workflow-dispatch inputs, source files, logs, or commits. A token was exposed in chat and embedded in an earlier repository workflow commit. Revoke it immediately: removing the value from the current workflow does not remove it from Git history. Workflows in this branch now rely on the repository secret only.

Downloaded code and assets remain untrusted. Review their source, licenses, competition rules, and dependencies before reuse. Large downloads should stay in expiring Actions artifacts, not Git.
