# Submission ledger (live, 2026-12-10)

Account: `sonnguyen10`. Competition: `generalist-gaming-agent` (165501).
Quota: 5 submissions/day, 5 remaining at the start of this session; a public score appears ~6 h
after a submission is created.

## Our submissions

| ref | created (UTC) | description | public score |
|---:|---|---|---:|
| 59555397 | 2026-12-08 16:11 | probe: ozertuu public kernel submitted directly (`scriptVersionId=378721190`) | **0.369** |
| 59556479 | 2026-12-08 16:35 | s10 v2: opener/restart guard on the 0.429 stack | **0.321** |
| 59568506 | 2026-12-08 22:25 | "GGA variant" (previous session) | **0.403** |
| 59656882 | 2026-12-10 14:16 | (parallel session on this account) v5 stack + coach every 10 s, 1400 coach tokens | pending |
| 59657905 | 2026-12-10 14:46 | (parallel session) c2 hybrid: ozertuu 0.429 core + anti-hijack start step + static menu gate | pending |
| — | 2026-12-10 | `v6-startladder` (this session; entry-04 v34 + blind start ladder) | kernel COMPLETE, submission blocked — see below |

Best so far: **0.403**.

## Leaderboard (top of the public LB, 2026-12-10)

| # | team | score |
|---:|---|---:|
| 1 | Daniel Franzen | 0.588 |
| 2 | Majkel | 0.505 |
| 3 | Elias T.-H. Shieh | 0.494 |
| 4 | Android | 0.490 |
| 5 | Naoism | 0.484 |
| 6 | Zero | 0.478 |
| 7 | Keith Tyser | 0.477 |
| 8 | root | 0.473 |

Target: **> 0.588**.

## What the arithmetic says

The published CPU-only entry (`dariushafshar/gga-cpu-only-0-196-public-lb-sample-games-alone`) scores
0.196 by solving only the four sample games, so those four are worth ~0.78 each when solved and the
public LB is the mean over 16 games:

* sample games contribution: 4 x 0.78 / 16 = 0.195
* our 0.403  => the twelve unseen public games average **~0.28**
* the 0.588 leader => the same twelve average **~0.52**

So the whole gap is unseen-game competence, not the four solvable sample games. Any change that only
helps the sample games is worth at most a few thousandths.

## Public code entries that matter (2026-12-10 refresh, 100 entries scanned)

| kernel | votes | note |
|---|---:|---|
| `ozertuu/gga-agent-0-429` | 231 | the 0.429 title-holder; the stack every fork shares |
| `kindasomethin/gga-0-415-...-turn-mode` | 95 | turn-mode lineage (coach ACT is the only input) |
| `dosjannazirbayev/notebook47bfca4f36` | 31 | **v34 feature set**, written for unseen genres — our base |
| `zhitaozou/gga-bfix3-0-429-v22-path-5-coach-fixes` | 0 | claims 0.429 with five coach fixes |
| `evgendvorkin/gga-cat-out-40-300-stay-off-the-line-11932` | 85 | names two public games and their raw scores |
| `areebbb/gga-0-387-...-ignore-its-coach` | 71 | coach-advice gating |
| `dariushafshar/gga-cpu-only-0-196-...` | — | the 0.196 lower bound used above |

Also observed in entry titles: public-game names *Cat Out* and *Stay Off the Line*, and a 0.360 lineage
(`kozykappa/gga-lb-0-360`, 158 votes).

## Notes

* A submission of a *public* kernel works without our own GPU session (ref 59555397), but the score is
  that kernel version's, not ours; it is only useful as calibration. The two calibration attempts made
  this session failed with "Code competition submissions require both the kernel name and the version
  number": the CLI cannot report another user's version number, so calibration of foreign kernels needs
  their version id from the web page.
* `kaggle competitions episodes <ref>` returns "No episodes found" for our submissions, so per-game
  scores are not exposed to us; only the aggregate public score is observable.

## v6-startladder: kernel state and the submission blocker (2026-12-10 15:10 UTC)

The candidate itself is done and validated:

* `submissions/v6-startladder/gga-v6-startladder.ipynb` — entry-04 v34 base plus H1 blind start
  ladder, H2 opening unstick window, H3 keys in the unstick probes; 22/22 code cells parse; the diff
  touches two code cells only.
* kernel `sonnguyen10/gga-v6-startladder` **ran and finished** (`KernelWorkerStatus.COMPLETE`), and its
  output contains `submission.parquet`, `agent.py`, `o1/`, `solvers/`, `game-trace.json`, `serve.log`
  and the run log — i.e. the stack boots, serves and plays as intended on the competition rerun path.

`kaggle competitions submit -c generalist-gaming-agent -f submission.parquet -k sonnguyen10/gga-v6-startladder -v 1`
(and `-v 2`) returns **400 Bad Request** from
`competitions.CompetitionApiService/CreateCodeSubmission`; `-v 3` returns 403 ("don't have access"),
which is the CLI's answer for a version that does not exist. The same command form works on this
account for other kernels (see the two 2026-12-10 submissions above, made by parallel sessions), so the
difference is a property of this kernel rather than the account: the most likely cause is that a newer
version of the kernel was pushed (and was still running) while a completed older version was offered for
submission. Two automated runs were left retrying the submit after the wait completes
(`.gga/task3_62007895.sh`, `.gga/task_62007895.sh`), and the next step is a single re-push to
`--no-run`, then one submit of the printed version, which removes the race entirely.

Kernel log of the completed run: `kaggle kernels output sonnguyen10/gga-v6-startladder -p /tmp/ko`.
