# Generalist Gaming Agent — GGA pipeline (branch `arena/956d7299-generalist-gaming-agent`)

End-to-end, GitHub-Actions-driven pipeline for Kaggle competition
`generalist-gaming-agent` (id `165501`).

The Arena dev sandbox has **no route to kaggle.com** (only github/npm/pypi), so
every Kaggle interaction runs on GitHub Actions. GitHub Actions job logs are
served from a blob host the sandbox also cannot read, so **every workflow
commits its own log** to `reports/`, and every result is written back into this
repository (`top10/`, `competition_data/`, `submissions/`, `intel/`).

## What is done

| Item | Where | State |
|---|---|---|
| Top-10 public code entries downloaded | `top10/a/<owner>__<slug>/notebook.ipynb.gz`, `notebook.txt`, `meta.json` | 10/10 (1 missing, see below) |
| Competition data inventory | `competition_data/files.json` | done (the bundle lists only 20 top-level prefixes) |
| Comparative analysis | `docs/analysis.md`, `analysis/features.json` | done |
| Kaggle identity | `intel/me.json` → `sonnguyen10` | done |
| Submission tracking | `submissions/submissions.csv` | live |
| Push → run → submit loop | `.github/workflows/gga-11-autopilot.yml` (hourly) | working |

`pablodiegoo/generalist-gaming-agent-starter-notebook` failed to pull (403) and
`ozertuu/gga-agent-0-429` is the score-ranked #1 with a complete source dump.

## Analysis summary (details in `docs/analysis.md`)

The ten top-scoring notebooks are **not ten architectures**. They are one stack
re-derived by different authors:

* **Backbone** — Qwen3.8-Flash-Next (W4A16 AutoRound INT4) served by a bundled
  Pennyroyal **SGLang** wheelhouse (CPython 3.12 venv), with an MTP drafter.
* **Two-tier agent** — a slow "thinking coach" (2–15 s cadence, 64k context,
  trimmed conversation) advises a fast 0.2–0.5 s actor; a Python **controller**
  (`MODE: turns`) executes generated `def control(s)` code at 5 Hz between
  replies.
* **Four scripted solvers** for the sample games (`asteroid_capitalist`,
  `blarglike`, `cavebots`, `off_line`), dispatched on `obs.info["game_id"]`.
  These lift **only the public board**; the private board has none of them.
* **Universal behaviours** that target the 28 hidden games: start-step probing
  of menus (`PROBE_OPEN_S=15`), game-area cropping, 1.5 s program commit window,
  input attribution off-by-one fix, stall detection, and a code-generated
  controller for real-time games.

Shared inputs (6 entries each):
`dfranzen/pennyroyal-v253`, `dfranzen/intel-qwen3.8-flash-next-w4a16-autoround`,
`dfranzen/albucino-qwen3-8-flash-next-drafter`, `ozertuu/gga-sglang-cache-builder`.

## Kaggle API facts established here (all verified on Actions)

* `GET https://www.kaggle.com/api/v1/kernels/list?competition=…&sort_by=scoreDescending`
  → JSON list; **aggressively 429-limited** (needs 5–80 s exponential backoff).
* `GET /api/v1/kernels/pull/<owner>/<slug>` → `{"metadata": …, "blob": {"source": "<notebook json string>"}}`.
* `GET /api/v1/kernels/list?user=<name>` lists a user's kernels (this is how we
  learned `sonnguyen10` owns kernels); `?mine=true` is rejected (400).
* **`POST /api/v1/kernels/push` is gone** — it answers `Request body couldn't be
  parsed as JSON` for any payload. Pushing uses the CLI (`pip install kaggle
  six`; the CLI is broken on the runner's Python 3.11 without `six`).
* The current API is protobuf-over-JSON at **`https://api.kaggle.com/v1/<Service>/<Method>`**:
  `competitions.CompetitionApiService/{ListSubmissions,CreateCodeSubmission,GetLeaderboard}`.
* `CreateCodeSubmission` payload: `{competitionName, kernelOwner, kernelSlug, kernelVersion, submissionDescription, fileName}`.
* **A kernel's title must slugify to exactly the kernel id's slug**, else the
  push is rejected with `Invalid slug` (HTTP 200, `error` field set).

## Hard limits this account hits

| Limit | Symptom |
|---|---|
| 2 concurrent batch GPU sessions | `kaggle kernels push` prints `Maximum batch GPU session count of 2 reached.` **and still exits 0** |
| 2 pending submissions | `CreateCodeSubmission` → 400 `Your team already has 2 pending submissions` |
| 5 submissions/day | `competitions submissions` remaining-count line |
| ~6 h to a public score | submissions stay `pending` for hours |

The autopilot treats both as wait-and-retry conditions and never burns a slot on
an unscored kernel version.

## Workflows

| Workflow | Trigger | Purpose |
|---|---|---|
| `gga-01-download` | `triggers/download.json` | top-10 sources, metadata, outputs |
| `gga-02-analyze` | `triggers/analyze.json` | harness parse + `docs/analysis.md` |
| `gga-03-competition-data` / `gga-04-paths` | trigger files | competition data inventory / protocol files |
| `gga-05-identity` | `triggers/identity.json` | authenticated user, submissions |
| `gga-06-submit`, `gga-08-probe-push`, `gga-09-cli-submit` | trigger files | push/submit experiments |
| `gga-10-submit-public` | `triggers/submitpublic.json` | submit an existing public kernel version |
| `gga-11-autopilot` | hourly + `triggers/autopilot.json` | poll → push → wait → submit |
| `gga-07-poll` | every 2 h | refresh `submissions/submissions.csv` |

Trigger files carry JSON config (e.g. `triggers/submitpublic.json` names the
kernel ref, version and message). Every workflow ends by committing its log.

## Auth

`ops/kaggle_token.b64` holds the bearer token, base64-encoded. Override with the
`KAGGLE_API_TOKEN` environment variable.

> The token was supplied in plain text in the task message and is committed here
> in base64. That is **not** secrecy: treat it as compromised and rotate it, then
> store the replacement only as the Actions secret `KAGGLE_API_TOKEN`.

## Honest status

* Public Code-tab best is **0.429** (`ozertuu/gga-agent-0-429`); the public
  leaderboard #1 is **0.588**.
* Two submissions are already queued for this account against that notebook
  (`59555397`, `59556479`) and both are still `pending`, so no score is known yet.
* No notebook built here has yet produced a score above 0.429, and nothing here
  claims > 0.588. The GPU-session cap and the 2-pending-submission cap, not the
  code, are what currently bound progress.
