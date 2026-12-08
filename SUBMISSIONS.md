# Submissions (ordered by public score)

Rendered 2026-12-08 18:00 UTC by `scripts/render_ledger.py`.

_No scored submission yet._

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
