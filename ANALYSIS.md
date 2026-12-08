# Analysis — top-10 comparison (competition 165501)

Generated: 2026-12-08T15:32:50.819574+00:00

Source: `top10/index.json` (downloaded via GitHub Actions) or
`research/notebooks.json` snapshot when no download is present.

| Rank | Score | Kernel | Cells | Code lines | Server run | agent.py | Tools |
|---|---|---|---|---|---|---|---|---|
| 1 | 0.429 | ozertuu/gga-agent-0-429 | 34 | 5587 | True | True | click, drag, hold_keys, move, press_key, scroll, sequence, skip, wait |
| 2 | 0.415 | kindasomethin/gga-0-415-thinking-coach-fast-actor-turn-mode | 34 | 5405 | True | True | click, drag, hold_keys, move, press_key, scroll, sequence, skip, wait |
| 3 | 0.41 | shoryakumarmishra/gga-rebuild-0-399-credited-kindasomethin | 34 | 5405 | True | True | click, drag, hold_keys, move, press_key, scroll, sequence, skip, wait |
| 4 | 0.401 | dosjannazirbayev/notebook47bfca4f36 | None | None | None | None |  |
| 5 | 0.392 | flexonafft/qwen-you-have-10-minutes-gga | None | None | None | None |  |
| 6 | 0.388 | kindasomethin/gga-0-388-stateful-thinking-coach-fast-actor | None | None | None | None |  |
| 7 | 0.388 | goodpjw2008/gga-coach-agent-fixes-noise-a-b-lb-0-388 | 36 | 5717 | True | True | click, drag, hold_keys, move, press_key, scroll, sequence, skip, wait |
| 8 | 0.387 | ozertuu/gga-sglang-cache-builder | None | None | None | None |  |
| 9 | 0.387 | areebbb/gga-0-387-when-should-an-agent-ignore-its-coach | 36 | 5683 | True | True | click, drag, hold_keys, move, press_key, scroll, sequence, skip, wait |
| 10 | 0.386 | dennis6886/gga-agent-qwen-actor-and-background-coach | 24 | 5604 | True | True | click, drag, hold_keys, move, press_key, scroll, sequence, skip, wait |

## Key constants per entry (matched keywords)

