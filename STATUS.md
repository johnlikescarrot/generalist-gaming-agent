# Status (2026-12-10, latest)

## Deliverable

`submissions/synth-v1/` — the best-public notebook (**0.429**,
`ozertuu/gga-sglang-cache-builder`) plus a dependency-closed merge of the
`CtlState` controller skills the donor entry (`dosjannazirbayev`, 0.401)
implements and the base's own prompt assumes.

+262 lines, **0 base lines removed or rewritten**.

## What is proven

| gate | result |
|---|---|
| every cell parses | 22/22 |
| base integrity (insert-only merge) | all 2214 base agent lines present, in order |
| attribute closure (`self.<attr>`) | 36/36 defined |
| merged-feature execution on a synthetic frame | 22/22 |

All four run in the ops job before `kaggle kernels push`; a failure blocks the
push (it did twice, on real bugs).

## Submission state

* Pusher: `.gga/ops/task.sh` + `.gga/ops/job.json` + `scripts/push_candidate.py`
  on the `Ops 7e4eea19` workflow (Kaggle is unreachable from this workspace).
* Fixed on the way: a `409 Conflict` push (title must slugify to the kernel id)
  and the missing `ozertuu/gga-sglang-cache-builder` kernel source (the prebuilt
  SGLang + SM120 cache lives in its output, so without it startup would not fit
  the 15-minute budget).
* The account has **2 concurrent batch GPU sessions** and other sessions are
  using both (two pending submissions from other Arena sessions appeared today),
  so the push waits in a 300-minute window for a slot.

## Score

Leaderboard #1 is **0.588**. Our best measured score is **0.403**. A single
verified delta on this shared lineage is expected to land in the 0.38-0.45 band;
nothing above 0.403 is claimed, and the score appears ~6 h after the run.
