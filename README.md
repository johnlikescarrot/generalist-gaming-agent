# Generalist Gaming Agent — automated Kaggle research

Work toward a **>0.588 public score** on Kaggle's
[Generalist Gaming Agent (165501)](https://www.kaggle.com/competitions/generalist-gaming-agent).

The current leaderboard target is `0.588` from a private notebook. The best
public code baseline recorded on 2026-12-08 is `0.429`
(`ozertuu/gga-agent-0-429`). The strong public entries share a Qwen3.8-Flash-Next
+ SGLang/Pennyroyal stack with a fast actor, asynchronous thinking coach,
program-commit windows, frame history, and closed-loop controllers. See
[`docs/initial-research.md`](docs/initial-research.md) and
[`research/notebooks.json`](research/notebooks.json) for the initial snapshot.

## GitHub Actions pipeline

The Arena sandbox cannot reach `kaggle.com`, so Kaggle network operations run in
GitHub Actions.

1. **Download and audit the top 10** —
   [`.github/workflows/download-top10.yml`](.github/workflows/download-top10.yml)
   (`scripts/download_top10.py`) lists public notebooks by `scoreDescending`,
   pulls each source and metadata, records all attached input sources, downloads
   every paginated output and persisted log, and writes a ranked static audit.
   Results are uploaded as the `gga-top10-complete` and `gga-top10-audit`
   artifacts. Large downloads are not committed to Git.
2. **Analyze and synthesize** — compare constants, prompts, controllers, model
   serving, and recovery logic in [`ANALYSIS.md`](ANALYSIS.md), then place the
   selected notebook under `submissions/vN/`.
3. **Push and submit** —
   [`.github/workflows/push-submit.yml`](.github/workflows/push-submit.yml)
   (`scripts/push_and_submit.py`) pushes the selected kernel with GPU enabled and
   internet disabled, waits for the Kaggle notebook run, and submits that exact
   version to the competition.
4. **Track scores** — record every official result in
   [`SUBMISSIONS.md`](SUBMISSIONS.md), ordered by score descending.

Kaggle competition reruns take about six hours to score (32 games × 10 minutes),
and the competition allows at most five submissions per day.

## Authentication

Set the repository secret `KAGGLE_API_TOKEN`, or pass the token as the
`kaggle_api_token` workflow-dispatch input. The workflows accept either method,
never print the token, and never write it to the repository. Rotate a token if
it has been exposed outside a protected secret store.

```bash
# Local equivalent for the research step (requires KAGGLE_API_TOKEN)
python -m pip install kaggle==1.8.4 six
python scripts/download_top10.py --out research/top10 --analysis research/analysis
```

Do not run downloaded code without reviewing it; respect each source's license
and the competition rules.
