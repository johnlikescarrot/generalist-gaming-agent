# Submissions and campaign log

Everything here is produced by the GitHub Actions pipeline (`ci/`); the competition's own leaderboard is the
source of truth.

## Current state (2026-12-08 ~17:30 UTC)

| Submission | Notebook version | Change | Status | Public LB |
|---|---|---|---|---|
| `arena-v1` | v1 base (`ozertuu/gga-agent-0-429` stack) | reference point; kernel run verified on the GPU (model ready 789 s, serving 792 s, placeholder parquet written) | queued behind Kaggle's 2-pending-submission cap | — |
| `arena-v2` | v2 (+ V43 turn-live bailout) | 4 live frames after a coach move release `MODE: turns` back to the 0.25 s actor | queued | — |
| `arena-v3` | v3 (+ V43 + V34 instant-replay guard) | caps the turns-mode ACT replay (≤6 per session, never on a live screen / after a live bailout) | kernel queued for a GPU slot | — |

Two submissions from the same account were already `pending` when the pipeline started running (submission
refs `59555397`, `59556479`), which is Kaggle's limit per team — our versions are published and submitted as
soon as those clear (`ci/campaign.py` retries with backoff inside a 2.5 h job budget).

## Reproducing / re-running

```bash
# 1. publish the notebook in notebook/gga_submission.ipynb and submit it when the GPU + submission slots allow
ci/do.sh campaign '{"tag":"v3","message":"arena-v3 V43+V34","budget_s":"9000"}'

# 2. check what Kaggle says about the kernel run and our submissions
ci/do.sh status '{"what":"all"}'

# 3. refresh the public-entry corpus / re-extract cells
ci/do.sh fetch '{}'
ci/do.sh analyze '{}'
```

Results land in `ci_state/` (`publish_history.jsonl`, `submit_history.jsonl`, `submissions.json`,
`run_log_<tag>.txt`, `campaign_<tag>.json`) — those files are committed back to the branch by the workflow.

## Notes on scoring
* Kaggle reruns the notebook against all 32 games (~6 h) before a score appears; the public LB covers 16 games
  including the 4 sample games, the private LB (final rank) covers the other 16.
* Identical notebook → identical score only if the agent is deterministic; this stack is greedy with one
  request at a time, so reruns move by ~0.001-0.01.
