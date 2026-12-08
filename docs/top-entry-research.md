# GGA leaderboard research snapshot

**Snapshot date:** 2026-12-08 (UTC). Scores and rankings are a point-in-time view of Kaggle's public Code tab; the collector workflow re-queries Kaggle when manually run. Kaggle's hidden/private leaderboard is not observable here.

## First ten entries shown in the score-descending Code tab

| Rank | Public score shown | Kaggle notebook |
|---:|---:|---|
| 1 | 0.429 | [GGA Agent 0.429+](https://www.kaggle.com/code/ozertuu/gga-agent-0-429) |
| 2 | 0.415 | [GGA 0.415 — Thinking Coach, Fast Actor, Turn Mode](https://www.kaggle.com/code/kindasomethin/gga-0-415-thinking-coach-fast-actor-turn-mode) |
| 3 | 0.41 | [GGA rebuild 0.399 credited](https://www.kaggle.com/code/shoryakumarmishra/gga-rebuild-0-399-credited-kindasomethin) |
| 4 | 0.401 | [notebook47bfca4f36](https://www.kaggle.com/code/dosjannazirbayev/notebook47bfca4f36) |
| 5 | 0.392 | [Qwen, You Have 10 Minutes — GGA](https://www.kaggle.com/code/flexonafft/qwen-you-have-10-minutes-gga) |
| 6 | 0.388 | [GGA 0.388 — Stateful Thinking Coach + Fast Actor](https://www.kaggle.com/code/kindasomethin/gga-0-388-stateful-thinking-coach-fast-actor) |
| 7 | 0.388 | [GGA — Coach Agent Fixes + Noise A/B](https://www.kaggle.com/code/goodpjw2008/gga-coach-agent-fixes-noise-a-b-lb-0-388) |
| 8 | 0.387 | [GGA SGLang Cache Builder](https://www.kaggle.com/code/ozertuu/gga-sglang-cache-builder) |
| 9 | 0.387 | [GGA 0.387 — When Should an Agent Ignore Its Coach?](https://www.kaggle.com/code/areebbb/gga-0-387-when-should-an-agent-ignore-its-coach) |
| 10 | 0.386 | [GGA Agent — Qwen actor and background coach](https://www.kaggle.com/code/dennis6886/gga-agent-qwen-actor-and-background-coach) |

These are public scores surfaced in the Code tab and may not be directly comparable to a notebook's currently selected version. The Kaggle CLI collector records the live response and per-kernel download status instead of treating this table as immutable truth.

## What the 0.429 notebook reports

The public description for [GGA Agent 0.429+](https://www.kaggle.com/code/ozertuu/gga-agent-0-429) describes a Qwen3.8-Flash-Next quantized model and an SGLang serving stack, with a low-latency actor plus a stateful, background reasoning coach. It credits earlier public work and reports these engineering changes:

- Correctly attribute an observed screen change to the command that was active before that observation (the action/effect feedback is delayed by the game loop).
- Let timed multi-action programs finish; reply with `skip` while the program is running rather than replacing it prematurely. Interrupt waits on major state changes.
- Crop and scale a detected game canvas so the model gets useful pixels and actionable coordinates.
- Keep a persistent coach context while retaining a fast actor on the per-decision path.
- Add game-specific solvers for the visible practice games, plus a generic fallback for unknown games.
- Use HUD/turn-mode routing, movement masks, trial/lead controller logic and a grid cache to make model-produced actions more executable.
- Fit model/server initialization into the 15-minute startup ceiling and keep each decision below 90 seconds.

These points are claims and implementation notes in the public notebook page, not independent reproduction results. The top page alone does not establish which individual change caused which score gain.

## Cross-entry findings from the public notebook pages

The first ten are not ten unrelated algorithms: the notebook descriptions show a shared Qwen3.8/SGLang + coach/actor lineage, with numerous credited forks and overlapping dependency notebooks. The apparent leaderboard progress is mostly successive fixes and controlled variants on a common baseline.

- [0.415 Turn Mode](https://www.kaggle.com/code/kindasomethin/gga-0-415-thinking-coach-fast-actor-turn-mode) highlights a coach-written closed-loop controller that runs between model replies at 0.2-second intervals, 64k coach context, and audited opening probes rather than blind `r`/`Escape` taps. Its description identifies corrected action attribution and finishing timed programs as upstream v2 changes.
- [0.401 multi-genre upgrade](https://www.kaggle.com/code/dosjannazirbayev/notebook47bfca4f36) describes A/B trace-driven changes across 11 genres: adaptive coach token budgets, safer controller-code extraction, color/motion/velocity helpers, trial with rollback, turn-mode-specific tap spacing, drag-contract fixes, menu-start safeguards, a stricter score parser, and short-cycle detection. Its notebook's current displayed public score and its best historical version differ, so comparisons must pin a version.
- [0.392 “Qwen, You Have 10 Minutes”](https://www.kaggle.com/code/flexonafft/qwen-you-have-10-minutes-gga) emphasizes turn-based mouse/game play, waiting for the board to settle, handing control back to the fast actor during ongoing motion, and recording failure lessons. It documents the exact model, cache, and dataset dependencies necessary for offline execution.
- [0.388 stateful coach](https://www.kaggle.com/code/kindasomethin/gga-0-388-stateful-thinking-coach-fast-actor) reports two submissions at 0.374 and 0.388 and explicitly notes run-to-run variance. Its coach keeps per-game reasoning/journal state, sees changed pixels and game-over frames, uses genre hints and limits opening probes; it also lets a controller act between slower coach calls.
- [0.388 coach fixes + noise A/B](https://www.kaggle.com/code/goodpjw2008/gga-coach-agent-fixes-noise-a-b-lb-0-388) reports an unchanged-upstream read of 0.324 and variant scores ranging from 0.340 to 0.388 (mean 0.365). Its reported deeper-coach and faster-coach variants were not consistently better. This is evidence to repeat experiments and report distributions rather than chase one noisy result.
- [0.387 coach gating](https://www.kaggle.com/code/areebbb/gga-0-387-when-should-an-agent-ignore-its-coach) uses a pending coach command only when the advice is fresh, scene/crop still match, and it has not already failed for that state. Its author cautions that a short diagnostic trace demonstrates the path ran, not that the move improved score.
- [0.386 fast-actor handoff](https://www.kaggle.com/code/dennis6886/gga-agent-qwen-actor-and-background-coach) ports a four-live-frame handoff to the fast actor and says to leave baseline waits, prompts and model behavior unchanged for that experiment. This is a good example of isolating one variable.
- [0.387 cache builder](https://www.kaggle.com/code/ozertuu/gga-sglang-cache-builder) is also an infrastructure/dependency notebook, not an independent general-policy breakthrough. Its description centers on prebuilt SGLang cache and latency/turn-live follow-up changes.

The [0.410 credited rebuild](https://www.kaggle.com/code/shoryakumarmishra/gga-rebuild-0-399-credited-kindasomethin) largely republishes the same turn-mode v2 family and credits its upstream. Treat close forks as correlated evidence, not independent confirmations. The page score and title also need disambiguation: it is titled “0.399 credited” but the page shows a best score of 0.410.

## Implications for a >0.588 attempt

The reported leader score is 0.429 in this snapshot, so >0.588 requires a substantial improvement, not a small prompt tweak. The public score is an average over 16 games; the final private score uses 16 different hidden games. Four sample-game specialists can help public performance but cannot by themselves solve the private half. The most promising engineering priorities are therefore:

1. **Timing-correct control first.** Model the action latch delay and persistent held-input semantics explicitly; do not treat the latest frame as the immediate result of the latest reply.
2. **Fast closed-loop perception/action.** Keep a small deterministic controller on the critical path and use slower reasoning asynchronously; avoid letting the coach stall every 200 ms decision.
3. **Robust unseen-game behavior.** Detect game mode/turn/HUD changes and infer objectives/controls from the brief and pixels, with safe generic policies when model output is uncertain.
4. **Measure components separately.** A/B timing, crop/mapping, controller, actor/coach and solver changes on reproducible local runs. Preserve exact notebook version, model/data references, runtime logs and submission score for every experiment.
5. **Protect hidden-game generalization.** Optimize improvements that apply across genres, and avoid selecting a policy solely because it raises scores on the four public practice games.

No notebook in this repository has been executed on Kaggle's competition rerun, and no score above 0.588 is claimed. A valid competition rerun and leaderboard result are necessary to verify the target. GitHub Actions can archive public notebook sources and downloadable run outputs; it cannot provide Kaggle's RTX Pro 6000 execution environment or guarantee a competition submission/score.

## Collection boundaries

Run **Actions — Collect top GGA entries with declared inputs — Run workflow** after adding a fresh, rotated token as the repository Actions secret `KAGGLE_API_TOKEN`. The workflow attempts to save each selected notebook version's source, kernel metadata, latest output files and execution log, plus direct competition, dataset, model and kernel sources declared in that metadata. It uses capped delay/backoff on HTTP 429 and emits a manifest/static inventory without executing downloaded notebooks.

The previous Actions collection attempt on 2026-12-08 was rate-limited (HTTP 429) before any entries could be downloaded. The new workflow still depends on Kaggle access and API quota; it cannot guarantee a complete dump of notebook input payloads, every historical log/version or private dependencies. Direct data sources may be very large or governed by separate licenses/access rules. This repository is public, so verify those terms before uploading the artifact. No score-validated submission above 0.588 is claimed, and no unbounded submission loop is enabled.
