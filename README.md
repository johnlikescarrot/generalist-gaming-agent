# Generalist Gaming Agent research

Research, tooling and the live submission pipeline for the [Kaggle Generalist Gaming Agent competition](https://www.kaggle.com/competitions/generalist-gaming-agent) (competition 165501). The public Code-tab snapshot in [docs/top-entry-research.md](docs/top-entry-research.md) showed a best public score of **0.429** on 2026-12-08; the leaderboard's private **#1 sits at 0.588**, which is the target to beat (**> 0.588**). No score above 0.588 is claimed yet.

The repository includes an experimental exploration-first policy in `notebook/agent.py`, earlier candidates under `submissions/`, and the current reproducible submission candidates: `notebook/gga_submission.ipynb` (public 0.429 notebook + V43 turn-live bailout + V34 bounded-replay guard, `python ci/build_candidate.py`) and `submissions/v5-guards/` (the full top-10 synthesis: V43 + V34 + stuck ladder + stagnation/endgame prompts, `python scripts/build_v5.py --check`), plus the isolated `submissions/v4_turn_live_bailout/` experiment. None has been scored above 0.588. Local tests can validate packaging and syntax but cannot reproduce the official hidden-game score.

## Score-driven GitHub Actions (this branch)

| workflow | trigger | what it does |
|---|---|---|
| `submit.yml` | manual | Safe dispatcher to `submit-candidate.yml`; the delegated runner validates candidates, enforces the daily quota/idempotency guard, submits only with the repository `KAGGLE_API_TOKEN` secret, and records a PR-ready ledger. No recurring submit schedule. |
| `refresh-top10.yml` | weekly + manual | Re-pulls the top-10 code entries (source/outputs/logs) **plus the two official starter notebooks** and harness source; PR under `downloads/` |
| `dev-run.yml` | manual | Push + run the kernel for debugging **without** consuming a submission; archives logs under `devlogs/` via PR |
| `probe.yml` | manual | workflow_dispatch input-visibility diagnostic (fake value only) |

The submission workflow records each exact notebook hash, kernel version, submission reference, and returned score in a ledger; it opens a PR for reviewable state changes. A PR merge is a separate GitHub operation and does not itself change Kaggle submission status or scores.

## GitHub Actions (collection & research, from main)

- **Collect top GGA entries with declared inputs** (`collect-kaggle-top-entries.yml`) is the manual full-input collection path. It requests the ten score-descending entries, pulls their source and metadata, latest outputs and execution logs, and direct competition, dataset, model, and kernel references declared by each entry. It creates a static inventory without executing downloaded notebooks and uploads the bundle as a 30-day Actions artifact.
- **Collect top Kaggle code entries** (`collect-entries.yml`), **Kaggle top-entry research** (`kaggle-top-entry-research.yml`), **Archive top 10 GGA notebooks** (`archive-top10.yml`), and **Download top-10 Kaggle notebooks** (`download-top10.yml`) are other manually triggered collection variants. They archive source/metadata and available outputs/logs; some limit or summarize large output files. They do not mirror every attached input dataset or model weight.
- **Complete top-10 Kaggle source bundle** (`complete-top10.yml`) performs paced, resumable source-only pulls for entries that previously hit Kaggle HTTP 429. The tracked `top10/` bundle is the consolidated public corpus; `top10/COMPLETENESS.md` and `top10/COMPLETENESS.json` record notebook, metadata, output, and log coverage (**10/10 complete as of 2026-12-08**).
- **GGA job runner** (`gga.yml`) and **Publish and submit notebook** (`publish-submit.yml`) provide manually dispatched Kaggle operations. Submitting is an explicit mode; results are uploaded as artifacts and recorded under `submissions/`.
- **Submit GGA candidate through Kaggle** (`submit-candidate.yml`) pushes, submits, polls, or runs a read-only doctor for candidates in `research/candidates.json`. **Continuous Kaggle candidate dispatch** (`continuous-dispatch.yml`) dispatches the next candidate or score poll to the active Arena branch every two hours.
- **Push Kaggle notebook and optionally submit** (`push-submit.yml`) is an additional manual path.
- **CI** (`ci.yml`) runs policy tests and validates that the notebook is in sync with the source.

The scheduled dispatcher is concurrency-limited and delegates to explicit submit/poll modes; it does not run an unbounded in-process submission loop. Kaggle-hosted execution and reruns are required to evaluate a score (~6h from submit to public score).

## Authentication, artifact visibility, and safety

A Kaggle API token was exposed in public workflow revisions. **Treat it as compromised: revoke it in Kaggle and create a fresh token.** Store the fresh token only as the repository Actions secret `KAGGLE_API_TOKEN`. Workflows use that secret only; never pass Kaggle credentials through dispatch inputs, source files, commits, or logs. The exposed token may remain in public Git history, so removing it from current files does not make it safe to reuse.

Kaggle Actions workflows accept credentials only from the repository secret `secrets.KAGGLE_API_TOKEN`; they do not accept token dispatch inputs or checked-in/base64 fallbacks. `scripts/kaggle_env.sh` refuses a missing or malformed token and writes it only to the runner's private Kaggle config. Rotate any credential exposed in Git history before using these workflows.

The recorded Kaggle submission attempt returned HTTP 403: `competitions.participate` was denied. This indicates the Kaggle account used by the workflow needs competition participation access (join the competition and accept its rules) before a code submission can succeed. A valid API token alone cannot bypass that permission.

Kaggle API requests are rate-limited (HTTP 429) under concurrent load — scripts retry with backoff and keep call counts low. A valid, rotated secret is required to run authenticated Actions jobs.

This repository is public. Its GitHub Actions artifacts may be accessible to repository readers. Before running a collection workflow, confirm Kaggle's competition and each data/model source's license and access terms permit storing the downloaded inputs and outputs in an artifact here. The workflows keep bulk model weights out of Git, but artifacts are still hosted by GitHub.

The current Kaggle CLI provides score-descending ordering but does not expose numeric scores in its kernel-list response. The collector records server order and best-effort score/version metadata scraped from each public code page; failed lookups remain unknown rather than being inferred. The browser URL's `excludeNonAccessedDatasources=true` filter has no equivalent CLI option; inaccessible dependencies are reported in the collection manifest. Standard Kaggle API/CLI endpoints also cannot guarantee a complete copy of every historical run log or access-restricted source.

See [the leaderboard snapshot and entry findings](docs/top-entry-research.md), [the analysis/collection notes](ANALYSIS.md), the [2026-12-10 corpus/submission assessment](docs/assessment-2026-12-10.md), and [the submission ledger](SUBMISSIONS.md).

## Status snapshot (last Kaggle refresh: 2026-12-08)

The table below is historical local evidence, not a live leaderboard/API poll. The 2026-12-10 audit is in [docs/assessment-2026-12-10.md](docs/assessment-2026-12-10.md); no new Kaggle score was verified in this turn.

| Item | State |
|---|---|
| Public leader #1 | **0.588** (Daniel Franzen). Best *public notebook*: 0.429 (`ozertuu/gga-agent-0-429`). |
| Baseline reproduced | `submissions/baseline-v1/` - the 0.429 notebook **verbatim** + its pinned environment (`dfranzen/intel-qwen3.8-flash-next-w4a16-autoround`, `dfranzen/albucino-qwen3-8-flash-next-drafter`, `dfranzen/pennyroyal-v253`, `ozertuu/gga-sglang-cache-builder`, RTX Pro 6000, internet off). |
| First improvement | `submissions/v3-unstick/` - three additive hunks: throttle actor/coach work on a screen that has stopped moving (probe every 8 s of game time, never a full stop). One code cell differs; every cell parses. |
| Next controlled experiment | `submissions/v4_turn_live_bailout/` - one isolated V43-style turn-live handoff on the 0.429 source; four-frame counter reset per game. Built and statically tested, not submitted or scored. |
| Independent fallback | `notebook/agent.py` - model-free frame-delta + UCB policy, tested offline in CI. |
| Loop | `.github/workflows/autopilot.yml` (every 30 min) picks the best unscored candidate, waits for a free GPU session, pushes, waits for that version, submits **that exact version**, records `submissions/`. |
| Ledger | `SUBMISSIONS.md`, regenerated each cycle by `scripts/render_ledger.py`, **ordered by public score**. |
| Scores so far | none returned yet; 2 submissions are pending scoring (`59555397` probe, `59556479` an s10 variant). |

### Hard limits this account hit (recorded, not hidden)

* **2 concurrent batch GPU sessions.** While both are busy, `kernels push` prints
  `Kernel push error: Maximum batch GPU session count of 2 reached.` **and still exits 0** - the
  publisher now treats that text as failure and waits for a slot (`GPU_SLOT_WAITS`).
* **5 submissions/day**, ~6 h until a score appears (32 games x 10 min + queue).
* **Shared API token, aggressive 429s.** Every Kaggle call in `scripts/` is paced
  (`KAGGLE_PACE_SECONDS`) and backs off (`KAGGLE_429_SLEEPS`); the workflows share one
  `kaggle-api-global` concurrency group so concurrent writers cannot starve each other.
* **Kernel title must slugify to the kernel id**, otherwise `SaveKernel` returns 400.
  `align_title()` enforces it.

### Why changes are kept minimal

The four sample games already score near the cap and the private half is the 28 unseen games, so
only universal behaviour matters. Public scores also move by 0.001-0.01 between reruns; with five
submissions a day, a change is only worth a slot if it is a one-variable, diff-verifiable edit to a
scored baseline (see `submissions/v3-unstick/CHANGES.md`).