### #1 ozertuu/gga-agent-0-429 — score 0.429
- `BACKGROUND_COACH = BackgroundCoach(FlashNextBackend(FLASH_URL, SERVED_MODEL_NAME))`
- `COACH_STALE_S = 75.0   # coach replies older than this (game time since the request started) are dropped`
- `COACH_STATS = {'calls': 0, 'fallbacks': 0, 'think_chars': 0, 'seconds': 0.0}`
- `COACH_THINK = 2000   # tokens of coach reasoning per call (0: thinking off)`
- `COMMIT_MAX_S = 1.5       # the timed part of a program (taps, clicks, waits, timed holds) runs to its end, up to this`
- `CROP = True              # send the model only the game area when the page around it is a flat colour`
- `CROP_MARGIN = 0.03       # margin kept around the game area, share of each frame side`
- `CROP_MIN_CUT = 0.15      # crop only when that removes at least this share of the frame`
- `CROP_MIN_SIDE = 0.2      # ... and the game area is at least this share of each frame side`
- `CROP_TOL = 20            # colour distance (max over RGB, 0-255) still counted as the page colour`
- `CTL_CELL = 4            # blobs: pixels within one 4 px cell of each other belong to one blob`
- `CTL_COACH = "\nFast real-time games (shooters, dodging, racing / steering, paddle and ball, runners, flyers): your replies come every few seconds and the player's every hal`
- `CTL_MAX_ERR = 3         # consecutive failing calls before the controller is dropped`
- `CTL_MAX_LINES = 20000   # lines of controller code one call may execute`
- `CTL_MAX_S = 75.0        # a controller runs at most this long (game time) without the coach renewing it`
- `CTL_ME_EV = 3           # ... over which the movement keys changed at least this many times`
- `CTL_ME_N = 10           # unambiguous observations of an object before it can be called the player`
- `CTL_ME_R = 0.75         # correlation of its motion (relative to the scene) with the movement keys`
- `CTL_PLAN_EVERY_S = 6.0   # coach period while a controller plays`
- `CTL_RESEND_S = 1.0      # an unchanged command is re-sent after this long (open-ended holds last 1.6 s)`
- `CTL_SHIFT_MIN = 0.12    # phase-correlation peak below which the scene's shift is unknown (no evidence then)`
- `CTL_SIDE = 256          # long side (px) of the controller's view of the game area; coordinates are on the 0-999 grid`
- `CTL_SLOW_S = 0.12       # a call taking longer than this is a failure`
- `CTL_SRC_MAX = 3000      # longest controller source accepted (characters, without comment lines)`
- `CTL_STATIC_S = 5.0      # pixels unchanged this long are static (HUD text, labels, walls): blob.static`
- `CTL_STILL = 8           # calls (0.2 s each) without a changed pixel in the game area before handing back`
- `CTL_STILL_PX = 4        # fewer changed pixels (|diff| > CTL_TOL) than this between two calls = no change`
- `CTL_TOL = 30            # default colour tolerance (largest |difference| over R, G, B)`
- `CTL_TRACE = 50          # recent calls summarised for the coach (what each query found, what was sent)`
- `CTL_TRACK_R = 120       # largest move (0-999 grid) of one object between two observations that is still tracked`
- `DREX_IMAGE_SIDE = 448          # for the short list. Measured on the RTX Pro 6000 (kernel gga-drex-latency v2, bf16,`
- `FLASH_MODEL_DIR = _find_dir('/kaggle/input/models/dfranzen/intel-qwen3.8-flash-next-w4a16-autoround/transformers/default/1',`
- `FULL_COMMIT = True   # True: start the model server in the commit run too (a full smoke test)`
- `GRID = (96, 60)                # the frame is reduced to this many cells`
- `GRID_OVERLAY = True      # faint 0-999 axis grid drawn on the screenshot (axis-grid grounding scaffold)`
- `MAX_PROGRAM_MS = 5000`
- `MODEL_AGENT = QwenAgent   # any agent with step(obs, tools), last_action, thought_s`
- `SERVED_MODEL_NAME = 'flashnext'`
- `SERVED_MODEL_PORT = 8001`
- `SGLANG = f"{VENV}/bin/sglang"`
- `STARTER_GRID = 15, 13`
- `STARTER_IMAGE_SIDE = 768       # the host starter's frame size, for the 255-option arm`
- `START_CLICK_GRID = [(x, y) for x in (50, 30, 70) for y in range(20, 93, 6)]`
- `TURN_SETTLE_MAX_S = 3.0   # screen (3 grid points) or this much longer, before asking the coach again`
- `TURN_SETTLE_S = 0.8       # turns mode: after the coach's move has played, wait this long, then for a still`

