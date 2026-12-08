# baseline-v1: reproduction of the best public entry (0.429)

`gga-agent-0-429.ipynb` is **verbatim** the public notebook
[ozertuu/gga-agent-0-429](https://www.kaggle.com/code/ozertuu/gga-agent-0-429)
("GGA Agent 0.429+", 177 votes, public score 0.429), the highest-scoring public
entry in the competition's Code tab on 2026-12-08. It is redistributed here
unmodified for reproduction, under the competition's code-sharing terms.

That notebook is itself a fork chain; its own header credits, among others:
`kindasomethin` (Turn Mode v2 backbone), `nihilisticneuralnet` (QwenFN
planner/actor), `dfranzen` (Qwen3.8-Flash-Next serving stack / ARC-AGI-3
milestone-2), `lightningv08`, `areebbb`, `kozykappa`, `dosjannazirbayev`,
`dennis6886`, `evgendvorkin`, `huikang` (scripted sample-game solvers).

## Why it is committed

Reproducing a known-good 0.429 run is the only way to establish a scored
baseline for this repository before attempting improvements. `repro.json` in
this directory is the pinned environment (from the kernel metadata) that the
baseline needs: model sources, dataset sources, kernel sources, docker image.

## Environment (from `kernel-metadata.json` of the original)

| Field | Value |
|---|---|
| `competition_sources` | `generalist-gaming-agent` |
| `dataset_sources` | `dfranzen/pennyroyal-v253` |
| `kernel_sources` | `ozertuu/gga-sglang-cache-builder` |
| `model_sources` | `dfranzen/albucino-qwen3-8-flash-next-drafter/Transformers/default/1`, `dfranzen/intel-qwen3.8-flash-next-w4a16-autoround/Transformers/default/1` |
| `docker_image` | `gcr.io/kaggle-images/python@sha256:17b2fc7f27c25c6c2fd4230ec8e66097ab2b89fc88e1e4d6f338b72e1ee0bc3e` |
| `machine_shape` | `NvidiaRtxPro6000` |
| `enable_gpu` / `enable_internet` | `true` / `false` |

`kernel-metadata.json` in this directory is the metadata used to publish our
copy (`johnlikescarrot/gga-agent`), with the same inputs so the run is
comparable. Nothing in the notebook is edited.
