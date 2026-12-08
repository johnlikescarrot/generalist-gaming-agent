# GGA (Generalist Gaming Agent) — top-entry analysis

Competition: `generalist-gaming-agent` (Kaggle, code competition, 32 real-time browser games, public LB = 16 games incl. the 4 sample games, private LB = the other 16).
Metric: per game `(value - floor) / (human - floor)` capped to [0, 1]; submission = mean over 16 games.

State of the leaderboard when this analysis was run (2026-12-08):

| Rank | Team | Public LB |
|---|---|---|
| 1 | Daniel Franzen | 0.588 |
| 2 | Majkel | 0.505 |
| 3 | Elias T.-H. Shieh | 0.494 |
| 4 | Android | 0.490 |
| 5 | Keith Tyser | 0.477 |

Best **public notebook** is 0.429 (`ozertuu/gga-agent-0-429`); the 0.588 leader has not published code
(he is the author of the model and wheelhouse everyone else uses).

## The 10 highest-scoring public code entries

Downloaded by `.github/workflows/20_publish.yml` (task `fetch`) into `entries/top_NN__owner__slug/`
(`source.py` = raw blob, `notebook.ipynb` = reconstructed notebook, `cells/` = per-cell split,
`all_code.py` / `all_markdown.md` = concatenations, `metadata.json` = GPU/dataset/model dependencies).

| # | Entry | Claimed LB | Stack |
|---|---|---|---|
| 1 | `ozertuu/gga-agent-0-429` — *GGA Agent 0.429+* | 0.429 | Qwen3.8-Flash-Next (125B MoE / 6B active, W4A16 AutoRound) + MTP drafter on SGLang "Pennyroyal v2.5.3" fork; `ozertuu/gga-sglang-cache-builder` SM120 cache (≈6.5 min startup); stateful 64k thinking coach + 1-image fast actor (0.25 s) + 5 Hz closed-loop Python controller written by the coach |
| 2 | `kindasomethin/gga-0-415-…turn-mode` — *Thinking Coach, Fast Actor, Turn Mode* | 0.415 | same stack, "C15": turns mode v2, 64k coach memory, game-over frame to the coach, `TURN_SETTLE_S=1.2` |
| 3 | `shoryakumarmishra/gga-rebuild-0-399-…` | 0.399 | literal rebuild of #6 (0.399); pull rate-limited on first pass, retried |
| 4 | `dosjannazirbayev/notebook47bfca4f36` — *GGA v34 (PRIVATE)* | 0.401 | 11-genre A/B trace analysis; `V34_*` flags: adaptive think (2000/1300), coach cache fallback, controller v2 (`s.dodge`, `s.steer`, `s.rot_steer`, `s.bfs`), turn mode v3 (0.6/2.5 s settle), drag contract fix, menu-hijack cap, score-stagnation + period-2/3 cycle detector |
| 5 | `flexonafft/qwen-you-have-10-minutes-gga` — *Qwen, You Have 10 Minutes* | 0.392 | V43: hand control back to the fast actor after 4 consecutive live frames in turns mode (author measured 0.343 → 0.392) |
| 6 | `kindasomethin/gga-0-388-stateful-…` | 0.388 | the pre-64k version of #2 |
| 7 | `goodpjw2008/gga-coach-agent-fixes-noise-a-b-lb-0-388` | 0.388 | coach staleness/noise fixes A/B'd against the same backbone |
| 8 | `ozertuu/gga-sglang-cache-builder` | — | infrastructure: builds the pre-compiled SGLang + SM120 kernel cache that makes the 15-minute startup budget |
| 9 | `areebbb/gga-0-387-when-should-an-agent-ignore-its-coach` | 0.387 | "when should an agent ignore its coach": fresh-scene / no-op / age guards on coach advice (13 s-old advice discarded) |
| 10 | `dennis6886/gga-agent-qwen-actor-and-background-coach` | — | = #1 + V43 live-frames handoff (30-line diff, verified above) |

All ten are the **same backbone** with small, measured deltas: the notebook family is a shared evolutionary
tree (nihilisticneuralnet → lightningv08 → kozykappa → ozertuu → kindasomethin/flexonafft/dosjannazirbayev).

## Common architecture

1. **Serving**: Qwen3.8-Flash-Next W4A16 + MTP speculative drafter, SGLang fork, greedy decoding, one
   request at a time, pre-built SM120 cache to fit the 15-minute startup limit.
