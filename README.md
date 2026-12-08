# generalist-gaming-agent

Work toward a >0.588 public score on Kaggle competition
[Generalist Gaming Agent (165501)](https://www.kaggle.com/competitions/generalist-gaming-agent).

Current public leaderboard #1 is 0.588 (private notebook); best *public* notebook
is 0.429 (`ozertuu/gga-agent-0-429`). Public notebook-page descriptions
suggest the leading entries share a Qwen/SGLang coach-plus-actor lineage
(W4A16 weights, MTP drafter/cache, frequent closed-loop control, game-area
crops, and turn-mode guards), but the source code and best-scoring versions
still need to be verified from a download. See `docs/initial-research.md`,
`ANALYSIS.md`, and `research/notebooks.json` for the 2026-12-08 snapshot and
its evidence limits.

## Pipeline (GitHub Actions — the Arena sandbox cannot reach kaggle.com)

1. **Download top-10** — `.github/workflows/download-top10.yml`
   (`scripts/download_top10.py`): lists kernels sorted by score descending,
   pulls each notebook + metadata (input-source references), and best-effort
   outputs/logs. An optional text-only competition extract is disabled by
   default. Results are uploaded as a short-lived Actions artifact;
   `top10/INDEX.md` summarises scores, sources and key constants per entry.
   (An earlier collector, `.github/workflows/collect.yml` +
   `scripts/collect.py`, pulls the snapshot list in `research/notebooks.json`.)
2. **Analyse** — compare constants/prompts/controllers across the top 10
   (see `ANALYSIS.md`), synthesise the best verified knobs into a new notebook
   under `submissions/vN/`.
3. **Push + submit** — `.github/workflows/push-submit.yml`
   (`scripts/push_and_submit.py`): pushes the kernel (GPU, no internet,
   competition + model/dataset sources from the top-1 metadata), waits for the
   run to complete, then submits that version to the competition.
   Kaggle reruns take ~6 h to score (32 games x 10 min); max 5 submissions/day.

Auth: configure a freshly rotated token only as the repository Actions secret
`KAGGLE_API_TOKEN`. Never pass credentials as workflow-dispatch inputs or store
them in workflow files. A token was exposed in the request and in a historical
workflow revision; treat it as compromised, revoke it in Kaggle, and rotate it
before running any Kaggle workflow. The current workflows use the secret only.

Collection and submission workflows are manually dispatched. The push/submit
workflow defaults to **not submitting**; explicitly opt in only after reviewing
the candidate. Kaggle limits attempts per day, and no workflow continuously
submits or retries submissions.

## Score log

| Notebook | Public score | Notes |
|---|---|---|
| (public top-1 baseline) `ozertuu/gga-agent-0-429` | 0.429 | reference from the 2026-12-08 snapshot |
| `notebook/gga_agent.ipynb` | — | local exploration-first baseline; not yet scored on Kaggle |
| candidate targeting >0.588 | — | not yet validated |

See `ANALYSIS.md` for the preliminary top-10 analysis and `SUBMISSIONS.md` for
the submission ledger (organised by score). Downloaded notebooks/outputs are
expiring Actions artifacts, not committed to Git. Do not run downloaded code
without reviewing it; respect each source's license and competition rules.

---

# Generalist Gaming Agent

Working repository for the Kaggle **Generalist Gaming Agent** competition
(<https://www.kaggle.com/competitions/generalist-gaming-agent>).

## What is in here

| Path | Purpose |
|---|---|
| `notebook/agent.py` | The agent policy. Pure Python + Pillow, no model server, no network. |
| `notebook/gga_agent.ipynb` | Generated submission notebook (`scripts/build_notebook.py`). |
| `scripts/build_notebook.py` | Assembles the notebook from `agent.py` (single source of truth). |
| `scripts/collect_entries.py` | Downloads the top-scoring public code entries (static, never executed). |
| `scripts/kaggle_publish.py` | `push` / `submit` / `status` against the Kaggle API. |
| `tests/test_agent.py` | Offline policy tests: no exceptions, variety, unstick, refusal handling, schema adaptation. |
| `.github/workflows/ci.yml` | Tests + notebook validation on every push and PR. |
| `.github/workflows/collect-entries.yml` | Downloads top entries and uploads `collection/` (report + sources + logs) as an Actions artifact. |
| `.github/workflows/publish-submit.yml` | Publishes the notebook to Kaggle, submits the version, records scores. |

## Agent design

The agent does not call an LLM. On a 200 ms decision grid with a 90 s limit and
15 minutes of startup, a hosted model is a liability (queueing, sampling noise,
stalls) while the game itself supplies a dense training signal: *did the screen
change after my input?*

1. **Self-supervised reward.** A 10x10 luminance grid of each frame is diffed
   against the previous frame; changed-cell fraction plus mean delta is the
   reward credited to the macro that produced the frame.
2. **UCB1 bandit per game** over generic macros: `hold_keys` per movement key,
   `sequence` (timed two-key program), `press_key` taps, `click` (grid + the
   most salient cell), `drag`, `scroll`, `wait`. The controls brief prunes the
   space (no drag probes in an arrow-key platformer).
3. **Commitment.** Timed holds/sequences are followed by `skip` replies so the
   program plays out instead of being replaced mid-motion.
4. **Unstick ladder.** Static screens escalate through click-centre,
   Enter, Space, arrow, scroll, salient-click, Escape - this is what dismisses
   intros, pause screens and level-complete overlays.
5. **Self-repair.** Parameter names come from the advertised tool schemas when
   available; refusals (`obs.last_action`) demote and blacklist a macro; every
   path is exception-guarded and falls back to `skip`.

Everything is per-game state: a new game is detected when `elapsed_s` drops
back near zero, and the tracker, bandit statistics and blacklist reset.

## Exploration-first agent (this branch)

## Running it

Local tests (no Kaggle needed):

```bash
pip install pillow
python tests/test_agent.py
python scripts/build_notebook.py
```

Kaggle downloads and submissions run through GitHub Actions because they need
the `KAGGLE_API_TOKEN` secret:

* **Actions -> Collect top Kaggle code entries -> Run workflow** writes
  `collection/` (listing, per-entry source, execution logs, small outputs,
  `report.json`) and uploads it as a 14-day Actions artifact.
* **Actions -> Publish and submit notebook** with `mode=push-and-submit`
  uploads `notebook/gga_agent.ipynb`, waits for the Kaggle run, submits that
  version, and commits `submissions/ledger.json`, `submissions/status.json`,
  `submissions/submissions.csv`.

Configuration: repository secret `KAGGLE_API_TOKEN` (required) and, optionally,
repository variable `KAGGLE_KERNEL_REF=owner/slug` to name the Kaggle
notebook instead of passing `kernel_ref` as a workflow input.

## Score notes

Public scores vary by 0.001-0.01 between reruns, and only 16 of the 32 games
are public. Submissions are capped per day by Kaggle, so each variant is pushed
as a separate notebook version and submitted once, with the resulting score
recorded in `submissions/`.
