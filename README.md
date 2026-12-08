# Generalist Gaming Agent — automated Kaggle research

Work toward a **>0.588 public score** on Kaggle's
[Generalist Gaming Agent (165501)](https://www.kaggle.com/competitions/generalist-gaming-agent).

The leaderboard target is `0.588` from a private notebook. The best public code
baseline recorded on 2026-12-08 is `0.429` (`ozertuu/gga-agent-0-429`). The strong
public entries share a Qwen3.8-Flash-Next + SGLang/Pennyroyal stack with a fast
actor, asynchronous thinking coach, program-commit windows, frame history, and
closed-loop controllers. See [`docs/initial-research.md`](docs/initial-research.md)
and [`research/notebooks.json`](research/notebooks.json) for the initial snapshot.

## Repository map

| Path | Purpose |
|---|---|
| `scripts/download_top10.py` | Official-API downloader and static architecture auditor |
| `scripts/push_and_submit.py` | Push a selected notebook and submit its completed version |
| `scripts/gga_job.py` | Content-triggered GitHub Actions job runner |
| `scripts/kaggle_publish.py` | Alternate publish/submit/status client with a score ledger |
| `notebook/agent.py` | Pure Python + Pillow exploration-first fallback policy |
| `notebook/gga_agent.ipynb` | Generated fallback submission notebook |
| `scripts/build_notebook.py` | Rebuilds the fallback notebook from `agent.py` |
| `tests/test_agent.py` | Offline policy tests |
| `ANALYSIS.md` | Top-10 comparative analysis |
| `SUBMISSIONS.md` | Official score ledger, ordered by score |

## GitHub Actions pipeline

The Arena sandbox cannot reach `kaggle.com`, so Kaggle network operations run in
GitHub Actions.

1. **Download and audit the top 10** —
   [`.github/workflows/download-top10.yml`](.github/workflows/download-top10.yml)
   lists public notebooks by `scoreDescending`, pulls each source and metadata,
   records all attached input sources, downloads every paginated output and
   persisted log, and writes a ranked static audit. Results are uploaded as the
   `gga-top10-complete` and `gga-top10-audit` artifacts. Large downloads are not
   committed to Git.
2. **Analyze and synthesize** — compare constants, prompts, controllers, model
   serving, and recovery logic in [`ANALYSIS.md`](ANALYSIS.md), then place the
   selected notebook under `submissions/vN/` or `notebook/`.
3. **Push and submit** —
   [`.github/workflows/push-submit.yml`](.github/workflows/push-submit.yml) or
   [`.github/workflows/publish-submit.yml`](.github/workflows/publish-submit.yml)
   pushes the selected kernel with GPU enabled and internet disabled, waits for
   the Kaggle notebook run, and submits that exact version to the competition.
4. **Track scores** — record every official result in
   [`SUBMISSIONS.md`](SUBMISSIONS.md) and `submissions/`, ordered by score.

Kaggle competition reruns take about six hours to score (32 games × 10 minutes),
and the competition allows at most five submissions per day.

## Fallback agent

`notebook/agent.py` is a deterministic, model-free exploration policy. It uses a
10×10 luminance grid as a self-supervised reward, a per-game UCB1 bandit over
generic macros, timed-program commitment, saliency clicks, an unstick ladder,
and schema/refusal adaptation. It is useful as a low-latency fallback and as a
baseline for controlled ablations, but it is not expected to beat the strongest
VLM actor/coach entries without further work.

```bash
pip install pillow
python tests/test_agent.py
python scripts/build_notebook.py
```

## Authentication and security

Set the repository secret `KAGGLE_API_TOKEN`, or pass the token as the
`kaggle_api_token` / `kaggle_token` workflow-dispatch input. Workflows never print
the token or write it to the repository. A token that has ever been committed
must be rotated.

Do not run downloaded code without reviewing it; respect each source's license
and the competition rules.