2. **Actor** (every decision point, target ≤0.25 s): cropped game area (up to 1024 px), 0-999 coordinate
   grid overlay, brief + coach notes + input/effect log → one compact command line → compiled either to a
   `sequence` program (timed inputs, up to 1.5 s "commit window") or to `skip` while a program runs.
3. **Coach / planner** (background thread, every 15-20 s, up to 2 000 thinking tokens): stateful
   conversation (up to 64k context), emits `SCREEN/SCORE/LEARNED/PLAN/MODE/ACT/CODE:` notes; `MODE: turns`
   switches the agent into turn-based play for grid/board games; `CODE:` lets it write a small closed-loop
   `def control(s)` controller that plays at the full 5 Hz between model replies.
4. **Reflex controller** (5 Hz, pure numpy/PIL): colour/motion blobs, `s.me()`, `s.find`, `s.moving`,
   `s.nearest`, `s.lead`, `s.mem` — the only component fast enough for shooters, dodging, steering.
5. **Guards**: input-effect attribution (off-by-one fixed), refusal tracking, no-op memory per screen,
   loop/cycle detection, freeze→unstick, menu-hijack caps, coach-advice staleness checks.
6. **Sample-game solvers** (huikang's pixel solvers) for the 4 public games — worth ~+0.09 public LB, worth
   **nothing** on the private LB.

## What the numbers say (measured ablations from the entries)

| Change | Result |
|---|---|
| Perfect scripted `off_line` player, action delayed 0 / 0.4 / 1.25 s | 0.825 / 0.259 / 0.118 → **latency is the dominant term** |
| Faster but smaller model (Gemma 4 26B-A4B, 0.46 s vs 0.87 s) | 0.036 vs 0.091 → a weaker model is not worth the speed |
| Sample-game solvers on/off | +0.09 public, 0.00 private |
| Background coach on/off (same actor) | 0.318 → 0.326 (within the ±0.01 board noise) |
| Turns mode v2 + live bailout (V43) | 0.343 → 0.392 (author-measured) |
| Coach-advice staleness guard | 13 s-old advice discarded (guard test table, not a board delta) |
| Program commit window (1.5 s) | enables "move then jump" plans; part of the 0.360 stack |

Read across the family: **the score comes from (a) never idling, (b) escaping menus/game-over fast,
(c) handing control to the 5 Hz reflex layer whenever the game is live, and (d) never obeying stale advice.**

## Our pipeline

`ci/` (all Kaggle work happens in GitHub Actions because the sandbox cannot reach kaggle.com):

| script | role |
|---|---|
| `kg.py` | rate-limit-aware Kaggle REST client (`KAGGLE_API_TOKEN` bearer) |
| `fetch_entries.py` / `harvest.py` | download top-N scored notebooks + metadata + harness sources |
| `nb_extract.py` | split notebooks into cells, all_code/all_markdown for diffing |
| `build_notebook.py` | rebuild a submission notebook from a base entry + credits cell |
| `apply_patches.py` | behaviour-preserving source patches (exact-match anchors, asserted counts) |
| `publish.py` | push a kernel version (private, GPU RTX Pro 6000, internet off) |
| `status.py` | kernel status / run log / submissions |
| `submit.py` | `POST api.kaggle.com/v1/competitions.CompetitionApiService/CreateCodeSubmission` |
| `do.sh` | fire a task through a pushed trigger file, self-healing the workflow if it is disabled |
| `arena_runner.yml` | the workflow: runs a task, commits logs/state back to the branch |

## Improvement plan (iterated by submission, kept only if the score improves)

| version | change | rationale |
|---|---|---|
| v1 | base = `ozertuu/gga-agent-0-429` (best public notebook) | reference point |
| v2 | **V43 turn-live bailout** (`patches`/`ci/apply_patches.py::v43`) | 4 consecutive live frames after a turn → release turns mode back to the 0.25 s actor; largest measured delta in the family |
| v3 | + `TURN_QUIET_S`/`TURN_SETTLE_S` sweep + coach age guard tightened | V43's counterpart knobs; guard against acting on stale advice |
| v4 | + V34 "fast start" menu-hijack cap and cycle detector | protects the first ~10 s of every game and stops period-2 loops |
| v5 | + controller v2 helpers (`s.dodge`, `s.steer`, `s.rot_steer`) | broaden what the 5 Hz layer can do in shooters/racers |

Guardrails against over-fitting the public board: every change must be a *general* mechanism (no game ids,
no per-title branches), because the private board is 16 unseen games.
