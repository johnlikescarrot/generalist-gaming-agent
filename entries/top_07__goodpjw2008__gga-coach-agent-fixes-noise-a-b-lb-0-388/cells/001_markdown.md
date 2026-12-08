# GGA | Coach Agent Fixes + Noise A/B | LB 0.388

**What this is.** The best public GGA stack (ozertuu's 0.429 notebook, itself built on the work of kindasomethin,
lightningv08, nihilisticneuralnet, alexchilton, kozykappa, huikang and dfranzen: see *Credits* below) with four small
bug fixes and two ported ideas, every one behind an `OURS_*` flag, plus what we measured while doing it: a jam-game A/B
harness and every public-leaderboard read we got. The figures above come from those runs.

## Results, honestly

| What | Public LB reads |
|---|---|
| Upstream notebook (ozertuu v21), unchanged, submitted from our account | 0.324 |
| **This version (B2)** | **0.340, 0.368, 0.364, 0.388** (mean 0.365) |
| Other variants we tried | B1 (fixes + failure notes only) 0.369; deeper coach (think 3500) 0.349; faster coach (think 1200, re-plan 8 s) 0.369, 0.359; very fast coach (think 700, re-plan 5 s) 0.360 |

- On 23 open js13k games (alexchilton's jam test set, 150 s each, one run per game, same model server) this version beat
  the upstream agent on 14, tied 3 and lost 7 (geo-mean ratio of the best raw score 1.16). But the **same** agent re-run
  on the same game varies by 1.5x to 4.7x (the dot plot above), so read this as "not worse, maybe a little better", not
  as a measured gain.
- On the leaderboard one fixed version reads within ~0.05 on our account. Notebook titles here, ours included, are the
  best of several reads.

## What we changed

| Flag | Change | Fired in 24 jam runs | Origin |
|---|---|---|---|
| `OURS_FIELDS` | **Fix.** The coach's reply fields were parsed case-sensitively and without Markdown bold, so `**MODE:** turns` silently lost MODE / ACT / PLAN. A second pass now fills only the fields the original parse missed (outside code fences): a superset of the original parse. | 0 (the model rarely uses bold) | ours |
| `OURS_CTL_RESUME` | **Fix.** A frame change above 22% (hit flash, explosion, shake) stopped the coach's controller as a "scene change" and dropped the in-flight renewal, so the slow actor played until the next coach reply. The controller now resumes once the game area looks as it did before the change. | 0 | ours |
| `OURS_CTL_QUIET` | **Fix.** The controller prompt says to return `''` to keep the current input, but 5 s of `''` stopped the controller. Now 15 s. | n/a | ours |
| `OURS_REFLECT` | **Port.** After a game over the coach fills `REFLECT: cause; change`; the last 3 lessons stay in the coach and actor prompts for the rest of the game, also after the conversation is trimmed. | 86 notes | idea alexchilton, field design dosjannazirbayev |
| `OURS_START_CAP` | **Port + fix.** The opening screen is never forgotten upstream, so in games whose play screen looks like their opening, the start step held the model off with probes for up to 10 s per menu (33% of the decisions in one of our runs). Now: after 10 s only when the coach calls the screen a menu, at most 5 tries per new menu (2 on a known one), at most 6 s per menu. | start-step decisions 52-153 -> ~10 per run | rules dosjannazirbayev |
| `OURS_STALL_FRAME` | **Port.** When the screen is frozen or the actor repeats itself, the actor also sees a 384 px frame from 1.5-5 s earlier (at most once per 5 s). | 159 | idea evgendvorkin ("Fast Actor"), shape dosjannazirbayev |

## What did not help (so you can skip it)
- **Cache-keeping coach fallback** (partial reasoning as an assistant turn instead of rewriting the image turn): it worked
  every time but was slower (5.5 s vs 4.7 s per fallback) and lost 9 of 12 jam games. Removed.
- **Faster actor** (no 0.25 s pad, 768 px actor image): actor latency fell only from 318 to 287 ms (the model call itself
  is ~280 ms, so the pad never bound); jam games 11 / 1 / 12.
- **Coach depth or tempo** (thinking 3500 / 2000 / 1200 / 700 tokens, re-plan every 15 / 8 / 5 s): LB 0.349 / 0.365 avg /
  0.364 avg / 0.360. Flat.
- **More controller time**: within a game, runs where the coach-written controller played more were not better
  (128 vs 119 run pairs).

## How we measured
An eval notebook (private, same inputs plus `alexchilton/gga-open-jam-games-test-set`) runs this exact agent in-process
through the competition harness (`gga.game.Game`), alternating flag variants on each game against one model server, and
logs every decision (tier, latency, best score so far). The tier, curve, noise and firing figures above are from those
logs. Leaderboard reads are listed in full.

## How to use
Attach the same inputs (competition data, `dfranzen/pennyroyal-v253`, the two dfranzen model sources,
`ozertuu/gga-sglang-cache-builder`), RTX Pro 6000, internet off; Save & Run All; submit. `FULL_COMMIT = False` here, so
the notebook's own run does not load the model (that run plays no games anyway); the competition rerun always loads it.
Every change can be switched off at the top of the agent cell (search for `OURS_`).

## This version: an experiment on top of B2
**B7 (testing): guarded stall recovery with the coach's ACT** (`OURS_STALL_ACT`; idea and guards: areebbb's V6, code shape: dosjannazirbayev). Upstream never plays the coach's ACT outside turn mode. Here, when the screen is frozen (3+ unchanged replies) or the actor loops, the coach's latest ACT is played once if it is at most 12 s old, the crop is unchanged, the screen still matches what the coach saw (mean diff < 0.008), and the move is not already known to do nothing on this screen.

