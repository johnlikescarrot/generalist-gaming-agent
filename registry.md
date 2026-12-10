# Notebook submission registry

PRs are organized by the public score of the notebook they delivered.
Candidate notebooks live in `submissions/` (see `research/candidates.json` for the
priority order used by the submit pipelines).

| public score | submission ref | kernel / notebook | submitted (UTC) | status | message |
|---|---|---|---|---|---|
| **0.403** | `59568506` | "GGA variant" | 2026-12-08 22:25 | scored | best scored submission so far |
| **0.369** | `59555397` | `ozertuu/gga-agent-0-429` (public kernel, probe) | 2026-12-08 16:11 | scored | same notebook that badges 0.429 — rerun variance is ±0.03-0.06 |
| **0.321** | `59556479` | s10 v2 opener/restart guard + 0.429 stack | 2026-12-08 16:35 | scored | guard-only edits can hurt badly |
| pending | — | `sonnguyen10/gga-agent-v5-guards` (v5-guards) | 2026-12-10 | in flight | v5-submit.yml (parallel session) |
| pending | — | `sonnguyen10/gga-agent-v5-synthesis` (v5-synthesis) | 2026-12-10 | in flight | submit-candidate.yml priority 0 (parallel session) |
| pending | — | `sonnguyen10/gga-agent-v6-complete` (v6-complete) | 2026-12-10 | in flight | v6-submit-on-push.yml on `arena/1ec41a71` — **highest expected score**: v5 synthesis + drag contract fix + turn timing + adaptive think + death-learned |

Leader (private): **0.588** — target **> 0.588**. Best public notebook: 0.429.

## PR order (merged by expected notebook score)

| PR | notebook / content | score signal |
|---|---|---|
| #153 | synth-v1 best-public-base candidate (submitted) | pending |
| #165 | **v6-complete** (drag contract fix + turn timing + adaptive think) | pending, expected best |
| #146/#148/#149 | v5-synthesis / v5-guards + submit pipelines | pending |
| #128 | v4 synthesis | pending |
| #147/#151→#165 | top-10 downloads refresh | corpus (0.429…0.386) |
| #150 | CI hardening (token literals) | — |

_last run: 2026-12-10 — arena/1ec41a71 (v6 complete + downloads refresh + analysis)_
