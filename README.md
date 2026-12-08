# Generalist Gaming Agent

Research and agents for Kaggle's [Generalist Gaming Agent competition](https://www.kaggle.com/competitions/generalist-gaming-agent). The target in this project is a public score above 0.588; no such score is currently established here.

## Research and collection

`docs/initial-research.md` and `research/notebooks.json` record a public-page snapshot of the top notebook entries. `.github/workflows/download-top10.yml` and `scripts/download_top10.py` retrieve score-sorted notebook sources, their metadata, declared dataset/competition inputs, published outputs and available logs. The competition input archive and a text-only inspection extract are retained. Dataset and competition downloads are best-effort; model payloads are recorded as metadata references rather than mirrored. Large or permission-restricted files may not fit in GitHub Actions artifacts. Downloads and third-party notebook code are treated as untrusted; they are not executed during collection.

`ANALYSIS.md` and the collection report describe preliminary architecture themes, not verified score improvements. The initial public-page snapshot identifies a Qwen/SGLang actor-plus-coach approach among the leading public entries. Public score is noisy and a notebook's latest version may differ from the version that earned its best displayed score.

## Current agent

- `notebook/agent.py` contains a model-free exploration policy using image-difference feedback, per-game action statistics, macro actions, a commitment window, and an unstick ladder.
- `notebook/gga_agent.ipynb` is generated from that Python source by `scripts/build_notebook.py`.
- `tests/test_agent.py` provides offline policy checks.

This is an experimental alternative, not a proven improvement over the leading submissions. It has not been established to score above 0.588. Kaggle-only evaluation is needed before making score claims.

## GitHub Actions

- **Download and audit**: manually trigger `.github/workflows/download-top10.yml`; inspect its Actions artifact and logs.
- **Collect entries**: `.github/workflows/collect-entries.yml` supports a separate collection flow.
- **Publish and submit**: `.github/workflows/publish-submit.yml` is manual; choose the mode deliberately and respect Kaggle's submission limit (five per day).

There is no scheduled/repeated competition-submission loop. A submission should be made only after reviewing the candidate, its inputs, and the run result. Kaggle scoring can take hours and no score threshold can be guaranteed.

## Credentials

Configure a **newly rotated** Kaggle token only as the repository Actions secret `KAGGLE_API_TOKEN` (Settings → Secrets and variables → Actions). Do not paste tokens into workflow-dispatch inputs, source files, logs, or commits. The token previously exposed in chat and in a repository workflow must be revoked immediately; removing it from the current file does not erase old Git history. Any Kaggle workflow without the repository secret should stop rather than fall back to a raw token.

Downloaded notebooks/data should remain in expiring Actions artifacts rather than Git. Review source licenses and competition rules before reusing code or assets.