### #2 kindasomethin/gga-0-415-thinking-coach-fast-actor-turn-mode — score 0.415
- `BACKGROUND_COACH = BackgroundCoach(FlashNextBackend(FLASH_URL, SERVED_MODEL_NAME))`
- `COACH_STALE_S = 75.0   # coach replies older than this (game time since the request started) are dropped`
- `COACH_STATS = {'calls': 0, 'fallbacks': 0, 'think_chars': 0, 'seconds': 0.0}`
- `COACH_THINK = 2000   # tokens of coach reasoning per call (0: thinking off)`
- `COMMIT_MAX_S = 1.5       # the timed part of a program (taps, clicks, waits, timed holds) runs to its end, up to this`
- `CROP = True              # send the model only the game area when the page around it is a flat colour`
- `CROP_MARGIN = 0.03       # margin kept around the game area, share of each frame side`
- `CROP_MIN_CUT = 0.15      # crop only when that removes at least this share of the frame`
- `CROP_MIN_SIDE = 0.2      # ... and the game area is at least this share of each frame side`
- `CROP_TOL = 20            # colour distance (max over RGB, 0-255) still counted as the page colour`
- `CTL_CELL = 4            # blobs: pixels within one 4 px cell of each other belong to one blob`
- `CTL_COACH = "\nFast real-time games (shooters, dodging, racing / steering, paddle and ball, runners, flyers): your replies come every few seconds and the player's every hal`
- `CTL_MAX_ERR = 3         # consecutive failing calls before the controller is dropped`
- `CTL_MAX_LINES = 20000   # lines of controller code one call may execute`
- `CTL_MAX_S = 75.0        # a controller runs at most this long (game time) without the coach renewing it`
- `CTL_ME_EV = 3           # ... over which the movement keys changed at least this many times`
- `CTL_ME_N = 10           # unambiguous observations of an object before it can be called the player`
- `CTL_ME_R = 0.75         # correlation of its motion (relative to the scene) with the movement keys`
- `CTL_PLAN_EVERY_S = 6.0   # coach period while a controller plays`
- `CTL_RESEND_S = 1.0      # an unchanged command is re-sent after this long (open-ended holds last 1.6 s)`
- `CTL_SHIFT_MIN = 0.12    # phase-correlation peak below which the scene's shift is unknown (no evidence then)`
- `CTL_SIDE = 256          # long side (px) of the controller's view of the game area; coordinates are on the 0-999 grid`
- `CTL_SLOW_S = 0.12       # a call taking longer than this is a failure`
- `CTL_SRC_MAX = 3000      # longest controller source accepted (characters, without comment lines)`
- `CTL_STATIC_S = 5.0      # pixels unchanged this long are static (HUD text, labels, walls): blob.static`
- `CTL_STILL = 8           # calls (0.2 s each) without a changed pixel in the game area before handing back`
- `CTL_STILL_PX = 4        # fewer changed pixels (|diff| > CTL_TOL) than this between two calls = no change`
- `CTL_TOL = 30            # default colour tolerance (largest |difference| over R, G, B)`
- `CTL_TRACE = 50          # recent calls summarised for the coach (what each query found, what was sent)`
- `CTL_TRACK_R = 120       # largest move (0-999 grid) of one object between two observations that is still tracked`
- `DREX_IMAGE_SIDE = 448          # for the short list. Measured on the RTX Pro 6000 (kernel gga-drex-latency v2, bf16,`
- `FLASH_MODEL_DIR = _find_dir('/kaggle/input/models/dfranzen/intel-qwen3.8-flash-next-w4a16-autoround/transformers/default/1',`
- `FULL_COMMIT = False   # True: start the model server in the commit run too (a full smoke test)`
- `GRID = (96, 60)                # the frame is reduced to this many cells`
- `GRID_OVERLAY = True      # faint 0-999 axis grid drawn on the screenshot (axis-grid grounding scaffold)`
- `MAX_PROGRAM_MS = 5000`
- `MODEL_AGENT = QwenAgent   # any agent with step(obs, tools), last_action, thought_s`
- `SERVED_MODEL_NAME = 'flashnext'`
- `SERVED_MODEL_PORT = 8001`
- `SGLANG = f"{VENV}/bin/sglang"`
- `STARTER_GRID = 15, 13`
- `STARTER_IMAGE_SIDE = 768       # the host starter's frame size, for the 255-option arm`
- `START_CLICK_GRID = [(x, y) for x in (50, 30, 70) for y in range(20, 93, 6)]`
- `TURN_SETTLE_MAX_S = 4.0   # screen (3 grid points) or this much longer, before asking the coach again`
- `TURN_SETTLE_S = 1.2       # turns mode: after the coach's move has played, wait this long, then for a still`

