
# ===== cell 0 =====
# Qwen, You Have 10 Minutes | GGA

The coach can take a mouse-driven turn, wait for the board to settle, and then choose the next move. The fast actor handles live play.

Adapted from [kindasomethin’s Turn Mode notebook](https://www.kaggle.com/code/kindasomethin/gga-0-415-thinking-coach-fast-actor-turn-mode). The agent uses the Qwen serving stack by Daniel Franzen, the background coach from lightningv08, the work of nihilisticneuralnet, ozertuu and kozykappa, and the practice-game solvers by Tong Hui Kang.

Save & Run All checks Qwen with an image before writing the submission file.

After the turn settles, three consecutive observations with screen movement return control to the fast actor.

After a failed attempt, the coach can record a lesson for its next try. Inspired by [Alex Chilton’s failure-notes experiment](https://www.kaggle.com/code/alexchilton/gga-0-369-failure-notes-two-frames-measured).

# ===== cell 1 =====
## Environment and inputs

Run the first code cell in the Kaggle editor. It prints the mounted paths and requests any missing sources when Kaggle allows automatic attachment. If it reports missing sources, use **Add Input** with the corresponding links below before saving the version.

- [Generalist Gaming Agent](https://www.kaggle.com/competitions/generalist-gaming-agent)
- [Pennyroyal v2.5.3](https://www.kaggle.com/datasets/dfranzen/pennyroyal-v253)
- [GGA SGLang cache notebook](https://www.kaggle.com/code/ozertuu/gga-sglang-cache-builder)
- [Intel Qwen3.8 Flash Next](https://www.kaggle.com/models/dfranzen/intel-qwen3.8-flash-next-w4a16-autoround/transformers/default/1)
- [Albucino MTP drafter](https://www.kaggle.com/models/dfranzen/albucino-qwen3-8-flash-next-drafter/transformers/default/1)

# ===== cell 4 =====
## Qwen inference server
# ===== cell 6 =====
## Model clients
# ===== cell 8 =====
## Stateful coach and fast actor
# ===== cell 16 =====
## Practice-game solvers
# ===== cell 26 =====
## Assemble the agent
# ===== cell 28 =====
## Serve the submission