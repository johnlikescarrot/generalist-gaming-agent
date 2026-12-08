# Submission ledger (organised by score, descending)

Competition: <https://www.kaggle.com/competitions/generalist-gaming-agent> · Kaggle account `sonnguyen10`

| Score | Notebook (kernel) | Version | Submitted (UTC) | Notes |
|---:|---|---:|---|---|
| 0.588 | — (leaderboard #1, `dfranzen`, not public) | — | — | reference ceiling for the private LB |
| 0.429 | `ozertuu/gga-agent-0-429` (public, not ours) | — | — | best *public* entry; base of `gga-v1` |
| pending | `sonnguyen10/gga-v1` | — | — | ours: entry #1 + 4 patches, push+submit in progress |

## Rules we are working under

* max 5 submissions/day, ~6 h scoring latency, run-to-run noise 0.001–0.01
* a code submission needs an explicit kernel **version** (`-k owner/slug -v N`)
* each notebook version only runs if an account-wide GPU session slot is free
  (`Maximum batch GPU session count of 2 reached` otherwise)
* public LB = 16 games *including* the 4 sample games; private LB = the other 16

## How a submission is produced

1. `python scripts/build_notebook.py --base entries/01_...ipynb --name gga-vN --id sonnguyen10/gga-vN --patch ...`
2. commit + push the branch (the workflow lives on `main`, so jobs are dispatched, not push-triggered)
3. `gh workflow run gga.yml -f mode=push -f args="--dir notebooks/gga-vN --wait 90 --submit --message ..."`
4. the job pushes the kernel, waits for the version, submits it, and commits `out/push_result.json`,
   `logs/<id>.log`, `notebooks/gga-vN/run_log.txt` back onto the branch
5. `mode=submissions` polls `out/submissions.json` until the public score appears
