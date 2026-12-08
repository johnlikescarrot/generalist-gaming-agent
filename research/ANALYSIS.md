# GGA entry analysis

Base for deltas: **ozertuu/gga-agent-0-429** (GGA Agent 0.429+).

## Ranking and stack

| # | entry | votes | cells | code chars | knobs | GPU | accelerator | inputs |
| - | ----- | ----- | ----- | ---------- | ----- | --- | ----------- | ------ |
| 1 | [`ozertuu/gga-agent-0-429`](https://www.kaggle.com/code/ozertuu/gga-agent-0-429) | 177 | 34 | 290951 | 53 | True | NvidiaRtxPro6000 | dfranzen, dfranzen, dfranzen, ozertuu |
| 2 | [`kindasomethin/gga-0-415-thinking-coach-fast-actor-turn-mode`](https://www.kaggle.com/code/kindasomethin/gga-0-415-thinking-coach-fast-actor-turn-mode) | 84 | 34 | 281289 | 53 | True | NvidiaRtxPro6000 | dfranzen, dfranzen, dfranzen, ozertuu |
| 3 | [`shoryakumarmishra/gga-rebuild-0-399-credited-kindasomethin`](https://www.kaggle.com/code/shoryakumarmishra/gga-rebuild-0-399-credited-kindasomethin) | 12 | 34 | 281289 | 53 | True | NvidiaRtxPro6000 | dfranzen, dfranzen, dfranzen, ozertuu |
| 4 | [`dosjannazirbayev/notebook47bfca4f36`](https://www.kaggle.com/code/dosjannazirbayev/notebook47bfca4f36) | 28 | 35 | 338346 | 68 | True | NvidiaRtxPro6000 | dfranzen, carsonrodrigues, dfranzen, dfranzen, ozertuu |
| 5 | [`flexonafft/qwen-you-have-10-minutes-gga`](https://www.kaggle.com/code/flexonafft/qwen-you-have-10-minutes-gga) | 70 | 30 | 244221 | 54 | True | NvidiaRtxPro6000 | dfranzen, dfranzen, dfranzen, ozertuu |
| 6 | [`kindasomethin/gga-0-388-stateful-thinking-coach-fast-actor`](https://www.kaggle.com/code/kindasomethin/gga-0-388-stateful-thinking-coach-fast-actor) | 140 | 34 | 277906 | 49 | True | NvidiaRtxPro6000 | dfranzen, dfranzen, dfranzen, ozertuu |
| 7 | [`goodpjw2008/gga-coach-agent-fixes-noise-a-b-lb-0-388`](https://www.kaggle.com/code/goodpjw2008/gga-coach-agent-fixes-noise-a-b-lb-0-388) | 1 | 36 | 557601 | 64 | True | NvidiaRtxPro6000 | dfranzen, dfranzen, dfranzen, ozertuu |
| 8 | [`ozertuu/gga-sglang-cache-builder`](https://www.kaggle.com/code/ozertuu/gga-sglang-cache-builder) | 10 | 34 | 297745 | 55 | True | NvidiaRtxPro6000 | dfranzen, dfranzen, dfranzen |
| 9 | [`areebbb/gga-0-387-when-should-an-agent-ignore-its-coach`](https://www.kaggle.com/code/areebbb/gga-0-387-when-should-an-agent-ignore-its-coach) | 69 | 0 | 0 | 0 | None | None |  |
| 10 | [`dennis6886/gga-agent-qwen-actor-and-background-coach`](https://www.kaggle.com/code/dennis6886/gga-agent-qwen-actor-and-background-coach) | 66 | 0 | 0 | 0 | None | None |  |

## Knobs that differ between entries

| knob | #1 | #2 | #3 | #4 | #5 | #6 | #7 | #8 | #9 | #10 |
| ---- | --- | --- | --- | --- | --- | --- | --- | --- | --- | --- |
| `BACKGROUND_COACH` | BackgroundCoach(FlashN | BackgroundCoach(FlashN | BackgroundCoach(FlashN | BackgroundCoach(FlashN | BackgroundCoach(FlashN | BackgroundCoach(FlashN | BackgroundCoach(FlashN | BackgroundCoach(FlashN | - | - |
| `BIG_CHANGE` | 0.22 | 0.22 | 0.22 | 0.22 | 0.22 | 0.22 | 0.22 | 0.22 | - | - |
| `COACH_STALE_S` | 75.0 | 75.0 | 75.0 | 75.0 | 75.0 | 75.0 | 75.0 | 75.0 | - | - |
| `COMMANDS` | '''Commands (coordinat | '''Commands (coordinat | '''Commands (coordinat | '''Commands (coordinat | '''Commands (coordinat | '''Commands (coordinat | '''Commands (coordinat | '''Commands (coordinat | - | - |
| `COMMIT_MAX_S` | 1.5 | 1.5 | 1.5 | 1.5 | 1.5 | 1.5 | 1.5 | 1.5 | - | - |
| `CROP` | True | True | True | True | True | True | True | True | - | - |
| `CROP_MARGIN` | 0.03 | 0.03 | 0.03 | 0.03 | 0.03 | 0.03 | 0.03 | 0.03 | - | - |
| `CROP_MIN_CUT` | 0.15 | 0.15 | 0.15 | 0.15 | 0.15 | 0.15 | 0.15 | 0.15 | - | - |
| `CROP_MIN_SIDE` | 0.2 | 0.2 | 0.2 | 0.2 | 0.2 | 0.2 | 0.2 | 0.2 | - | - |
| `CROP_TOL` | 20 | 20 | 20 | 20 | 20 | 20 | 20 | 20 | - | - |
| `CTL_CELL` | 4 | 4 | 4 | 4 | 4 | 4 | 4 | 4 | - | - |
| `CTL_COACH` | "\nFast real-time game | "\nFast real-time game | "\nFast real-time game | "\nFast real-time game | "\nFast real-time game | "\nFast real-time game | "\nFast real-time game | "\nFast real-time game | - | - |
| `CTL_MAX_ERR` | 3 | 3 | 3 | 3 | 3 | 3 | 3 | 3 | - | - |
| `CTL_MAX_LINES` | 20000 | 20000 | 20000 | 20000 | 20000 | 20000 | 20000 | 20000 | - | - |
| `CTL_MAX_S` | 75.0 | 75.0 | 75.0 | 75.0 | 75.0 | 75.0 | 75.0 | 75.0 | - | - |
| `CTL_ME_EV` | 3 | 3 | 3 | 3 | 3 | 3 | 3 | 3 | - | - |
| `CTL_ME_N` | 10 | 10 | 10 | 10 | 10 | 10 | 10 | 10 | - | - |
| `CTL_ME_R` | 0.75 | 0.75 | 0.75 | 0.75 | 0.75 | 0.75 | 0.75 | 0.75 | - | - |
| `CTL_PLAN_EVERY_S` | 6.0 | 6.0 | 6.0 | 6.0 | 6.0 | 6.0 | 6.0 | 6.0 | - | - |
| `CTL_RESEND_S` | 1.0 | 1.0 | 1.0 | 1.0 | 1.0 | 1.0 | 1.0 | 1.0 | - | - |
| `CTL_SHIFT_MIN` | 0.12 | 0.12 | 0.12 | 0.12 | 0.12 | 0.12 | 0.12 | 0.12 | - | - |
| `CTL_SIDE` | 256 | 256 | 256 | 256 | 256 | 256 | 256 | 256 | - | - |
| `CTL_SLOW_S` | 0.12 | 0.12 | 0.12 | 0.12 | 0.12 | 0.12 | 0.12 | 0.12 | - | - |
| `CTL_SRC_MAX` | 3000 | 3000 | 3000 | 3000 | 3000 | 3000 | 3000 | 3000 | - | - |
| `CTL_STATIC_S` | 5.0 | 5.0 | 5.0 | 5.0 | 5.0 | 5.0 | 5.0 | 5.0 | - | - |
| `CTL_STILL` | 8 | 8 | 8 | 8 | 8 | 8 | 8 | 8 | - | - |
| `CTL_STILL_PX` | 4 | 4 | 4 | 4 | 4 | 4 | 4 | 4 | - | - |
| `CTL_TOL` | 30 | 30 | 30 | 30 | 30 | 30 | 30 | 30 | - | - |
| `CTL_TRACE` | 50 | 50 | 50 | 50 | 50 | 50 | 50 | 50 | - | - |
| `CTL_TRACK_R` | 120 | 120 | 120 | 120 | 120 | 120 | 120 | 120 | - | - |
| `DIFF_EPS` | 24 | 24 | 24 | 24 | 24 | 24 | 24 | 24 | - | - |
| `DIFF_MIN_SHARE` | 0.0005 | 0.0005 | 0.0005 | 0.0005 | 0.0005 | 0.0005 | 0.0005 | 0.0005 | - | - |
| `FROZEN_EPS` | 0.004 | 0.004 | 0.004 | 0.004 | 0.004 | 0.004 | 0.004 | 0.004 | - | - |
| `GRID_OVERLAY` | True | True | True | True | True | True | True | True | - | - |
| `IMG_SIDE` | 1024 | 1024 | 1024 | 1024 | 1024 | 1024 | 1024 | 1024 | - | - |
| `JOURNAL_FIELD_MAX` | 400 | 400 | 400 | 400 | 400 | 400 | 400 | 400 | - | - |
| `JOURNAL_MAX_CHARS` | 4000 | 4000 | 4000 | 4000 | 4000 | 4000 | 4000 | 4000 | - | - |
| `JOURNAL_N` | 8 | 8 | 8 | 8 | 8 | 8 | 8 | 8 | - | - |
| `JOURNAL_NOTE_MAX` | 450 | 450 | 450 | 450 | 450 | 450 | 450 | 450 | - | - |
| `MAX_PROGRAM_MS` | 5000 | 5000 | 5000 | 5000 | 5000 | 5000 | 5000 | 5000 | - | - |
| `MENU_SCREEN_RE` | re.compile(r'title|mai | re.compile(r'title|mai | re.compile(r'title|mai | re.compile(r'title|mai | re.compile(r'title|mai | re.compile(r'title|mai | re.compile(r'title|mai | re.compile(r'title|mai | - | - |
| `NAMED_LOWER` | {k.lower(): k for k in | {k.lower(): k for k in | {k.lower(): k for k in | {k.lower(): k for k in | {k.lower(): k for k in | {k.lower(): k for k in | {k.lower(): k for k in | {k.lower(): k for k in | - | - |
| `PROBE_OPEN_S` | 15.0 | 15.0 | 15.0 | 15.0 | 15.0 | 15.0 | 15.0 | 15.0 | - | - |
| `REFLECT_KEEP` | - | - | - | 3 | - | - | 3 | - | - | - |
| `REFLECT_MAX` | - | - | - | 220 | - | - | 220 | - | - | - |
| `SYSTEM_ACT` | SYSTEM_ACT + _TB_TIP | f'''You are an expert  | f'''You are an expert  | f'''You are an expert  | f'''You are an expert  | f'''You are an expert  | SYSTEM_ACT + _TB_TIP | SYSTEM_ACT + _TB_TIP | - | - |
| `SYSTEM_PLAN` | SYSTEM_PLAN + _TB_TIP | (SYSTEM_PLAN.replace(' | (SYSTEM_PLAN.replace(' | (_SP_V34.replace('\nRe | (SYSTEM_PLAN.replace(' | (SYSTEM_PLAN.replace(' | SYSTEM_PLAN + _TB_TIP | SYSTEM_PLAN + _TB_TIP | - | - |
| `TRAIL_HOLD_MS` | 1600 | 1600 | 1600 | 1600 | 1600 | 1600 | 1600 | 1600 | - | - |
| `TURN_LIVE_EPS` | 0.008 | 0.008 | 0.008 | 0.008 | 0.008 | - | 0.008 | 0.008 | - | - |
| `TURN_LIVE_FRAMES` | - | - | - | - | 3 | - | - | 3 | - | - |
| `TURN_QUIET_S` | 3.0 | 3.0 | 3.0 | 3.0 | 3.0 | - | 3.0 | 3.0 | - | - |
| `TURN_SETTLE_MAX_S` | 3.0 | 4.0 | 4.0 | 4.0 | 4.0 | - | 3.0 | 3.0 | - | - |
| `TURN_SETTLE_S` | 0.8 | 1.2 | 1.2 | 1.2 | 1.2 | - | 0.8 | 0.8 | - | - |
| `UNSTICK` | [ | [ | [ | [ | [ | [ | [ | [ | - | - |
| `UNSTICK_AFTER` | 6 | 6 | 6 | 6 | 6 | 6 | 6 | 6 | - | - |
| `UPSCALE_TO` | 448 | 448 | 448 | 448 | 448 | 448 | 448 | 448 | - | - |
| `V34_DRAG_FIX` | - | - | - | True | - | - | - | True | - | - |

## Deltas vs the top entry

### 2. `kindasomethin/gga-0-415-thinking-coach-fast-actor-turn-mode` — 1 changed hunks
- **replace**
  - base: `kwargs={"threads": 8}, daemon=True).start()`
  - own:  `kwargs={"threads": 3}, daemon=True).start()`

### 3. `shoryakumarmishra/gga-rebuild-0-399-credited-kindasomethin` — 1 changed hunks
- **replace**
  - base: `kwargs={"threads": 8}, daemon=True).start()`
  - own:  `kwargs={"threads": 3}, daemon=True).start()`

### 4. `dosjannazirbayev/notebook47bfca4f36` — 1 changed hunks
- **replace**
  - base: `kwargs={"threads": 8}, daemon=True).start()`
  - own:  `kwargs={"threads": 3}, daemon=True).start()`

### 5. `flexonafft/qwen-you-have-10-minutes-gga` — 20 changed hunks
- **delete**
  - base: `# From GGA: QwenFN agent by nihilisticneuralnet (Version 4): https://www.kaggle.com/code/nihilisticneuralnet/gga-qwenfn-agent?scriptVersionId=37337666`
  - base: `# 2. Launch Qwen3.8-Flash-Next on SGLang (Pennyroyal v2.5.3 fork) in the background.`
  - base: `# The Pennyroyal wheelhouse is built for CPython 3.12 (cp312) only, while the current Kaggle image runs 3.13, so the`
- **replace**
  - base: `CTX=64 * 1024,           # the stateful coach's conversation runs to ~45k tokens (CONVO_BIG)`
  - own:  `CTX=64 * 1024,`
- **replace**
  - base: `MAMBA_CACHE=16,          # 8 slots per request (the ARC config used 6: 60 for 10)`
  - own:  `MAMBA_CACHE=16,`
- **replace**
  - base: `SPEC=FLASH_DRAFT_DIR is not None,   # MTP drafter: ~2-3x decode speed with greedy decoding`
  - own:  `SPEC=FLASH_DRAFT_DIR is not None,`
- **replace**
  - base: `# Content/path-specific directory makes notebook reruns idempotent without`
  - base: `# overwriting an unrelated view. We never modify the read-only datasets.`
  - own:  ``
  - own:  ``
- **replace**
  - base: `CHUNK_SIZE = 32 * 1024 * 1024  # 128 MB`
  - base: ``
  - base: `chunks = []  # list of (path, offset, length)`
  - own:  `CHUNK_SIZE = 32 * 1024 * 1024`
  - own:  ``
  - own:  `chunks = []`

### 6. `kindasomethin/gga-0-388-stateful-thinking-coach-fast-actor` — 1 changed hunks
- **replace**
  - base: `kwargs={"threads": 8}, daemon=True).start()`
  - own:  `kwargs={"threads": 3}, daemon=True).start()`

### 7. `goodpjw2008/gga-coach-agent-fixes-noise-a-b-lb-0-388` — 0 changed hunks

### 8. `ozertuu/gga-sglang-cache-builder` — 0 changed hunks

### 9. `areebbb/gga-0-387-when-should-an-agent-ignore-its-coach` — 0 changed hunks

### 10. `dennis6886/gga-agent-qwen-actor-and-background-coach` — 0 changed hunks
