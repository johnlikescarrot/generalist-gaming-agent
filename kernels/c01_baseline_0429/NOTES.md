# c01_baseline_0429

Direct reproduction of the current #1 public notebook
[`ozertuu/gga-agent-0-429`](https://www.kaggle.com/code/ozertuu/gga-agent-0-429)
(downloaded to `research/entries/ozertuu__gga-agent-0-429/`).

Baseline candidate: establishes an account baseline score and validates the
push -> run -> submit -> score pipeline end to end.

Stack: Qwen3.8-Flash-Next (W4A16 AutoRound + MTP drafter) via a prebuilt SGLang
cache kernel; stateful 64k thinking coach + fast 1-image actor + 5 Hz closed-loop
Python controller (turns mode); scripted solvers for the 4 sample games.
