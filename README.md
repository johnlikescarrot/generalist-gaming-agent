# generalist-gaming-agent

Work toward a >0.588 public score on Kaggle competition
[Generalist Gaming Agent (165501)](https://www.kaggle.com/competitions/generalist-gaming-agent).

Current public leaderboard #1 is 0.588 (private notebook); best *public* notebook
is 0.429 (`ozertuu/gga-agent-0-429`). All top public entries share one lineage:
Qwen3.8-Flash-Next (W4A16 AutoRound + MTP drafter, dfranzen `pennyroyal-v253`
cache dataset) served via SGLang, with a stateful background "thinking coach",
a fast 1-image actor, program-commit windows, game-area crop, turn-mode
guards, and a Python closed-loop controller (`ctl`) that acts every 0.2 s
between model replies. See `docs/initial-research.md` and
`research/notebooks.json` for the recorded top-10 snapshot (2026-12-08).

## Pipeline (GitHub Actions — the Arena sandbox cannot reach kaggle.com)

1. **Download top-10** — `.github/workflows/download-top10.yml`
   (`scripts/download_top10.py`): lists kernels sorted by score descending,
   pulls each notebook + metadata (input sources), best-effort outputs/logs,
   and a text-only extract of the competition harness (`gga/protocol.py` etc.).
   Results are uploaded as the `top10-bundle` artifact; `top10/INDEX.md`
   summarises scores, sources and key constants per entry.
   (An earlier collector, `.github/workflows/collect.yml` +
   `scripts/collect.py`, pulls the snapshot list in `research/notebooks.json`.)
2. **Analyse** — compare constants/prompts/controllers across the top 10
   (see `ANALYSIS.md`), synthesise the best verified knobs into a new notebook
   under `submissions/vN/`.
3. **Push + submit** — `.github/workflows/push-submit.yml`
   (`scripts/push_and_submit.py`): pushes the kernel (GPU, no internet,
   competition + model/dataset sources from the top-1 metadata), waits for the
   run to complete, then submits that version to the competition.
   Kaggle reruns take ~6 h to score (32 games x 10 min); max 5 submissions/day.

Auth: set repo secret `KAGGLE_API_TOKEN`, or pass it as the
`kaggle_api_token` workflow-dispatch input (used until the secret is set;
rotate the token afterwards if passed as an input). Never commit tokens.

## Score log

| Notebook | Public score | Notes |
|---|---|---|
| (public top-1 baseline) ozertuu/gga-agent-0-429 | 0.429 | reference |
| submissions/v1 | pending (~6 h after submit) | synthesis of top-10 |

See `ANALYSIS.md` for the full top-10 breakdown and `SUBMISSIONS.md` for the
submission ledger (organised by score). Downloaded notebooks/outputs are
expiring Actions artifacts, not committed to Git. Do not run downloaded code
without reviewing it; respect each source's license and competition rules.
x
