# Generalist Gaming Agent: initial research

Snapshot: 2026-12-08 UTC. This is a preliminary review of the public Kaggle pages, **not** a download or audit of all notebook versions, dependencies, outputs, or logs. The ordering and scores on the code page may change. Pinned starter notebooks are excluded below.

| Rank | Notebook | Displayed best public score |
|---:|---|---:|
| 1 | [ozertuu/gga-agent-0-429](https://www.kaggle.com/code/ozertuu/gga-agent-0-429) | 0.429 |
| 2 | [kindasomethin/gga-0-415-thinking-coach-fast-actor-turn-mode](https://www.kaggle.com/code/kindasomethin/gga-0-415-thinking-coach-fast-actor-turn-mode) | 0.415 |
| 3 | [shoryakumarmishra/gga-rebuild-0-399-credited-kindasomethin](https://www.kaggle.com/code/shoryakumarmishra/gga-rebuild-0-399-credited-kindasomethin) | 0.410 |
| 4 | [dosjannazirbayev/notebook47bfca4f36](https://www.kaggle.com/code/dosjannazirbayev/notebook47bfca4f36) | 0.401 |
| 5 | [flexonafft/qwen-you-have-10-minutes-gga](https://www.kaggle.com/code/flexonafft/qwen-you-have-10-minutes-gga) | 0.392 |
| 6 | [kindasomethin/gga-0-388-stateful-thinking-coach-fast-actor](https://www.kaggle.com/code/kindasomethin/gga-0-388-stateful-thinking-coach-fast-actor) | 0.388 |
| 7 | [goodpjw2008/gga-coach-agent-fixes-noise-a-b-lb-0-388](https://www.kaggle.com/code/goodpjw2008/gga-coach-agent-fixes-noise-a-b-lb-0-388) | 0.388 |
| 8 | [ozertuu/gga-sglang-cache-builder](https://www.kaggle.com/code/ozertuu/gga-sglang-cache-builder) | 0.387 |
| 9 | [areebbb/gga-0-387-when-should-an-agent-ignore-its-coach](https://www.kaggle.com/code/areebbb/gga-0-387-when-should-an-agent-ignore-its-coach) | 0.387 |
| 10 | [dennis6886/gga-agent-qwen-actor-and-background-coach](https://www.kaggle.com/code/dennis6886/gga-agent-qwen-actor-and-background-coach) | 0.386 |

## Initial observations

- Rankings are by each notebook's **best** public score, not necessarily its latest version. For example, #1's best is V21, while V22 was displayed; #4's best is V32, while its latest displayed version scored 0.375. Fetch and compare the actual scored versions, and record version identifiers and dependencies before using them as baselines.
- Pages for the first five describe related Qwen3.8 Flash Next / SGLang stacks with a slow background coach, fast actor, and scripted sample-game solvers. These are not ten independent architectures. The #1 page describes a 5 Hz closed-loop controller, turn-mode handling, cache and motion/grid helpers. It credits other public contributors.
- The #2 and #3 pages describe correcting action-feedback attribution, allowing timed programs to finish, and cropping game areas. The #5 page describes yielding to the fast actor after persistent motion and retaining lessons after failed attempts. These are author claims; we have not verified their implementation or contribution to score.
- The #4 latest version describes a number of further changes, but its best score is attached to an earlier version. Do not attribute the 0.401 result to the latest version without checking.
- Public scores are noisy and do not prove the expected value of any change. The [data page](https://www.kaggle.com/competitions/generalist-gaming-agent/data) says repeated runs typically vary by 0.001–0.01, the public score averages 16 games and the private score averages the other 16. Local runs report no score. One-factor changes and repeated public evaluations are preferable to bundling untested ideas.

## Constraints and next steps

Kaggle's [rules](https://www.kaggle.com/competitions/generalist-gaming-agent/rules) permit at most five submissions per day. Its [data page](https://www.kaggle.com/competitions/generalist-gaming-agent/data) describes a 15-minute startup limit, a 90-second decision limit, offline execution and an approximately six-hour scoring delay. Notebook input weights and cached dependencies can be large; do not commit them or unreviewed outputs to the public repository. Verify licensing and competition sharing rules first. Preserve authorship and upstream version provenance.

Download the ten entries and available logs, output files and input manifests through an authenticated runner; input assets may be separate resources or inaccessible and cannot be assumed downloadable. Compare the best-scoring and latest versions, check startup and server protocol, then run focused experiments under the competition limits. No notebook has yet been built, evaluated, or submitted by this repository, and no score above 0.588 has been established.
