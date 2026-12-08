# Qwen, You Have 10 Minutes | GGA

The coach can take a mouse-driven turn, wait for the board to settle, and then choose the next move. The fast actor handles live play.

Adapted from [kindasomethin’s Turn Mode notebook](https://www.kaggle.com/code/kindasomethin/gga-0-415-thinking-coach-fast-actor-turn-mode). The agent uses the Qwen serving stack by Daniel Franzen, the background coach from lightningv08, the work of nihilisticneuralnet, ozertuu and kozykappa, and the practice-game solvers by Tong Hui Kang.

Save & Run All checks Qwen with an image before writing the submission file.

After the turn settles, three consecutive observations with screen movement return control to the fast actor.

After a failed attempt, the coach can record a lesson for its next try. Inspired by [Alex Chilton’s failure-notes experiment](https://www.kaggle.com/code/alexchilton/gga-0-369-failure-notes-two-frames-measured).
