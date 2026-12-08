## Credits and references

- [kindasomethin, Stateful Thinking Coach + Fast Actor · V1](https://www.kaggle.com/code/kindasomethin/gga-0-388-stateful-thinking-coach-fast-actor?scriptVersionId=376370188) is the notebook I forked. It supplied the stateful coach, fast actor and controller. My V6 change was the one-use stall-recovery guard and the checks for when it accepts or discards advice. **0.388 belongs to the original notebook. My V6 submission scored 0.383.**

- [lightningv08, Qwen3.8-Flash-Next 125B + Background Coach](https://www.kaggle.com/code/lightningv08/0-294-qwen3-8-flash-next-125b-background-coach) introduced the asynchronous coach used in this notebook’s lineage. It lets the actor keep playing while a planning request is in flight. I tested what happens when the resulting command arrives after the screen has changed.

- [nihilisticneuralnet, GGA: QwenFN agent · V4](https://www.kaggle.com/code/nihilisticneuralnet/gga-qwenfn-agent?scriptVersionId=373376666) supplied the Qwen planner/actor harness, model backend and serving setup. I retained that implementation for the GPU check.

- [Tong Hui Kang, GGA Public Solver](https://www.kaggle.com/code/huikang/gga-public-solver) supplied the four scripted practice-game solvers and dispatch logic. I kept those solvers in the submitted agent and deliberately bypassed the Asteroid Capitalist solver to test the general controller.

- [kozykappa, Generalist Gaming Agent](https://www.kaggle.com/code/kozykappa/lb-0-327-generalist-gaming-agent) supplied the game-area crop, timed input programs and corrected action feedback in the inherited stack. My guard uses that crop to check whether a coach command still refers to the same part of the screen.

- [ozertuu, SGLang Cache Builder](https://www.kaggle.com/code/ozertuu/gga-sglang-cache-builder) supplied the prebuilt serving cache. The startup figures here come from the V6 log.

- dfranzen packaged the [Pennyroyal wheelhouse](https://www.kaggle.com/datasets/dfranzen/pennyroyal-v253), [quantized Flash-Next weights](https://www.kaggle.com/models/dfranzen/intel-qwen3.8-flash-next-w4a16-autoround) and [speculative draft model](https://www.kaggle.com/models/dfranzen/albucino-qwen3-8-flash-next-drafter) used for offline inference. I used the packaged weights in the scored run.

- [GARC, Generalist Gaming Agent](https://www.kaggle.com/competitions/generalist-gaming-agent) provided the game kit, observation and action interface, practice games and scoring rules. I used its game clock for the bounded practice check.

- [Asterios Panoras, Best Agents Explained in Pictures](https://www.kaggle.com/code/asteriospanoras/gga-best-agents-explained-in-pictures) inspired the placement of a figure beside each gameplay question. I drew the controller diagrams from this implementation.

- [Ertuğrul Özer, GGA Agent 0.429+](https://www.kaggle.com/code/ozertuu/gga-agent-0-429) supplied the V22 production policy for the V52 reference run, including controller trials, motion prediction and serving changes. I ran its production cells as published and added separate validation on Kaggle.