### #3 shoryakumarmishra/gga-rebuild-0-399-credited-kindasomethin — score 0.41
- `BACKGROUND_COACH = BackgroundCoach(FlashNextBackend(FLASH_URL, SERVED_MODEL_NAME))`
- `COACH_STALE_S = 75.0   # coach replies older than this (game time since the request started) are dropped`
- `COACH_STATS = {'calls': 0, 'fallbacks': 0, 'think_chars': 0, 'seconds': 0.0}`
- `COACH_THINK = 2000   # tokens of coach reasoning per call (0: thinking off)`
- `COMMIT_MAX_S = 1.5       # the timed part of a program (taps, clicks, waits, timed holds) runs to its end, up to this`
- `CROP = True              # send the model only the game area when the page around it is a flat colour`
- `CROP_MARGIN = 0.03       # margin kept around the game area, share of each frame side`
- `CROP_MIN_CUT = 0.15      # crop only when that removes at least this share of the frame`
- `CROP_MIN_SIDE = 0.2      # ... and the game area is at least this share of each frame side`
- `CROP_TOL = 20            # colour distance (max over RGB, 0-255) still counted as the page colour`
- `CTL_CELL = 4            # blobs: pixels within one 4 px cell of each other belong to one blob`
- `CTL_COACH = "\nFast real-time games (shooters, dodging, racing / steering, paddle and ball, runners, flyers): your replies come every few seconds and the player's every hal`
- `CTL_MAX_ERR = 3         # consecutive failing calls before the controller is dropped`
- `CTL_MAX_LINES = 20000   # lines of controller code one call may execute`
- `CTL_MAX_S = 75.0        # a controller runs at most this long (game time) without the coach renewing it`
- `CTL_ME_EV = 3           # ... over which the movement keys changed at least this many times`
- `CTL_ME_N = 10           # unambiguous observations of an object before it can be called the player`
- `CTL_ME_R = 0.75         # correlation of its motion (relative to the scene) with the movement keys`
- `CTL_PLAN_EVERY_S = 6.0   # coach period while a controller plays`
- `CTL_RESEND_S = 1.0      # an unchanged command is re-sent after this long (open-ended holds last 1.6 s)`
- `CTL_SHIFT_MIN = 0.12    # phase-correlation peak below which the scene's shift is unknown (no evidence then)`
- `CTL_SIDE = 256          # long side (px) of the controller's view of the game area; coordinates are on the 0-999 grid`
- `CTL_SLOW_S = 0.12       # a call taking longer than this is a failure`
- `CTL_SRC_MAX = 3000      # longest controller source accepted (characters, without comment lines)`
- `CTL_STATIC_S = 5.0      # pixels unchanged this long are static (HUD text, labels, walls): blob.static`
- `CTL_STILL = 8           # calls (0.2 s each) without a changed pixel in the game area before handing back`
- `CTL_STILL_PX = 4        # fewer changed pixels (|diff| > CTL_TOL) than this between two calls = no change`
- `CTL_TOL = 30            # default colour tolerance (largest |difference| over R, G, B)`
- `CTL_TRACE = 50          # recent calls summarised for the coach (what each query found, what was sent)`
- `CTL_TRACK_R = 120       # largest move (0-999 grid) of one object between two observations that is still tracked`
- `DREX_IMAGE_SIDE = 448          # for the short list. Measured on the RTX Pro 6000 (kernel gga-drex-latency v2, bf16,`
- `FLASH_MODEL_DIR = _find_dir('/kaggle/input/models/dfranzen/intel-qwen3.8-flash-next-w4a16-autoround/transformers/default/1',`
- `FULL_COMMIT = False   # True: start the model server in the commit run too (a full smoke test)`
- `GRID = (96, 60)                # the frame is reduced to this many cells`
- `GRID_OVERLAY = True      # faint 0-999 axis grid drawn on the screenshot (axis-grid grounding scaffold)`
- `MAX_PROGRAM_MS = 5000`
- `MODEL_AGENT = QwenAgent   # any agent with step(obs, tools), last_action, thought_s`
- `SERVED_MODEL_NAME = 'flashnext'`
- `SERVED_MODEL_PORT = 8001`
- `SGLANG = f"{VENV}/bin/sglang"`
- `STARTER_GRID = 15, 13`
- `STARTER_IMAGE_SIDE = 768       # the host starter's frame size, for the 255-option arm`
- `START_CLICK_GRID = [(x, y) for x in (50, 30, 70) for y in range(20, 93, 6)]`
- `TURN_SETTLE_MAX_S = 4.0   # screen (3 grid points) or this much longer, before asking the coach again`
- `TURN_SETTLE_S = 1.2       # turns mode: after the coach's move has played, wait this long, then for a still`

### #4 dosjannazirbayev/notebook47bfca4f36 — score 0.401
- (no constants extracted — see raw notebook)
- pull_errors: `['CLI pull rc=1: 429 Client Error: Too Many Requests for url: https://api.kaggle.com/v1/kernels.KernelsApiService/GetKernel\n\nYou have been rate limited. Wait a little while before retrying.\n', 'API pull JSON: b\'{"metadata":{"languageNullable":"python","kernelTypeNullable":"notebook","isPrivateNu`

