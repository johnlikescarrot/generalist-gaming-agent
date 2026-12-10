# Submissions (ordered by public score)

Updated 2026-12-10 14:25 UTC by the `ops` command channel (`ci/ops.py poll`; raw records in
`ci_state/submissions.json`).

## Scored

| Submission | Kernel / version | Created (UTC) | Public score | Description |
|---|---|---|---:|---|
| `59568506` | `sonnguyen10/gga-generalist-agent` | 2026-12-08 22:25 | **0.403** | GGA variant (0.429 stack, rerun) |
| `59555397` | `ozertuu/gga-agent-0-429` v? | 2026-12-08 16:11 | 0.369 | probe: can we submit a public kernel |
| `59556479` | `sonnguyen10/gga-agent` | 2026-12-08 16:35 | 0.321 | s10 v2: opener/restart guard + proven 0.429 stack |

Run-to-run noise on this competition is 0.001-0.01, so 0.403 vs 0.369 for the same 0.429 stack is
noise, not a delta.

## Awaiting a score (~6 h)

| Submission | Kernel / version | Created (UTC) | Variant | What differs from 0.429 |
|---|---|---|---|---|
| `59656882` | `sonnguyen10/gga-v6-union-cadence` v1 | 2026-12-10 14:16 | **v6** | 0.429 + six public fixes + V43 live bailout + M1-M4 + coach every 10 s / 1400 tokens |
| queued | `sonnguyen10/gga-v5-union-fixes` | 2026-12-10 | **v5** | the same without the cadence change (control) |
| queued | `sonnguyen10/gga-v7-controller-nudge` | 2026-12-10 | **v7** | v5 + controller-first coach prompt |

## 2026-12-10 20:38 UTC — v6-complete submitted (ref 59670604)

`sonnguyen10/gga-agent-v6-complete` version 2 was accepted as submission
**`59670604`** ("v6 complete: v5 synthesis + drag contract fix + turn timing +
adaptive think + death-learned"), scoring now, expected result ~02:38 UTC.
Also scored since the previous update: `59656882` (v6-union-cadence) = **0.362**.
The best completed result remains **0.403**; three submissions are scored
(0.403 / 0.369 / 0.362 / 0.321), two are pending (`59670604`, `59657905`).
Operational notes recorded in `ops/v5_state.json`: the account's 2 batch GPU
sessions are continuously contended (push retries needed), a fresh push can
report the previous version's `complete` (wait_run now guards 120 s), and code
competition submissions require an explicit `-v <version>`.

## Awaiting a score

- submissions today: 1 / 5 (account-wide, shared with the other Arena sessions on this repo)
- GPU sessions: 2 concurrent (account cap). `kernels push` fails with
  `Maximum batch GPU session count of 2 reached` while both are busy; `ci/ops.py ship`
  waits and retries instead of dropping the version.

## Public leaderboard (snapshot 2026-12-08)

| # | Team | Score |
|---:|---|---:|
| 1 | Daniel Franzen | 0.588 |
| 2 | Majkel | 0.505 |
| 3 | Elias T.-H. Shieh | 0.494 |
| 4 | Android | 0.49 |
| 5 | Keith Tyser | 0.477 |
| 6 | root | 0.473 |
| 7 | Zero | 0.448 |
| 8 | Emre Cirak | 0.446 |
| 9 | Dries | 0.444 |
| 10 | Naoism | 0.444 |

Leader: **0.588**. Target: **> 0.588**. Best public *notebook*: **0.429**
(`ozertuu/gga-agent-0-429`, reforked by nine of the ten top entries on 2026-12-10).

The visible score decomposes as `0.25 * solver quality + 0.75 * hidden-game average`
(the four sample games are part of the 16 public games and are played by scripted solvers), so at
0.429 the agent's unseen-game average is ~0.24 against the leader's implied ~0.45.
