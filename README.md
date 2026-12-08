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
| `.github/workflows/collect-entries.yml` | Downloads top entries and commits `collection/` (report + sources + logs). |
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
  `report.json`) and commits it.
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