### #5 flexonafft/qwen-you-have-10-minutes-gga — score 0.392
- (no constants extracted — see raw notebook)
- pull_errors: `['CLI pull rc=1: 429 Client Error: Too Many Requests for url: https://api.kaggle.com/v1/kernels.KernelsApiService/GetKernel\n\nYou have been rate limited. Wait a little while before retrying.\n', 'API pull JSON: b\'{"metadata":{"languageNullable":"python","kernelTypeNullable":"notebook","isPrivateNu`

### #6 kindasomethin/gga-0-388-stateful-thinking-coach-fast-actor — score 0.388
- (no constants extracted — see raw notebook)
- pull_errors: `['CLI pull rc=1: 429 Client Error: Too Many Requests for url: https://api.kaggle.com/v1/kernels.KernelsApiService/GetKernel\n\nYou have been rate limited. Wait a little while before retrying.\n', 'API pull JSON: b\'{"metadata":{"languageNullable":"python","kernelTypeNullable":"notebook","isPrivateNu`

### #7 goodpjw2008/gga-coach-agent-fixes-noise-a-b-lb-0-388 — score 0.388
- `BACKGROUND_COACH = BackgroundCoach(FlashNextBackend(FLASH_URL, SERVED_MODEL_NAME))`
- `COACH_STALE_S = 75.0   # coach replies older than this (game time since the request started) are dropped`
- `COACH_STATS = {'calls': 0, 'fallbacks': 0, 'think_chars': 0, 'seconds': 0.0}`
- `COACH_THINK = 2000   # tokens of coach reasoning per call (0: thinking off)`
- `COMMIT_MAX_S = 1.5       # the timed part of a program (taps, clicks, waits, timed holds) runs to its end, up to this`
- `CROP = True              # send the model only the game area when the page around it is a flat colour`
- `CROP_MARGIN = 0.03       # margin kept around the game area, share of each frame side`
- `CROP_MIN_CUT = 0.15      # crop only when that removes at least this share of the frame`
- `CROP_MIN_SIDE = 0.2      # ... and the game area is at least this share of each frame side`
- `CROP_TOL = 20            # colour distance (max over RGB, 0-255) still counted as the page colour`
- `CTL_CELL = 4            # blobs: pixels within one 4 px cell of each other belong to one blob`
- `CTL_COACH = "\nFast real-time games (shooters, dodging, racing / steering, paddle and ball, runners, flyers): your replies come every few seconds and the player's every hal`
- `CTL_MAX_ERR = 3         # consecutive failing calls before the controller is dropped`
- `CTL_MAX_LINES = 20000   # lines of controller code one call may execute`
- `CTL_MAX_S = 75.0        # a controller runs at most this long (game time) without the coach renewing it`
- `CTL_ME_EV = 3           # ... over which the movement keys changed at least this many times`
- `CTL_ME_N = 10           # unambiguous observations of an object before it can be called the player`
- `CTL_ME_R = 0.75         # correlation of its motion (relative to the scene) with the movement keys`
- `CTL_PLAN_EVERY_S = 6.0   # coach period while a controller plays`
- `CTL_RESEND_S = 1.0      # an unchanged command is re-sent after this long (open-ended holds last 1.6 s)`
- `CTL_SHIFT_MIN = 0.12    # phase-correlation peak below which the scene's shift is unknown (no evidence then)`
- `CTL_SIDE = 256          # long side (px) of the controller's view of the game area; coordinates are on the 0-999 grid`
- `CTL_SLOW_S = 0.12       # a call taking longer than this is a failure`
- `CTL_SRC_MAX = 3000      # longest controller source accepted (characters, without comment lines)`
- `CTL_STATIC_S = 5.0      # pixels unchanged this long are static (HUD text, labels, walls): blob.static`
- `CTL_STILL = 8           # calls (0.2 s each) without a changed pixel in the game area before handing back`
- `CTL_STILL_PX = 4        # fewer changed pixels (|diff| > CTL_TOL) than this between two calls = no change`
- `CTL_TOL = 30            # default colour tolerance (largest |difference| over R, G, B)`
- `CTL_TRACE = 50          # recent calls summarised for the coach (what each query found, what was sent)`
- `CTL_TRACK_R = 120       # largest move (0-999 grid) of one object between two observations that is still tracked`
- `DREX_IMAGE_SIDE = 448          # for the short list. Measured on the RTX Pro 6000 (kernel gga-drex-latency v2, bf16,`
- `FLASH_MODEL_DIR = _find_dir('/kaggle/input/models/dfranzen/intel-qwen3.8-flash-next-w4a16-autoround/transformers/default/1',`
- `FULL_COMMIT = False   # True: start the model server in the commit run too (a full smoke test)`
- `GRID = (96, 60)                # the frame is reduced to this many cells`
- `GRID_OVERLAY = True      # faint 0-999 axis grid drawn on the screenshot (axis-grid grounding scaffold)`
- `MAX_PROGRAM_MS = 5000`
- `MODEL_AGENT = QwenAgent   # any agent with step(obs, tools), last_action, thought_s`
- `OURS_CTL_QUIET = True`
- `OURS_CTL_RESUME = True`
- `SERVED_MODEL_NAME = 'flashnext'`
- `SERVED_MODEL_PORT = 8001`
- `SGLANG = f"{VENV}/bin/sglang"`
- `STARTER_GRID = 15, 13`
- `STARTER_IMAGE_SIDE = 768       # the host starter's frame size, for the 255-option arm`
- `START_CLICK_GRID = [(x, y) for x in (50, 30, 70) for y in range(20, 93, 6)]`
- `TURN_SETTLE_MAX_S = 3.0   # screen (3 grid points) or this much longer, before asking the coach again`
- `TURN_SETTLE_S = 0.8       # turns mode: after the coach's move has played, wait this long, then for a still`

