# GGA top public entries — comparative analysis

Entries analysed: 10

| Notebook | Votes | chars | cells | GPU | writes agent.py | class Agent | LLM calls |
|---|---:|---:|---:|---|---|---|---:|
| [areebbb/gga-0-387-when-should-an-agent-ignore-its-coach](https://www.kaggle.com/code/areebbb/gga-0-387-when-should-an-agent-ignore-its-coach) | 69 | 321524 | 36 | True | True | True | 9 |
| [evgendvorkin/gga-glitched-15-3-15-terraform-0-0-831-local](https://www.kaggle.com/code/evgendvorkin/gga-glitched-15-3-15-terraform-0-0-831-local) | 81 | 809902 | 139 | True | True | True | 9 |
| [huikang/gga-public-solver](https://www.kaggle.com/code/huikang/gga-public-solver) | 73 | 186805 | 27 | True | True | True | 9 |
| [kindasomethin/gga-0-388-stateful-thinking-coach-fast-actor](https://www.kaggle.com/code/kindasomethin/gga-0-388-stateful-thinking-coach-fast-actor) | 140 | 278831 | 34 | True | True | True | 9 |
| [kindasomethin/gga-0-415-thinking-coach-fast-actor-turn-mode](https://www.kaggle.com/code/kindasomethin/gga-0-415-thinking-coach-fast-actor-turn-mode) | 85 | 282214 | 34 | True | True | True | 9 |
| [kozykappa/gga-lb-0-360](https://www.kaggle.com/code/kozykappa/gga-lb-0-360) | 155 | 218449 | 33 | True | True | True | 7 |
| [martynaplomecka/gga-starter-drex-max-decision-model](https://www.kaggle.com/code/martynaplomecka/gga-starter-drex-max-decision-model) | 385 | 11734 | 8 | True | True | True | 0 |
| [martynaplomecka/gga-starter-gemma-4-31b-on-transformers](https://www.kaggle.com/code/martynaplomecka/gga-starter-gemma-4-31b-on-transformers) | 463 | 12589 | 8 | True | True | True | 1 |
| [ozertuu/gga-agent-0-429](https://www.kaggle.com/code/ozertuu/gga-agent-0-429) | 179 | 291876 | 34 | True | True | True | 9 |
| [pablodiegoo/generalist-gaming-agent-starter-notebook](https://www.kaggle.com/code/pablodiegoo/generalist-gaming-agent-starter-notebook) | 86 | 0 | 0 | None | False | False | 0 |

## Technique frequency


Count of entries in which each technique appears (regex hits).

| Technique | entries | total hits |
|---|---:|---:|
| coach | 7/10 | 453 |
| actor_fast | 7/10 | 167 |
| turn_mode | 2/10 | 8 |
| sequence | 9/10 | 303 |
| ocr | 7/10 | 35 |
| template_matching | 0/10 | 0 |
| frame_diff | 6/10 | 196 |
| hud_detection | 7/10 | 370 |
| gpu_llm | 8/10 | 345 |
| quantized | 8/10 | 56 |
| background_thread | 9/10 | 80 |
| cache | 7/10 | 139 |
| sample_games_hardcoded | 9/10 | 237 |
| grid_search_actions | 9/10 | 564 |
| stall_detection | 9/10 | 321 |
| score_reading | 9/10 | 700 |
| keyboard_only | 8/10 | 101 |
| mouse_only | 9/10 | 803 |

## Shared model / dataset sources


**model_sources**

- `dfranzen/albucino-qwen3-8-flash-next-drafter/Transformers/default/1` — 6 entries
- `dfranzen/intel-qwen3.8-flash-next-w4a16-autoround/Transformers/default/1` — 6 entries
- `huikang/qwen4-35b-a3b-fp8/Transformers/default/2` — 1 entries
- `nace-ai/drex-max/Transformers/v1/1` — 1 entries
- `google/gemma-4/Other/gemma-4-31b-it-qat-w4a16-ct/2` — 1 entries

**dataset_sources**

- `dfranzen/pennyroyal-v253` — 6 entries
- `alexchilton/gga-open-jam-games-test-set` — 2 entries
- `huikang/cuda-13-0-nvcc` — 1 entries
- `huikang/gga-scripted-solvers` — 1 entries
- `huikang/sglang-qwen4-cu130` — 1 entries

**kernel_sources**

- `ozertuu/gga-sglang-cache-builder` — 5 entries


## Imports across entries


`PIL`×9, `collections`×9, `concurrent`×9, `contextlib`×9, `gga`×9, `kaggle_evaluation`×9, `pathlib`×9, `base64`×7, `colorsys`×7, `dataclasses`×7, `io`×7, `json`×7, `math`×7, `numpy`×7, `o1_actions`×7, `o1_agent`×7, `o1_perception`×7, `os`×7, `random`×7, `re`×7, `solvers`×7, `sys`×7, `time`×7, `traceback`×7, `__future__`×6, `ast`×6, `builtins`×6, `importlib`×6, `tarfile`×6, `IPython`×3, `queue`×2, `statistics`×2, `tqdm`×2, `runpy`×1, `functools`×1, `heapq`×1, `matplotlib`×1, `pandas`×1, `scipy`×1, `shutil`×1

## Per-entry detail



### areebbb/gga-0-387-when-should-an-agent-ignore-its-coach (v39, 69 votes)

- models: ['dfranzen/albucino-qwen3-8-flash-next-drafter/Transformers/default/1', 'dfranzen/intel-qwen3.8-flash-next-w4a16-autoround/Transformers/default/1']
- datasets: ['alexchilton/gga-open-jam-games-test-set', 'dfranzen/pennyroyal-v253']
- kernels: ['ozertuu/gga-sglang-cache-builder']
- machine: NvidiaRtxPro6000 gpu=True
- techniques: coach, actor_fast, sequence, ocr, frame_diff, hud_detection, gpu_llm, quantized, background_thread, cache, sample_games_hardcoded, grid_search_actions, stall_detection, score_reading, keyboard_only, mouse_only
- sleeps: ['delay', '5', 'poll', 'max(0.0, pad - self.thought_s']
- time budget numbers: [0.2, 0.3, 0.4, 0.5, 0.6, 0.8, 1.0, 1.5, 1.6, 2.0, 3.0, 4.0]
- source: `areebbb/gga-0-387-when-should-an-agent-ignore-its-coach` / `top10/a/areebbb__gga-0-387-when-should-an-agent-ignore-its-coach/notebook.txt`

### evgendvorkin/gga-glitched-15-3-15-terraform-0-0-831-local (v47, 81 votes)

- models: ['dfranzen/albucino-qwen3-8-flash-next-drafter/Transformers/default/1', 'dfranzen/intel-qwen3.8-flash-next-w4a16-autoround/Transformers/default/1']
- datasets: ['alexchilton/gga-open-jam-games-test-set', 'dfranzen/pennyroyal-v253']
- kernels: ['ozertuu/gga-sglang-cache-builder']
- machine: NvidiaRtxPro6000 gpu=True
- techniques: coach, actor_fast, turn_mode, sequence, ocr, frame_diff, hud_detection, gpu_llm, quantized, background_thread, cache, sample_games_hardcoded, grid_search_actions, stall_detection, score_reading, keyboard_only, mouse_only
- sleeps: ['delay', '5', 'poll', 'max(0.0, pad - self.thought_s']
- time budget numbers: [0.2, 0.3, 0.4, 0.5, 0.6, 0.8, 0.87, 1.0, 1.25, 1.5, 1.6, 2.0]
- source: `evgendvorkin/gga-glitched-15-3-15-terraform-0-0-831-local` / `top10/a/evgendvorkin__gga-glitched-15-3-15-terraform-0-0-831-local/notebook.txt`

### huikang/gga-public-solver (v15, 73 votes)

- models: ['huikang/qwen4-35b-a3b-fp8/Transformers/default/2']
- datasets: ['huikang/cuda-13-0-nvcc', 'huikang/gga-scripted-solvers', 'huikang/sglang-qwen4-cu130']
- kernels: []
- machine: NvidiaRtxPro6000 gpu=True
- techniques: coach, actor_fast, sequence, ocr, hud_detection, gpu_llm, quantized, background_thread, cache, sample_games_hardcoded, grid_search_actions, stall_detection, score_reading, keyboard_only, mouse_only
- sleeps: ['5', 'poll', 'max(0.0, pad - self.thought_s']
- time budget numbers: [0.0, 0.2, 0.25, 0.3, 0.4, 0.46, 0.5, 0.6, 0.8, 0.87, 1.0, 1.25]
- source: `huikang/gga-public-solver` / `top10/a/huikang__gga-public-solver/notebook.txt`

### kindasomethin/gga-0-388-stateful-thinking-coach-fast-actor (v2, 140 votes)

- models: ['dfranzen/albucino-qwen3-8-flash-next-drafter/Transformers/default/1', 'dfranzen/intel-qwen3.8-flash-next-w4a16-autoround/Transformers/default/1']
- datasets: ['dfranzen/pennyroyal-v253']
- kernels: ['ozertuu/gga-sglang-cache-builder']
- machine: NvidiaRtxPro6000 gpu=True
- techniques: coach, actor_fast, sequence, ocr, frame_diff, hud_detection, gpu_llm, quantized, background_thread, cache, sample_games_hardcoded, grid_search_actions, stall_detection, score_reading, keyboard_only, mouse_only
- sleeps: ['delay', '5', 'poll', 'max(0.0, pad - self.thought_s']
- time budget numbers: [0.0, 0.2, 0.25, 0.3, 0.4, 0.46, 0.5, 0.6, 0.8, 0.87, 1.0, 1.25]
- source: `kindasomethin/gga-0-388-stateful-thinking-coach-fast-actor` / `top10/a/kindasomethin__gga-0-388-stateful-thinking-coach-fast-actor/notebook.txt`

### kindasomethin/gga-0-415-thinking-coach-fast-actor-turn-mode (v2, 85 votes)

- models: ['dfranzen/albucino-qwen3-8-flash-next-drafter/Transformers/default/1', 'dfranzen/intel-qwen3.8-flash-next-w4a16-autoround/Transformers/default/1']
- datasets: ['dfranzen/pennyroyal-v253']
- kernels: ['ozertuu/gga-sglang-cache-builder']
- machine: NvidiaRtxPro6000 gpu=True
- techniques: coach, actor_fast, sequence, ocr, frame_diff, hud_detection, gpu_llm, quantized, background_thread, cache, sample_games_hardcoded, grid_search_actions, stall_detection, score_reading, keyboard_only, mouse_only
- sleeps: ['delay', '5', 'poll', 'max(0.0, pad - self.thought_s']
- time budget numbers: [0.0, 0.2, 0.25, 0.3, 0.4, 0.46, 0.5, 0.6, 0.8, 0.87, 1.0, 1.25]
- source: `kindasomethin/gga-0-415-thinking-coach-fast-actor-turn-mode` / `top10/a/kindasomethin__gga-0-415-thinking-coach-fast-actor-turn-mode/notebook.txt`

### kozykappa/gga-lb-0-360 (v8, 155 votes)

- models: ['dfranzen/albucino-qwen3-8-flash-next-drafter/Transformers/default/1', 'dfranzen/intel-qwen3.8-flash-next-w4a16-autoround/Transformers/default/1']
- datasets: ['dfranzen/pennyroyal-v253']
- kernels: []
- machine: NvidiaRtxPro6000 gpu=True
- techniques: coach, actor_fast, sequence, ocr, frame_diff, hud_detection, gpu_llm, quantized, background_thread, cache, sample_games_hardcoded, grid_search_actions, stall_detection, score_reading, keyboard_only, mouse_only
- sleeps: ['delay', '5', 'poll', 'max(0.0, pad - self.thought_s']
- time budget numbers: [0.0, 0.2, 0.25, 0.3, 0.4, 0.46, 0.8, 0.87, 1.0, 1.25, 1.5, 2.0]
- source: `kozykappa/gga-lb-0-360` / `top10/a/kozykappa__gga-lb-0-360/notebook.txt`

### martynaplomecka/gga-starter-drex-max-decision-model (v3, 385 votes)

- models: ['nace-ai/drex-max/Transformers/v1/1']
- datasets: []
- kernels: []
- machine: NvidiaRtxPro6000 gpu=True
- techniques: sequence, background_thread, sample_games_hardcoded, grid_search_actions, stall_detection, score_reading, mouse_only
- sleeps: ['1', 'max(0, REPLY_SECONDS - self.thought_s', 'max(0, start + i * step - time.time(']
- time budget numbers: [90.0]
- source: `martynaplomecka/gga-starter-drex-max-decision-model` / `top10/a/martynaplomecka__gga-starter-drex-max-decision-model/notebook.txt`

### martynaplomecka/gga-starter-gemma-4-31b-on-transformers (v4, 463 votes)

- models: ['google/gemma-4/Other/gemma-4-31b-it-qat-w4a16-ct/2']
- datasets: []
- kernels: []
- machine: NvidiaRtxPro6000 gpu=True
- techniques: sequence, gpu_llm, quantized, background_thread, sample_games_hardcoded, grid_search_actions, stall_detection, score_reading, keyboard_only, mouse_only
- sleeps: ['1', 'max(0, REPLY_SECONDS - self.thought_s', 'max(0, start + i * step - time.time(']
- time budget numbers: [90.0]
- source: `martynaplomecka/gga-starter-gemma-4-31b-on-transformers` / `top10/a/martynaplomecka__gga-starter-gemma-4-31b-on-transformers/notebook.txt`

### ozertuu/gga-agent-0-429 (v22, 179 votes)

- models: ['dfranzen/albucino-qwen3-8-flash-next-drafter/Transformers/default/1', 'dfranzen/intel-qwen3.8-flash-next-w4a16-autoround/Transformers/default/1']
- datasets: ['dfranzen/pennyroyal-v253']
- kernels: ['ozertuu/gga-sglang-cache-builder']
- machine: NvidiaRtxPro6000 gpu=True
- techniques: coach, actor_fast, turn_mode, sequence, ocr, frame_diff, hud_detection, gpu_llm, quantized, background_thread, cache, sample_games_hardcoded, grid_search_actions, stall_detection, score_reading, keyboard_only, mouse_only
- sleeps: ['delay', '5', 'poll', 'max(0.0, pad - self.thought_s']
- time budget numbers: [0.0, 0.2, 0.25, 0.3, 0.4, 0.46, 0.5, 0.6, 0.8, 0.87, 1.0, 1.25]
- source: `ozertuu/gga-agent-0-429` / `top10/a/ozertuu__gga-agent-0-429/notebook.txt`

### pablodiegoo/generalist-gaming-agent-starter-notebook (vNone, 86 votes)

- models: []
- datasets: []
- kernels: []
- machine: None gpu=None
- techniques: 
- sleeps: []
- time budget numbers: []
- source: `pablodiegoo/generalist-gaming-agent-starter-notebook` / `top10/a/pablodiegoo__generalist-gaming-agent-starter-notebook/notebook.txt`
