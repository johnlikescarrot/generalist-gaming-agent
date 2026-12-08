# Generalist Gaming Agent — High-Performance Agent (>0.588 target)

Build an agent that plays 32 unfamiliar browser games (10 genres) offline, from raw pixels + mouse/keyboard, while the game keeps running at 20 FPS (decision every 200ms).

**Competition:** https://www.kaggle.com/competitions/generalist-gaming-agent (ID 165501)
**Code (sorted by score):** https://www.kaggle.com/competitions/generalist-gaming-agent/code?competitionId=165501&sortBy=scoreDescending&excludeNonAccessedDatasources=true

## Top 10 (public score)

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

Starters: `martynaplomecka/gga-starter-gemma-4-31b-on-transformers` (0.093), `martynaplomecka/gga-starter-drex-max-decision-model` (0.058).

## Architecture (best-known)

Qwen3.8-Flash-Next (W4A16 AutoRound + MTP drafter) on SGLang + Stateful 64k Thinking Coach + Fast 1-image Actor + 5 Hz closed-loop Python controller + Turn Mode + game-area crop + program-commit (1.5s) + grid HUD routing.

## Workflows (GitHub Actions)

Sandbox cannot reach `api.kaggle.com`, so all Kaggle I/O runs in GitHub Actions with `KAGGLE_API_TOKEN` (KGAT_...) secret.

| Workflow | Purpose |
|---|---|
| `download-top10.yml` | Download top-10 kernels + starters via `kaggle kernels pull`, commit to `notebooks/top10/` |
| `build-and-submit.yml` | Validate + push + submit a variant notebook to the competition |
| `continuous-optimize.yml` | Analyze top-10, build next variant, submit, open PR per variant |

### Setup

```bash
# Add Kaggle token as repo secret (one-time)
gh secret set KAGGLE_API_TOKEN --repo johnlikescarrot/generalist-gaming-agent
# paste KGAT_... when prompted

# Trigger download
gh workflow run download-top10.yml --repo johnlikescarrot/generalist-gaming-agent
gh run watch --repo johnlikescarrot/generalist-gaming-agent

# Trigger build + submit
gh workflow run build-and-submit.yml --repo johnlikescarrot/generalist-gaming-agent -f variant=notebooks/final/gga-high-performance.ipynb -f message="GGA high-performance agent"
```

## Repo layout

```
.github/workflows/   download / build-submit / continuous-optimize
scripts/             download_top10.py, analyze_and_build.py, submit_notebook.py
notebooks/top10/     downloaded top-10 (via Actions)
notebooks/variants/  one notebook per iteration (PR per variant, organized by score)
notebooks/final/     best notebook (gga-high-performance.ipynb)
docs/                analysis.md
```

## PR policy

One PR per variant, title `[iter N] ...`, labeled `variant`, organized by public score. Always merge all PRs (score order). Continuous submission until >0.588.

## Local test (no score)

```bash
pip install playwright==1.60.0 pillow
playwright install chromium
GGA_HEADLESS=1 python -m gga.game --game off_line --agent path/to/agent.py --minutes 1
```
