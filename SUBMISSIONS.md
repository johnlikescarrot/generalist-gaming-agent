# Submission ledger (organised by score, descending)

Competition: [Generalist Gaming Agent](https://www.kaggle.com/competitions/generalist-gaming-agent)
· account `sonnguyen10` · 5 submissions/day · scores appear ~6 h after a submission.

Reference points: private leaderboard #1 = **0.588** (`dfranzen`), best public notebook
= **0.429** (`ozertuu/gga-agent-0-429`). The target of > 0.588 is therefore above every
public entry; see `ANALYSIS.md` §5 for why that gap cannot be closed by recombining
public notebooks alone.

| # | Score | Notebook | Kernel | Sources | Status |
|---:|---:|---|---|---|---|
| 1 | 0.588 | `dfranzen` (leaderboard #1) | private | — | reference to beat |
| 2 | 0.429 | `ozertuu/gga-agent-0-429` v22 | — | public | best public entry (v1 base) |
| 3 | 0.401–0.433 | `dosjannazirbayev/notebook47bfca4f36` v33 | — | public | v34 stack (v2 base) |
| — | pending | s10 v2: opener/restart guard + proven 0.429 stack (ref **59556479**, submitted 16:35) | (other session's kernel) | entry #1 | submitted, awaiting public score (~6 h) |
| — | pending | "probe: can we submit a public kernel" (ref **59555397**, 16:11) | (other session's kernel) | public kernel | submitted, awaiting public score |
| — | blocked | `submissions/v1` (public 0.429 stack, `FULL_COMMIT=False`) | `sonnguyen10/gga-v1-429-turnmode` | entry #1 | **push blocked**: both GPU sessions held by other sessions on this account; retried 44× |
| — | pending | `submissions/v2` (v34 stack: adaptive coach think, ctl v2, turns v3) | `sonnguyen10/gga-v2-v34` | entry #4 | built, awaits GPU slot |

## Rules the pipeline follows

* One notebook per kernel; each version is pushed, run, then submitted with
  `kaggle competitions submit -k <ref> -v <version> -f submission.parquet`.
* `FULL_COMMIT = False` in both notebooks: the commit run builds the environment and
  starts serving without loading the 125B model, halving the GPU time per version,
  which matters because the account allows only **2 concurrent GPU sessions**.
* Every remote action is driven by committing `ops/job.json`; the workflow commits
  results, logs and the account status back to this branch (the sandbox has no route
  to kaggle.com and cannot read Actions artifacts).
* Scores are recorded here as they arrive, sorted descending.