### #8 ozertuu/gga-sglang-cache-builder — score 0.387
- (no constants extracted — see raw notebook)
- pull_errors: `['CLI pull rc=1: 429 Client Error: Too Many Requests for url: https://api.kaggle.com/v1/kernels.KernelsApiService/GetKernel\n\nYou have been rate limited. Wait a little while before retrying.\n', 'API pull JSON: b\'{"metadata":{"languageNullable":"python","kernelTypeNullable":"notebook","isPrivateNu`

### #9 areebbb/gga-0-387-when-should-an-agent-ignore-its-coach — score 0.387
- `BACKGROUND_COACH = BackgroundCoach(FlashNextBackend(FLASH_URL, SERVED_MODEL_NAME))`
- `COACH_STALE_S = 75.0   # coach replies older than this (game time since the request started) are dropped`
- `COACH_STATS = {'calls': 0, 'fallbacks': 0, 'think_chars': 0, 'seconds': 0.0}`
- `COACH_THINK = 2000   # tokens of coach reasoning per call (0: thinking off)`
- `COMMIT_MAX_S = 1.5       # the timed part of a program (taps, clicks, waits, timed holds) runs to its end, up to this`
- `CROP = True              # send the model only the game area when the page around it is a flat colour`
- `CROP_MARGIN = 0.03       # margin kept around the game area, share of each frame side`
- `CROP_MIN_CUT = 0.15      # crop only when that removes at least this share of the frame`
- `CROP_MIN_SIDE = 0.2      # ... and the game area is at least this share of each frame side`
- `CROP_TOL = 20            # colour distance (max over RGB, 0-255) still counted as the page colour`
- `CTL_CELL = 4            # blobs: pixels within one 4 px cell of each other belong to one blob`
- `CTL_COACH = "\nFast real-time games (shooters, dodging, racing / steering, paddle and ball, runners, flyers): your replies come every few seconds and the player's every hal`
- `CTL_MAX_ERR = 3         # consecutive failing calls before the controller is dropped`
- `CTL_MAX_LINES = 20000   # lines of controller code one call may execute`
- `CTL_MAX_S = 75.0        # a controller runs at most this long (game time) without the coach renewing it`
- `CTL_ME_EV = 3           # ... over which the movement keys changed at least this many times`
- `CTL_ME_N = 10           # unambiguous observations of an object before it can be called the player`
- `CTL_ME_R = 0.75         # correlation of its motion (relative to the scene) with the movement keys`
- `CTL_PLAN_EVERY_S = 6.0   # coach period while a controller plays`
- `CTL_RESEND_S = 1.0      # an unchanged command is re-sent after this long (open-ended holds last 1.6 s)`
- `CTL_SHIFT_MIN = 0.12    # phase-correlation peak below which the scene's shift is unknown (no evidence then)`
- `CTL_SIDE = 256          # long side (px) of the controller's view of the game area; coordinates are on the 0-999 grid`
- `CTL_SLOW_S = 0.12       # a call taking longer than this is a failure`
- `CTL_SRC_MAX = 3000      # longest controller source accepted (characters, without comment lines)`
- `CTL_STATIC_S = 5.0      # pixels unchanged this long are static (HUD text, labels, walls): blob.static`
- `CTL_STILL = 8           # calls (0.2 s each) without a changed pixel in the game area before handing back`
- `CTL_STILL_PX = 4        # fewer changed pixels (|diff| > CTL_TOL) than this between two calls = no change`
- `CTL_TOL = 30            # default colour tolerance (largest |difference| over R, G, B)`
- `CTL_TRACE = 50          # recent calls summarised for the coach (what each query found, what was sent)`
- `CTL_TRACK_R = 120       # largest move (0-999 grid) of one object between two observations that is still tracked`
- `DREX_IMAGE_SIDE = 448          # for the short list. Measured on the RTX Pro 6000 (kernel gga-drex-latency v2, bf16,`
- `FLASH_MODEL_DIR = _find_dir('/kaggle/input/models/dfranzen/intel-qwen3.8-flash-next-w4a16-autoround/transformers/default/1',`
- `FULL_COMMIT = True   # True: start the model server in the commit run too (a full smoke test)`
- `GRID = (96, 60)                # the frame is reduced to this many cells`
- `GRID_OVERLAY = True      # faint 0-999 axis grid drawn on the screenshot (axis-grid grounding scaffold)`
- `MAX_PROGRAM_MS = 5000`
- `MODEL_AGENT = QwenAgent   # any agent with step(obs, tools), last_action, thought_s`
- `SERVED_MODEL_NAME = 'flashnext'`
- `SERVED_MODEL_PORT = 8001`
- `SGLANG = f"{VENV}/bin/sglang"`
- `STARTER_GRID = 15, 13`
- `STARTER_IMAGE_SIDE = 768       # the host starter's frame size, for the 255-option arm`
- `START_CLICK_GRID = [(x, y) for x in (50, 30, 70) for y in range(20, 93, 6)]`
- `TURN_SETTLE_MAX_S = 3.0   # screen (3 grid points) or this much longer, before asking the coach again`
- `TURN_SETTLE_S = 0.8       # turns mode: after the coach's move has played, wait this long, then for a still`

