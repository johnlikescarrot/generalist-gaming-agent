# GGA improved v1 — top-10 synthesis

This private candidate is derived from the public Kaggle notebook
`ozertuu/gga-agent-0-429` (public best score 0.429) and the complete top-10
public corpus archived in `top10/` from GitHub Actions run `48090181668`.

The notebook preserves the upstream Qwen3.8-Flash-Next W4A16 AutoRound + MTP
drafter, Pennyroyal/SGLang cache, stateful background coach, fast actor,
controller, prompts, and sample-game solvers. It adds diff-verified, guarded
ports from entries #4, #5, #7, #8, and #10, with fixes for two latent NameErrors
in the #8 cache-builder code. Full attribution is in the notebook's first cell
and in `provenance.json`.

This candidate has not yet received an official competition score. The target
is strictly greater than `0.588`; no improvement is claimed until Kaggle returns
a measured result. Upstream authors and dependencies retain their respective
licenses.
