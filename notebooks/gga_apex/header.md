# GGA APEX — generalist agent (start step + Qwen3.8-Flash-Next coach/actor + scripted sample solvers)

Derived from the top-scoring public notebooks of the **Generalist Gaming Agent**
competition (MIT-licensed competition code), with an overlay of runtime-tunable
knobs so a single build can be evaluated under different settings.

Credits (unchanged upstream work): `ozertuu` (0.429 stack), `kindasomethin`
(turn mode / thinking coach / fast actor), `dfranzen` (Qwen3.8-Flash-Next SGLang
serving stack + Pennyroyal wheels), `nihilisticneuralnet` (QwenFN agent),
`lightningv08` (background coach), `areebbb` (stale-coach guard), `kozykappa`
(game-area crop / program commit / turn settle), `dosjannazirbayev` (grid cache),
`dennis6886` (motion mask), `huikang` (sample-game scripted solvers).

Our additions are additive and switchable through `GGA_*` environment variables
(applied in the last cells) so each change can be measured against the baseline.
