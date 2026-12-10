# Submissions (ordered by public score)

Rendered 2026-12-08 18:00 UTC by `scripts/render_ledger.py`.

## 2026-12-10 update (arena/1ec41a71 — v6 complete + second-pass top-10 analysis)

Scores for the 2026-12-08 batch landed (competition submissions API):

| public | ref | description |
|---:|---|---|
| **0.403** | `59568506` | "GGA variant" |
| **0.369** | `59555397` | probe: public `ozertuu/gga-agent-0-429` kernel |
| **0.321** | `59556479` | s10 v2: opener/restart guard + 0.429 stack |

Two lessons recorded in `docs/top10-analysis-v6.md`: (1) rerun variance is
±0.03-0.06 (the 0.429-badge public kernel scored 0.369 on our rerun), so one
number cannot validate a change; (2) guard-only edits can hurt badly (s10 v2).

In flight 2026-12-10 (quota 3/5): `gga-agent-v5-guards`, `gga-agent-v5-synthesis`,
and **`gga-agent-v6-complete`** (this branch: v5 synthesis + native drag contract
fix + anim-safe taps + turn live-bail + adaptive think + death-learned — see
`submissions/v6-complete/CHANGES.md`). PR order by expected score in `registry.md`.

## Awaiting a score

| Submission | Created | Status | Description |
|---|---|---|---|
| `59555397` | 2026-12-08 16:11:14.737000 | SubmissionStatus.PENDING | probe: can we submit a public kernel |
| `59556479` | 2026-12-08 16:35:18.197000 | SubmissionStatus.PENDING | s10 v2: opener/restart guard + proven 0.429 stack |

## Public leaderboard (top 10)

| # | Team | Score |
|---:|---|---:|
| 1 | Daniel Franzen | 0.588 |
| 2 | Majkel | 0.505 |
| 3 | Elias T.-H. Shieh | 0.494 |
| 4 | Android | 0.49 |
| 5 | Keith Tyser | 0.477 |
| 6 | root | 0.473 |
| 7 | Zero | 0.448 |
| 8 | Emre Cirak | 0.446 |
| 9 | Dries | 0.444 |
| 10 | Naoism | 0.444 |

Leader: **0.588**. Target: **> 0.588**.

## Quota

- submissions today: 2 / 5
- still being scored: 2

## Pushes from this repository

| Kernel | Version | At | Exit |
|---|---:|---|---:|
| `sonnguyen10/gga-agent` | None | 2026-12-08T16:36:57Z | 0 |
| `sonnguyen10/gga-agent` | None | 2026-12-08T17:25:24Z | 1 |
| `sonnguyen10/gga-agent-baseline` | None | 2026-12-08T16:31:40Z | 1 |

## Candidates in this repository

| Order | Directory | Kernel |
|---:|---|---|
| 10 | `submissions/baseline-v1/` | `sonnguyen10/gga-agent` |
| 20 | `submissions/v3-unstick/` | `sonnguyen10/gga-agent-v3-unstick` |
| 50 | `submissions/v1/` | `` |
| 50 | `submissions/v1_coach_memory_turn_cadence/` | `sonnguyen10/gga-agent-v1-64k-replay-coach-faster-turns` |
| 50 | `submissions/v2/` | `` |

## Update from v1-synthesis branch (2026-12-08 ~18:05 UTC)

- Kaggle token account is **sonnguyen10** (not johnlikescarrot, the GitHub
  owner name all sessions initially assumed; found via `kernels list --mine`
  probe run 48113346066).
- Kernel `sonnguyen10/gga-v1-top10-synthesis` v1 exists (saved --no-run) but
  submission is rejected (400) until a version completes a run with outputs.
- The 2 pending submissions above occupy both batch GPU sessions
  ("Maximum batch GPU session count of 2"), blocking new kernel runs.
- Long retry job (push-submit-v1) retries the v1 push every 300 s within a
  285-min window, then runs + submits automatically when a GPU slot frees
  (expected ~22:11-22:35 UTC). v1 = ozertuu 0.429 base + top-10 ports
  (see ANALYSIS.md). Earlier attempts: run 48124435719 cancelled (window too
  short), 48124660227 crashed instantly (--wait-min 300 > script ceiling 180;
  fixed to 330).

## Update from v1-synthesis branch (2026-12-08 ~21:40 UTC)

- Token account is **sonnguyen10** (probe run 48113346066). Kernel:
  `sonnguyen10/gga-v1-top10-synthesis` (v1 = ozertuu 0.429 base + top-10 ports).
- v2 and v3 pushed successfully but errored ~2 min into execution:
  `AssertionError: CUDA unavailable` in the venv-torch check inside
  `_prepare_flashnext`. Our notebook cells 0-1 are byte-identical to
  ozertuu #1 and metadata matches the parallel session's kernel, whose log
  (`ci_state/run_log.json`) shows the same check passing on an
  RTX PRO 6000 Blackwell worker → transient worker assignment, not our code.
  Diag log: `submissions/v1/diag/`.
- `push_and_submit.py` now auto-re-pushes a fresh version when a kernel
  ERRORs with a transient CUDA signature (up to 15 attempts), then submits
  once a run completes. Run 48167360661 dispatched with wait_min=300.
- No scored submission from this branch yet; score expected ~6 h after a
  successful submit.

## 2026-12-10 update (arena/fc06364f — ops channel + four candidates)

The Kaggle channel for this branch is `scripts/ops_task.py` driven by
`.github/workflows/ops.yml` (write) and `.github/workflows/gga_ops_read.yml`
(read-only), queued with a plain `git push` (`scripts/request.sh`,
`scripts/request_read.sh`) because the shared GitHub API is rate-limited.

| public | ref | what was submitted |
|---:|---|---|
| **0.403** | `59568506` | GGA variant (entry 1 lineage) |
| 0.369 | `59555397` | public `ozertuu/gga-agent-0-429` version 374126166 |
| 0.321 | `59556479` | entry 1 + opener/restart guard (v3-unstick) |

Shipped 2026-12-10 from this branch (each waits for a batch GPU session, runs
~5 min, then submits):

| candidate | kernel | base | change | submission |
|---|---|---|---|---|
| `c2-hybrid-antihijack` | `sonnguyen10/gga-c2-hybrid-antihijack` | entry 1 (0.429) | start-step anti-hijack + static-gated opening menu + `SERVE_AT_S` 13.0 min | **59657905** |
| `c1-v34-multigenre` | `sonnguyen10/gga-c1-v34-multigenre` | entry 4 (0.401) | verbatim multi-genre upgrade | queued |
| `c3-turnmode-0415` | `sonnguyen10/gga-c3-turnmode-0415` | entry 2 (0.415) | verbatim turn-mode backbone | built |
| `c4-entry1-control` | `sonnguyen10/gga-c4-entry1-control` | entry 1 (0.429) | verbatim control | built |

Mechanism (learned the hard way): a submitted version must have **run**; a
`--no-run` version is marked COMPLETE in seconds with no output file and
`CreateCodeSubmission` answers `400 … Did not find provided Notebook Output
File`. See `docs/CANDIDATE_NOTES.md` for the full analysis, including why a
fork of this corpus cannot reach 0.588.
