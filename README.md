# Generalist Gaming Agent (GGA) — HPA agent build

End-to-end, GitHub-Actions-driven pipeline for Kaggle competition
`generalist-gaming-agent` (id `165501`).

The Arena workspace sandbox has **no route to kaggle.com** (only github/npm/pypi),
so every Kaggle interaction runs on GitHub Actions runners. All results are
written back into this repository (`top10/`, `competition_data/`, `reports/`,
`notebook/`, `submissions/`) so they are reviewable from the sandbox.

## Layout

| Path | Purpose |
|---|---|
| `ops/kaggle_common.py` | Kaggle REST helpers, auth, 429 backoff |
| `ops/download_top10.py` | Top-N public code entries → `top10/` |
| `ops/fetch_competition.py` | Competition harness/data extract → `competition_data/` |
| `ops/analyze_entries.py` | Comparative analysis of the collected entries |
| `ops/parse_harness.py` | Extract the protocol facts from the harness sources |
| `notebook/agent.py` | The submitted agent |
| `.github/workflows/gga-*.yml` | Orchestration |

## Workflows

* `gga-01-download` — collect top-scoring notebooks (+ outputs/logs) and the
  competition extract. Push trigger: `triggers/download.json`.
* `gga-02-analyze` — parse the harness, produce `docs/analysis.md`.
  Push trigger: `triggers/analyze.json`.
* `gga-03-competition-data` — competition data file inventory.
  Push trigger: `triggers/competition.json`.

Every workflow commits its own log to `reports/`, because GitHub Actions job
logs are served from a blob host that the dev sandbox cannot read.

## Auth

`ops/kaggle_token.b64` holds the bearer token (base64). Override with
`KAGGLE_API_TOKEN` in the environment when available.

## Kaggle API notes (observed)

* `GET /api/v1/kernels/list?competition=…&sort_by=scoreDescending` → JSON list;
  **aggressively 429-limited**, needs 5–80 s exponential backoff.
* `GET /api/v1/kernels/pull/<owner>/<slug>` → `{"metadata": {...},
  "blob": {"source": "<notebook json string>"}}` (not a zip).
* `GET /api/v1/kernels/output/<ref>` → file listing; download per file.
* `GET /api/v1/competitions/data/list/<ref>` → only the top-level entries of the
  bundle (directory prefixes), not a recursive listing.
* `kaggle` 2.x CLI is broken on the runner's Python 3.11 (missing `six`), so the
  pipeline talks REST directly.
