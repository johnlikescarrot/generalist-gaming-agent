# GGA — submission ledger (ordered by score, newest at the top of each block)

Account: `sonnguyen10` · Team: Sơn Nguyễn · Competition: `generalist-gaming-agent` (id 165501)
Scores take ~6 h to appear after a submission is accepted.

## Submissions made from this branch (s10)

| # | UTC time | Kernel (version) | Public score | Status | Note |
|---|----------|------------------|--------------|--------|------|
| 2 | 2026-12-08 16:35 | `ozertuu/gga-agent-0-429` (v1) | pending | PENDING (ref 59556479) | baseline stack, submitted explicitly by this branch as the first safe entry |
| 1 | 2026-12-08 17:07 | `sonnguyen10/gga-v3-opener-guard` (v1) | — | **rejected (HTTP 400)** | Quick-Save version had never been run by Kaggle, so it was not yet submittable; it is now queued for its first run |

*(ref 59555397 at 16:11 was created by a sibling session, not by this branch; it is listed here for
completeness because all branches share the one Kaggle account.)*

## Candidate queue, ordered by expected score

| Rank | Candidate | Why it should score | State |
|------|-----------|---------------------|-------|
| 1 | **v3 opener guard** (`notebooks/v2.ipynb` → kernel `sonnguyen10/gga-v3-opener-guard`) | deterministic frame-hash freeze detector plays Enter/Space/centre-click/arrows/WASD before the model on unseen games, re-arms with classic restart keys after mid-game freezes, and leaves the 4 sample solvers untouched | version created (v1); needs one Kaggle run, then submit |
| 2 | v1 baseline (`entries/01` verbatim → `sonnguyen10/gga-v1-baseline-0429`) | reproduces the best public notebook exactly | needs a GPU slot |
| 3 | v4 turn-mode A/B | `MODE: turns` vs concurrent, the one knob the two best public notebooks disagree on | to build |
| 4 | v5 supervisor | retry/relaunch the SGLang server if a game ends early | to build |

## What blocks progress

The account is limited to **2 concurrent batch GPU sessions** and the other Arena sessions hold
both. A `Save & Run All` push needs a free slot, but a **Quick Save** version does not — however a
version must have completed at least one Kaggle run before the competition accepts it as a
submission (verified: HTTP 400 `CreateCodeSubmission`). So the critical path is exactly one
successful Kaggle run per candidate; `ops/cli_push.py pipeline ... 300` holds the queue for up to
four hours and submits the moment a slot opens.
