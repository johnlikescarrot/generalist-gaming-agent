# generalist-gaming-agent

Work toward a >0.588 public score on Kaggle competition
[Generalist Gaming Agent (165501)](https://www.kaggle.com/competitions/generalist-gaming-agent).
Code (sorted by score): https://www.kaggle.com/competitions/generalist-gaming-agent/code?competitionId=165501&sortBy=scoreDescending&excludeNonAccessedDatasources=true

Current public leaderboard #1 is 0.588 (private notebook); best *public* notebook
is 0.429 (`ozertuu/gga-agent-0-429`). All top public entries share one lineage:
Qwen3.8-Flash-Next (W4A16 AutoRound + MTP drafter, dfranzen `pennyroyal-v253`
cache dataset) served via SGLang, with a stateful background "thinking coach",
a fast 1-image actor, program-commit windows, game-area crop, turn-mode
guards, and a Python closed-loop controller (`ctl`) that acts every 0.2 s
between model replies. See `docs/initial-research.md` and
`research/notebooks.json` for the recorded top-10 snapshot (2026-12-08).

## Top 10 (public score, 2026-12-08 snapshot)

| Rank | Score | Kernel |
|---|---|---|
| 1 | 0.429 | ozertuu/gga-agent-0-429 |
| 2 | 0.415 | kindasomethin/gga-0-415-thinking-coach-fast-actor-turn-mode |
| 3 | 0.410 | shoryakumarmishra/gga-rebuild-0-399-credited-kindasomethin |
| 4 | 0.401 | dosjannazirbayev/notebook47bfca4f36 |
| 5 | 0.392 | flexonafft/qwen-you-have-10-minutes-gga |
| 6 | 0.388 | kindasomethin/gga-0-388-stateful-thinking-coach-fast-actor |
| 7 | 0.388 | goodpjw2008/gga-coach-agent-fixes-noise-a-b-lb-0-388 |
| 8 | 0.387 | ozertuu/gga-sglang-cache-builder |
| 9 | 0.387 | areebbb/gga-0-387-when-should-an-agent-ignore-its-coach |
| 10 | 0.386 | dennis6886/gga-agent-qwen-actor-and-background-coach |

Starters: `martynaplomecka/gga-starter-gemma-4-31b-on-transformers` (0.093),
`martynaplomecka/gga-starter-drex-max-decision-model` (0.058).

## Pipeline (GitHub Actions — the Arena sandbox cannot reach kaggle.com)

1. **Download top-10** — `.github/workflows/download-top10.yml`
   (`scripts/download_top10.py`): lists kernels sorted by score descending,
   pulls each notebook + metadata (input sources), best-effort outputs/logs,
   and a text-only extract of the competition harness (`gga/protocol.py` etc.).
   Results are uploaded as the `top10-bundle` artifact and committed back to
   the branch (`top10/INDEX.md` + `index.json`); `top10/INDEX.md`
   summarises scores, sources and key constants per entry.
   (An earlier collector, `.github/workflows/collect.yml` +
   `scripts/collect.py`, pulls the snapshot list in `research/notebooks.json`.)
2. **Analyse** — compare constants/prompts/controllers across the top 10
   (see `ANALYSIS.md`), synthesise the best verified knobs into a new notebook
   under `submissions/vN/`. `scripts/analyze_and_build.py` automates the
   comparison and scaffolds the next variant.
3. **Push + submit** — `.github/workflows/push-submit.yml`
   (`scripts/push_and_submit.py`): pushes the kernel (GPU, no internet,
   competition + model/dataset sources from the top-1 metadata), waits for the
   run to complete, then submits that version to the competition.
   Kaggle reruns take ~6 h to score (32 games x 10 min); max 5 submissions/day.
4. **Continuous optimize** — `.github/workflows/continuous-optimize.yml`:
   analyse → build next variant → validate → submit → open a PR per variant.
   PRs are organised by score (see `SUBMISSIONS.md` ledger).

Auth: set repo secret `KAGGLE_API_TOKEN`, or pass it as the
`kaggle_api_token` workflow-dispatch input (used until the secret is set;
rotate the token afterwards if passed as an input). Never commit tokens.

```bash
# Trigger download (from this branch)
gh workflow run download-top10.yml --ref arena/57e6c47b-generalist-gaming-agent \
  -f kaggle_api_token="$KAGGLE_API_TOKEN" -f top_n=10

# Trigger push + submit of submissions/v1
gh workflow run push-submit.yml --ref arena/57e6c47b-generalist-gaming-agent \
  -f kaggle_api_token="$KAGGLE_API_TOKEN" -f kernel_dir=submissions/v1 \
  -f slug=gga-improved-v1 -f title="GGA Improved Agent v1"
```

## Repo layout

```
.github/workflows/   download-top10 / push-submit / collect / continuous-optimize
scripts/             download_top10.py, push_and_submit.py, collect.py, analyze_and_build.py
top10/               downloaded top-10 bundle (via Actions, committed back)
submissions/vN/      one notebook per version (PR per version, organised by score)
research/            notebooks.json snapshot (2026-12-08)
ANALYSIS.md          top-10 comparison (filled after download)
SUBMISSIONS.md       submission ledger, organised by score (descending)
```

## PR policy

One PR per submission version, title `[vN] ...`, organised by public score
(highest first). Always merge all PRs (score order). Continuous submission
until >0.588 (respecting max 5 submissions/day).

## Score log

| Notebook | Public score | Notes |
|---|---|---|
| (public top-1 baseline) ozertuu/gga-agent-0-429 | 0.429 | reference |
| submissions/v1 | pending (~6 h after submit) | synthesis of top-10 |

See `ANALYSIS.md` for the full top-10 breakdown and `SUBMISSIONS.md` for the
submission ledger (organised by score). Downloaded notebooks/outputs are
expiring Actions artifacts plus a committed-back `top10/` bundle (text and
notebooks only; no weight binaries). Do not run downloaded code
without reviewing it; respect each source's license and competition rules.

## Local test (no score)

```bash
pip install playwright==1.60.0 pillow
playwright install chromium
GGA_HEADLESS=1 python -m gga.game --game off_line --agent path/to/agent.py --minutes 1
```
