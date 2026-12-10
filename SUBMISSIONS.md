# Submissions — measured ledger

Updated 2026-12-10. Ordered by public score. Only *measured* scores appear;
`pending` means Kaggle has not returned a score yet (~6 h after submission).

## Scored

| public | submission ref | what was actually submitted | submitted (UTC) | status |
|---:|---|---|---|---|
| **0.403** | 59568506 | GGA variant — entry 1 lineage (apex stack) | 2026-12-08 22:25 | complete |
| 0.369 | 59555397 | `ozertuu/gga-agent-0-429` **public version 374126166** | 2026-12-08 16:11 | complete |
| 0.321 | 59556479 | entry 1 + opener/restart guard (v3-unstick) | 2026-12-08 16:35 | complete |

Reading: the public notebook whose page says **0.429** scores **0.369** when we
submit its current version, and a one-factor edit scored **0.321**. Our band is
0.37–0.41 with ±0.03 of run noise (entry #7's own A/B: 0.340–0.388).

## Shipped this session (candidates in `submissions/`)

| candidate | kernel | base | change |
|---|---|---|---|
| `c2-hybrid-antihijack` | `sonnguyen10/gga-c2-hybrid-antihijack` | entry 1 (0.429) | + start-step anti-hijack, static-gated opening menu, `SERVE_AT_S` 13.0 min |
| `c1-v34-multigenre` | `sonnguyen10/gga-c1-v34-multigenre` | entry 4 (0.401) | verbatim multi-genre upgrade |
| `c3-turnmode-0415` | `sonnguyen10/gga-c3-turnmode-0415` | entry 2 (0.415) | verbatim turn-mode backbone |
| `c4-entry1-control` | `sonnguyen10/gga-c4-entry1-control` | entry 1 (0.429) | verbatim control |

## Public leaderboard (2026-12-10)

| # | team | score |
|---:|---|---:|
| 1 | Daniel Franzen | **0.588** |
| 2 | Majkel | 0.505 |
| 3 | Elias T.-H. Shieh | 0.494 |
| 4 | Android | 0.490 |
| 5 | Naoism | 0.484 |
| 6 | Zero | 0.478 |
| 7 | Keith Tyser | 0.477 |
| 8 | root | 0.473 |
| 9 | Emre Cirak | 0.446 |
| 10 | amashigure | 0.445 |

Target stated by the operator: **> 0.588**. See `docs/CANDIDATE_NOTES.md` §3 for
why a fork of the public corpus cannot reach it, and what the gap is made of.

## Quota

- submissions today: **0 / 5** (as of 14:09 UTC; other automation on the same
  account shares this quota)
- the account holds **2** concurrent batch GPU sessions; a push is refused
  (`Maximum batch GPU session count of 2 reached`, still exit 0) while both are
  busy, so `scripts/ops_task.py` waits for a slot.

## How to reproduce

```bash
python scripts/build_candidates.py                 # build c1..c4 from top10/
python scripts/verify_candidates.py                # every code cell must parse
gh workflow run ops.yml -f task=full \
  -f notebook=submissions/c2-hybrid-antihijack/c2-hybrid-antihijack.ipynb \
  -f slug=gga-c2-hybrid-antihijack -f wait_min=150     # push -> run -> submit
gh workflow run ops.yml -f task=state                  # submissions + leaderboard
```