Its leaderboard read will be added here when it is scored. The best version so far is listed in *Results* above.

## Credits and thanks

This notebook is the public **0.429** stack with a small set of changes on top. Almost everything that plays the games
was written by other people; thank you all for publishing your work so openly.

| Part | Author(s) | Where it came from |
|---|---|---|
| Whole upstream notebook (layout, settings, every patch listed in its own header) | **Ertuğrul Özer (ozertuu)** | [GGA Agent 0.351+](https://www.kaggle.com/code/ozertuu/gga-agent-0-351), version 21 |
| Turn mode v2, stateful thinking coach, controller written by the coach | **Pratham Jain (kindasomethin)** | [GGA 0.415](https://www.kaggle.com/code/kindasomethin/gga-0-415-thinking-coach-fast-actor-turn-mode), [GGA 0.388](https://www.kaggle.com/code/kindasomethin/gga-0-388-stateful-thinking-coach-fast-actor) |
| Background coach | **lightningv08** | 0.294 Qwen3.8-Flash-Next background coach; `ctl_trial`, `s.lead` |
| Planner/actor agent (QwenFN) | **parthenos (nihilisticneuralnet)** | [GGA: QwenFN agent](https://www.kaggle.com/code/nihilisticneuralnet/gga-qwenfn-agent) |
| Start step, game-area crop, program commit, input attribution fix | **alexchilton**, **kozykappa** | [GGA 0.350 Start Step + Qwen + Coach: Measured](https://www.kaggle.com/code/alexchilton/gga-0-350-start-step-qwen-coach-measured), [GGA LB 0.360](https://www.kaggle.com/code/kozykappa/gga-lb-0-360) |
| Scripted solvers for the 4 sample games | **Tong Hui Kang (huikang)** | [GGA Public Solver](https://www.kaggle.com/code/huikang/gga-public-solver) |
| Serving stack: Pennyroyal SGLang, Qwen3.8-Flash-Next w4a16 AutoRound weights, albucino MTP drafter | **Daniel Franzen (dfranzen)** | `dfranzen/pennyroyal-v253` and the two model sources attached here |
| Prebuilt SGLang + SM120 cache (fast startup) | **ozertuu** | `ozertuu/gga-sglang-cache-builder` |
| Small patches inside the upstream notebook | areebbb, evgendvorkin, dennis6886, dosjannazirbayev | credited in the upstream header below |
| Failure-notes idea (REFLECT) | **alexchilton** (idea, measurement), **dosjannazirbayev** (field design) | [GGA 0.369 Failure Notes](https://www.kaggle.com/code/alexchilton/gga-0-369-failure-notes-two-frames-measured), [notebook47bfca4f36](https://www.kaggle.com/code/dosjannazirbayev/notebook47bfca4f36) |
| Start-step cap rules, stall-only second frame | **dosjannazirbayev**, **evgendvorkin** ("Fast Actor") | same notebooks |
| Open jam-game test set used for our A/B runs | **alexchilton** | [gga-open-jam-games-test-set](https://www.kaggle.com/datasets/alexchilton/gga-open-jam-games-test-set) |

If I missed or misattributed anything, please tell me in the comments and I will fix it.

---
# Upstream notebook (ozertuu v21), with our flag-gated changes
The cells below are the upstream notebook. Its own header and credits are kept as written. Every line we changed is
gated by one of the `OURS_*` flags defined at the top of the agent cell: search the notebook for `OURS_` to see all of them.
