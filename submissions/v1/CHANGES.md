# v1 — baseline reproduction (expected ~0.429)

- Base: `ozertuu/gga-agent-0-429` (public 0.429, best public notebook as of 2026-12-08),
  reproduced verbatim (plus this credit header) to verify our push + submit
  pipeline and establish our own scored baseline.
- No behavioral changes. All improvements land in v2+ as one-factor changes
  (see `docs/deltas.md` for the mapped 0.415 -> 0.429 delta and candidate factors).
- Sources (copied from top-1 metadata at push time): dataset
  `dfranzen/pennyroyal-v253`, models `dfranzen/albucino-qwen3-8-flash-next-drafter`
  + `dfranzen/intel-qwen3.8-flash-next-w4a16-autoround`, kernel
  `ozertuu/gga-sglang-cache-builder`, competition `generalist-gaming-agent`.
- Submit: GPU, no internet. Score pending (~6 h after submit).
