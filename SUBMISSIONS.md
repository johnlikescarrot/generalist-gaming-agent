# Submission ledger — organised by score (descending)

Notebook: `notebooks/gga_apex/` → pushed as `sonnguyen10/gga-apex`.
Pipeline: `.github/workflows/kaggle.yml` (`GGA ops`): build → `kaggle kernels push` →
poll `kernels status` → `kaggle competitions submit -k sonnguyen10/gga-apex -v N`.

## Public leaderboard context (2026-12-08)

| Rank | Team | Score |
|---:|---|---:|
| 1 | dfranzen (target to beat) | **0.588** |
| 2 | Majkel | 0.505 |
| 3 | Elias T.-H. Shieh | 0.494 |
| 4 | Android | 0.490 |
| 5 | Keith Tyser | 0.477 |
| — | 2063 scored teams | median 0.313 |

Only 2 of 2063 public scores exceed 0.50; the top public *notebook* reads 0.429.

## Our submissions

| Public score | Kernel version | Notebook | Notes |
|---|---|---|---|
| pending | — | `gga-apex` v1 | 0.429 reference stack + additive overlay; GPU-session quota blocked the first push |

## Score-noise context (from the top entries themselves)

- `goodpjw2008`: the *same* code read 0.340 / 0.368 / 0.364 / 0.388 on four submissions
  (mean 0.365); an unchanged upstream notebook read 0.324 on a different account.
- `ozertuu`: "Board reads of the same code differ by about 0.01"; the 0.429 title is the
  best of several reads.
- Implication: a single submission is a noisy sample. A rank-1 attempt (~0.588) needs both
  a strong agent **and** repeated submissions (~6 h scoring latency each, 5/day).

## Account constraints observed

- Kaggle GPU session quota: **2 concurrent batch GPU sessions** for this account; two
  other kernels were occupying both, which rejected our first push.
- `kaggle` 2.x CLI is rate-limited (HTTP 429) from Actions; the pipeline pins 1.7.4.5 and
  authenticates with `KAGGLE_USERNAME`/`KAGGLE_KEY` (the KGAT token works as the key).
