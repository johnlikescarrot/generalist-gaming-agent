# Submission ledger (organised by score, descending)

| Score | Notebook / kernel | Status |
|---|---|---|
| 0.588 | leaderboard #1 (dfranzen, private) | target to beat |
| 0.429 | ozertuu/gga-agent-0-429 (public best) | reference baseline |
| 0.415 | kindasomethin/gga-0-415-thinking-coach-fast-actor-turn-mode | reference |
| 0.410 | shoryakumarmishra/gga-rebuild-0-399-credited-kindasomethin | reference |
| 0.401 | dosjannazirbayev/notebook47bfca4f36 | reference |
| 0.392 | flexonafft/qwen-you-have-10-minutes-gga | reference |
| 0.388 | kindasomethin/gga-0-388-stateful-thinking-coach-fast-actor | reference |
| 0.388 | goodpjw2008/gga-coach-agent-fixes-noise-a-b-lb-0-388 | reference |
| 0.387 | ozertuu/gga-sglang-cache-builder | reference |
| 0.387 | areebbb/gga-0-387-when-should-an-agent-ignore-its-coach | reference |
| 0.386 | dennis6886/gga-agent-qwen-actor-and-background-coach | reference |
| — | submissions/baseline-v1, submissions/v2 (parallel sessions, main) | publish run 48094034820: no Kaggle submission recorded |
| pending | submissions/v1/gga-improved-v1.ipynb (this branch) | push+submit via GH Actions; score ~6 h after submit |

## PRs merged from this branch

#5 pipeline · #7 commit-back · #10 CLI pin · #12 log capture · #15 pipefail fix ·
#16 kaggle==2.2.5 · #19 429 resilience · #44 v1 synthesis + top-10 bundle (this PR)

## Update 2026-12-08 ~18:00 UTC (this branch)

- Kaggle token account is **sonnguyen10** (not johnlikescarrot — assumed by all
  sessions from the GitHub owner name; discovered via `kernels list --mine`
  probe, run 48113346066). All pushes must use username=sonnguyen10.
- Kernel `sonnguyen10/gga-v1-top10-synthesis` v1 saved via `--no-run`, but
  CreateCodeSubmission rejects it (400) — a completed run with outputs
  (submission.parquet) is required before submitting.
- Account has 2 PENDING submissions from a parallel session (s10 v2 +
  a probe, refs 59556479 / 59555397); their scoring reruns occupy both batch
  GPU sessions ("Maximum batch GPU session count of 2"), blocking new kernel
  runs until ~22:xx UTC.
- Long retry job dispatched (push-submit-v1, run 48124435719): retries push
  every 300 s for up to 240 min, then runs + submits v1 automatically when a
  GPU slot frees. Score expected ~6 h after that submission completes.
