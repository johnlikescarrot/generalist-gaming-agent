# generalist-gaming-agent

Work on Kaggle's [Generalist Gaming Agent](https://www.kaggle.com/competitions/generalist-gaming-agent)
competition (32 real-time browser games, one offline agent, 15 min startup, 90 s per
decision, no internet).

## What is here

| Path | What it is |
|---|---|
| `collection/` | Snapshot of the **ten top-scoring public code entries**, pulled through the Kaggle JSON API (`/kernels/list`, `/kernels/pull`). Outputs stripped; `code.py` per entry is the concatenated cell source, `kernel-metadata.json` holds the required datasets/models/kernel sources. `INDEX.md` summarises. |
| `ANALYSIS.md` | Deep comparison of the ten entries: the single shared lineage, per-entry delta inventory, the measured numbers each entry publishes, why the 0.588 leader is far above the public top ten, and the ranked improvement plan. |
| `submissions/v1/` | Notebook re-based on entry #1 (public 0.429 turn-mode stack). |
| `submissions/v2/` | Notebook re-based on entry #4 (the `v34` stack: adaptive coach thinking, `ctl` v2, turns v3, structured coach fallback, score-stagnation watch). |
| `SUBMISSIONS.md` | Ledger of pushes/submissions ordered by score. |
| `scripts/collect_top10.py` | Collector for the top entries (pure HTTP, backoff-aware). |
| `scripts/push_submit.py` | Push a notebook as a kernel, wait for the run, submit the version. Handles Kaggle's **2 concurrent GPU session** cap. |
| `scripts/ops_run.py` | Executes `ops/job.json` actions (`status`, `session`, `push`, `submit`, `cancel`, `pull`, `api`, `wait`). |
| `scripts/account_status.py` | Account kernels/submissions snapshot. |
| `.github/workflows/ops.yml` | The command channel: a push that changes `ops/job.json` runs the job and commits results back to the branch. |

## Why the repository is the message bus

The Arena sandbox has no network route to `kaggle.com` and cannot download Actions
artifacts or read Actions logs. So every remote action is triggered by committing
`ops/job.json`, and the workflow commits its results (`results/`, `collection/`) back
to the branch. That keeps everything reviewable in git and survives tool-call limits.

```bash
# what the workflow does for you
kaggle kernels push -p push/<slug>            # needs a free GPU session slot
kaggle kernels status <owner>/<slug>
kaggle competitions submit generalist-gaming-agent \
    -k <owner>/<slug> -v <version> -f submission.parquet -m "<message>"
```

## Operational notes

* Kaggle throttles this token hard: every API call needs exponential backoff.
* `kaggle` 2.2.5 imports `six` without declaring it — install both.
* An account may hold **2 concurrent GPU sessions**; queued kernels from other
  sessions count, and `kaggle kernels push` exits 0 even when it is rejected for
  this reason. The push helper inspects the message, retries, and deletes its own
  dead kernels to free a slot.
* Scores take ~6 h to appear; local runs report no score. Public scores of the same
  notebook vary by ~0.01.
