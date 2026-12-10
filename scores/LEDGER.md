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
| — | 2026-12-10 | `v6-startladder` (this session; entry-04 v34 + blind start ladder) | pending |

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