### #10 dennis6886/gga-agent-qwen-actor-and-background-coach — score 0.386
- `BACKGROUND_COACH = BackgroundCoach(FlashNextBackend(FLASH_URL, SERVED_MODEL_NAME))`
- `COACH_STALE_S = 75.0   # coach replies older than this (game time since the request started) are dropped`
- `COACH_STATS = {'calls': 0, 'fallbacks': 0, 'think_chars': 0, 'seconds': 0.0}`
- `COACH_THINK = 2000   # tokens of coach reasoning per call (0: thinking off)`
- `COMMIT_MAX_S = 1.5       # the timed part of a program (taps, clicks, waits, timed holds) runs to its end, up to this`
- `CROP = True              # send the model only the game area when the page around it is a flat colour`
- `CROP_MARGIN = 0.03       # margin kept around the game area, share of each frame side`
- `CROP_MIN_CUT = 0.15      # crop only when that removes at least this share of the frame`
- `CROP_MIN_SIDE = 0.2      # ... and the game area is at least this share of each frame side`
- `CROP_TOL = 20            # colour distance (max over RGB, 0-255) still counted as the page colour`
- `CTL_CELL = 4            # blobs: pixels within one 4 px cell of each other belong to one blob`
- `CTL_COACH = "\nFast real-time games (shooters, dodging, racing / steering, paddle and ball, runners, flyers): your replies come every few seconds and the player's every hal`
- `CTL_MAX_ERR = 3         # consecutive failing calls before the controller is dropped`
- `CTL_MAX_LINES = 20000   # lines of controller code one call may execute`
- `CTL_MAX_S = 75.0        # a controller runs at most this long (game time) without the coach renewing it`
- `CTL_ME_EV = 3           # ... over which the movement keys changed at least this many times`
- `CTL_ME_N = 10           # unambiguous observations of an object before it can be called the player`
- `CTL_ME_R = 0.75         # correlation of its motion (relative to the scene) with the movement keys`
- `CTL_PLAN_EVERY_S = 6.0   # coach period while a controller plays`
- `CTL_RESEND_S = 1.0      # an unchanged command is re-sent after this long (open-ended holds last 1.6 s)`
- `CTL_SHIFT_MIN = 0.12    # phase-correlation peak below which the scene's shift is unknown (no evidence then)`
- `CTL_SIDE = 256          # long side (px) of the controller's view of the game area; coordinates are on the 0-999 grid`
- `CTL_SLOW_S = 0.12       # a call taking longer than this is a failure`
- `CTL_SRC_MAX = 3000      # longest controller source accepted (characters, without comment lines)`
- `CTL_STATIC_S = 5.0      # pixels unchanged this long are static (HUD text, labels, walls): blob.static`
- `CTL_STILL = 8           # calls (0.2 s each) without a changed pixel in the game area before handing back`
- `CTL_STILL_PX = 4        # fewer changed pixels (|diff| > CTL_TOL) than this between two calls = no change`
- `CTL_TOL = 30            # default colour tolerance (largest |difference| over R, G, B)`
- `CTL_TRACE = 50          # recent calls summarised for the coach (what each query found, what was sent)`
- `CTL_TRACK_R = 120       # largest move (0-999 grid) of one object between two observations that is still tracked`
- `DREX_IMAGE_SIDE = 448          # for the short list. Measured on the RTX Pro 6000 (kernel gga-drex-latency v2, bf16,`
- `FLASH_MODEL_DIR = _find_dir('/kaggle/input/models/dfranzen/intel-qwen3.8-flash-next-w4a16-autoround/transformers/default/1',`
- `FULL_COMMIT = True   # True: start the model server in the commit run too (a full smoke test)`
- `GRID = (96, 60)                # the frame is reduced to this many cells`
- `GRID_OVERLAY = True      # faint 0-999 axis grid drawn on the screenshot (axis-grid grounding scaffold)`
- `MAX_PROGRAM_MS = 5000`
- `MODEL_AGENT = QwenAgent   # any agent with step(obs, tools), last_action, thought_s`
- `SERVED_MODEL_NAME = 'flashnext'`
- `SERVED_MODEL_PORT = 8001`
- `SGLANG = f"{VENV}/bin/sglang"`
- `STARTER_GRID = 15, 13`
- `STARTER_IMAGE_SIDE = 768       # the host starter's frame size, for the 255-option arm`
- `START_CLICK_GRID = [(x, y) for x in (50, 30, 70) for y in range(20, 93, 6)]`
- `TURN_SETTLE_MAX_S = 3.0   # screen (3 grid points) or this much longer, before asking the coach again`
- `TURN_SETTLE_S = 0.8       # turns mode: after the coach's move has played, wait this long, then for a still`

## Verified patterns (all top-10 share one lineage)
- Qwen3.8-Flash-Next (W4A16 AutoRound + MTP drafter) via SGLang.
- Stateful background thinking coach + fast 1-image actor.
- Program-commit window (~1.5 s) + game-area crop + turn-mode guards.
- Python closed-loop controller (`ctl`) acting every ~0.2 s between model replies.
- Sample games near cap: hidden-game generalisation decides private LB.
- Target >0.588 needs generalisation gains, not sample overfit.
- Deltas to verify per version: coach cadence/context, actor slot, commit window,
  turn settle, controller features, crop/HUD routing, sample-game solvers.
