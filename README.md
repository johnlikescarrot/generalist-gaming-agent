# Generalist Gaming Agent research

Research, tooling and the live submission pipeline for the [Kaggle Generalist Gaming Agent competition](https://www.kaggle.com/competitions/generalist-gaming-agent) (competition 165501). The public Code-tab snapshot in [docs/top-entry-research.md](docs/top-entry-research.md) showed a best public score of **0.429** on 2026-12-08; the leaderboard's private **#1 sits at 0.588**, which is the target to beat (**> 0.588**). No score above 0.588 is claimed yet.

The repository includes an experimental exploration-first policy in `notebook/agent.py` and several candidates under `submissions/`. The highest-priority candidate in `research/candidates.json` is `submissions/v5-synthesis/gga-agent-v5-synthesis.ipynb`, built on the public 0.429 notebook plus v4 recovery/stagnation and top-entry evidence (reflection, guarded stall recovery, controller recovery, and turn/live handoff). `submissions/v5-guards/` is a smaller comparison candidate. Separately, the v6-union-cadence notebook merged in PR #159 was accepted by Kaggle as submission `59656882` (kernel v1, 2026-12-10 14:16 UTC); its score is pending. This confirms submission, not a score above 0.588. The latest recorded completed account scores remain 0.403, 0.369, and 0.321 (`ops/summary.json`, 2026-12-10 13:53 UTC). Local tests validate packaging and syntax, not the official hidden-game score.

The Actions candidate queue prioritizes `v5` (`submissions/v5-synthesis/`), then `v4` (`submissions/v4-synthesis/`), followed by `v4_turn_live_bailout` as a one-variable V43 ablation on the public baseline. The ablation is unscored; it measures the turn-live handoff separately from the combined synthesis candidates rather than implying a score gain.

## This branch's channel (2026-12-10)

The sandbox that drives this repository cannot reach `kaggle.com`, so every
Kaggle call runs inside GitHub Actions and the result is committed back:

| workflow | trigger | what it does |
|---|---|---|
| `ops.yml` | `workflow_dispatch`, or a push to `ops/trigger` | one task per run: `state`, `versions`, `ship`, `push`, `submit`, `status`, `output`, `full`, `pipeline`, `score`, `probe` |
| `gga_ops_read.yml` | push to `ops/trigger_read` | read-only queries, so a 2-hour publish never blocks a status check |
| `pipeline.yml` | every 30 min | drives `ops/candidates.json`: push the next candidate (waiting for a batch GPU session), wait for its run, submit that exact version as soon as Kaggle allows, and refresh `ops/SCORES.md` |

Queue an action without the GitHub API (it is shared and rate-limited by sibling
sessions):

```bash
./scripts/request.sh full submissions/c2-hybrid-antihijack/c.2.ipynb gga-c2-hybrid-antihijack "message" 150
./scripts/request_read.sh state
```

Facts that shaped this:

* A submitted kernel version must have **run**: a `--no-run` version is marked
  COMPLETE in seconds with no output file, and `CreateCodeSubmission` answers
  `400 … Did not find provided Notebook Output File`.
* The account allows **2 pending submissions** (`Your team already has 2 pending
  submissions`) and **5 submissions/day**; a push is refused while both batch GPU
  sessions are busy — *still with exit code 0*.
* Scores arrive ~6 h after a submission, so the pipeline, not this session, is
  what lands them.

See `docs/CANDIDATE_NOTES.md` for the corpus analysis and `ops/SCORES.md` for the
live ledger.

## Score-driven GitHub Actions (this branch)

| workflow | trigger | what it does |
|---|---|---|
| `submit.yml` | manual | Safe dispatcher to `submit-candidate.yml`; the delegated runner validates candidates, enforces the daily quota/idempotency guard, submits only with the repository `KAGGLE_API_TOKEN` secret, and records a PR-ready ledger. No recurring submit schedule. |
| `v5-submit.yml` | manual | Pushes a selected notebook, waits for its exact Kaggle run to finish, then submits that version; run records are committed to the dispatching branch. |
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

Historical submission logs include an HTTP 403 `competitions.participate` denial, but the latest account snapshot also contains three completed, scored submissions. Treat the old 403 as historical rather than proof of the current account state; inspect each Actions result before calling a new attempt successful. The v5 submission driver waits for a completed kernel run and submits that exact version—saving a notebook without running it has previously produced a 400 response.

Kaggle API requests are rate-limited (HTTP 429) under concurrent load — scripts retry with backoff and keep call counts low. A valid, rotated secret is required to run authenticated Actions jobs.

This repository is public. Its GitHub Actions artifacts may be accessible to repository readers. Before running a collection workflow, confirm Kaggle's competition and each data/model source's license and access terms permit storing the downloaded inputs and outputs in an artifact here. The workflows keep bulk model weights out of Git, but artifacts are still hosted by GitHub.

The current Kaggle CLI provides score-descending ordering but does not expose numeric scores in its kernel-list response. The collector records server order and best-effort score/version metadata scraped from each public code page; failed lookups remain unknown rather than being inferred. The browser URL's `excludeNonAccessedDatasources=true` filter has no equivalent CLI option; inaccessible dependencies are reported in the collection manifest. Standard Kaggle API/CLI endpoints also cannot guarantee a complete copy of every historical run log or access-restricted source.

See [the leaderboard snapshot and entry findings](docs/top-entry-research.md), [the analysis/collection notes](ANALYSIS.md), the [2026-12-10 corpus/submission assessment](docs/assessment-2026-12-10.md), and [the submission ledger](SUBMISSIONS.md).

## Status snapshot (Kaggle account record: 2026-12-10 13:53 UTC)

These are recorded snapshots, not a live leaderboard/API poll. The latest downloaded source/output/log manifest is `downloads/manifest.json` (generated 2026-12-10 14:00 UTC): it includes ten score-ordered code entries plus two official starters, with source pulls successful and best-effort outputs/logs recorded. Large model weights and every dataset payload are not mirrored into Git; see the collection caveat above and `docs/assessment-2026-12-10.md`.

| Item | State |
|---|---|
| Public leader #1 | **0.588** (Daniel Franzen). Best public source in the collected code snapshot: 0.429 (`ozertuu/gga-agent-0-429`). |
| Account's scored submissions | Three completed; best **0.403**, others 0.369 and 0.321 (`ops/summary.json`, `ops/state.json`). |
| Latest accepted submission | `59656882` — `sonnguyen10/gga-v6-union-cadence` v1; Kaggle returned HTTP 200 at 14:16 UTC, score pending (source merged via PR #159). |
| Highest-priority queued candidate | `submissions/v5-synthesis/gga-agent-v5-synthesis.ipynb`; static validation passes, official score not yet verified. |
| Submission path | `v5-submit.yml` pushes the selected notebook, waits for that run to complete, then submits that exact version. `submit-candidate.yml` also provides quota-aware submit/poll/doctor modes. |
| Result discipline | A kernel push or a queued/pending competition submission is not a score. Kaggle reruns can take about six hours; no score above 0.588 is claimed. |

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
