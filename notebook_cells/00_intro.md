# GGA Arena Agent

Offline agent for the **Generalist Gaming Agent** competition (32 real-time browser
games, scored 0–1 per game, public LB = mean of 16 games).

- Built from analysis of the top public code entries (see `downloads/` and `analysis/`).
- Source cells live in `notebook/src/cells/`; `notebook/notebook.ipynb` is generated
  by `scripts/build_notebook.py` and pushed to Kaggle by the `submit.yml` workflow.
- Target: public score **> 0.588**.

Cells:

1. **Setup** – locate the competition harness, set paths/env.
2. **Agent** – writes `/kaggle/working/agent.py` (the `Agent` class Kaggle evaluates).
3. **Play** – optional local sample-game run (`GGA_PLAY_SECONDS`, off by default).
4. **Serve** – starts `GGAInferenceServer` (required, unconditional).
