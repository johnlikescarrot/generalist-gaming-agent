# dosjannazirbayev/notebook47bfca4f36

notebook47bfca4f36

- url: https://www.kaggle.com/code/dosjannazirbayev/notebook47bfca4f36
- author: dosjan nazirbayev  votes: 28

## Inputs

- : agent.cpython-313.pyc (None)
- : agent.py (None)
- : first-controller-input.jpg (None)
- : first-model-input.jpg (None)
- : game-trace.json (None)
- : o1_actions.cpython-313.pyc (None)
- : o1_agent.cpython-313.pyc (None)
- : o1_perception.cpython-313.pyc (None)
- : o1_actions.py (None)
- : o1_agent.py (None)
- : o1_perception.py (None)
- : o1_pickers.py (None)
- : scripted_agent.py (None)
- : serve.log (None)
- : __init__.py (None)
- : __init__.cpython-313.pyc (None)
- : dispatch.cpython-313.pyc (None)
- : off_line.cpython-313.pyc (None)
- : asteroid_capitalist.py (None)
- : blarglike.py (None)
- : cavebots.py (None)
- : dispatch.py (None)
- : generic.py (None)
- : off_line.py (None)
- : submission.parquet (None)


## [Source] kernel-metadata.json  (898 bytes)

```
{
  "id": "dosjannazirbayev/notebook47bfca4f36",
  "id_no": 149013064,
  "title": "notebook47bfca4f36",
  "code_file": "notebook47bfca4f36.ipynb",
  "language": "python",
  "kernel_type": "notebook",
  "is_private": false,
  "enable_gpu": true,
  "enable_tpu": false,
  "enable_internet": false,
  "keywords": [
    "gpu"
  ],
  "dataset_sources": [
    "dfranzen/pennyroyal-v253",
    "carsonrodrigues/py312-portable"
  ],
  "kernel_sources": [
    "ozertuu/gga-sglang-cache-builder"
  ],
  "competition_sources": [
    "generalist-gaming-agent"
  ],
  "model_sources": [
    "dfranzen/albucino-qwen3-8-flash-next-drafter/Transformers/default/1",
    "dfranzen/intel-qwen3.8-flash-next-w4a16-autoround/Transformers/default/1"
  ],
  "docker_image": "gcr.io/kaggle-private-byod/python@sha256:fc720c15545eb096a510e1f085b17fc118387a007599424d953a4f327b71cacf",
  "machine_shape": "NvidiaRtxPro6000"
}
```


## [Source] notebook47bfca4f36.ipynb  (362734 bytes)

```
{"metadata":{"kernelspec":{"display_name":"Python 3","language":"python","name":"python3"},"language_info":{"codemirror_mode":{"name":"ipython","version":3},"file_extension":".py","mimetype":"text/x-python","name":"python","nbconvert_exporter":"python","pygments_lexer":"ipython3","version":"3.13.16"},"kaggle":{"accelerator":"nvidiaRtxPro6000","dataSources":[{"sourceType":"competition","sourceId":165501},{"sourceType":"datasetVersion","sourceId":20134793},{"sourceType":"modelInstanceVersion","sourceId":1007009},{"sourceType":"modelInstanceVersion","sourceId":1007514}],"dockerImageVersionId":31499,"isInternetEnabled":false,"language":"python","sourceType":"notebook","isGpuEnabled":false},"papermill":{"default_parameters":{},"duration":545.799897,"end_time":"2026-11-27T10:56:15.541564+00:00","environment_variables":{},"exception":null,"input_path":"__notebook__.ipynb","output_path":"__notebook__.ipynb","parameters":{},"start_time":"2026-11-27T10:47:09.741667+00:00","version":"2.7.0"}},"nbformat_minor":4,"nbformat":4,"cells":[{"cell_type":"markdown","metadata":{},"source":"# GGA v34 (PRIVATE): Verified Multi-Genre Upgrade on v32 (0.401) Backbone\n\nBuilt from 11-genre A/B trace analysis of v32 vs v33:\n- **Coach Thinking (`V34_ADAPTIVE_THINK`, `V34_COACH_CACHE_FB`)**: Keeps `COACH_THINK=2000` / `PLAN_MAX_TOKENS=1000` (eliminating 32s blowups), uses `COACH_THINK_FAST=1300` on ALL `MODE: turns` moves after turn 1 (even before first score) and healthy controller checks, plus fast structured fallback.\n- **Controller v2 + Phase 2 Skills (`V34_CTL_V2`)**: Bulletproof `def control(s):` extraction even when `CODE:` prefix is omitted; fast `ctl_motion_mask`; moving-color palette; 3-frame pre-flight `trial()` with safe rollback; `s.color`, `s.vel`, `s.lead`, `s.box`, `s.row_x`, `s.grid`, `s.bfs`, **`s.dodge`**, **`s.steer`**, **`s.rot_steer`**; no-stutter continuous-hold rule.\n- **Turn Mode v3 (`V34_TURNS_V3`)**: Fast settle (`0.6s`/`2.5s`, 2 still ticks), half-token `NOW+CHANGES` images, safe keyboard turns (guarding 2048 live), animation-safe 210ms tap spacing for turn-mode multi-taps, 1-shot rule for physics/golf/card turns, and hard live bailout.\n- **Native Drag Fix (`V34_DRAG_FIX`)**: Fixes GGA `drag(x, y, x2, y2)` contract + commit window + `scroll(dy=0)` guard.\n- **Menu Hijack Fix (`V34_FAST_START`) + `on_reload` Fix**: Hard cap on `StartStepAgent` (never hijacks live gameplay after 10s when not a menu; max 2 repeat tries on `self.worked`; max 5 initial tries; static opening check).\n- **Strict Score Parser & Cycle Detector (`V34_SCORE_STAGNATION`, `V34_CYCLE_LOOP`)**: Ignores `Hole 1 of 10` / `P6/6` / `Floor: 300`, prioritizes real score keywords, disables false stagnation in active turns mode, and detects period-2/3 screen+command cycles.\n"},{"id":"b1ef67ce","cell_type":"markdown","source":"> **v10 Update (0.360 Stack + Fast SM120 Cache):** Incorporates the verified **0.360** v2 stack ([kozykappa/lb-0-327-generalist-gaming-agent](https://www.kaggle.com/code/kozykappa/lb-0-327-generalist-gaming-agent): game-area crop, 1.5s program commit window, off-by-one input attribution fix, `ACT_SECONDS=0.25`) combined with our public prebuilt SGLang + SM120 cache (`ozertuu/gga-sglang-cache-builder`) for ~6.5 min startup.\n\n# GGA: Qwen3.8-Flash-Next stack, v2 (game-area crop, program commit, correct input feedback)\n\nBuilt on the 0.339 public notebook (credits below); the sample-game solvers, the start step, the model server and\nthe background coach are unchanged. The sample games already score near the cap, so every change targets the\nhidden games, which are also the whole private leaderboard.\n\n| Change | Why |\n|---|---|\n| **Input feedback credited to the right command** | A reply takes effect at the next observation's grid point, so the screen change seen there was caused by the *previous* program. The old agent credited it to the command it had just sent: the \"screen change\" log, the \"these inputs did nothing\" warnings and the loop detector were all one reply off. |\n| **Programs finish their timed part** (up to 1.5 s) | Replies come every ~0.4 s and each one replaced the running program, so anything the model planned after ~0.4 s (\"move, then jump\", \"click, then buy\") never ran. Now the agent replies `skip` while the timed part runs and asks the model again just before it ends; an open-ended final hold still gets replaced at once. A big screen change (game over, new level) cuts the wait. |\n| **Game-area crop** | Many jam games draw a fixed-size canvas in the middle of a flat-coloured page (3 of the 4 sample games do). The model now sees just the game area, at native size or enlarged (up to 3x), instead of a shrunken copy inside the page, with fewer image tokens. Its 0-999 coordinates are mapped back onto that area. Off when the page around the game is not one flat colour. |\n| **Prompt facts** | Programs run to their end; in grid / turn-based games one tap is one move (a held key moves once). |\n| Actor slot 0.45 → 0.25 s, failed/empty reply repeats the last program that moved the screen, actor timeout 15 s, coach every 15 s | from the previous version (0.327) |\n\nInputs: competition data, `dfranzen/pennyroyal-v253`, `dfranzen/intel-qwen3.8-flash-next-w4a16-autoround`, `dfranzen/albucino-qwen3-8-flash-next-drafter`. RTX Pro 6000, internet off. No Gemma.\n\n---\n\n# GGA 0.326: a start step, Qwen3.8-Flash-Next with a background coach, sample-game solvers, and what we measured\n\nThis version scored **0.326** on the public board (our submission 58885568, 2026-11-25).\nEarlier versions of this notebook: 0.138 and 0.142 (Gemma 4 31B + our start step), 0.317 (the same + the sample-game solvers).\n\nEach game goes to exactly one agent:\n- the four sample games: **Tong Hui Kang's scripted pixel solvers** ([GGA Public Solver](https://www.kaggle.com/code/huikang/gga-public-solver), copied unchanged), picked by `obs.info[\"game_id\"]` or the brief;\n- every other game: **our start step** (pixel perception + the inputs the brief names, until the game leaves its opening screen) in front of the **QwenFN agent** by parthenos ([GGA: QwenFN agent](https://www.kaggle.com/code/nihilisticneuralnet/gga-qwenfn-agent)), with **lightningv08's background coach** ([0.294 | Qwen3.8-Flash-Next 125B + Background Coach](https://www.kaggle.com/code/lightningv08/0-294-qwen3-8-flash-next-125b-background-coach)): the planner runs on a background thread, one request at a time, and replies older than 12 s of game time are dropped.\nThe model slot is one line (`MODEL_AGENT = QwenAgent`): any class with `step(obs, tools)`, `last_action` and `thought_s` fits.\n\n**Read this before copying it:** the public board's 16 games include the 4 sample games; the private board (the final rank) has none of them.\nThe solvers lift only the public board and are worth nothing on the final rank.\nBoard reads of the same code differ by about 0.01 (0.314-0.325 for one stack, 0.138-0.145 for another), so 0.326 vs 0.318 (the same stack without the coach) is not yet a measured gain.\n\n## Measured (2026-11-25)\n\n| Change | Result |\n|---|---|\n| Gemma 4 31B + start step, rerun | board 0.138, 0.142 |\n| + Tong Hui Kang's sample-game solvers | board 0.317 |\n| Start step + QwenFN + solvers | board 0.318 (huikang's QwenFN + solvers without the start step: 0.314-0.325) |\n| + lightningv08's background coach (this version) | board **0.326** |\n| Start step on vs off, small Gemma (e4b) locally, 11 jam games, 2 min, 2 repeats | +0.18 capped mean (0.604 / 0.610 vs 0.365 / 0.496): the start step does work on games other than the sample games |\n| RULES examples with X, Y instead of 500, 500 | board 0.097: null (a local small-Gemma test had said +0.14) |\n| A perfect scripted off_line player with every action delayed after its frame | local 0.825 at 0 s, 0.259 at 0.4 s, 0.118 at 1.25 s: on real-time games reply latency costs most of the score |\n| A smaller model for speed (Gemma 4 26B-A4B, 0.46 s vs 0.87 s per reply) | board 0.036 vs 0.091 for the 31B: faster is not better |\n| Reading the score from a crop the model points at | local 54% exact vs 62% on the full frame: null |\n| A restart handler that learns game-over screens and replays the start input | local 0.547 vs 0.547 (6 seeds, 7 games): null |\n| A \"think mode\" when the game waits for input | detector fails: 37% of real-time games classed as waiting |\n| A learned \"game not running\" classifier from cheap frame features (52 games, leave-one-game-out) | 0.785 accuracy vs 0.739 for \"always playing\": fails the 90% bar |\n| Re-aiming the model's click target on the newest frame (1.25 s reply delay) | local 0.156 vs 0.177 without it: null |\n\nIt is a complete agent: save a version, then submit it.\n","metadata":{"papermill":{"duration":0.002864,"end_time":"2026-11-27T10:47:11.276955+00:00","exception":false,"start_time":"2026-11-27T10:47:11.274091+00:00","status":"completed"},"tags":[]}},{"id":"dafc5a1d","cell_type":"markdown","source":"# GGA: start step + any model agent + scripted sample-game solvers\n\nEach game goes to exactly one agent.\nThe four sample games go to Tong Hui Kang's scripted pixel solvers ([GGA Public Solver](https://www.kaggle.com/code/huikang/gga-public-solver)).\nEvery other game goes to our start step (it clicks through title screens in code), then to the model agent in `MODEL_AGENT`.\nThe model agent here is nihilisticneuralnet's QwenFN planner/actor ([GGA: QwenFN agent](https://www.kaggle.com/code/nihilisticneuralnet/gga-qwenfn-agent)) on dfranzen's Qwen3.8-Flash-Next serving stack, unchanged.\n","metadata":{"papermill":{"duration":0.00237,"end_time":"2026-11-27T10:47:11.281829+00:00","exception":false,"start_time":"2026-11-27T10:47:11.279459+00:00","status":"completed"},"tags":[]}},{"id":"819659ec","cell_type":"markdown","source":"## Credit: the general agent\n\nThe general agent for the hidden games, and the cells that set it up, serve it, play a sample game and submit, are\nfrom **[GGA: QwenFN agent](https://www.kaggle.com/code/nihilisticneuralnet/gga-qwenfn-agent?scriptVersionId=373376666)** by **nihilisticneuralnet** (Version 4), used unchanged apart from a source\ncomment at the top of each cell and the play cell driving the base agent directly. That notebook in turn reuses\ndfranzen's Qwen3.8-Flash-Next serving stack from the ARC-AGI-3 milestone-2 solution (built on Tufa Labs' Duck\nharness). The scripted solvers for the four sample games and the routing agent are this notebook's own.","metadata":{"papermill":{"duration":0.002331,"end_time":"2026-11-27T10:47:11.286563+00:00","exception":false,"start_time":"2026-11-27T10:47:11.284232+00:00","status":"completed"},"tags":[]}},{"id":"8466daee","cell_type":"markdown","source":"# GGA: Qwen3.8-Flash-Next planner/actor agent\n\nPlanner/actor agent served by **Qwen3.8-Flash-Next** (125B MoE, 6B active) through the Pennyroyal SGLang fork\n(v2.5.3) with the albucino MTP drafter. This is the stack from dfranzen's ARC-AGI-3 milestone-2 solution (built\non Tufa Labs' Duck harness); its install and launch code is reused unchanged except for sizing and the interpreter.\n\n**Startup:** the server installs and loads in the background while Chromium installs. The serve cell waits for it\nuntil 12.5 min after notebook start, then serves regardless (limit: 15 min); until the model answers, the agent\nplays cheap scripted probes. If the server dies mid-run it is relaunched (up to twice). Log: `/kaggle/working/serve.log`.\n","metadata":{"papermill":{"duration":0.002336,"end_time":"2026-11-27T10:47:11.291296+00:00","exception":false,"start_time":"2026-11-27T10:47:11.28896+00:00","status":"completed"},"tags":[]}},{"id":"0b58a044","cell_type":"markdown","source":"## 1. Config and common setup","metadata":{"papermill":{"duration":0.071654,"end_time":"2026-11-27T10:47:11.36534+00:00","exception":false,"start_time":"2026-11-27T10:47:11.293686+00:00","status":"completed"},"tags":[]}},{"id":"ffaaf1bb","cell_type":"code","source":"# From GGA: QwenFN agent by nihilisticneuralnet (Version 4): https://www.kaggle.com/code/nihilisticneuralnet/gga-qwenfn-agent?scriptVersionId=373376666\n# 1. Config + common setup (GGA kit, Chromium, Xvfb). Nothing here touches the GPU.\nimport os, sys, time\nNOTEBOOK_START_TIME = time.time()\nos.environ.setdefault('PYTHONHASHSEED', '0')\nos.environ.setdefault('TOKENIZERS_PARALLELISM', 'false')\n\nimport contextlib, io, json, random, subprocess, threading, warnings\nfrom pathlib import Path\n\nRERUN = os.getenv('KAGGLE_IS_COMPETITION_RERUN', '').strip().lower() in {'1', 'true'}\nFULL_COMMIT = True    # True: start the model server in the commit run too (full GPU smoke test; set False to save GPU quota)\nWORKING_DIR = Path('/kaggle/working')\nWORKING_DIR.mkdir(parents=True, exist_ok=True)\n\n# ---- startup budget (seconds from notebook start) -------------------------------------------------------\nSERVE_AT_S = 13.0 * 60              # start the GGA server by then, ready or not (hard limit is 15 min)\n\n# ---- inputs: the ARC-AGI-3 milestone-2 notebook's paths first, then a search by name --------------------\nroot = Path('/kaggle/input')\n\n\ndef _find_dir(preferred, *patterns):\n    if preferred and Path(preferred).is_dir():\n        return Path(preferred)\n    for pat in patterns:\n        hits = sorted({p.parent for p in root.rglob(pat)})\n        if hits:\n            return hits[0]\n    return None\n\n\nWHEELHOUSE_DIR = _find_dir('/kaggle/input/datasets/dfranzen/pennyroyal-v253')\nif WHEELHOUSE_DIR is None:   # any attached dataset whose path mentions pennyroyal and that holds a requirements.lock\n    WHEELHOUSE_DIR = next((p for p in sorted(root.glob('**/*pennyroyal*'))\n                           if p.is_dir() and any(p.rglob('requirements.lock'))), None)\nFLASH_MODEL_DIR = _find_dir('/kaggle/input/models/dfranzen/intel-qwen3.8-flash-next-w4a16-autoround/transformers/default/1',\n                            '*flash-next-w4a16*/**/model.safetensors.index.json')\nFLASH_DRAFT_DIR = _find_dir('/kaggle/input/models/dfranzen/albucino-qwen3-8-flash-next-drafter/transformers/default/1',\n                            '*flash-next-drafter*/**/model.safetensors.index.json')\nSERVED_MODEL_NAME = 'flashnext'\nSERVED_MODEL_PORT = 8001\nFLASH_URL = f'http://127.0.0.1:{SERVED_MODEL_PORT}'\n\nharness = next(root.rglob('gga/protocol.py')).parents[1]\nkit = next(root.rglob('kit/wheels')).parent\nprint(f'rerun={RERUN}\\nwheelhouse={WHEELHOUSE_DIR}\\nflash={FLASH_MODEL_DIR}\\ndraft={FLASH_DRAFT_DIR}')\nif not (WHEELHOUSE_DIR and FLASH_MODEL_DIR):\n    raise RuntimeError('Attach dfranzen/pennyroyal-v253 and dfranzen/intel-qwen3.8-flash-next-w4a16-autoround')\nif FLASH_DRAFT_DIR is None:\n    print('warning: MTP drafter not attached -> no speculative decoding (slower replies)')\n\n# ---- GGA kit: Chromium (background), Playwright, virtual display ----------------------------------------\nchromium = subprocess.Popen(f'cp -r {kit}/browsers /tmp && chmod -R +x /tmp/browsers'\n                            f' && dpkg -i {kit}/debs/*.deb > /dev/null 2>&1', shell=True)\nsubprocess.run(f'pip install -q --no-index --find-links {kit}/wheels playwright',\n               shell=True, check=True)\nsubprocess.Popen(['Xvfb', ':99', '-screen', '0', '1920x1080x24'], stdout=subprocess.DEVNULL, stderr=subprocess.DEVNULL)\nsys.path.insert(0, str(harness))\nos.environ.update(GGA_ROOT=str(harness), GGA_SEED='0', DISPLAY=':99', PLAYWRIGHT_BROWSERS_PATH='/tmp/browsers')\n\nimport numpy as np\nrandom.seed(0)\nnp.random.seed(0)\nwarnings.filterwarnings('ignore')\nprint(f'common setup done at {time.time() - NOTEBOOK_START_TIME:.0f}s')\n","metadata":{"execution":{"iopub.execute_input":"2026-11-27T10:47:11.371256Z","iopub.status.busy":"2026-11-27T10:47:11.370928Z","iopub.status.idle":"2026-11-27T10:47:14.862793Z","shell.execute_reply":"2026-11-27T10:47:14.862563Z"},"papermill":{"duration":3.495437,"end_time":"2026-11-27T10:47:14.863409+00:00","exception":false,"start_time":"2026-11-27T10:47:11.367972+00:00","status":"completed"},"tags":[]},"outputs":[],"execution_count":null},{"id":"9952dfab","cell_type":"markdown","source":"## 2. Launch Qwen3.8-Flash-Next (SGLang, background)","metadata":{"papermill":{"duration":0.002512,"end_time":"2026-11-27T10:47:14.868858+00:00","exception":false,"start_time":"2026-11-27T10:47:14.866346+00:00","status":"completed"},"tags":[]}},{"id":"d1d43e1a","cell_type":"code","source":"# From GGA: QwenFN agent by nihilisticneuralnet (Version 4): https://www.kaggle.com/code/nihilisticneuralnet/gga-qwenfn-agent?scriptVersionId=373376666\n# 2. Launch Qwen3.8-Flash-Next on SGLang (Pennyroyal v2.5.3 fork) in the background.\n# The Pennyroyal wheelhouse is built for CPython 3.12 (cp312) only, while the current Kaggle image runs 3.13, so the\n# server gets its own Python 3.12 (see find_python312); the notebook itself stays on 3.13 and only talks HTTP.\n# Install / CUDA / draft-view / argument code is taken verbatim from the ARC-AGI-3 milestone-2 solution\n# (dfranzen, built on Tufa Labs' Duck harness); only the sizing changed: this agent sends ONE request at a time\n# with a ~3k-token prompt, so a small context and batch free memory and shorten CUDA-graph capture.\nimport os, sys, glob, time, shutil, subprocess, urllib.request, urllib.error, threading, signal\nimport contextlib, copy, hashlib, json, re, shlex, socket, zipfile\nfrom pathlib import Path\nfrom concurrent.futures import ThreadPoolExecutor\n\nPREFIX = \"/tmp/sgl-intel\"\nLOG = str(Path(WORKING_DIR) / \"serve.log\")\nCFG = dict(\n    CTX=64 * 1024,           # the stateful coach's conversation runs to ~45k tokens (CONVO_BIG)\n    MEMFRAC=0.94,\n    MAXREQ=2,\n    CUDAGRAPH_MAXBS=2,\n    MAMBA_CACHE=16,          # 8 slots per request (the ARC config used 6: 60 for 10)\n    CHUNK=8192,\n    MAX_PREFILL=16384,\n    SPEC=FLASH_DRAFT_DIR is not None,   # MTP drafter: ~2-3x decode speed with greedy decoding\n    FRSPEC=True,\n    AUTOTUNE=True,\n    PREFETCH_CHECKPOINTS=True,\n    DROP_CACHE_AFTER_LOAD=True,\n    LINEAR_BACKEND=\"flashinfer\",\n    KVDTYPE=\"fp8_e4m3\",\n    SSM_DTYPE=\"bfloat16\",\n    MAMBA_RADIX=\"extra_buffer\",\n    GDN_MTP_CACHE_MODE=\"none\",\n    SERVED_NAME=SERVED_MODEL_NAME,\n    SPEC_ACCEPT_SINGLE=1.0,\n    SPEC_ACCEPT_ACC=1.0,\n    SPEC_STEPS=3,\n)\nVENV = f\"{PREFIX}/venv\"\nPYTHON = f\"{VENV}/bin/python\"\nSGLANG = f\"{VENV}/bin/sglang\"\nTOKEN_MAP_SHA = \"becfa41d394b86c26c632bea8f3c6ea64bbb76d7b238d8673c06afae21269f25\"\nTOKENIZER_SHA = \"06b9509352d2af50381ab2247e083b80d32d5c0aba91c272ca9ff729b6a0e523\"\nEXPERT_TARGET = r\"re:^mtp\\.layers\\.0\\.mlp\\.experts\\.[0-9]+\\.(gate_proj|up_proj|down_proj)$\"\nDENSE_IGNORE = r\"re:^(?!mtp\\.layers\\.0\\.mlp\\.experts(?:\\.|$)).*\"\n\n\ndef run(cmd, *, check=True, env=None):\n    cmd = list(map(str, cmd))\n    print(\"$\", shlex.join(cmd))\n    result = subprocess.run(cmd, text=True, capture_output=True, env=env)\n    if result.stdout.strip(): print(result.stdout.strip()[-6000:])\n    if result.stderr.strip() and result.returncode: print(result.stderr.strip()[-6000:])\n    if check and result.returncode:\n        raise RuntimeError(f\"Command failed ({result.returncode}): {shlex.join(cmd)}\")\n    return result\n\n\ndef find_unique(root, name, *, directory=False, required=True):\n    root = Path(root)\n    direct = root if root.name == name else root / name\n    valid = lambda p: p.is_dir() if directory else p.is_file()\n    if valid(direct): return direct\n    hits = sorted(p for p in root.rglob(name) if valid(p))\n    if len(hits) > 1:\n        raise RuntimeError(f\"Multiple {name} matches under {root}; use a more specific directory: {hits}\")\n    if hits: return hits[0]\n    if required: raise FileNotFoundError(f\"{name} not found under {root}\")\n    return None\n\n\ndef sha256(path):\n    h = hashlib.sha256()\n    with Path(path).open(\"rb\") as f:\n        for block in iter(lambda: f.read(8*1024*1024), b\"\"): h.update(block)\n    return h.hexdigest()\n\n\ndef indexed_shards(root):\n    root = Path(root)\n    index = json.loads((root / \"model.safetensors.index.json\").read_text())\n    names = sorted(set(index[\"weight_map\"].values()))\n    if not names: raise RuntimeError(f\"Empty weight index: {root}\")\n    for name in names:\n        rel = Path(name)\n        if rel.is_absolute() or \"..\" in rel.parts:\n            raise RuntimeError(f\"Invalid shard path: {name}\")\n        p = root / rel\n        if not p.is_file() or p.stat().st_size < 8:\n            raise RuntimeError(f\"Missing/empty shard: {p}\")\n    return index, names\n\n\ndef prepare_draft_view(target, source_root, work_root):\n    \"\"\"Adapt metadata only; link original dataset weights without copying them.\"\"\"\n    target, source_root, work_root = map(Path, (target, source_root, work_root))\n    configs = [source_root / \"config.json\"] if (source_root / \"config.json\").is_file() else []\n    configs += sorted(p for p in source_root.rglob(\"config.json\") if p not in configs)\n    candidates = []\n    for path in configs:\n        cfg = json.loads(path.read_text())\n        q = cfg.get(\"quantization_config\", {})\n        if q.get(\"quant_method\") == \"compressed-tensors\" and \"mtp_routed_experts\" in q.get(\"config_groups\", {}):\n            candidates.append((path.parent, cfg))\n    if len(candidates) != 1:\n        raise RuntimeError(f\"Expected one INT4 g32 MTP checkpoint under DRAFT_MODEL_DIR={source_root}; found {len(candidates)}\")\n    source, cfg = candidates[0]\n    index, shards = indexed_shards(source)\n    if not any(k.startswith(\"mtp.layers.0.mlp.experts.\") for k in index[\"weight_map\"]):\n        raise RuntimeError(\"Draft index does not contain the expected MTP experts\")\n    cfg = copy.deepcopy(cfg)\n    q = cfg[\"quantization_config\"]\n    group = q[\"config_groups\"][\"mtp_routed_experts\"]\n    w = group[\"weights\"]\n    if (w[\"num_bits\"], w[\"group_size\"], w[\"symmetric\"]) != (4, 32, True):\n        raise RuntimeError(\"Expected symmetric INT4 group32 draft experts\")\n    if group[\"targets\"] not in ([\"RoutedExperts\"], [EXPERT_TARGET]):\n        raise RuntimeError(f\"Unexpected draft target rules: {group['targets']}\")\n    if q.get(\"ignore\", []) not in ([], [DENSE_IGNORE]):\n        raise RuntimeError(\"Unexpected draft ignore rules\")\n    group[\"targets\"] = [EXPERT_TARGET]\n    q[\"ignore\"] = [DENSE_IGNORE]\n    # Content/path-specific directory makes notebook reruns idempotent without\n    # overwriting an unrelated view. We never modify the read-only datasets.\n    identity = json.dumps({\"source\": str(source.resolve()), \"target\": str(target.resolve()), \"config\": cfg}, sort_keys=True)\n    suffix = hashlib.sha256(identity.encode()).hexdigest()[:16]\n    view = work_root / f\"draft-view-{suffix}\"\n    view.mkdir(parents=True, exist_ok=True)\n    config_path = view / \"config.json\"\n    config_text = json.dumps(cfg, indent=2) + \"\\n\"\n    if config_path.exists() or config_path.is_symlink():\n        if config_path.is_symlink() or config_path.read_text() != config_text:\n            raise RuntimeError(f\"Unexpected existing draft-view config: {config_path}\")\n    else:\n        config_path.write_text(config_text)\n    links = {name: source / name for name in shards}\n    links[\"model.safetensors.index.json\"] = source / \"model.safetensors.index.json\"\n    for name in (\"tokenizer.json\", \"tokenizer_config.json\", \"chat_template.jinja\", \"preprocessor_config.json\", \"generation_config.json\"):\n        if (target / name).is_file(): links[name] = target / name\n    for name, src in links.items():\n        dest = view / name\n        dest.parent.mkdir(parents=True, exist_ok=True)\n        if dest.exists() or dest.is_symlink():\n            if not dest.is_symlink() or dest.resolve() != src.resolve():\n                raise RuntimeError(f\"Unexpected existing draft-view file: {dest}\")\n        else:\n            dest.symlink_to(src.resolve())\n    print(f\"Draft source: {source}\\nSGLang draft view: {view} ({len(shards)} linked weight shards)\")\n    return view\n\n\n\n\ndef precache(*paths, times=1, delay=0, threads=16) -> None:\n    time.sleep(delay)\n    print(f'Precaching: Started...')\n    start_time = time.time()\n\n    CHUNK_SIZE = 32 * 1024 * 1024  # 128 MB\n\n    chunks = []  # list of (path, offset, length)\n    total_size = 0\n    file_count = 0\n\n    def _add_file(i: int, path: str) -> None:\n        nonlocal total_size, file_count\n        size = os.path.getsize(path)\n        total_size += size\n        file_count += 1\n        for offset in range(0, max(size, 1), CHUNK_SIZE):\n            length = min(CHUNK_SIZE, size - offset)\n            chunks.append((i, path, offset, length))\n\n    for i, path in enumerate(paths):\n        try:\n            if os.path.isfile(path):\n                _add_file(i, path)\n                continue\n            for root, _, files in os.walk(path):\n                for file_name in files:\n                    file_path = os.path.join(root, file_name)\n                    if os.path.isfile(file_path):\n                        _add_file(i, file_path)\n        except: pass\n\n    chunks.sort()\n\n    _local = threading.local()\n\n    def _read_chunk(chunk: tuple) -> None:\n        try:\n            buf = _local.buf\n        except AttributeError:\n            _local.buf = buf = bytearray(CHUNK_SIZE)\n        i, path, offset, _ = chunk\n        try:\n            with open(path, 'rb') as f:\n                f.seek(offset)\n                remaining = CHUNK_SIZE\n                for i in range(1024):\n                    n = f.readinto(buf)\n                    if not n:\n                        break\n                    remaining -= n\n                    if remaining <= 0: break\n        except: pass\n\n    with ThreadPoolExecutor(max_workers=threads) as pool:\n        for _ in range(times):\n            list(pool.map(_read_chunk, chunks))\n\n    elapsed = time.time() - start_time\n    print(f'Precaching: loaded {file_count} files ({total_size / 1e9:.2f} GB) in {elapsed:.2f} seconds.\\n')\n\n\n\ndef _py_version(exe):\n    try:\n        out = subprocess.run([exe, \"-c\", \"import sys, sysconfig, os; print(sys.version_info[0], sys.version_info[1], \"\n                              \"int(os.path.isfile(os.path.join(sysconfig.get_paths()['include'], 'Python.h'))))\"],\n                             text=True, capture_output=True, timeout=30).stdout.split()\n        return int(out[0]), int(out[1]), bool(int(out[2]))\n    except Exception:\n        return None\n\n\ndef _usable312(exe):\n    v = _py_version(exe) if exe and os.path.isfile(exe) else None\n    return v is not None and v[:2] == (3, 12) and v[2]   # headers are needed for Triton / JIT kernel builds\n\n\ndef find_python312():\n    \"\"\"A CPython 3.12 with headers: on the image, or a python-build-standalone build attached as an input.\"\"\"\n    cands = [shutil.which(\"python3.12\"), \"/usr/bin/python3.12\", \"/usr/local/bin/python3.12\", \"/opt/conda/bin/python3.12\",\n             *sorted(glob.glob(\"/opt/conda/envs/*/bin/python3.12\")),\n             *sorted(glob.glob(\"/root/.local/share/uv/python/cpython-3.12*/bin/python3.12\")),\n             \"/tmp/py312/python/bin/python3.12\"]\n    for exe in cands:\n        if _usable312(exe):\n            return exe\n    # python-build-standalone (\"cpython-3.12.*-x86_64-unknown-linux-gnu-install_only.tar.gz\"), as a tarball or as the\n    # folder Kaggle unpacks it into. /kaggle/input drops exec bits, so it is copied to /tmp first.\n    dest = Path(\"/tmp/py312\")\n    tars = sorted(p for p in Path(\"/kaggle/input\").rglob(\"cpython-3.12*x86_64*linux-gnu*.tar.gz\"))\n    dirs = sorted(p.parents[1] for p in Path(\"/kaggle/input\").rglob(\"python3.12\")\n                  if p.parent.name == \"bin\" and (p.parents[1] / \"include\").is_dir())\n    if tars:\n        import tarfile\n        shutil.rmtree(dest, ignore_errors=True)\n        dest.mkdir(parents=True)\n        with tarfile.open(tars[0]) as tf:\n            tf.extractall(dest, filter=\"tar\") if sys.version_info >= (3, 12) else tf.extractall(dest)\n    elif dirs:\n        shutil.rmtree(dest, ignore_errors=True)\n        shutil.copytree(dirs[0], dest / \"python\", symlinks=True)\n    else:\n        raise RuntimeError(\n            \"No Python 3.12 found. The Pennyroyal wheelhouse only has cp312 wheels. Attach a dataset with \"\n            \"python-build-standalone 'cpython-3.12.<x>+<date>-x86_64-unknown-linux-gnu-install_only.tar.gz' \"\n            \"(github.com/astral-sh/python-build-standalone/releases), or pin the notebook to a Python 3.12 Kaggle image.\")\n    exe = dest / \"python/bin/python3.12\"\n    for p in (dest / \"python/bin\").iterdir():\n        with contextlib.suppress(Exception):\n            p.chmod(0o755)\n    if not _usable312(str(exe)):\n        raise RuntimeError(f\"Attached Python 3.12 at {exe} does not run or lacks headers\")\n    return str(exe)\n\n\nPY312 = find_python312()\nprint(\"server interpreter:\", PY312, _py_version(PY312))\n\n\ndef _prepare_flashnext(MODEL_DIR, DRAFT_MODEL_DIR, WHEELHOUSE_DIR):\n    # ---- validate notebook inputs / identify the offline bundle ----\n    MODEL_DIR = str(Path(MODEL_DIR).expanduser().resolve())\n    assert Path(MODEL_DIR).is_dir(), f\"model dir not found: {MODEL_DIR}\"\n    assert CFG[\"CUDAGRAPH_MAXBS\"] >= CFG[\"MAXREQ\"], \"CUDAGRAPH_MAXBS must cover MAXREQ\"\n    assert CFG[\"CHUNK\"] > 0 and CFG[\"CHUNK\"] % 64 == 0\n    # Refuse to start a second server on an occupied port; do not kill other jobs.\n    with socket.socket() as probe:\n        if probe.connect_ex((\"127.0.0.1\", int(SERVED_MODEL_PORT))) == 0:\n            raise RuntimeError(f\"Port {SERVED_MODEL_PORT} is occupied; stop the existing server before rerunning\")\n    Path(PREFIX).mkdir(parents=True, exist_ok=True)\n    Path(LOG).parent.mkdir(parents=True, exist_ok=True)\n    WHEELS = find_unique(WHEELHOUSE_DIR, \"wheels\", directory=True)\n    LOCK = find_unique(WHEELHOUSE_DIR, \"requirements.lock\")\n    sglang_wheels = sorted(WHEELS.glob(\"sglang-*.whl\"))\n    assert len(sglang_wheels) == 1, f\"Expected one SGLang wheel, found {sglang_wheels}\"\n    wheel = sglang_wheels[0]\n    install_marker = Path(PREFIX) / \"installed-bundle.txt\"\n\n    # ---- one-time offline install, isolated from the old mratsim environment ----\n    install_env = dict(os.environ, UV_OFFLINE=\"1\", UV_PYTHON_DOWNLOADS=\"never\", PYTHONNOUSERSITE=\"1\")\n    install_env.pop(\"PYTHONPATH\", None)\n    prebuilt = next((p for p in Path(\"/kaggle/input\").rglob(\"sgl-intel-prebuilt.tar*\") if p.is_file()), None)\n    if prebuilt is not None and not Path(SGLANG).exists():\n        t_ext = time.time()\n        print(f\"=== extracting prebuilt SGLang + SM120 cache from {prebuilt} ===\")\n        if prebuilt.name.endswith(\".zst\"):\n            subprocess.run(f\"tar -I zstd -xf {prebuilt} -C {PREFIX}\", shell=True, check=True)\n        else:\n            subprocess.run(f\"tar -xf {prebuilt} -C {PREFIX}\", shell=True, check=True)\n        for lc in Path(VENV).rglob(\"libcuda.so\"):\n            lc.unlink(missing_ok=True)\n        install_marker.write_text(\"install\")\n        print(f\"=== extracted in {time.time() - t_ext:.1f}s ===\")\n    if not Path(SGLANG).exists() or not install_marker.is_file() or (_py_version(PYTHON) or (0, 0))[:2] != (3, 12):\n        print(\"=== installing Pennyroyal (offline) ===\")\n        # Bootstrap uv directly from its wheel; no global pip changes/ensurepip.\n        uv_wheels = sorted(WHEELS.glob(\"uv-*.whl\"))\n        assert len(uv_wheels) == 1, \"Expected one bundled uv wheel\"\n        uv_binary = Path(PREFIX) / \"bin/uv\"\n        uv_binary.parent.mkdir(parents=True, exist_ok=True)\n        with zipfile.ZipFile(uv_wheels[0]) as archive:\n            members = [n for n in archive.namelist() if Path(n).name == \"uv\" and not n.endswith(\"/\")]\n            assert len(members) == 1, \"Cannot identify the Linux uv executable in its wheel\"\n            binary = archive.read(members[0])\n            assert binary.startswith(b\"\\x7fELF\"), \"Bundled uv executable is not a Linux ELF binary\"\n            uv_binary.write_bytes(binary)\n        uv_binary.chmod(0o755)\n        uv = [str(uv_binary)]\n        if Path(PYTHON).exists() and (_py_version(PYTHON) or (0, 0))[:2] != (3, 12):\n            shutil.rmtree(VENV, ignore_errors=True)   # left over from an attempt with the wrong interpreter\n        if not Path(PYTHON).exists():\n            run(uv + [\"venv\", \"--python\", PY312, VENV], env=install_env)\n        install = uv + [\"pip\", \"install\", \"--python\", PYTHON, \"--no-index\", \"--find-links\", str(WHEELS)]\n        run(install + [\"-r\", str(LOCK)], env=install_env)\n        run(install + [\"--reinstall\", \"--no-deps\", str(wheel)], env=install_env)\n        install_marker.write_text('install')\n    else:\n        print(f\"Matching offline bundle already installed at {VENV}\")\n\n    # ---- bundled CUDA toolkit and linker symlinks ----\n    cu13 = sorted(Path(VENV).glob(\"lib/python*/site-packages/nvidia/cu13\"))\n    if not cu13 or not (cu13[0] / \"bin/nvcc\").is_file():\n        raise RuntimeError(\"Bundled CUDA 13 nvcc missing; check that the complete Pennyroyal wheelhouse was uploaded\")\n    CUDA_HOME = str(cu13[0])\n    libdir = Path(CUDA_HOME) / \"lib\"\n    lib64 = Path(CUDA_HOME) / \"lib64\"\n    if not lib64.exists() and not lib64.is_symlink(): lib64.symlink_to(\"lib\")\n    for so in sorted(libdir.glob(\"*.so.*\")):\n        link = libdir / re.sub(r\"\\.so\\..*$\", \".so\", so.name)\n        if not link.exists() and not link.is_symlink(): link.symlink_to(so.name)\n    assert (libdir / \"libcudart.so\").exists(), \"libcudart.so missing: JIT linker cannot find CUDA runtime\"\n    if not (libdir / \"libcuda.so\").exists():\n        candidates = []\n        for directory in (\"/usr/local/nvidia/lib64\", \"/usr/local/nvidia/lib\", \"/usr/lib/x86_64-linux-gnu\", \"/usr/lib64\"):\n            candidates += sorted(p for p in Path(directory).glob(\"libcuda.so*\") if p.is_file())\n        if not candidates:\n            code = 'import torch; torch.cuda.init(); print(open(\"/proc/self/maps\").read())'\n            maps = run([PYTHON, \"-c\", code], env=install_env).stdout\n            candidates = [Path(p) for p in re.findall(r\"(/[^\\s]*libcuda\\.so[^\\s]*)\", maps)]\n        if not candidates: raise RuntimeError(\"GPU driver libcuda.so not found\")\n        link = libdir / \"libcuda.so\"\n        if link.is_symlink(): link.unlink()\n        link.symlink_to(candidates[0].resolve())\n    CXX = next((c for c in (\"g++-15\", \"g++-14\", \"g++-13\", \"g++-12\", \"g++-11\", \"g++\") if shutil.which(c)), None)\n    assert CXX, \"Host C++ compiler not found\"\n    CC = CXX.replace(\"g++\", \"gcc\")\n    assert shutil.which(CC), f\"Matching C compiler missing: {CC}\"\n\n    # ---- runtime environment ----\n    env = dict(os.environ)\n    env.pop(\"PYTHONPATH\", None)\n    cache = f\"{PREFIX}/cache\"\n    for name in (\"huggingface\", \"torch\", \"torchinductor\", \"triton\", \"flashinfer\", \"cuda\", \"sglang/jit\"):\n        Path(cache, name).mkdir(parents=True, exist_ok=True)\n    env.update({\n        \"PYTHONNOUSERSITE\": \"1\", \"HF_HUB_OFFLINE\": \"1\", \"TRANSFORMERS_OFFLINE\": \"1\",\n        \"HF_DATASETS_OFFLINE\": \"1\", \"UV_OFFLINE\": \"1\", \"UV_PYTHON_DOWNLOADS\": \"never\",\n        \"PYTORCH_CUDA_ALLOC_CONF\": \"expandable_segments:True\",\n        \"CUDA_HOME\": CUDA_HOME, \"CUDACXX\": f\"{CUDA_HOME}/bin/nvcc\",\n        \"PATH\": f\"{CUDA_HOME}/bin:{VENV}/bin:\" + env.get(\"PATH\", \"\"),\n        \"LD_LIBRARY_PATH\": f\"{CUDA_HOME}/lib64:{CUDA_HOME}/lib:\" + env.get(\"LD_LIBRARY_PATH\", \"\"),\n        \"CC\": CC, \"CXX\": CXX, \"CUDAHOSTCXX\": CXX,\n        \"TORCH_CUDA_ARCH_LIST\": \"12.0\",\n        \"HF_HOME\": f\"{cache}/huggingface\", \"XDG_CACHE_HOME\": cache,\n        \"TORCH_HOME\": f\"{cache}/torch\", \"CUDA_CACHE_PATH\": f\"{cache}/cuda\",\n        \"TORCHINDUCTOR_CACHE_DIR\": f\"{cache}/torchinductor\", \"TRITON_CACHE_DIR\": f\"{cache}/triton\",\n        \"FLASHINFER_WORKSPACE_BASE\": f\"{cache}/flashinfer\",\n        \"SGLANG_CACHE_DIR\": f\"{cache}/sglang\", \"SGLANG_JIT_CACHE_DIR\": f\"{cache}/sglang/jit\",\n        \"SGLANG_ALLOW_OVERWRITE_LONGER_CONTEXT_LEN\": \"1\",\n        \"OMP_NUM_THREADS\": \"8\", \"MKL_NUM_THREADS\": \"8\", \"TOKENIZERS_PARALLELISM\": \"false\",\n        \"MAX_JOBS\": \"8\", \"CMAKE_BUILD_PARALLEL_LEVEL\": \"8\",\n        \"FLASHINFER_NINJA_JOBS\": \"8\", \"FLASHINFER_NVCC_THREADS\": \"2\", \"TORCHINDUCTOR_COMPILE_THREADS\": \"8\",\n        \"SGLANG_ENABLE_SM120_LOWM_BF16_GEMM\": \"1\", \"SGLANG_SM120_ONLINE_MXFP8\": \"0\",\n        \"SGLANG_SM120_LOWM_FP8_WEIGHT\": \"0\", \"SGLANG_SM120_LM_HEAD_FP8\": \"0\",\n        \"SGLANG_MAMBA_CONV_DTYPE\": \"bfloat16\", \"SGLANG_NUMA_BIND_V2\": \"false\",\n        \"SGLANG_MM_PREPROCESS_DEVICE\": \"cpu\", \"NUMPY_MADVISE_HUGEPAGE\": \"0\",\n    })\n    run([str(Path(CUDA_HOME) / \"bin/nvcc\"), \"--version\"], env=env)\n    print(\"Host compiler:\", CXX)\n    # Report the optional later caching patch. This cell does not modify wheel code.\n    run([PYTHON, \"-c\", \"import sglang, torch; \"\n         \"print('sglang', sglang.__version__, '| torch', torch.__version__); \"\n         \"assert torch.cuda.is_available(), 'CUDA unavailable'; \"\n         \"print('GPU:', torch.cuda.get_device_name(0), 'capability:', torch.cuda.get_device_capability(0))\"],\n        env=env)\n\n    # ---- validate target and create the read-only draft's SGLang view ----\n    target_cfg = json.loads(Path(MODEL_DIR, \"config.json\").read_text())\n    q = target_cfg.get(\"quantization_config\", {})\n    assert q.get(\"quant_method\") == \"auto-round\" and q.get(\"bits\") == 4, \"MODEL_DIR must be the Intel/albucino AutoRound INT4 checkpoint\"\n    _, target_shards = indexed_shards(MODEL_DIR)\n    print(\"Target:\", MODEL_DIR, \"| shards:\", len(target_shards), \"| PLE dtype:\", target_cfg.get(\"text_config\", {}).get(\"ple_embedding_dtype\", \"checkpoint default (typically BF16)\"))\n    DRAFT_VIEW = None\n    if CFG[\"SPEC\"]:\n        assert Path(DRAFT_MODEL_DIR).is_dir(), f\"draft dir not found: {DRAFT_MODEL_DIR}\"\n        DRAFT_VIEW = prepare_draft_view(MODEL_DIR, DRAFT_MODEL_DIR, PREFIX)\n\n    # ---- assemble Pennyroyal / AutoRound launch arguments ----\n    graph_bs = sorted({1, 2, 4, 7, 8, 9, 10, CFG[\"MAXREQ\"], CFG[\"CUDAGRAPH_MAXBS\"]})\n    graph_bs = [n for n in graph_bs if n <= CFG[\"CUDAGRAPH_MAXBS\"]]\n    args = [SGLANG, \"serve\", \"--model-path\", MODEL_DIR, \"--load-format\", \"safetensors\",\n        \"--model-loader-extra-config\", '{\"enable_multithread_load\":false}',\n        \"--served-model-name\", str(CFG[\"SERVED_NAME\"]), \"--host\", \"127.0.0.1\",\n        \"--port\", str(SERVED_MODEL_PORT), \"--tensor-parallel-size\", \"1\",\n        \"--dtype\", \"bfloat16\", \"--quantization\", \"auto-round\",\n        \"--kv-cache-dtype\", CFG[\"KVDTYPE\"], \"--mem-fraction-static\", str(CFG[\"MEMFRAC\"]),\n        \"--context-length\", str(CFG[\"CTX\"]), \"--page-size\", \"64\",\n        \"--max-running-requests\", str(CFG[\"MAXREQ\"]), \"--chunked-prefill-size\", str(CFG[\"CHUNK\"]),\n        \"--max-prefill-tokens\", str(CFG[\"MAX_PREFILL\"]),\n        \"--cuda-graph-max-bs-decode\", str(CFG[\"CUDAGRAPH_MAXBS\"]),\n        \"--cuda-graph-bs-decode\", *map(str, graph_bs),\n        \"--mamba-ssm-dtype\", CFG[\"SSM_DTYPE\"], \"--max-mamba-cache-size\", str(CFG[\"MAMBA_CACHE\"]),\n        \"--mamba-radix-cache-strategy\", CFG[\"MAMBA_RADIX\"], \"--mamba-track-interval\", \"64\",\n        \"--mamba-backend\", CFG[\"LINEAR_BACKEND\"],\n        \"--linear-attn-decode-backend\", CFG[\"LINEAR_BACKEND\"],\n        \"--linear-attn-prefill-backend\", CFG[\"LINEAR_BACKEND\"],\n        \"--moe-runner-backend\", \"auto\", \"--ple-offload-embedding\", \"--trust-remote-code\",\n        \"--mm-feature-transport\", \"cpu\", \"--image-processor-backend\", \"pil\",\n        \"--reasoning-parser\", \"qwen3\", \"--tool-call-parser\", \"qwen3_coder\",\n        \"--default-chat-template-kwargs\", '{\"preserve_thinking\":true}',\n        \"--watchdog-timeout\", \"1800\", \"--schedule-policy\", \"lpm\", \"--warmups\", \"structured_output\",\n        \"--enable-cache-report\", \"--enable-metrics\", \"--enable-request-time-stats-logging\"]\n    if CFG[\"PREFETCH_CHECKPOINTS\"]: args += [\"--weight-loader-prefetch-checkpoints\"]\n    if CFG[\"DROP_CACHE_AFTER_LOAD\"]: args += [\"--weight-loader-drop-cache-after-load\"]\n    tmpl = Path(MODEL_DIR, \"chat_template.jinja\")\n    if tmpl.is_file(): args += [\"--chat-template\", str(tmpl)]\n    if not CFG[\"AUTOTUNE\"]: args += [\"--disable-flashinfer-autotune\"]\n    if CFG[\"GDN_MTP_CACHE_MODE\"]: args += [\"--gdn-mtp-cache-mode\", CFG[\"GDN_MTP_CACHE_MODE\"]]\n    if CFG[\"SPEC\"]:\n        args += [\"--speculative-algorithm\", \"NEXTN\", \"--speculative-num-steps\", str(CFG[\"SPEC_STEPS\"]),\n            \"--speculative-eagle-topk\", \"1\", \"--speculative-num-draft-tokens\", str(CFG[\"SPEC_STEPS\"]+1),\n            \"--speculative-draft-model-path\", str(DRAFT_VIEW),\n            \"--speculative-draft-model-quantization\", \"compressed-tensors\", \"--speculative-moe-runner-backend\", \"auto\",\n            \"--speculative-draft-kv-cache-dtype\", CFG[\"KVDTYPE\"],\n            \"--speculative-accept-threshold-single\", str(CFG[\"SPEC_ACCEPT_SINGLE\"]),\n            \"--speculative-accept-threshold-acc\", str(CFG[\"SPEC_ACCEPT_ACC\"])]\n        if CFG[\"FRSPEC\"]:\n            tok = find_unique(WHEELHOUSE_DIR, \"hot_tokens_64k.pt\", required=False)\n            if tok is None: tok = find_unique(WHEELHOUSE_DIR, \"flash-next-64k.pt\")\n            assert sha256(tok) == TOKEN_MAP_SHA, \"Wrong FR-Spec map; use the map from the pinned Pennyroyal bundle\"\n            assert sha256(Path(MODEL_DIR, \"tokenizer.json\")) == TOKENIZER_SHA, \"Tokenizer differs from the FR-Spec map; set CFG['FRSPEC']=False\"\n            args += [\"--speculative-token-map\", str(tok)]\n\n\n    return args, env\n\n\ndef _flash_healthy(timeout=2.0):\n    try:\n        with urllib.request.urlopen(f\"{FLASH_URL}/health\", timeout=timeout) as r:\n            return r.status == 200\n    except Exception:\n        return False\n\n\nFLASH_PROC = None\nFLASH_ARGS = FLASH_ENV = None\n\n\ndef launch_flash():\n    \"\"\"Start (or restart) the SGLang server process in the background; returns the Popen.\"\"\"\n    global FLASH_PROC\n    with open(LOG, \"ab\", buffering=0) as logf:\n        FLASH_PROC = subprocess.Popen(FLASH_ARGS, env=FLASH_ENV, stdout=logf, stderr=subprocess.STDOUT,\n                                      start_new_session=True)\n    print(f\"SGLang pid {FLASH_PROC.pid} -> {LOG} (launched at {time.time() - NOTEBOOK_START_TIME:.0f}s)\")\n    return FLASH_PROC\n\n\ndef show_log_tail(n=6000):\n    with contextlib.suppress(Exception):\n        with open(LOG, \"rb\") as f:\n            f.seek(0, 2)\n            f.seek(max(0, f.tell() - n))\n            print(f.read().decode(errors=\"replace\"))\n\n\nif not (RERUN or FULL_COMMIT):\n    print(\"commit run (not a competition rerun): the model server starts only in the rerun\")\nelif _flash_healthy():\n    print(\"Flash-Next server already running; reusing it\")\nelse:\n    precache(str(WHEELHOUSE_DIR))   # wheels first (the install reads them), weights stream in meanwhile\n    FLASH_ARGS, FLASH_ENV = _prepare_flashnext(str(FLASH_MODEL_DIR), str(FLASH_DRAFT_DIR or \"\"), str(WHEELHOUSE_DIR))\n    threading.Thread(target=precache, args=(str(FLASH_MODEL_DIR), str(FLASH_DRAFT_DIR or FLASH_MODEL_DIR)),\n                     kwargs={\"threads\": 3}, daemon=True).start()\n    print(\"\\n\" + shlex.join(FLASH_ARGS) + \"\\n\")\n    launch_flash()\n","metadata":{"execution":{"iopub.execute_input":"2026-11-27T10:47:14.874846Z","iopub.status.busy":"2026-11-27T10:47:14.874706Z","iopub.status.idle":"2026-11-27T10:47:57.075617Z","shell.execute_reply":"2026-11-27T10:47:57.075372Z"},"papermill":{"duration":42.2049,"end_time":"2026-11-27T10:47:57.076418+00:00","exception":false,"start_time":"2026-11-27T10:47:14.871518+00:00","status":"completed"},"tags":[]},"outputs":[],"execution_count":null},{"id":"3bf065ee","cell_type":"markdown","source":"## 3. Model backends","metadata":{"papermill":{"duration":0.003922,"end_time":"2026-11-27T10:47:57.084631+00:00","exception":false,"start_time":"2026-11-27T10:47:57.080709+00:00","status":"completed"},"tags":[]}},{"id":"e17e1bae","cell_type":"code","source":"# From GGA: QwenFN agent by nihilisticneuralnet (Version 4): https://www.kaggle.com/code/nihilisticneuralnet/gga-qwenfn-agent?scriptVersionId=373376666\n# 3. Model backend: Qwen3.8-Flash-Next over SGLang's OpenAI-compatible API, plus a manager that waits for the server\n#    and relaunches it if it dies.\nimport base64, contextlib, io, json, os, re, signal, threading, time, urllib.request\nfrom PIL import Image\n\n\nCOACH_THINK = 2000        # tokens of coach reasoning on deep calls (v32 cap: avoids 32s blowups)\nCOACH_THINK_FAST = 1300   # tokens of coach reasoning on routine turns & healthy controller checks\nV34_COACH_CACHE_FB = True # fast structured fallback without mutating user image turn\nV34_ADAPTIVE_THINK = True # use COACH_THINK_FAST on routine turns / healthy controller checks\nCOACH_STATS = {'calls': 0, 'fallbacks': 0, 'think_chars': 0, 'seconds': 0.0}\n\n\nCONVO_TRIM_AT = 44000   # tokens (prompt + reply of the coach's last call): past this the conversation is cut\nCONVO_KEEP_PAIRS = 3    # ... back to its last exchanges (older images dropped, brief + journal up front)\nCOACH_STATS.update(prompt_tokens=0, cached_tokens=0, trims=0, errors=0, think_in_content=0)\nCONVO_THINK_IN_CONTENT = False   # set if the server refuses reasoning_content in earlier assistant turns\n\n\nclass CoachConvo:\n    \"\"\"One game's coach conversation: user turns and the coach's replies with their reasoning, appended and\n    never rewritten between trims, so SGLang reuses the cached prefix.\"\"\"\n\n    def __init__(self):\n        self.messages, self.turns, self.trims, self.tokens = [], 0, 0, 0\n\n    def add(self, user, out, thought, size):\n        a = {'role': 'assistant', 'content': out}\n        if thought and CONVO_THINK_IN_CONTENT:\n            a['content'] = '<think>\\n' + thought + '\\n</think>\\n\\n' + out\n        elif thought:\n            a['reasoning_content'] = thought\n        self.messages += [user, a]\n        self.turns += 1\n        self.tokens = size\n\n\nclass FlashNextBackend:\n    \"\"\"Qwen3.8-Flash-Next (125B MoE, 6B active) behind SGLang's OpenAI-compatible API; thinking off, greedy.\"\"\"\n    name = 'flashnext'\n    # 6B active params + MTP drafting -> far faster replies than a dense 31B: more decisions, more planning\n    timing = dict(ACT_SECONDS=0.25, PLAN_SECONDS=2.5, PLAN_EVERY_S=15.0, PLAN_MIN_GAP_S=6.0,\n                  ACT_MAX_TOKENS=56, PLAN_MAX_TOKENS=1000)\n\n    def __init__(self, url, model):\n        self.url, self.model = url.rstrip('/'), model\n\n    @staticmethod\n    def _data_url(im):\n        buf = io.BytesIO()\n        im.save(buf, format='JPEG', quality=90)\n        return 'data:image/jpeg;base64,' + base64.b64encode(buf.getvalue()).decode()\n\n    def generate(self, system, images, text, prefill, max_new, mode, budget=None, convo=None):\n        if mode == 'plan' and convo is not None:\n            return self._converse(convo, system, images, text, prefill, max_new, think_budget=budget)\n        content = [{'type': 'image_url', 'image_url': {'url': self._data_url(im)}} for im in images]\n        content.append({'type': 'text', 'text': text})\n        body = {\n            'model': self.model,\n            'messages': [{'role': 'system', 'content': system}, {'role': 'user', 'content': content}],\n            'temperature': 0.0, 'top_p': 1.0, 'top_k': 1, 'max_tokens': int(max_new),\n            'chat_template_kwargs': {'enable_thinking': False},\n            'skip_special_tokens': True,\n        }\n        if mode == 'line':\n            body['stop'] = ['\\n']\n        if mode == 'plan' and COACH_THINK > 0:\n            return self._think_plan(body, prefill, max_new)\n        req = urllib.request.Request(f'{self.url}/v1/chat/completions', data=json.dumps(body).encode(),\n                                     headers={'Content-Type': 'application/json'})\n        with urllib.request.urlopen(req, timeout=15 if mode == 'line' else 60) as r:   # a hung actor call must not freeze a game for a minute\n            msg = json.loads(r.read())['choices'][0]['message']\n        out = (msg.get('content') or msg.get('reasoning_content') or '').strip()\n        out = re.sub(r'(?s)<think>.*?</think>', '', out).strip()\n        if prefill and not out.lstrip().upper().startswith(prefill.rstrip(':').upper()):\n            out = prefill + ' ' + out\n        return out\n\n    def _post(self, body, timeout):\n        req = urllib.request.Request(f'{self.url}/v1/chat/completions', data=json.dumps(body).encode(),\n                                     headers={'Content-Type': 'application/json'})\n        with urllib.request.urlopen(req, timeout=timeout) as r:\n            return json.loads(r.read())['choices'][0]\n\n    def _think_plan(self, body, prefill, max_new):\n        t0 = time.time()\n        tb = dict(body, temperature=0.6, top_p=0.95, top_k=20, max_tokens=COACH_THINK + int(max_new),\n                  chat_template_kwargs={'enable_thinking': True})\n        ch = self._post(tb, 150)\n        msg = ch.get('message') or {}\n        out = re.sub(r'(?s)<think>.*?</think>', '', (msg.get('content') or '')).strip()\n        thought = (msg.get('reasoning_content') or '').strip()\n        COACH_STATS['calls'] += 1\n        COACH_STATS['think_chars'] += len(thought)\n        if not out or ch.get('finish_reason') == 'length' or 'SCREEN' not in out.upper():\n            COACH_STATS['fallbacks'] += 1\n            fb = json.loads(json.dumps(body))\n            last = fb['messages'][1]['content'][-1]\n            last['text'] = (last['text'] + '\\n\\nYOUR ANALYSIS SO FAR (unfinished):\\n' + thought[-3000:]\n                            + '\\n\\nNow reply in exactly the required format.')\n            out = ((self._post(fb, 60).get('message') or {}).get('content') or '').strip()\n        COACH_STATS['seconds'] += time.time() - t0\n        if prefill and not out.lstrip().upper().startswith(prefill.rstrip(':').upper()):\n            out = prefill + ' ' + out\n        return out\n\n    def _post_full(self, body, timeout):\n        req = urllib.request.Request(f'{self.url}/v1/chat/completions', data=json.dumps(body).encode(),\n                                     headers={'Content-Type': 'application/json'})\n        with urllib.request.urlopen(req, timeout=timeout) as r:\n            d = json.loads(r.read())\n        return d['choices'][0], d.get('usage') or {}\n\n    def _converse(self, convo, system, images, text, prefill, max_new, think_budget=None):\n        \"\"\"A coach call inside the game's conversation (STATEFUL); the turn and reply are appended to it.\"\"\"\n        t0 = time.time()\n        tb = int(think_budget) if (V34_ADAPTIVE_THINK and think_budget is not None) else int(COACH_THINK)\n        user = {'role': 'user', 'content': [{'type': 'image_url', 'image_url': {'url': self._data_url(im)}}\n                                            for im in images] + [{'type': 'text', 'text': text}]}\n        body = {'model': self.model, 'messages': [{'role': 'system', 'content': system}] + convo.messages + [user],\n                'temperature': 0.6, 'top_p': 0.95, 'top_k': 20, 'max_tokens': tb + int(max_new),\n                'skip_special_tokens': True,\n                'chat_template_kwargs': {'enable_thinking': True, 'preserve_thinking': True}}\n        global CONVO_THINK_IN_CONTENT\n        try:\n            ch, usage = self._post_full(body, 150)\n        except urllib.error.HTTPError as e:\n            COACH_STATS['errors'] += 1\n            if e.code in (400, 422) and not CONVO_THINK_IN_CONTENT and any('reasoning_content' in m for m in convo.messages):\n                # the server refused the separate reasoning field: carry the reasoning inside the content\n                CONVO_THINK_IN_CONTENT = True\n                COACH_STATS['think_in_content'] = 1\n                for m in convo.messages:\n                    r = m.pop('reasoning_content', None)\n                    if r:\n                        m['content'] = '<think>\\n' + r + '\\n</think>\\n\\n' + m['content']\n                body['messages'] = [{'role': 'system', 'content': system}] + convo.messages + [user]\n                ch, usage = self._post_full(body, 150)\n            else:\n                convo.tokens = 10 ** 9  # a too-long conversation must not fail every call: trim before the next\n                raise\n        except Exception:\n            COACH_STATS['errors'] += 1\n            convo.tokens = 10 ** 9\n            raise\n        msg = ch.get('message') or {}\n        out = re.sub(r'(?s)<think>.*?</think>', '', (msg.get('content') or '')).strip()\n        thought = (msg.get('reasoning_content') or '').strip()\n        COACH_STATS['calls'] += 1\n        COACH_STATS['think_chars'] += len(thought)\n        COACH_STATS['prompt_tokens'] += int(usage.get('prompt_tokens') or 0)\n        COACH_STATS['cached_tokens'] += int((usage.get('prompt_tokens_details') or {}).get('cached_tokens') or 0)\n        size = int(usage.get('prompt_tokens') or 0) + int(usage.get('completion_tokens') or 0)\n        if not out or ch.get('finish_reason') == 'length' or 'SCREEN' not in out.upper():\n            COACH_STATS['fallbacks'] += 1\n            if V34_COACH_CACHE_FB:\n                partial = {'role': 'assistant', 'content': out or '(thinking truncated)'}\n                if thought:\n                    if CONVO_THINK_IN_CONTENT:\n                        partial['content'] = '<think>\\n' + thought[-2800:] + '\\n</think>\\n\\n' + partial['content']\n                    else:\n                        partial['reasoning_content'] = thought[-2800:]\n                follow = {'role': 'user', 'content': 'Stop thinking and output ONLY the final formatted fields now '\n                          '(SCREEN, SCORE, LEARNED, REFLECT, PLAN, MODE, ACT, CODE).'}\n                fb = {'model': self.model,\n                      'messages': [{'role': 'system', 'content': system}] + convo.messages + [user, partial, follow],\n                      'temperature': 0.0, 'top_p': 1.0, 'top_k': 1, 'max_tokens': int(max_new),\n                      'skip_special_tokens': True,\n                      'chat_template_kwargs': {'enable_thinking': False, 'preserve_thinking': True}}\n                try:\n                    ch2, usage2 = self._post_full(fb, 60)\n                except Exception:\n                    fb = json.loads(json.dumps(body))\n                    fb.update(temperature=0.0, top_p=1.0, top_k=1, max_tokens=int(max_new),\n                              chat_template_kwargs={'enable_thinking': False, 'preserve_thinking': True})\n                    last = fb['messages'][-1]['content'][-1]\n                    last['text'] = (last['text'] + '\\n\\nYOUR ANALYSIS SO FAR (unfinished):\\n' + thought[-3000:]\n                                    + '\\n\\nNow reply in exactly the required format.')\n                    ch2, usage2 = self._post_full(fb, 60)\n            else:\n                fb = json.loads(json.dumps(body))\n                fb.update(temperature=0.0, top_p=1.0, top_k=1, max_tokens=int(max_new),\n                          chat_template_kwargs={'enable_thinking': False, 'preserve_thinking': True})\n                last = fb['messages'][-1]['content'][-1]\n                last['text'] = (last['text'] + '\\n\\nYOUR ANALYSIS SO FAR (unfinished):\\n' + thought[-3000:]\n                                + '\\n\\nNow reply in exactly the required format.')\n                ch2, usage2 = self._post_full(fb, 60)\n            out2 = re.sub(r'(?s)<think>.*?</think>', '', ((ch2.get('message') or {}).get('content') or '')).strip()\n            if out2:\n                out = out2\n            size = max(size, int(usage2.get('prompt_tokens') or 0) + int(usage2.get('completion_tokens') or 0))\n        COACH_STATS['seconds'] += time.time() - t0\n        if prefill and not out.lstrip().upper().startswith(prefill.rstrip(':').upper()):\n            out = prefill + ' ' + out\n        convo.add(user, out, thought, size)\n        return out\n\n    def _warmup_call(self, imgs, thinking=False):\n        content = [{'type': 'image_url', 'image_url': {'url': self._data_url(im)}} for im in imgs]\n        content.append({'type': 'text', 'text': 'Say ok.'})\n        body = {\n            'model': self.model,\n            'messages': [{'role': 'system', 'content': 'Reply with one word.'}, {'role': 'user', 'content': content}],\n            'temperature': 0.6 if thinking else 0.0,\n            'top_p': 0.95 if thinking else 1.0,\n            'top_k': 20 if thinking else 1,\n            'max_tokens': 16 if thinking else 4,\n            'chat_template_kwargs': {'enable_thinking': thinking, 'preserve_thinking': True} if thinking else {'enable_thinking': False},\n            'skip_special_tokens': True,\n        }\n        if not thinking:\n            body['stop'] = ['\\n']\n        self._post(body, 60)\n\n    def warmup(self):\n        # Pre-compile SGLang vision + prefill kernels for real Actor (16:10, 16:9) and full-res 3-image Thinking Coach\n        im_16_10 = Image.new('RGB', (1024, 640), (40, 44, 52))\n        im_16_9 = Image.new('RGB', (1024, 576), (36, 42, 48))\n        self._warmup_call([im_16_10], thinking=False)\n        self._warmup_call([im_16_9], thinking=False)\n        self._warmup_call([im_16_10, im_16_10, im_16_10], thinking=True)\n\n\nclass BackendManager:\n    \"\"\"Waits for the SGLang server; relaunches it (once per crash, up to 2 times) if it dies mid-run.\"\"\"\n\n    def __init__(self):\n        self.flash = FlashNextBackend(FLASH_URL, SERVED_MODEL_NAME)\n        self.backend, self.state, self.errors, self.relaunches = None, 'starting', 0, 0\n        self._last_poll = 0.0\n        self.timing = FlashNextBackend.timing\n\n    def _relaunch(self, why):\n        print(f'SGLang problem: {why}')\n        show_log_tail()\n        if self.relaunches >= 2 or FLASH_ARGS is None:\n            return\n        self.relaunches += 1\n        with contextlib.suppress(Exception):\n            if FLASH_PROC is not None and FLASH_PROC.poll() is None:\n                os.killpg(FLASH_PROC.pid, signal.SIGKILL)\n                FLASH_PROC.wait(timeout=60)\n        time.sleep(5)   # let the driver release GPU memory\n        launch_flash()\n        self.backend, self.state = None, 'starting'\n\n    def ready(self):\n        if self.state == 'ready':\n            return True\n        now = time.time()\n        if now - self._last_poll < 3.0:\n            return False\n        self._last_poll = now\n        if _flash_healthy(1.5):\n            try:\n                self.flash.warmup()\n                self.backend, self.state, self.errors = self.flash, 'ready', 0\n                print(f'Flash-Next ready at notebook {now - NOTEBOOK_START_TIME:.0f}s')\n                return True\n            except Exception as e:\n                print('Flash-Next warm-up failed:', repr(e)[:200])\n        if FLASH_PROC is not None and FLASH_PROC.poll() is not None:\n            self._relaunch(f'server exited with code {FLASH_PROC.returncode}')\n        return False\n\n    def wait_until(self, deadline_s, poll=2.0):\n        while time.time() - NOTEBOOK_START_TIME < deadline_s:\n            if self.ready():\n                return True\n            if FLASH_PROC is not None and FLASH_PROC.poll() is not None and self.relaunches >= 2:\n                raise RuntimeError('SGLang keeps exiting; see /kaggle/working/serve.log')\n            time.sleep(poll)\n        return self.ready()\n\n    def generate(self, *args, **kwargs):\n        try:\n            out = self.flash.generate(*args, **kwargs)\n            self.errors = 0\n            return out\n        except Exception:\n            self.errors += 1\n            if self.errors >= 3 and not _flash_healthy(2.0):\n                self.state, self.backend = 'starting', None\n                if FLASH_PROC is not None and FLASH_PROC.poll() is not None:\n                    self._relaunch(f'server exited with code {FLASH_PROC.returncode}')\n            raise\n\n\nif 'MANAGER' not in globals():\n    MANAGER = BackendManager()\n","metadata":{"execution":{"iopub.execute_input":"2026-11-27T10:47:57.093598Z","iopub.status.busy":"2026-11-27T10:47:57.093501Z","iopub.status.idle":"2026-11-27T10:47:57.153754Z","shell.execute_reply":"2026-11-27T10:47:57.153499Z"},"papermill":{"duration":0.066016,"end_time":"2026-11-27T10:47:57.154627+00:00","exception":false,"start_time":"2026-11-27T10:47:57.088611+00:00","status":"completed"},"tags":[]},"outputs":[],"execution_count":null},{"id":"ad8c8ff9","cell_type":"markdown","source":"## 4. The agent","metadata":{"papermill":{"duration":0.003962,"end_time":"2026-11-27T10:47:57.16282+00:00","exception":false,"start_time":"2026-11-27T10:47:57.158858+00:00","status":"completed"},"tags":[]}},{"id":"c05cc0c4","cell_type":"markdown","source":"## Background coach (from lightningv08)\n\nThe planner (\"coach\") runs in the background, as in lightningv08's notebook\n[0.294 Qwen3.8-Flash-Next 125B background coach](https://www.kaggle.com/code/lightningv08/0-294-qwen3-8-flash-next-125b-background-coach).\nOnly one coach request is outstanding at a time; the actor keeps acting on every step while it runs.\nA coach reply goes into the actor's notes; the actor still sees the current frame, so a stale menu hint meets a fresh screen.\nA reply that lands more than 12 s of game time after its request started is discarded.\nThe coach's own ACT line is not executed.\nEverything else in this notebook is gga-qwen-start unchanged.\n","metadata":{"papermill":{"duration":0.004126,"end_time":"2026-11-27T10:47:57.170923+00:00","exception":false,"start_time":"2026-11-27T10:47:57.166797+00:00","status":"completed"},"tags":[]}},{"id":"61e5f06e","cell_type":"code","source":"# From GGA: QwenFN agent by nihilisticneuralnet (Version 4): https://www.kaggle.com/code/nihilisticneuralnet/gga-qwenfn-agent?scriptVersionId=373376666\n# ======================================================================================================\n# Generalist Gaming Agent — planner/actor harness around Qwen3.8-Flash-Next\n#\n# Problem notes\n#  - Metric: per game, progress mapped to [0,1] between \"do nothing\" (0) and a human baseline (1), capped;\n#    mean over 16 hidden games decides the rank. Rewards: never idling, escaping menus/game-over fast,\n#    understanding unseen rules, and sustained input. Being stuck = 0.\n#  - Real-time: 20 fps, decision point every 200 ms, the game never waits. A VLM answers in ~1 s, so\n#    one-key-per-reply play wastes ~80% of game time. The `sequence` tool runs a timed input program\n#    while the model thinks -> every reply is a 1-2 s program.\n#  - Only pixels + a brief reach the agent for 28/32 games; score is read from the screen by the model.\n#\n# Design (chosen over: RL/decision model — no training signal for unseen games; one big JSON call per\n#   step — too many tokens/slow; free chain-of-thought each step — 5-10 s latency kills real-time play)\n#  0. MODEL: Qwen3.8-Flash-Next (125B MoE, 6B active, MTP drafting) on SGLang — the same serving stack as the\n#     ARC-AGI-3 milestone-2 winner — behind MANAGER (local OpenAI-compatible API, greedy, thinking off).\n#  1. ACTOR (every step, ~0.3 s): screenshot + brief + planner notes + input/effect log -> ONE line of a\n#     compact command language (~15-25 tokens instead of ~50 JSON tokens), compiled to a `sequence`.\n#  2. PLANNER (game start, every 20 s, on stagnation or scene change, ~2 s): 3 screenshots across the\n#     last ~8 s + log -> SCREEN/SCORE/LEARNED/PLAN notes (persistent world model, as in the ARC-3\n#     winners' harness) + an immediate action.\n#  3. GUARDS: frame-diff feedback for every input, a soft no-op memory (screen hash + input that changed\n#     nothing, adapted from the ARC-3 noop_repeat_guard), loop detection, refusal tracking with a\n#     fallback to single-tool actions, and a deterministic scripted \"unstick\" cycle for frozen screens.\n#  4. PERCEPTION (from GUI-grounding work): faint 0-999 axis grid on every screenshot (axis-grid scaffold).\n#  4b. REFLECTION (Gemini-Plays-Pokemon critic, GameVerse failure reflection): the planner reviews the\n#     input/effect log like a replay and records causes of lost lives / stalls in LEARNED.\n#  4c. SPEED: 6B-active MoE + MTP speculative decoding, newline stop for the actor, no chat history\n#     (constant prompt length), server warm-up before the first game.\n#  5. DETERMINISM: greedy decoding, one request at a time, replies padded to fixed wall-time slots\n#     (ACT_SECONDS / PLAN_SECONDS), all triggers depend on game time and pixels only, no threads.\n# ======================================================================================================\nimport contextlib, dataclasses, io, re, time, hashlib\nfrom collections import deque\n\nimport numpy as np\nfrom PIL import Image, ImageDraw, ImageFont\nfrom gga.protocol import Action\n\ntry:\n    from gga.protocol import NAMED_KEYS as _NAMED_KEYS\n    NAMED_KEYS = {str(k) for k in _NAMED_KEYS}\nexcept Exception:\n    NAMED_KEYS = set()\nNAMED_LOWER = {k.lower(): k for k in NAMED_KEYS}\n\n# ---- closed-loop controllers written by the coach (after AutoPILOT, Zhao et al. 2026) -----------------\n# The actor answers every ~0.5 s, far too slow for shooters, dodging, steering or paddle games. The coach may\n# write a small Python function `control(s)` that runs on every observation (every 0.2 s grid point) between\n# model replies and plays from the pixels: find objects by colour or motion, aim, steer, dodge. It hands back\n# to the actor on a frozen screen, a scene change (menu / game over), a refused input, an error, a slow call,\n# 'DONE', or when the coach has not renewed it for CTL_MAX_S.\nimport ast as _ast\nimport builtins as _builtins\nimport collections as _collections\nimport math as _math\nimport random as _random\nimport re as _re\nimport sys as _sys\nimport time as _time\n\nimport numpy as _np\nfrom PIL import Image as _Image\n\nCTL_SIDE = 256          # long side (px) of the controller's view of the game area; coordinates are on the 0-999 grid\nCTL_CELL = 4            # blobs: pixels within one 4 px cell of each other belong to one blob\nCTL_TOL = 30            # default colour tolerance (largest |difference| over R, G, B)\nCTL_MAX_S = 75.0        # a controller runs at most this long (game time) without the coach renewing it\nCTL_MAX_ERR = 3         # consecutive failing calls before the controller is dropped\nCTL_SLOW_S = 0.12       # a call taking longer than this is a failure\nCTL_MAX_LINES = 20000   # lines of controller code one call may execute\nCTL_RESEND_S = 1.0      # an unchanged command is re-sent after this long (open-ended holds last 1.6 s)\nCTL_SRC_MAX = 3000      # longest controller source accepted (characters, without comment lines)\nCTL_STILL = 8           # calls (0.2 s each) without a changed pixel in the game area before handing back\nCTL_STILL_PX = 4        # fewer changed pixels (|diff| > CTL_TOL) than this between two calls = no change\nCTL_TRACE = 50          # recent calls summarised for the coach (what each query found, what was sent)\nCTL_STATIC_S = 5.0      # pixels unchanged this long are static (HUD text, labels, walls): blob.static\nCTL_TRACK_R = 120       # largest move (0-999 grid) of one object between two observations that is still tracked\nCTL_ME_N = 10           # unambiguous observations of an object before it can be called the player\nCTL_ME_EV = 3           # ... over which the movement keys changed at least this many times\nCTL_ME_R = 0.75         # correlation of its motion (relative to the scene) with the movement keys\nCTL_SHIFT_MIN = 0.12    # phase-correlation peak below which the scene's shift is unknown (no evidence then)\n\n# ---- v34 feature toggles (all False = exact v32 0.401 baseline for paired A/B eval) -------------------\nV34_CTL_V2 = True            # fast motion mask, moving-color palette, 3-frame trial(), CtlState skills, code-fence parse fix\nV34_TURNS_V3 = True          # faster turn settle, half-token turn images, safe kb turns, anim-safe tap spacing, hard live bailout\nV34_DRAG_FIX = True          # native GGA drag (x,y,x2,y2) + commit window + scroll(dy=0) guard\nV34_SCORE_STAGNATION = True  # strict numeric SCORE parser, peak score memory, live-mode 45s stagnation warning\nV34_CYCLE_LOOP = True        # detect period-2/3 screen and alternating-command cycles\nV34_FAST_START = True        # static opening check + strict StartStep cap (never hijacks live gameplay)\nSCORE_STAGNANT_S = 45.0\nSCORE_STAGNANT_TURNS = 3\n\n_SAFE_BUILTINS = {k: getattr(_builtins, k) for k in (\n    'abs', 'min', 'max', 'len', 'range', 'sorted', 'enumerate', 'zip', 'int', 'float', 'round', 'sum', 'any', 'all',\n    'list', 'dict', 'tuple', 'set', 'bool', 'str', 'isinstance', 'reversed', 'map', 'filter', 'divmod', 'pow',\n    'hasattr', 'callable', 'next', 'iter', 'ord', 'chr', 'repr', 'format', 'frozenset', 'slice', 'hex', 'bin',\n    'Exception', 'ValueError', 'IndexError', 'KeyError', 'ZeroDivisionError', 'TypeError')}\n_SAFE_BUILTINS['print'] = lambda *a, **k: None\n_BAD_NAMES = {'eval', 'exec', 'compile', 'open', 'input', 'globals', 'locals', 'vars', 'getattr', 'setattr',\n              'delattr', 'breakpoint', 'exit', 'quit', 'help', 'memoryview', 'type', 'object', 'super', 'dir'}\n_BAD_NODES = (_ast.Import, _ast.ImportFrom, _ast.While, _ast.AsyncFunctionDef, _ast.Await, _ast.Yield,\n              _ast.YieldFrom, _ast.Global, _ast.Nonlocal, _ast.ClassDef, _ast.With, _ast.AsyncWith, _ast.AsyncFor)\n_MATH_NAMES = {k: getattr(_math, k) for k in dir(_math) if not k.startswith('_')}\n_IMPORT_OK = _re.compile(r'^\\s*(import\\s+(math|random)(\\s+as\\s+\\w+)?|from\\s+(math|random)\\s+import\\s+[\\w\\s,*]+)\\s*$')\n_FIELD = _re.compile(r'^\\s*\\**\\s*(SCREEN|SCORE|LEARNED|REFLECT|PLAN|MODE|ACT|CODE)\\s*\\**\\s*:', _re.I)\n_CTL_FILE = '<controller>'\n\n\nclass Blob:\n    \"\"\"A connected patch of pixels; x, y = centre, w, h = size, x0..y1 = box, all on the 0-999 grid; n = pixels.\"\"\"\n    __slots__ = ('x', 'y', 'w', 'h', 'n', 'x0', 'y0', 'x1', 'y1', 'r', 'g', 'b', 'static')\n\n    def __init__(self, x, y, w, h, n, x0, y0, x1, y1, r=0, g=0, b=0, static=False):\n        self.x, self.y, self.w, self.h, self.n = x, y, w, h, n\n        self.x0, self.y0, self.x1, self.y1 = x0, y0, x1, y1\n        self.r, self.g, self.b = r, g, b                # mean colour\n        self.static = static                            # unchanged for CTL_STATIC_S (HUD, text, walls)\n\n    @property\n    def rgb(self):\n        return (self.r, self.g, self.b)\n\n    def __repr__(self):\n        return f'({self.x},{self.y} {self.w}x{self.h}{\" static\" if self.static else \"\"})'\n\n    # controllers written for (x, y) tuples work too: p[0], p[1] (p[2], p[3] = w, h), x, y = p, p['x']\n    def __getitem__(self, k):\n        if isinstance(k, str):\n            if k not in Blob.__slots__ and k != 'rgb':\n                raise KeyError(k)\n            return getattr(self, k)\n        return (self.x, self.y, self.w, self.h)[k]\n\n    def __iter__(self):\n        return iter((self.x, self.y))\n\n\ndef _make_point(x, y, w=1, h=1):\n    ix, iy = int(round(float(x))), int(round(float(y)))\n    iw, ih = max(1, int(round(float(w)))), max(1, int(round(float(h))))\n    return Blob(ix, iy, iw, ih, 1, ix, iy, ix + iw - 1, iy + ih - 1)\n\n\ndef ctl_view(frame, fbox=None):\n    \"\"\"Keep the most distinct RGB pixel per k x k block, with bounded int16 scratch arrays (2.9x faster).\"\"\"\n    im = frame.crop(fbox) if fbox else frame\n    pixels = _np.asarray(im.convert('RGB'))\n    h, w, _ = pixels.shape\n    k = max(1, min(h, w, -(-max(w, h) // CTL_SIDE)))\n    if k == 1:\n        return pixels.astype(_np.int16)\n    H2, W2 = (h // k) * k, (w // k) * k\n    pixels = pixels[:H2, :W2]\n    sample = pixels[::2 * k, ::2 * k].reshape(-1, 3).astype(_np.int16)\n    q = sample >> 4\n    code = (q[:, 0] << 8) | (q[:, 1] << 4) | q[:, 2]\n    vals, counts = _np.unique(code, return_counts=True)\n    bg = sample[code == vals[counts.argmax()]].mean(0).astype(_np.int16)\n    distance = _np.empty((H2, W2), dtype=_np.int16)\n    scratch = _np.empty_like(distance)\n    _np.subtract(pixels[..., 0], bg[0], dtype=_np.int16, out=distance)\n    _np.abs(distance, out=distance)\n    for channel in (1, 2):\n        _np.subtract(pixels[..., channel], bg[channel], dtype=_np.int16, out=scratch)\n        _np.abs(scratch, out=scratch)\n        _np.maximum(distance, scratch, out=distance)\n    blocks = distance.reshape(H2 // k, k, W2 // k, k).transpose(0, 2, 1, 3).reshape(H2 // k, W2 // k, k * k)\n    by, bx = _np.divmod(blocks.argmax(-1), k)\n    yy = _np.arange(H2 // k)[:, None] * k + by\n    xx = _np.arange(W2 // k)[None, :] * k + bx\n    return pixels[yy, xx].astype(_np.int16)\n\n\ndef ctl_blobs(mask, limit=40, min_n=1, img=None, static=None):\n    \"\"\"Blobs of a boolean (h, w) mask, largest first (8-connected 4 px cells, so fragments within a cell join);\n    with img (h, w, 3) each blob also gets its mean colour; with static (h, w) bool, blob.static = at least 90% of\n    its pixels are static.\"\"\"\n    h, w = mask.shape\n    C = CTL_CELL\n    H2, W2 = -(-h // C) * C, -(-w // C) * C\n    m = _np.zeros((H2, W2), bool)\n    m[:h, :w] = mask\n    cm = m.reshape(H2 // C, C, W2 // C, C).any(axis=(1, 3))\n    ys, xs = _np.nonzero(cm)\n    if len(ys) == 0:\n        return []\n    on = set(zip(ys.tolist(), xs.tolist()))\n    lab = _np.zeros(cm.shape, _np.int32)\n    n = 0\n    for cell in list(on):\n        if cell not in on:\n            continue\n        n += 1\n        on.discard(cell)\n        stack = [cell]\n        while stack:\n            cy, cx = stack.pop()\n            lab[cy, cx] = n\n            for nb in ((cy - 1, cx - 1), (cy - 1, cx), (cy - 1, cx + 1), (cy, cx - 1), (cy, cx + 1),\n                       (cy + 1, cx - 1), (cy + 1, cx), (cy + 1, cx + 1)):\n                if nb in on:\n                    on.discard(nb)\n                    stack.append(nb)\n    plab = _np.repeat(_np.repeat(lab, C, 0), C, 1)[:h, :w]\n    plab = _np.where(mask, plab, 0).ravel()\n    cnt = _np.bincount(plab, minlength=n + 1)\n    order = [int(i) for i in _np.argsort(-cnt[1:], kind='stable') + 1 if cnt[i] >= min_n][:limit]\n    if not order:\n        return []\n    X = _np.tile(_np.arange(w), h)\n    Y = _np.repeat(_np.arange(h), w)\n    sx = _np.bincount(plab, weights=X, minlength=n + 1)\n    sy = _np.bincount(plab, weights=Y, minlength=n + 1)\n    sel = plab > 0\n    lb, xb, yb = plab[sel], X[sel], Y[sel]\n    x0 = _np.full(n + 1, w)\n    y0 = _np.full(n + 1, h)\n    x1 = _np.zeros(n + 1, int)\n    y1 = _np.zeros(n + 1, int)\n    _np.minimum.at(x0, lb, xb)\n    _np.minimum.at(y0, lb, yb)\n    _np.maximum.at(x1, lb, xb)\n    _np.maximum.at(y1, lb, yb)\n    if img is not None and img.shape[:2] == (h, w):\n        px = img.reshape(-1, 3)[sel]\n        col = [_np.bincount(lb, weights=px[:, j], minlength=n + 1) for j in range(3)]\n    else:\n        col = None\n    stc = (_np.bincount(lb, weights=static.ravel()[sel].astype(_np.float64), minlength=n + 1)\n           if static is not None and static.shape == (h, w) else None)\n    gx, gy = 1000.0 / w, 1000.0 / h\n    out = []\n    for i in order:\n        c = cnt[i]\n        rgb = (int(col[0][i] / c), int(col[1][i] / c), int(col[2][i] / c)) if col is not None else (0, 0, 0)\n        out.append(Blob(int((sx[i] / c + 0.5) * gx), int((sy[i] / c + 0.5) * gy),\n                        max(1, int((x1[i] - x0[i] + 1) * gx)), max(1, int((y1[i] - y0[i] + 1) * gy)), int(c),\n                        int(x0[i] * gx), int(y0[i] * gy), int((x1[i] + 1) * gx) - 1, int((y1[i] + 1) * gy) - 1,\n                        *rgb, static=bool(stc is not None and stc[i] >= 0.9 * c)))\n    return out\n\n\ndef ctl_motion_mask(cur, prev, tol=CTL_TOL):\n    \"\"\"Fast channel-wise motion mask (avoids 3D abs/max allocation).\"\"\"\n    m = _np.abs(cur[..., 0] - prev[..., 0]) > tol\n    m |= _np.abs(cur[..., 1] - prev[..., 1]) > tol\n    m |= _np.abs(cur[..., 2] - prev[..., 2]) > tol\n    return m\n\n\ndef ctl_color_mask(img, name):\n    \"\"\"Vectorized hue/saturation mask for a named colour (never confuses grey with green/red/blue).\"\"\"\n    nm = str(name).strip().lower()\n    nm = {'grey': 'gray', 'violet': 'purple', 'magenta': 'pink', 'aqua': 'cyan', 'lime': 'green', 'dark': 'black'}.get(nm, nm)\n    r = img[..., 0].astype(_np.float32)\n    g = img[..., 1].astype(_np.float32)\n    b = img[..., 2].astype(_np.float32)\n    mx = _np.maximum(_np.maximum(r, g), b)\n    mn = _np.minimum(_np.minimum(r, g), b)\n    df = mx - mn\n    if nm == 'black':\n        return mx < 45.0\n    if nm == 'white':\n        return (mx > 210.0) & (df < 42.0)\n    if nm == 'gray':\n        return (mx >= 45.0) & (mx <= 210.0) & (df < 28.0)\n    sat = df / _np.maximum(mx, 1.0)\n    alive = (mx > 55.0) & (df > 26.0) & (sat > 0.25)\n    h = _np.zeros_like(mx)\n    nz = df > 1e-3\n    m_r = nz & (mx == r)\n    m_g = nz & (~m_r) & (mx == g)\n    m_b = nz & (~m_r) & (~m_g)\n    h[m_r] = (60.0 * ((g[m_r] - b[m_r]) / df[m_r])) % 360.0\n    h[m_g] = 60.0 * ((b[m_g] - r[m_g]) / df[m_g]) + 120.0\n    h[m_b] = 60.0 * ((r[m_b] - g[m_b]) / df[m_b]) + 240.0\n    if nm == 'red':\n        return alive & ((h < 18.0) | (h >= 340.0))\n    if nm == 'orange':\n        return alive & (h >= 18.0) & (h < 45.0)\n    if nm == 'yellow':\n        return alive & (h >= 45.0) & (h < 72.0)\n    if nm == 'green':\n        return alive & (h >= 72.0) & (h < 165.0)\n    if nm == 'cyan':\n        return alive & (h >= 165.0) & (h < 200.0)\n    if nm == 'blue':\n        return alive & (h >= 200.0) & (h < 260.0)\n    if nm == 'purple':\n        return alive & (h >= 260.0) & (h < 305.0)\n    if nm == 'pink':\n        return alive & (h >= 305.0) & (h < 340.0)\n    return _np.zeros(img.shape[:2], dtype=bool)\n\n\ndef ctl_still(cur, prev):\n    \"\"\"True when (almost) no pixel of the game area changed between two controller views.\"\"\"\n    if cur is None or prev is None or cur.shape != prev.shape:\n        return False\n    return int(ctl_motion_mask(cur, prev, CTL_TOL).sum()) < CTL_STILL_PX\n\n\n_DIRS = {'a': (-1, 0), 'arrowleft': (-1, 0), 'left': (-1, 0), 'd': (1, 0), 'arrowright': (1, 0), 'right': (1, 0),\n         'w': (0, -1), 'arrowup': (0, -1), 'up': (0, -1), 's': (0, 1), 'arrowdown': (0, 1), 'down': (0, 1)}\n\n\ndef ctl_keys_dir(cmd):\n    \"\"\"Unit direction (x, y on the 0-999 grid, y down) of the movement keys in a command line, or None:\n    'hold d+w+Mouse 500 500' -> (0.71, -0.71); opposite keys cancel; no movement keys -> None.\"\"\"\n    if not cmd:\n        return None\n    dirs = {_DIRS[t] for t in _re.split(r'[\\s;+,]+', str(cmd).lower()) if t in _DIRS}\n    ux, uy = sum(d[0] for d in dirs), sum(d[1] for d in dirs)\n    if ux == 0 and uy == 0:\n        return None\n    m = _math.hypot(ux, uy)\n    return (ux / m, uy / m)\n\n\ndef _near_rgb(a, b, tol=48):\n    return max(abs(a[0] - b[0]), abs(a[1] - b[1]), abs(a[2] - b[2])) <= tol\n\n\ndef _gray(v):\n    return v[..., 0] * 0.299 + v[..., 1] * 0.587 + v[..., 2] * 0.114\n\n\n_WIN = {}\n\n\ndef ctl_scene_shift(prev, cur, static=None):\n    \"\"\"(dx, dy, strength): how far (px) the scene as a whole moved from prev to cur, i.e. the camera scrolling.\n    Candidate shifts are the top peaks of a phase correlation (static pixels, the HUD, left out); the one kept is\n    the shift that explains most of the change between the two views, and only if it explains most of it and a\n    sizeable part of the view (a few sprites moving together do not make a scroll).\n    (0, 0, 1.0) = the scene did not scroll; strength 0 = unknown (a flash, a fade, a new screen).\"\"\"\n    if prev is None or cur is None or prev.shape != cur.shape:\n        return 0, 0, 0.0\n    h, w = cur.shape[:2]\n    area = h * w\n    live = _np.ones((h, w), bool) if static is None or static.shape != (h, w) else ~static\n    c0 = int(((_np.abs(cur - prev).max(-1) > CTL_TOL) & live).sum())\n    if c0 < max(20, 0.03 * area):                  # little changed: sprites moved, the scene did not scroll\n        return 0, 0, 1.0\n    big = 0.0 if c0 >= 0.25 * area else 1.0       # a large unexplained change = unknown\n    a, b = _gray(prev).astype(_np.float32), _gray(cur).astype(_np.float32)\n    if not live.all():\n        a[~live] = a[live].mean()\n        b[~live] = b[live].mean()\n    win = _WIN.get((h, w))\n    if win is None:\n        win = _WIN[(h, w)] = _np.outer(_np.hanning(h), _np.hanning(w)).astype(_np.float32)\n    F = _np.fft.rfft2((a - a.mean()) * win)\n    G = _np.fft.rfft2((b - b.mean()) * win)\n    R = G * _np.conj(F)\n    R /= _np.abs(R) + 1e-9\n    r = _np.fft.irfft2(R, s=(h, w))\n    r[0, 0] = -1.0                                 # no shift is the default, not a candidate\n    best = None\n    for i in _np.argpartition(r.ravel(), -5)[-5:]:\n        dy, dx = divmod(int(i), w)\n        dy, dx = (dy - h if dy > h // 2 else dy), (dx - w if dx > w // 2 else dx)\n        if abs(dx) >= w // 3 or abs(dy) >= h // 3:\n            continue\n        ys, xs = slice(max(0, dy), h + min(0, dy)), slice(max(0, dx), w + min(0, dx))\n        ys0, xs0 = slice(max(0, -dy), h + min(0, -dy)), slice(max(0, -dx), w + min(0, -dx))\n        c, m = cur[ys, xs], live[ys, xs]\n        cg = int(((_np.abs(c - prev[ys0, xs0]).max(-1) > CTL_TOL) & m).sum())\n        cz = int(((_np.abs(c - prev[ys, xs]).max(-1) > CTL_TOL) & m).sum())\n        if cg <= 0.5 * cz and cz - cg >= 0.03 * area and (best is None or cz - cg > best[0]):\n            best = (cz - cg, dx, dy, 1.0 - cg / max(1, cz))\n    if best is None:\n        return 0, 0, big\n    return best[1], best[2], best[3]\n\n\ndef _key_events(h):\n    \"\"\"How many times the held keys changed over a track's history.\"\"\"\n    return sum(1 for p, q in zip(h, list(h)[1:]) if (p[0], p[1]) != (q[0], q[1]))\n\n\ndef _responses(h):\n    \"\"\"How many key changes the track answered by moving along the new keys (in that observation or the next):\n    a correlation can rest on one lucky sample, this counts separate answers.\"\"\"\n    h = list(h)\n    n = 0\n    for i in range(1, len(h)):\n        ux, uy = h[i][0], h[i][1]\n        if (ux, uy) == (h[i - 1][0], h[i - 1][1]) or (ux, uy) == (0.0, 0.0):\n            continue\n        # a move along the new keys: at least 3 units their way, and more their way than across them (terrain\n        # whose outline shifts as it scrolls in can wobble the keys' way by chance while it mostly moves across)\n        if any(h[j][2] * ux + h[j][3] * uy >= max(3.0, abs(h[j][2] * uy - h[j][3] * ux))\n               for j in (i, i + 1) if j < len(h) and (h[j][0], h[j][1]) == (ux, uy)):\n            n += 1\n    return n\n\n\ndef _sprite(b):\n    \"\"\"Shaped like a sprite: bars and lines are not, nor are chunks of ground or sky.\"\"\"\n    return max(b.w, b.h) <= 3.5 * min(b.w, b.h) and max(b.w, b.h) <= 180\n\n\ndef _worldly(h):\n    \"\"\"Most of a track's own moves were made by distant objects too: it is part of the world.\"\"\"\n    mov = [s for s in h if abs(s[2]) + abs(s[3]) >= 3]\n    shr = sum(1 for s in mov if len(s) > 6 and s[6])\n    return shr >= 3 and shr >= 0.4 * len(mov)\n\n\nclass CtlTracker:\n    \"\"\"Follows the objects of the game area from observation to observation (whoever plays, actor or controller)\n    and finds the player: the object whose motion follows the movement keys, i.e. changes when they change (it\n    stops, turns, starts with them). Motion is measured relative to the scene, whose own shift (the camera\n    scrolling) is found by phase correlation, so scrolling ground does not count as moving; objects that drift, fly\n    in formation or fall like rain move the same whatever the keys do and are not taken for the player. The keys\n    must have changed CTL_ME_EV times while the object was followed (chance agreement over fewer changes is\n    common), else me() is None. When the scene scrolls against the keys the camera follows the player, who then\n    keeps its place on screen like the HUD and parallax layers do: me() is None and describe() says so.\n    Pixels unchanged for CTL_STATIC_S are static (HUD text, labels, walls).\n    Objects = blobs of each colour (8 levels per channel) that is neither the background nor a large area.\"\"\"\n\n    def __init__(self):\n        self.prior = None                          # (rgb, pixels) of the last player, kept across scene changes\n        self.reset()\n\n    def reset(self):\n        self.view = self.prev = None\n        self.changed_t = None\n        self.tracks = []\n        self.t = 0.0\n        self.moves = 0                             # observations with movement keys held since the reset\n        self.u_prev = (0.0, 0.0)\n        self.shift = (0.0, 0.0, 0.0)               # scene shift of the last observation (grid units) and strength\n        self.ghist = _collections.deque(maxlen=40)  # (keys, -scene shift) samples: does the camera follow?\n        self.follow = False\n        self.follow_known = False                  # enough key changes seen to tell whether the camera follows\n        self.me_ref = None                         # the player's track, kept while it lives\n        self._me = (None, None)                    # (t, me_track() result) cache\n\n    def static_mask(self):\n        if self.changed_t is None:\n            return None\n        return (self.t - self.changed_t) >= CTL_STATIC_S\n\n    def update(self, view, t, cmd=None, scene_change=False):\n        \"\"\"view: ctl_view() of this observation; cmd: the command line whose inputs were held during the interval\n        that just ended (None when none or expired); scene_change: drop the tracks (the prior colour stays).\"\"\"\n        if view is None:\n            return\n        if self.view is not None and view.shape != self.view.shape:\n            self.reset()\n        static = self.static_mask()\n        self.prev, self.view, self.t = self.view, view, float(t)\n        if self.changed_t is None:\n            self.changed_t = _np.full(view.shape[:2], self.t, _np.float32)\n        elif self.prev is not None:\n            self.changed_t[_np.abs(view - self.prev).max(-1) > CTL_TOL] = self.t\n        if scene_change:\n            self.tracks = []\n            self.ghist.clear()\n            self.follow = self.follow_known = False\n        self.last_cmd, self.last_scene = cmd, bool(scene_change)   # (for recordings)\n        u = ctl_keys_dir(cmd) or (0.0, 0.0)\n        self.moves += u != (0.0, 0.0)\n        h, w = view.shape[:2]\n        if self.prev is not None and not scene_change:\n            dx, dy, pk = ctl_scene_shift(self.prev, view, static)\n            self.shift = (dx * 1000.0 / w, dy * 1000.0 / h, pk)\n        else:\n            self.shift = (0.0, 0.0, 0.0)\n        gx, gy, pk = self.shift\n        if pk >= CTL_SHIFT_MIN:\n            self.ghist.append((u[0], u[1], -gx, -gy, self.u_prev[0], self.u_prev[1]))\n            if len(self.ghist) >= 10 and _key_events(self.ghist) >= CTL_ME_EV:\n                r, gain = self._fit(self.ghist)\n                # (hysteresis: once the camera is seen to follow, a few quiet observations do not undo it)\n                self.follow = (r >= 0.6 and gain >= 2.0) or (self.follow and r >= 0.35)\n                self.follow_known = True\n        self._match(self._objects(view), u)\n        self.u_prev = u\n\n    def _objects(self, view):\n        h, w, _ = view.shape\n        q = (view >> 5).astype(_np.int32)\n        code = (q[..., 0] << 6) | (q[..., 1] << 3) | q[..., 2]\n        counts = _np.bincount(code.ravel(), minlength=512)\n        total = float(h * w)\n        order = _np.argsort(-counts, kind='stable')\n        out, static = [], self.static_mask()\n        for c in order[:24]:\n            nc = counts[c]\n            if nc < 3:\n                break\n            if nc > 0.2 * total:                   # the background, floors, sky: not one object\n                continue\n            out.extend(b for b in ctl_blobs(code == c, limit=12, min_n=2, img=view, static=static)\n                       if b.n <= 0.04 * total and b.w <= 300 and b.h <= 300)\n            if len(out) >= 80:\n                break\n        return out\n\n    def _match(self, objs, u):\n        t, cand = self.t, {}\n        gx, gy, pk = self.shift\n        known_shift = pk >= CTL_SHIFT_MIN\n        for i, tr in enumerate(self.tracks):\n            for j, b in enumerate(objs):\n                r = b.n / max(1, tr['n'])\n                if 0.5 <= r <= 2.0 and _near_rgb(b.rgb, tr['rgb']):\n                    d = _math.hypot(b.x - tr['x'], b.y - tr['y'])\n                    if known_shift:                # or it moved with the scene\n                        d = min(d, _math.hypot(b.x - tr['x'] - gx, b.y - tr['y'] - gy))\n                    if d <= CTL_TRACK_R:\n                        cand.setdefault(i, []).append((d, j))\n        pairs = []\n        for i, lst in cand.items():\n            lst.sort()\n            pairs.extend((d, i, j) for d, j in lst)\n        pairs.sort()\n        ti, oj = set(), set()\n        matched = []\n        for d, i, j in pairs:\n            if i in ti or j in oj:\n                continue\n            ti.add(i)\n            oj.add(j)\n            lst = cand[i]\n            # a look-alike nearly as close (textures, formations): the match may be wrong, so it is no evidence\n            amb = len(lst) > 1 and lst[1][0] < max(1.5 * lst[0][0], lst[0][0] + 15)\n            matched.append((self.tracks[i], objs[j], amb))\n        # this observation's raw moves: a move that objects far away made too is the world's (a scroll too faint\n        # to measure, e.g. a dark scene, or a formation), not one object's own\n        mv = [(b.x, b.y, b.x - tr['x'], b.y - tr['y'], max(b.w, b.h)) for tr, b, amb in matched if not b.static]\n        mv = _np.array(mv, _np.float32).reshape(-1, 5)\n        for tr, b, amb in matched:\n            if not amb and known_shift:\n                dx, dy = b.x - tr['x'], b.y - tr['y']\n                rx, ry = dx - gx, dy - gy          # its own move, the scene's taken out\n                shared = False\n                m = _math.hypot(dx, dy)\n                if m >= 4 and len(mv) > 2:\n                    far = _np.hypot(mv[:, 0] - b.x, mv[:, 1] - b.y) > _np.maximum(120.0, 0.75 * (mv[:, 4] + max(b.w, b.h)))\n                    same = _np.hypot(mv[:, 2] - dx, mv[:, 3] - dy) <= max(5.0, 0.25 * m)\n                    shared = int((far & same).sum()) >= 2\n                tr['hist'].append((u[0], u[1], rx, ry, self.u_prev[0], self.u_prev[1], shared))\n                if u != (0.0, 0.0) and rx * u[0] + ry * u[1] >= 3:\n                    tr['mt'] = t                   # last time it moved along the keys\n            dt_tr = max(0.05, t - tr['seen']) if tr.get('seen') is not None else 0.2\n            if dt_tr <= 0.8:\n                ivx, ivy = (b.x - tr['x']) / dt_tr, (b.y - tr['y']) / dt_tr\n                pvx, pvy = tr.get('vx', ivx), tr.get('vy', ivy)\n                vx, vy = 0.55 * ivx + 0.45 * pvx, 0.55 * ivy + 0.45 * pvy\n            else:\n                vx, vy = 0.0, 0.0\n            tr.update(x=b.x, y=b.y, n=b.n, rgb=b.rgb, blob=b, seen=t, vx=vx, vy=vy)\n        pr = self.prior\n        for j, b in enumerate(objs):\n            if j in oj:\n                continue\n            known = pr is not None and _near_rgb(b.rgb, pr[0]) and 0.5 <= b.n / max(1, pr[1]) <= 2.0\n            self.tracks.append({'x': b.x, 'y': b.y, 'n': b.n, 'rgb': b.rgb, 'blob': b, 'seen': t, 'known': known,\n                                'hist': _collections.deque(maxlen=24), 'mt': -1e9, 'vx': 0.0, 'vy': 0.0})\n        self.tracks = [tr for tr in self.tracks if t - tr['seen'] <= 1.0][-150:]\n\n    @staticmethod\n    def _fit(h):\n        \"\"\"(correlation, gain) of a track's moves with the held keys over its history, best of lag 0 and lag 1\n        (the keys of this interval or of the one before); keys that never changed give (0, 0).\"\"\"\n        n = len(h)\n        best = (0.0, 0.0)\n        for k in (0, 4):\n            mux = sum(s[k] for s in h) / n\n            muy = sum(s[k + 1] for s in h) / n\n            mdx = sum(s[2] for s in h) / n\n            mdy = sum(s[3] for s in h) / n\n            cov = vu = vd = 0.0\n            for s in h:\n                ax, ay, bx, by = s[k] - mux, s[k + 1] - muy, s[2] - mdx, s[3] - mdy\n                cov += ax * bx + ay * by\n                vu += ax * ax + ay * ay\n                vd += bx * bx + by * by\n            if vu < 0.5 or vd < 1e-6:\n                continue\n            r = cov / _math.sqrt(vu * vd)\n            if r > best[0]:\n                best = (r, cov / vu)\n        return best\n\n    def me_track(self):\n        \"\"\"The player's track (its 'blob' is in this observation), or None.\"\"\"\n        if self._me[0] == self.t:\n            return self._me[1]\n        best = None\n        scrolls = sum(1 for g in self.ghist if g[2] or g[3])\n        if not self.follow and (self.follow_known or scrolls < 2):\n            # (while the scene scrolls and it is not yet clear whether the camera follows the player, wait)\n            # when the camera follows the player, everything fixed on screen (HUD, sky, parallax layers, the\n            # player) moves against the scene alike, so the player cannot be told apart by its motion: None\n            cands = []\n            for tr in self.tracks:\n                h, kn, b = tr['hist'], tr['known'], tr['blob']\n                tr['r'] = 0.0\n                if (tr['seen'] != self.t or b.static or len(h) < (4 if kn else CTL_ME_N)\n                        or _key_events(h) < (1 if kn else CTL_ME_EV) or _responses(h) < (1 if kn else 2)\n                        or not _sprite(b) or _worldly(h)):\n                    continue\n                r, gain = self._fit(h)\n                tr['r'] = r\n                if r >= (CTL_ME_R - 0.1 if kn else CTL_ME_R) and gain >= 2.0:\n                    cands.append(tr)\n            if cands:\n                best = max(cands, key=lambda tr: tr['r'])\n                # fragments of one sprite move together: the largest qualifying one close by stands for it\n                near = [tr for tr in cands if _math.hypot(tr['x'] - best['x'], tr['y'] - best['y']) < 60]\n                best = max(near, key=lambda tr: tr['n'])\n                self.prior = (best['rgb'], best['n'])\n            else:\n                # the player found before keeps the role while its track lives (missed matches up to 0.6 s: a\n                # sprite flickers or touches its own shots) and its moves do not go against the keys, also when\n                # no movement keys are held for a while; its blob is then where it was last seen\n                last = self.me_ref\n                if (last is not None and self.t - last['seen'] <= 0.6 and not last['blob'].static\n                        and _sprite(last['blob']) and not _worldly(last['hist'])\n                        and any(tr is last for tr in self.tracks)):\n                    h = last['hist']\n                    if _key_events(h) < CTL_ME_EV or self._fit(h)[0] >= 0.3:\n                        best = last\n        self.me_ref = best\n        self._me = (self.t, best)\n        return best\n\n    def me(self):\n        \"\"\"The player's blob in this observation, or None.\"\"\"\n        tr = self.me_track()\n        return tr['blob'] if tr is not None else None\n\n    def vel_of(self, x, y, rgb=None):\n        best, bd = None, 55.0\n        for tr in self.tracks:\n            if self.t - tr['seen'] > 0.4:\n                continue\n            if rgb is not None and not _near_rgb(tr['rgb'], rgb, tol=70):\n                continue\n            d = _math.hypot(tr['x'] - x, tr['y'] - y)\n            if d < bd:\n                bd, best = d, tr\n        return (float(best['vx']), float(best['vy'])) if best is not None else (0.0, 0.0)\n\n    def describe(self):\n        \"\"\"One line for the coach about the player.\"\"\"\n        tr = self.me_track()\n        if tr is not None:\n            b = tr['blob']\n            return (f'  player (its motion followed your movement keys over {len(tr[\"hist\"])} observations): {b!r} '\n                    f'rgb({b.r},{b.g},{b.b}) = s.me()')\n        if self.moves < 8:\n            return '  player: not identified yet (s.me() is None until movement keys have moved it)'\n        if self.follow:\n            return ('  player: the scene scrolls against your movement keys, so the camera follows the player, who '\n                    'keeps its place on screen (usually near the middle; s.me() is None: steer by the scene)')\n        return '  player: no object followed the movement keys (s.me() is None; find it by colour)'\n\n\ndef ctl_palette(cur, prev=None, k=9, tracker=None):\n    \"\"\"Text for the coach: the main colours of the game area with their largest blobs (static ones marked), what\n    moved, and (with a tracker) which object is the player.\"\"\"\n    h, w, _ = cur.shape\n    static = tracker.static_mask() if tracker is not None else None\n    q = (cur >> 5).astype(_np.int32)\n    code = (q[..., 0] << 6) | (q[..., 1] << 3) | q[..., 2]\n    counts = _np.bincount(code.ravel(), minlength=512)\n    total = float(h * w)\n    lines, shown, bg = [], 0, None\n    for c in _np.argsort(-counts, kind='stable'):\n        nc = counts[c]\n        if nc < max(4, total * 0.0002) or shown >= k:\n            break\n        mask = code == c\n        r, g, b = (int(v) for v in cur[mask].mean(0))\n        share = nc / total\n        if not lines and share >= 0.25:\n            lines.append(f'  background ({r},{g},{b}) {share:.0%}')\n            bg = (r, g, b)\n            continue\n        if bg is not None and max(abs(r - bg[0]), abs(g - bg[1]), abs(b - bg[2])) < CTL_TOL:\n            continue                                  # too close to the background to find by colour\n        bl = ctl_blobs(mask, limit=999, min_n=2, static=static)\n        if not bl:\n            continue\n        shown += 1\n        more = f' (+{len(bl) - 6} more)' if len(bl) > 6 else ''\n        lines.append(f'  ({r},{g},{b}) {100 * share:.1f}%: ' + ' '.join(map(repr, bl[:6])) + more)\n    if prev is not None and prev.shape == cur.shape:\n        mm = ctl_motion_mask(cur, prev, CTL_TOL)\n        mv = ctl_blobs(mm, limit=6, min_n=2, img=cur)\n        lines.append('  moving now: ' + (' '.join(map(repr, mv)) if mv else 'nothing'))\n        if V34_CTL_V2 and int(mm.sum()) >= 4:\n            mc = _np.bincount(code[mm].ravel(), minlength=512)\n            m_parts = []\n            for c in _np.argsort(-mc, kind='stable')[:10]:\n                if mc[c] < 3 or len(m_parts) >= 5:\n                    break\n                mmask = mm & (code == c)\n                mr, mg, mb = (int(v) for v in cur[mmask].mean(0))\n                if bg is not None and max(abs(mr - bg[0]), abs(mg - bg[1]), abs(mb - bg[2])) < CTL_TOL:\n                    continue\n                mbl = ctl_blobs(mmask, limit=3, min_n=2, static=static)\n                if mbl:\n                    m_parts.append(f'({mr},{mg},{mb}): ' + ' '.join(map(repr, mbl[:2])))\n            if m_parts:\n                lines.append('  moving colours: ' + ' | '.join(m_parts))\n    if tracker is not None:\n        lines.append(tracker.describe())\n    return '\\n'.join(lines)\n\n\nclass CtlState:\n    \"\"\"What a controller call gets as `s`.\"\"\"\n\n    def __init__(self, cur, prev, mem, t, n, last, tracker=None):\n        self._cur, self._prev, self._cache = cur, prev, {}\n        self.mem, self.t, self.n, self.last = mem, t, n, last\n        self.W = self.H = 1000\n        self.seen = {}                                # query -> blobs it found in this call (trace)\n        self._tracker = tracker if tracker is not None and tracker.view is cur else None\n        self._static = self._tracker.static_mask() if self._tracker is not None else None\n        sh = self._tracker.shift if self._tracker is not None else (0.0, 0.0, 0.0)\n        self.shift = (int(round(sh[0])), int(round(sh[1]))) if sh[2] >= CTL_SHIFT_MIN else (0, 0)   # camera moved\n\n    def find(self, rgb, tol=CTL_TOL, min_n=1):\n        key = ('f', tuple(int(v) for v in list(rgb)[:3]), int(tol), int(min_n))\n        if key not in self._cache:\n            d = _np.abs(self._cur - _np.array(key[1], dtype=_np.int16)).max(-1)\n            self._cache[key] = ctl_blobs(d <= tol, min_n=min_n, img=self._cur, static=self._static)\n        if len(self.seen) < 12:\n            self.seen[('find', key[1], key[2])] = self._cache[key]\n        return list(self._cache[key])\n\n    def moving(self, tol=CTL_TOL, min_n=1):\n        key = ('m', int(tol), int(min_n))\n        if key not in self._cache:\n            if self._prev is None or self._prev.shape != self._cur.shape:\n                self._cache[key] = []\n            else:\n                self._cache[key] = ctl_blobs(ctl_motion_mask(self._cur, self._prev, tol), min_n=min_n,\n                                             img=self._cur, static=self._static)\n        if len(self.seen) < 12:\n            self.seen[('moving', key[1])] = self._cache[key]\n        return list(self._cache[key])\n\n    def color(self, name, min_n=1):\n        \"\"\"Hue/saturation blob finder ('red','orange','yellow','green','cyan','blue','purple','pink','white','black').\"\"\"\n        nm = str(name).strip().lower()\n        key = ('c', nm, int(min_n))\n        if key not in self._cache:\n            self._cache[key] = ctl_blobs(ctl_color_mask(self._cur, nm), min_n=min_n,\n                                         img=self._cur, static=self._static)\n        if len(self.seen) < 12:\n            self.seen[('color', nm)] = self._cache[key]\n        return list(self._cache[key])\n\n    def me(self):\n        \"\"\"The player: the object that has been moving along the held movement keys, or None.\"\"\"\n        if 'me' not in self._cache:\n            self._cache['me'] = self._tracker.me() if self._tracker is not None else None\n        if len(self.seen) < 12:\n            b = self._cache['me']\n            self.seen[('me',)] = [b] if b is not None else []\n        return self._cache['me']\n\n    @staticmethod\n    def _xy(a):\n        return (a.x, a.y) if isinstance(a, Blob) else (float(a[0]), float(a[1]))\n\n    def dist(self, a, b):\n        (ax, ay), (bx, by) = self._xy(a), self._xy(b)\n        return _math.hypot(ax - bx, ay - by)\n\n    def nearest(self, blobs, x, y=None):\n        p = self._xy(x) if y is None else (float(x), float(y))\n        blobs = [b for b in (blobs or []) if isinstance(b, Blob)]\n        return min(blobs, key=lambda b: (b.x - p[0]) ** 2 + (b.y - p[1]) ** 2) if blobs else None\n\n    def pixel(self, x, y):\n        h, w, _ = self._cur.shape\n        px = int(min(w - 1, max(0, x * w / 1000.0)))\n        py = int(min(h - 1, max(0, y * h / 1000.0)))\n        return tuple(int(v) for v in self._cur[py, px])\n\n    def vel(self, b):\n        \"\"\"Estimated (vx, vy) in 0-999 grid units/s for blob or (x, y) point.\"\"\"\n        if b is None or self._tracker is None:\n            return (0.0, 0.0)\n        x, y = self._xy(b)\n        rgb = b.rgb if isinstance(b, Blob) else None\n        return self._tracker.vel_of(x, y, rgb)\n\n    def lead(self, target, shooter, speed=700.0):\n        \"\"\"Intercept (ix, iy) on 0-999 grid aiming at moving target from shooter at projectile speed (grid/s).\"\"\"\n        tx, ty = self._xy(target)\n        sx, sy = self._xy(shooter)\n        vx, vy = self.vel(target)\n        spd = max(50.0, float(speed))\n        dt = min(0.8, _math.hypot(tx - sx, ty - sy) / spd)\n        return (int(max(0, min(999, round(tx + vx * dt)))), int(max(0, min(999, round(ty + vy * dt)))))\n\n    @staticmethod\n    def _kset(keys):\n        if str(keys).lower().startswith('arrow'):\n            return ('ArrowLeft', 'ArrowRight', 'ArrowUp', 'ArrowDown')\n        return ('a', 'd', 'w', 's')\n\n    def steer(self, src, dst, keys='wasd', dead=25):\n        \"\"\"Movement keys string ('a+w', 'd', '') to move src toward dst.\"\"\"\n        (sx, sy), (tx, ty) = self._xy(src), self._xy(dst)\n        L, R, U, D = self._kset(keys)\n        ks = []\n        if tx - sx < -dead: ks.append(L)\n        elif tx - sx > dead: ks.append(R)\n        if ty - sy < -dead: ks.append(U)\n        elif ty - sy > dead: ks.append(D)\n        return '+'.join(ks)\n\n    def dodge(self, hazards, p, r=160, keys='wasd', margin=90):\n        \"\"\"Repulsive movement keys string away from nearby/approaching hazards and screen walls.\"\"\"\n        px, py = self._xy(p)\n        fx = fy = 0.0\n        r2 = float(r) * float(r)\n        for h in (hazards or ()):\n            hx, hy = self._xy(h)\n            dx, dy = px - hx, py - hy\n            d2 = dx * dx + dy * dy\n            if d2 < 1.0 or d2 > r2:\n                continue\n            d = _math.sqrt(d2)\n            vx, vy = self.vel(h)\n            approaching = 1.6 if (vx * dx + vy * dy) > 20.0 * d else 1.0\n            w = approaching / max(20.0, d2)\n            fx += dx * w; fy += dy * w\n        # soft wall repulsion so player never pins in corners\n        if px < margin: fx += (margin - px) / (margin * margin * 1.5)\n        elif px > 999 - margin: fx -= (px - (999 - margin)) / (margin * margin * 1.5)\n        if py < margin: fy += (margin - py) / (margin * margin * 1.5)\n        elif py > 999 - margin: fy -= (py - (999 - margin)) / (margin * margin * 1.5)\n        if _math.hypot(fx, fy) < 1e-5:\n            return ''\n        L, R, U, D = self._kset(keys)\n        mag = _math.hypot(fx, fy)\n        ks = []\n        if fx / mag < -0.35: ks.append(L)\n        elif fx / mag > 0.35: ks.append(R)\n        if fy / mag < -0.35: ks.append(U)\n        elif fy / mag > 0.35: ks.append(D)\n        return '+'.join(ks)\n\n    def rot_steer(self, pos, heading_xy, target, accel='ArrowUp', rev='ArrowDown', left='ArrowLeft', right='ArrowRight'):\n        \"\"\"Top-down car/ship rotational steering keys ('ArrowUp+ArrowRight', etc.) toward target given heading (hx, hy).\"\"\"\n        (px, py), (tx, ty) = self._xy(pos), self._xy(target)\n        hx, hy = float(heading_xy[0]), float(heading_xy[1])\n        hm = _math.hypot(hx, hy)\n        dx, dy = tx - px, ty - py\n        dm = _math.hypot(dx, dy)\n        if hm < 1e-3 or dm < 10.0:\n            return str(accel)\n        hx /= hm; hy /= hm; dx /= dm; dy /= dm\n        cross = hx * dy - hy * dx\n        dot = hx * dx + hy * dy\n        turn = right if cross > 0.14 else (left if cross < -0.14 else '')\n        if dot < -0.5:\n            return f'{rev}+{turn}' if turn else f'{rev}+{left}'\n        return f'{accel}+{turn}' if turn else str(accel)\n\n    def box(self, x0, y0, x1, y1):\n        \"\"\"(r, g, b, moved_frac) in 0-999 rectangle (rhythm lanes, upgrade buttons, ground-ahead, HUD).\"\"\"\n        h, w, _ = self._cur.shape\n        ix0 = max(0, min(w - 1, int(min(x0, x1) * w / 1000.0)))\n        ix1 = max(ix0 + 1, min(w, int(max(x0, x1) * w / 1000.0) + 1))\n        iy0 = max(0, min(h - 1, int(min(y0, y1) * h / 1000.0)))\n        iy1 = max(iy0 + 1, min(h, int(max(y0, y1) * h / 1000.0) + 1))\n        patch = self._cur[iy0:iy1, ix0:ix1]\n        m = patch.mean(axis=(0, 1))\n        mv = 0.0\n        if self._prev is not None and self._prev.shape == self._cur.shape:\n            mv = float(ctl_motion_mask(patch, self._prev[iy0:iy1, ix0:ix1], CTL_TOL).mean())\n        return (int(m[0]), int(m[1]), int(m[2]), round(mv, 3))\n\n    def row_x(self, y, target, tol=40, band=20):\n        \"\"\"Mean x (0-999) of pixels matching RGB tuple or colour name in y +- band, or None (racing/line).\"\"\"\n        h, w, _ = self._cur.shape\n        iy0 = max(0, min(h - 1, int((y - band) * h / 1000.0)))\n        iy1 = max(iy0 + 1, min(h, int((y + band) * h / 1000.0) + 1))\n        strip = self._cur[iy0:iy1]\n        if isinstance(target, str):\n            mask = ctl_color_mask(strip, target)\n        else:\n            rgb = _np.array([int(v) for v in list(target)[:3]], dtype=_np.int16)\n            mask = _np.abs(strip - rgb).max(-1) <= int(tol)\n        xs = _np.nonzero(mask)[1]\n        if xs.size < 2:\n            return None\n        return int(round((float(xs.mean()) + 0.5) * 1000.0 / w))\n\n    def grid(self, x0, y0, x1, y1, rows, cols):\n        \"\"\"Sample (rows x cols) cell centre mean RGBs inside 0-999 box (max 24x24).\"\"\"\n        R, C = max(1, min(24, int(rows))), max(1, min(24, int(cols)))\n        h, w, _ = self._cur.shape\n        out = []\n        dx, dy = (x1 - x0) / float(C), (y1 - y0) / float(R)\n        for r in range(R):\n            row = []\n            cy = int(max(0, min(h - 1, (y0 + (r + 0.5) * dy) * h / 1000.0)))\n            for c in range(C):\n                cx = int(max(0, min(w - 1, (x0 + (c + 0.5) * dx) * w / 1000.0)))\n                p = self._cur[max(0, cy - 1):min(h, cy + 2), max(0, cx - 1):min(w, cx + 2)].mean(axis=(0, 1))\n                row.append((int(p[0]), int(p[1]), int(p[2])))\n            out.append(row)\n        return out\n\n    def bfs(self, walkable, start, goal):\n        \"\"\"4-neighbour shortest path [(r, c), ...] from start to goal on 2D bool grid (<=64x64), or [].\"\"\"\n        if not walkable or not walkable[0]:\n            return []\n        R, C = min(64, len(walkable)), min(64, len(walkable[0]))\n        sr, sc = int(start[0]), int(start[1])\n        gr, gc = int(goal[0]), int(goal[1])\n        if not (0 <= sr < R and 0 <= sc < C and 0 <= gr < R and 0 <= gc < C):\n            return []\n        if (sr, sc) == (gr, gc):\n            return [(sr, sc)]\n        q = _collections.deque([(sr, sc)])\n        par = {(sr, sc): None}\n        while q:\n            r, c = q.popleft()\n            for nr, nc in ((r - 1, c), (r + 1, c), (r, c - 1), (r, c + 1)):\n                if 0 <= nr < R and 0 <= nc < C and (nr, nc) not in par and (walkable[nr][nc] or (nr, nc) == (gr, gc)):\n                    par[(nr, nc)] = (r, c)\n                    if (nr, nc) == (gr, gc):\n                        path = []\n                        cur = (gr, gc)\n                        while cur is not None:\n                            path.append(cur)\n                            cur = par[cur]\n                        path.reverse()\n                        return path\n                    q.append((nr, nc))\n        return []\n\n\nclass _Budget(Exception):\n    pass\n\n\ndef _limited(fn, args, max_lines=CTL_MAX_LINES):\n    \"\"\"Run fn(*args), counting only lines of controller code; too many raises _Budget inside it.\"\"\"\n    left = [max_lines]\n\n    def tracer(frame, event, arg):\n        if frame.f_code.co_filename != _CTL_FILE:\n            return None                               # helpers (s.find ...) run untraced\n        if event == 'line':\n            left[0] -= 1\n            if left[0] < 0:\n                raise _Budget('too many steps (a loop that does not end?)')\n        return tracer\n    old = _sys.gettrace()\n    _sys.settrace(tracer)\n    try:\n        return fn(*args)\n    finally:\n        _sys.settrace(old)\n\n\ndef ctl_source(text):\n    \"\"\"The controller code in a coach reply (the part after 'CODE:'), without fences or trailing prose.\"\"\"\n    t = text.strip()\n    in_fence = '```' in t\n    if in_fence:\n        parts = t.split('```')\n        if len(parts) >= 2:\n            t = parts[1]\n            if _re.match(r'^(python|py)\\b', t.lstrip(), _re.I):\n                t = _re.sub(r'^\\s*(?:python|py)\\b', '', t, count=1, flags=_re.I)\n    lines = [l.rstrip() for l in t.splitlines()]\n    ctrl_idx = next((i for i, l in enumerate(lines) if l.lstrip().startswith('def control')), None)\n    if ctrl_idx is None:\n        return ''\n    if in_fence:\n        start = next((i for i, l in enumerate(lines[:ctrl_idx + 1]) if l.strip()), ctrl_idx)\n    else:\n        start = ctrl_idx\n        while start > 0 and (not lines[start - 1].strip()\n                             or _re.match(r'^([A-Za-z_][A-Za-z0-9_]*\\s*=|def\\s+\\w+|\\s+|#)', lines[start - 1])):\n            if not _re.match(r'^([A-Za-z_][A-Za-z0-9_]*\\s*=|def\\s+\\w+|#)', lines[start - 1]):\n                if start < 2 or not lines[start - 1].startswith((' ', '\\t')):\n                    break\n            start -= 1\n    end = next((i for i in range(ctrl_idx + 1, len(lines)) if _FIELD.match(lines[i])), len(lines))\n    body = lines[start:end]\n    lead = min((len(l) - len(l.lstrip()) for l in body if l.strip()), default=0)\n    body = [l[lead:] for l in body]\n    while body and not body[-1].strip():\n        body.pop()\n    for cut in range(min(12, len(body))):             # drop prose written after the code until it parses\n        src = '\\n'.join(body[:len(body) - cut]).rstrip()\n        try:\n            _ast.parse(src)\n            return src\n        except SyntaxError:\n            continue\n    return '\\n'.join(body)\n\n\ndef ctl_compile(src):\n    \"\"\"(control function, '') or (None, reason). Static checks, then exec with a small set of builtins.\"\"\"\n    if not src or 'def control' not in src:\n        return None, 'no def control(s)'\n    src = '\\n'.join(l for l in src.splitlines() if not _IMPORT_OK.match(l) and not l.lstrip().startswith('#'))\n    if len(src) > CTL_SRC_MAX:                         # (comment lines do not count: they are dropped)\n        return None, f'too long ({len(src)} characters)'\n    try:\n        tree = _ast.parse(src)\n    except SyntaxError as e:\n        return None, f'syntax error line {e.lineno}: {e.msg}'\n    for node in _ast.walk(tree):\n        if isinstance(node, _BAD_NODES):\n            return None, f'{type(node).__name__} is not allowed'\n        if isinstance(node, _ast.Attribute) and node.attr.startswith('_'):\n            return None, f'attribute {node.attr} is not allowed'\n        if isinstance(node, _ast.Name) and (node.id in _BAD_NAMES or node.id.startswith('__')):\n            return None, f'{node.id} is not allowed'\n    g = dict(_MATH_NAMES)\n    g.update({'__builtins__': _SAFE_BUILTINS, 'math': _math, 'random': _random, 'Point': _make_point, 'Blob': Blob})\n    try:\n        _limited(exec, (compile(tree, _CTL_FILE, 'exec'), g), 5000)\n    except BaseException as e:\n        return None, f'{type(e).__name__}: {str(e)[:80]}'\n    fn = g.get('control')\n    if not callable(fn):\n        return None, 'no def control(s)'\n    return fn, ''\n\n\nclass Controller:\n    \"\"\"A compiled controller and its run state.\"\"\"\n\n    def __init__(self, fn, src, el):\n        self.fn, self.src = fn, src\n        self.t0 = self.renewed = el\n        self.mem, self.n, self.errors, self.still = {}, 0, 0, 0\n        self.last, self.last_t, self.err, self.on, self.stopped = '', -1e9, '', True, ''\n        self.trace = _collections.deque(maxlen=CTL_TRACE)   # (command or '(error)', {query: blobs found})\n        self.last_seen = {}\n\n    def call(self, cur, prev, el, tracker=None):\n        \"\"\"(command line, '') or (None, failure). An empty command line means: keep the current input.\"\"\"\n        s = CtlState(cur, prev, self.mem, el - self.t0, self.n, self.last, tracker)\n        t0 = _time.perf_counter()\n        why = ''\n        try:\n            out = _limited(self.fn, (s,))\n        except BaseException as e:\n            out, why = None, f'{type(e).__name__}: {str(e)[:100]}'\n        dt = _time.perf_counter() - t0\n        self.n += 1\n        if not why and dt > CTL_SLOW_S:\n            why = f'call took {dt * 1000:.0f} ms'\n        if not why and out is not None and not isinstance(out, str):\n            why = f'returned {type(out).__name__}, not a command line'\n        self.last_seen = s.seen\n        if why:\n            self.errors += 1\n            self.err = why\n            self.trace.append(('(error)', {q: len(b) for q, b in s.seen.items()}))\n            return None, why\n        out = (out or '').strip()\n        line = out.splitlines()[0].strip() if out else ''\n        if not line or line.upper().startswith('DONE') or parse_program(line):\n            self.errors = 0\n        self.trace.append((line, {q: len(b) for q, b in s.seen.items()}))\n        return line, ''\n\n    def status(self, el):\n        \"\"\"For the coach: running / paused, what each query found in the recent calls, what was sent.\"\"\"\n        if self.on:\n            head = f'running for {el - self.t0:.0f} s ({self.n} calls)'\n        else:\n            head = f'paused ({self.stopped}) after {self.n} calls; CODE: keep resumes it'\n        out = [head]\n        if self.trace:\n            hits, total = _collections.Counter(), _collections.Counter()\n            for _, seen in self.trace:\n                for q, k in seen.items():\n                    total[q] += 1\n                    hits[q] += k > 0\n            for q in list(total)[:8]:\n                name = (f's.find({q[1]}, tol={q[2]})' if q[0] == 'find' else f's.color({q[1]!r})' if q[0] == 'color'\n                        else 's.me()' if q[0] == 'me' else f's.moving(tol={q[1]})')\n                last = self.last_seen.get(q)\n                shown = (' '.join(f'{b!r} rgb({b.r},{b.g},{b.b})' for b in last[:4]) + (f' +{len(last) - 4}' if len(last) > 4 else '')\n                         if last else 'nothing')\n                out.append(f'  {name}: found something in {hits[q]} of the last {total[q]} calls; last call: {shown}')\n            cmds = _collections.Counter(c for c, _ in self.trace)\n            out.append(f'  commands (last {len(self.trace)} calls): '\n                       + ', '.join(f'{(c or \"(keep)\")[:60]} x{k}' for c, k in cmds.most_common(4)))\n        if self.err:\n            out.append(f'  last error: {self.err}')\n        return '\\n'.join(out)\n\n\nCTL_PLAN_EVERY_S = 6.0   # coach period while a controller plays\nPROBE_OPEN_S = 15.0     # start-step candidates play freely this long into a game\nMENU_SCREEN_RE = re.compile(r'title|main menu|start menu|pause menu|game menu|menu screen|on the menu|'\n                            r'start screen|splash|press (any key|a key|space|enter|start)|'\n                            r'click (to |on )?(start|play|begin|continue)|tap to (start|play)|'\n                            r'play button|start button|game ?over|you (died|lose|lost)|try again|retry|'\n                            r'continue\\?|paused|level (complete|cleared|select)|stage clear|victory|'\n                            r'you win|dialog|pop-?up|modal|enter (your )?name|loading', re.I)\n\n\ndef coach_reads_menu(notes):\n    \"\"\"The coach's latest SCREEN line names a screen that waits for a start / continue input.\"\"\"\n    screen = next((l for l in (notes or '').splitlines() if l.upper().startswith('SCREEN')), '')\n    return bool(MENU_SCREEN_RE.search(screen))\n\n\nCTL_COACH = \"\\nFast real-time games (shooters, dodging, racing / steering, paddle and ball, runners, flyers): your replies come every few seconds and the player's every half second, too slow to react. There, write CODE: a Python controller that runs every 0.2 s between replies and plays from the pixels. control(s) returns one line of commands (as above, 0-999 grid), '' to keep the current input, or 'DONE' to hand back. Return the whole input state every call, keys, pointer and fire together (hold ArrowLeft+Space; hold w+Mouse 610 340; wait 100 releases everything).\\n  s.me() -> the player once its motion has followed your movement keys (COLOURS says so); None while unsure (often): then find it by colour\\n  s.find((r, g, b), tol=30) -> blobs of that colour, largest first; blob.x, blob.y = centre, blob.w, blob.h = size, blob.n = pixels, blob.rgb = mean colour, blob.static = unchanged for 5 s (HUD text, labels, walls)\\n  s.moving() -> blobs that changed since the last call;  s.nearest(blobs, x, y) -> the closest blob or None\\n  s.dist(a, b) -> distance of blobs or (x, y) points;  s.mem -> dict kept between calls;  s.t -> seconds running;  math, random\\nUse s.me() when COLOURS names the player, else its colour; if you cannot find it, fire or keep still rather than hold one direction (that pins it in a corner). Skip static blobs when looking for enemies or targets. Take colours from COLOURS (approximate: tol 30-60). No imports, no while loops, no comments; keep it short. CONTROLLER shows what each s.find / s.moving found in the recent calls and the commands sent: fix a colour that finds nothing or the wrong objects. Example (aim at the nearest red enemy and fire, keep a distance):\\ndef control(s):\\n    p = s.me() or s.nearest(s.find((240, 240, 240)), 500, 500)\\n    foes = [f for f in s.find((200, 40, 40), tol=50) if not f.static]\\n    if not p or not foes:\\n        return 'hold Mouse 500 500'\\n    f = s.nearest(foes, p.x, p.y)\\n    away = 'a' if f.x > p.x else 'd'\\n    return f'hold {away}+Mouse {f.x} {f.y}'\\nPaddle / catcher / steering: move toward the target's x (or the track's centre): 'hold ArrowLeft' when it is left of you, 'hold ArrowRight' when right, '' when close.\\nCODE: keep keeps the running controller (and resumes it after a pause), CODE: none stops it. Menus, puzzles that need thought, idle / clicker and management games: CODE: none (2048-like merge puzzles are the exception: a controller cycling the keys plays them fast).\\n\"\n\n# ---- timing / budget knobs ---------------------------------------------------------------------------\n# reply timing and token limits live with the backend (MANAGER.timing)\ndef T(key):\n    return MANAGER.timing[key]\n\n\nTRAIL_HOLD_MS = 1600     # a final open-ended hold lasts this long (covers the next think time, then releases)\nMAX_PROGRAM_MS = 5000\nIMG_SIDE = 1024          # screenshot long side handed to the processor\nFROZEN_EPS = 0.004       # mean |diff| (0..1) under which the screen counts as unchanged\nBIG_CHANGE = 0.22        # scene change (level / game over / menu) -> re-plan\nREFLECT_KEEP = 3         # persistent failure lessons (cause -> change) kept per game\nREFLECT_MAX = 220        # max characters per failure lesson\nDEATH_RE = re.compile(r'game ?over|you (died|lose|lost)|try again|retry|continue\\?|restart|level failed|failed|'\n                      r'lost a life|life lost|crash|dead|killed|out of (lives|time)', re.I)\nUNSTICK_AFTER = 6        # frozen replies before scripted probes are interleaved\nGRID_OVERLAY = True      # faint 0-999 axis grid drawn on the screenshot (axis-grid grounding scaffold)\n\nCOMMANDS = '''Commands (coordinates are on a 0-999 grid over the screenshot: x 0=left..999=right, y 0=top..999=bottom; the faint magenta lines and labels mark every 100 units; MS = milliseconds):\n  click X Y               left click\n  rclick X Y              right click\n  clicks X Y N            N fast left clicks on one spot (N up to 40, about 16 per second)\n  move X Y [MS]           move the pointer there (hover / aim), then wait MS\n  drag X1 Y1 X2 Y2        press at X1 Y1, drag to X2 Y2, release\n  scroll X Y DY           scroll mouse wheel at X Y (DY > 0 down, DY < 0 up, e.g. 300 or -300)\n  tap KEY [N]             press KEY once (or N times)\n  hold KEYS [MS]          hold keys together for MS, join keys with + (example: hold ArrowRight+Space 400)\n  hold KEYS+Mouse X Y [MS]  also hold the left mouse button with the pointer at X Y (aim and fire)\n  wait MS                 do nothing\n  clear                   clear pre-filled text in a focused input field (use before type)\n  type TEXT               type letters\nKeys: single characters (w a s d r 1 2 ...) or ArrowLeft ArrowRight ArrowUp ArrowDown Space Enter Escape Shift Tab Backspace.\nChain commands with \";\" to make a short program that runs in order, e.g.\n  hold ArrowRight 500; hold ArrowRight+ArrowUp 300; hold ArrowRight\n  clicks 480 520 15; click 850 200\n  hold w+Mouse 610 340 600; hold d+Mouse 650 330\nYour program runs to its end (up to 1.5 s) before you are asked again; a final hold without MS keeps going until your next reply, about half a second later. So in fast action games write short programs (0.3-0.8 s) that end with an open hold; write a whole combo (move then jump, click then buy) when you need one; never pad with long waits.\nIn grid, puzzle and turn-based games each tap is one move and holding a key usually moves only once: use tap KEY N there.'''\n\nSYSTEM_ACT = f'''You are an expert video-game player controlling a real-time browser game from screenshots. The game keeps running while you think, so act decisively and keep inputs going. The score counts in-game progress (points, money, levels, distance, ...); doing nothing scores 0.\n\n{COMMANDS}\n\nHow to play well:\n- Follow the brief, the controls, LESSONS from failed tries, and the NOTES from your coach (if the screen just changed, react to what is visible now).\n- If a title, menu, pause, level-complete or game-over screen shows, get back into play: click its button (Play, Start, Retry, Continue, OK, Next) or press the key it names (often Enter or Space).\n- Click exactly on the centre of the buttons and targets you see.\n- If recent inputs caused no visible change, do something different.\n- The magenta grid lines are a coordinate aid, not part of the game.\nReply with ONE line of commands and nothing else.'''\n\nSYSTEM_PLAN = f'''You are an expert video-game player and coach for a real-time browser game you have never seen. You get screenshots from the last seconds (oldest first, the last one is NOW), the brief, your previous notes, and a log of recent inputs with how much the screen changed after each. Work out how this game is played and how to score more, then give the next inputs. The score counts in-game progress (points, money, levels, distance, ...); doing nothing scores 0.\n\n{COMMANDS}\n\nTactics by kind of game (the score is the best value reached in the 10 minutes: after a game over start again at once and try to beat it):\n- Clicker / idle / incremental / tycoon / management: click the main resource button fast (clicks), buy every upgrade, producer or better job as soon as it is affordable, look through every tab and panel for new actions; never press reset, restart, new game or prestige.\n- Tower defence: build towers on free tiles right beside the path (near its start and at bends), upgrade the best ones with spare money, and call the next wave early (Send Next / Next Wave / Start Wave) whenever your towers stand: the wave reached is usually the score.\n- Merge / slide puzzles (2048-like): move fast with a corner strategy: alternate two directions (e.g. Down and Left), use a third when nothing moves, the fourth only when forced; a controller cycling these keys plays it well.\n- Platformer / runner: move toward the goal (usually right or up), jump over gaps, hazards and enemies, collect items; in endless runners jump or duck as each obstacle comes close.\n- Shooter / arena / space: keep firing at the nearest enemy, keep moving but stay away from walls and corners, dodge bullets, pick up power-ups.\n- Racing / driving: hold accelerate and follow the road. In top-down racers Left/Right usually ROTATE the car instead of moving it sideways: steer by the angle between the car's heading and the road ahead; when stuck off the road, reverse briefly, then turn toward it.\n- Puzzle / board / logic / grid movement: work out the rule, make deliberate moves that make progress, never repeat moves that did nothing, restart or skip a level you cannot solve; one tap = one move (tap KEY N), holding a key moves once.\n- Card games (solitaire): move aces and low cards to the foundations first, uncover face-down cards, build down in alternating colours, draw from the stock when nothing else moves.\n- Roguelike / adventure / exploration: explore, fight, pick up items, take exits or stairs to progress, avoid dying.\n- Sports / physics / golf: aim with care and adjust direction and power from what the last shot did. Rhythm: press each lane's key as its note reaches the line.\n- Tutorials and dialogs: read the text and do exactly what it says (\"Press SPACE to continue\", \"Press W several times\"); the game often waits until you do.\n- Title / menu / game-over screens: click Play/Start/Retry or press the key shown (Enter, Space).\n\nReflect like a coach reviewing a replay: if the score stopped rising, a life was lost or the game ended, say in LEARNED what caused it and how to avoid it; keep what worked, drop what did not. Ignore the magenta grid lines, they are not part of the game.\n\nMODE says who plays between your replies. live: the game moves on its own (action, shooters, racing, platformers, rhythm, idle and clicker games, tower defence while a wave runs), or many quick moves beat a few careful ones (2048 and other sliding-tile merge games are always live: their score grows with the number of moves): a fast player follows your PLAN several times a second until your next reply. turns: nothing on screen changes until an input is made, each move counts, and moves are made with the mouse (puzzles with few or limited moves, board and card games, turn-based strategy, golf or aiming between shots): then ONLY your ACT runs, once, exactly as written, and nothing else touches the game until your next reply, which comes as soon as the screen settles. An ACT with no click or drag always plays live. In turns mode think each move through, take positions from the NOW screenshot, chain several moves with ; only when you are sure of them, and check in LEARNED what your last ACT did. When unsure, say live.\n\nThis is one conversation for the whole game: your earlier replies and your reasoning are above, and each new message shows what happened since. Build on what you established; change it where the new screenshots contradict it.\n\nReply in exactly this format, one short line each:\nSCREEN: what is on screen now\nSCORE: the score, money or level shown, or ?\nLEARNED: the rules and facts established so far in this game (carry earlier ones forward while they hold) and what your last inputs did\nREFLECT: only right after a game over, lost life, reset or failed level: 'cause: <what ended the run>; change: <the one concrete change for the retry>'; otherwise none\nPLAN: the best concrete tactic for the next 30 seconds (where to click, which keys, what to avoid)\nMODE: live or turns\nACT: one line of commands to run now (turns: your move, played once as written)'''\nSYSTEM_PLAN_V32 = (SYSTEM_PLAN.replace('\\nReply in exactly this format', CTL_COACH + '\\nReply in exactly this format')\n                   + '\\nCODE: none, keep, or a controller in a ```python block (fast real-time games only)')\nCTL_COACH_V34 = (\n    \"\\nReal-time, arcade, rhythm, racing, merge-puzzle, or clicker games: your replies come every few seconds and the actor's every ~0.3 s, too slow to react. \"\n    \"Write CODE: a Python controller `def control(s):` that runs every 0.2 s from the pixels and returns ONE command line (0-999 grid), '' to keep the current input, or 'DONE' to hand back. \"\n    \"Return the full input state every call. IMPORTANT: for continuous holds inside control(s), OMIT MS (e.g. 'hold a+w+Mouse 482 489', NOT '... 200') so movement/fire never stutters.\\n\"\n    \"  s.me() -> player blob once motion matched keys (COLOURS says so), else None\\n\"\n    \"  s.find((r,g,b), tol=30) -> RGB blobs largest first (x,y,w,h,n,rgb,static);  s.color(name) -> hue-safe blobs ('red','orange','yellow','green','cyan','blue','purple','pink','white','black' — never matches grey!)\\n\"\n    \"  s.moving() -> changed blobs;  s.nearest(blobs, x, y);  s.dist(a, b);  s.vel(b) -> (vx,vy) grid/s;  s.lead(target, shooter, speed=700) -> intercept (ix,iy)\\n\"\n    \"  s.dodge(hazards, p, r=160, keys='wasd') -> escape keys avoiding nearby/incoming foes & walls;  s.steer(p, dst, keys='wasd') -> move keys;  s.rot_steer(pos, (hx,hy), target) -> top-down car steering keys (e.g. 'ArrowUp+ArrowRight')\\n\"\n    \"  s.box(x0,y0,x1,y1) -> (r,g,b,moved_frac);  s.row_x(y, rgb_or_color, tol=40) -> mean x on scanline;  s.grid(x0,y0,x1,y1,rows,cols);  s.bfs(walkable, start, goal);  s.pixel(x,y);  s.mem;  s.t;  math, random\\n\"\n    \"Prefer s.me() or s.color(...) over wide-tolerance s.find(). Skip static blobs for moving targets. Take RGBs from COLOURS (especially 'moving colours'). \"\n    \"No imports, no while loops, no comments; keep short. ALWAYS put `CODE:` right before the ```python block. New code is pre-tested on 3 recent frames before replacing a working controller.\\n\"\n    \"Patterns: Shooter/arena -> mv = s.dodge(foes, p) or s.steer(p, tgt); ix,iy = s.lead(f, p); return f'hold {mv}+Mouse {ix} {iy}' if mv else f'hold Mouse {ix} {iy}'. \"\n    \"Top-down racer -> estimate heading from car motion/headlights and return f'hold {s.rot_steer(car, (hx,hy), road_pt)}' (or s.row_x for straight/vertical roads). \"\n    \"Rhythm -> s.box(...) on each lane hit-line. Clicker/2048 -> fast clicks or key-cycle.\\n\"\n    \"CODE: keep keeps/resumes the running controller; CODE: none stops it (use CODE: none on menus, tutorials, card/board/golf/turn-based puzzles unless s.grid+s.bfs fits).\\n\"\n)\n_SP_V34 = SYSTEM_PLAN.replace(\n    '- Tower defence: build towers on free tiles right beside the path (near its start and at bends), upgrade the best ones with spare money, and call the next wave early (Send Next / Next Wave / Start Wave) whenever your towers stand: the wave reached is usually the score.',\n    '- Tower defence: build towers on free tiles right beside the path (near its start and at bends), upgrade the best ones with spare money, enable fast-forward if controls offer one, and call the next wave early (Send Next / Next Wave / Start Wave) whenever your towers stand: the wave reached is usually the score.',\n).replace(\n    '- Shooter / arena / space: keep firing at the nearest enemy, keep moving but stay away from walls and corners, dodge bullets, pick up power-ups.',\n    '- Shooter / arena / space: keep firing at the nearest enemy (enable autofire if controls offer a toggle), keep moving away from walls and corners, dodge bullets, pick up power-ups.',\n).replace(\n    'MODE says who plays between your replies. live: the game moves on its own (action, shooters, racing, platformers, rhythm, idle and clicker games, tower defence while a wave runs), or many quick moves beat a few careful ones (2048 and other sliding-tile merge games are always live: their score grows with the number of moves): a fast player follows your PLAN several times a second until your next reply. turns: nothing on screen changes until an input is made, each move counts, and moves are made with the mouse (puzzles with few or limited moves, board and card games, turn-based strategy, golf or aiming between shots): then ONLY your ACT runs, once, exactly as written, and nothing else touches the game until your next reply, which comes as soon as the screen settles. An ACT with no click or drag always plays live. In turns mode think each move through, take positions from the NOW screenshot, chain several moves with ; only when you are sure of them, and check in LEARNED what your last ACT did. When unsure, say live.',\n    \"MODE says who plays between your replies. live: the game moves on its own (action, shooters, racing, platformers, rhythm, idle/clicker, tower defence during waves) OR many quick moves beat careful ones (2048 / sliding-tile merge games are ALWAYS live!). turns: nothing on screen changes until an input is made AND every move counts (logic/grid/word puzzles, turn-based dungeons/roguelikes with limited moves or battery, board and card games, mini-golf/aiming between shots): then ONLY your ACT runs, once, as written, and nothing else touches the game until your next reply as soon as the screen settles. In physics/aiming/golf/card turns where outcomes bounce or reveal hidden cards, play ONE move per turn; only chain multiple moves with ';' when completely deterministic (e.g. grid steps 'tap ArrowRight 3; tap ArrowDown 2' or guaranteed click chains). Check LEARNED for what your last ACT did. When unsure, say live.\",\n)\nSYSTEM_PLAN = (_SP_V34.replace('\\nReply in exactly this format', CTL_COACH_V34 + '\\nReply in exactly this format')\n               + '\\nCODE: none, keep, or a controller in a ```python block')\n\n# ---- key normalisation -------------------------------------------------------------------------------\n_ALIAS = {\n    'space': 'Space', 'spacebar': 'Space', 'enter': 'Enter', 'return': 'Enter', 'esc': 'Escape',\n    'escape': 'Escape', 'tab': 'Tab', 'shift': 'Shift', 'shiftleft': 'Shift', 'lshift': 'Shift',\n    'ctrl': 'Control', 'control': 'Control', 'controlleft': 'Control', 'alt': 'Alt', 'backspace': 'Backspace',\n    'delete': 'Delete', 'del': 'Delete', 'up': 'ArrowUp', 'arrowup': 'ArrowUp', 'uparrow': 'ArrowUp',\n    'down': 'ArrowDown', 'arrowdown': 'ArrowDown', 'downarrow': 'ArrowDown', 'left': 'ArrowLeft',\n    'arrowleft': 'ArrowLeft', 'leftarrow': 'ArrowLeft', 'right': 'ArrowRight', 'arrowright': 'ArrowRight',\n    'rightarrow': 'ArrowRight', 'pageup': 'PageUp', 'pagedown': 'PageDown', 'home': 'Home', 'end': 'End',\n    'insert': 'Insert', '↑': 'ArrowUp', '↓': 'ArrowDown', '←': 'ArrowLeft', '→': 'ArrowRight',\n}\n_LMB = {'mouse', 'lmb', 'mouseleft', 'leftmouse', 'leftclick', 'mouse1', 'leftbutton', 'lclick'}\n_RMB = {'rmb', 'mouseright', 'rightmouse', 'rightclick', 'mouse2', 'rightbutton'}\n_NUM = re.compile(r'^-?\\d+(?:\\.\\d+)?$')\n\n\ndef norm_key(tok):\n    t = tok.strip().strip('\"\\'`.,:[]{}()')\n    if not t:\n        return None\n    low = t.lower()\n    if low in _ALIAS:\n        k = _ALIAS[low]\n    elif len(t) == 1:\n        k = low if t.isalpha() else t\n    elif low in NAMED_LOWER:\n        k = NAMED_LOWER[low]\n    elif re.fullmatch(r'f\\d{1,2}', low):\n        k = low.upper()\n    elif re.fullmatch(r'key[a-z]', low):\n        k = low[3]\n    elif re.fullmatch(r'digit\\d', low):\n        k = low[5]\n    else:\n        return None\n    if NAMED_KEYS and len(k) > 1 and k not in NAMED_KEYS:\n        return NAMED_LOWER.get(k.lower())\n    return k\n\n\ndef _clamp(v, lo, hi):\n    return max(lo, min(hi, v))\n\n\n# ---- command language: parse -> ops -----------------------------------------------------------------\n_VERBS = {'click', 'lclick', 'rclick', 'rightclick', 'dblclick', 'doubleclick', 'clicks', 'move', 'hover', 'aim',\n          'drag', 'swipe', 'scroll', 'wheel', 'tap', 'press', 'key', 'hold', 'keys', 'wait', 'sleep', 'idle',\n          'clear', 'type', 'skip', 'noop'}\n\n\ndef _pick_line(text):\n    text = text.replace('`', ' ').replace('*', ' ')\n    m = re.search(r'ACT\\s*:\\s*([^\\n]*)', text)\n    if m and m.group(1).strip():\n        return m.group(1)\n    for line in text.splitlines():\n        words = line.replace(';', ' ').split()\n        if words and words[0].lower().rstrip(':') in _VERBS:\n            return line\n    return text.splitlines()[0] if text.strip() else ''\n\n\ndef parse_program(text):\n    ops = []\n    for part in re.split(r'[;|]', _pick_line(text)):\n        toks = re.sub(r'[,()=]', ' ', part).split()\n        if not toks:\n            continue\n        verb = toks[0].lower().rstrip(':')\n        args = toks[1:]\n        nums = [float(a) for a in args if _NUM.match(a)]\n        words = [a for a in args if not _NUM.match(a)]\n        xy = lambda i=0: (_clamp(int(nums[i]), 0, 999), _clamp(int(nums[i + 1]), 0, 999))\n        try:\n            if verb in ('click', 'lclick') and len(nums) >= 2:\n                ops.append({'op': 'click', 'xy': xy(), 'b': 'left'})\n            elif verb in ('rclick', 'rightclick') and len(nums) >= 2:\n                ops.append({'op': 'click', 'xy': xy(), 'b': 'right'})\n            elif verb in ('dblclick', 'doubleclick') and len(nums) >= 2:\n                ops.append({'op': 'clicks', 'xy': xy(), 'n': 2})\n            elif verb == 'clicks' and len(nums) >= 2:\n                n = int(nums[2]) if len(nums) >= 3 else 10\n                ops.append({'op': 'clicks', 'xy': xy(), 'n': _clamp(n, 1, 40)})\n            elif verb in ('move', 'hover', 'aim') and len(nums) >= 2:\n                ms = int(nums[2]) if len(nums) >= 3 else 0\n                ops.append({'op': 'move', 'xy': xy(), 'ms': _clamp(ms, 0, 3000)})\n            elif verb in ('drag', 'swipe') and len(nums) >= 4:\n                ops.append({'op': 'drag', 'xy': xy(0), 'xy2': xy(2)})\n            elif verb in ('scroll', 'wheel') and len(nums) >= 2:\n                dy = int(_clamp(nums[2], -2000, 2000)) if len(nums) >= 3 else 300\n                ops.append({'op': 'scroll', 'xy': xy(), 'dy': dy})\n            elif verb in ('tap', 'press', 'key') and words:\n                keys = [norm_key(k) for w in words for k in w.split('+')]\n                keys = [k for k in keys if k]\n                n = _clamp(int(nums[0]), 1, 20) if nums else 1\n                if len(keys) == 1:\n                    ops.append({'op': 'tap', 'key': keys[0], 'n': n})\n                elif keys:\n                    ops.append({'op': 'hold', 'keys': keys, 'buttons': [], 'xy': None, 'ms': 120})\n            elif verb in ('hold', 'keys') or (verb not in _VERBS and norm_key(toks[0]) and len(toks[0]) > 1):\n                if verb not in ('hold', 'keys'):\n                    words = [toks[0]] + words\n                keys, buttons = [], []\n                for w in words:\n                    for k in w.split('+'):\n                        lk = k.lower().strip()\n                        if lk in _LMB:\n                            buttons.append('left')\n                        elif lk in _RMB:\n                            buttons.append('right')\n                        else:\n                            nk = norm_key(k)\n                            if nk and nk not in keys:\n                                keys.append(nk)\n                pos, ms = None, None\n                if len(nums) >= 3:\n                    pos, ms = xy(), int(nums[2])\n                elif len(nums) == 2:\n                    pos = xy()\n                elif len(nums) == 1:\n                    ms = int(nums[0])\n                if keys or buttons:\n                    ops.append({'op': 'hold', 'keys': keys, 'buttons': sorted(set(buttons)), 'xy': pos,\n                                'ms': None if ms is None else _clamp(ms, 0, 3000)})\n            elif verb in ('wait', 'sleep', 'idle'):\n                ops.append({'op': 'wait', 'ms': _clamp(int(nums[0]) if nums else 300, 0, 3000)})\n            elif verb == 'clear':\n                ops.append({'op': 'clear'})\n            elif verb == 'type':\n                txt = part.split(None, 1)[1].strip().strip('\"\\'') if len(part.split(None, 1)) > 1 else ''\n                if txt:\n                    ops.append({'op': 'type', 'text': txt[:30]})\n            elif verb in ('skip', 'noop'):\n                ops.append({'op': 'wait', 'ms': 300})\n        except (ValueError, IndexError):\n            continue\n        if len(ops) >= 12:\n            break\n    return ops\n\n\ndef fmt_program(ops):\n    out = []\n    for o in ops:\n        k = o['op']\n        if k == 'click':\n            out.append(f\"{'click' if o['b'] == 'left' else 'rclick'} {o['xy'][0]} {o['xy'][1]}\")\n        elif k == 'clicks':\n            out.append(f\"clicks {o['xy'][0]} {o['xy'][1]} {o['n']}\")\n        elif k == 'move':\n            out.append(f\"move {o['xy'][0]} {o['xy'][1]}\" + (f\" {o['ms']}\" if o['ms'] else ''))\n        elif k == 'drag':\n            out.append(f\"drag {o['xy'][0]} {o['xy'][1]} {o['xy2'][0]} {o['xy2'][1]}\")\n        elif k == 'scroll':\n            out.append(f\"scroll {o['xy'][0]} {o['xy'][1]} {o['dy']}\")\n        elif k == 'clear':\n            out.append(\"clear\")\n        elif k == 'tap':\n            out.append(f\"tap {o['key']}\" + (f\" {o['n']}\" if o['n'] > 1 else ''))\n        elif k == 'hold':\n            ks = '+'.join(o['keys'] + (['Mouse'] if 'left' in o['buttons'] else []))\n            s = f\"hold {ks}\"\n            if o['xy']:\n                s += f\" {o['xy'][0]} {o['xy'][1]}\"\n            if o['ms'] is not None:\n                s += f\" {o['ms']}\"\n            out.append(s)\n        elif k == 'wait':\n            out.append(f\"wait {o['ms']}\")\n        elif k == 'type':\n            out.append(f\"type {o['text']}\")\n    return '; '.join(out)\n\n\n# ---- tool schemas (read at runtime, so compiled actions respect the harness' bounds) -----------------\ndef _as_dict(t):\n    if isinstance(t, dict):\n        return t\n    if hasattr(t, 'model_dump'):\n        return t.model_dump()\n    if dataclasses.is_dataclass(t):\n        return dataclasses.asdict(t)\n    return dict(getattr(t, '__dict__', {}))\n\n\nclass ToolTable:\n    def __init__(self, tools):\n        self.schemas = {}\n        for t in tools or []:\n            d = _as_dict(t)\n            name = d.get('name') or getattr(t, 'name', None)\n            schema = d.get('parameters') or d.get('input_schema') or d.get('schema') or d.get('params') or {}\n            if name:\n                self.schemas[str(name)] = schema if isinstance(schema, dict) else {}\n        self.has = lambda n: (not self.schemas) or n in self.schemas\n        seq = self.schemas.get('sequence', {})\n        steps = (seq.get('properties') or {}).get('steps') or {}\n        items = steps.get('items') or {}\n        self.step_fields = set((items.get('properties') or {}).keys())\n        self.max_steps = int(steps.get('maxItems') or 200)\n        dur = (items.get('properties') or {}).get('duration_ms') or {}\n        self.max_dur = int(dur.get('maximum') or 10000)\n\n    def props(self, name):\n        return set(((self.schemas.get(name) or {}).get('properties') or {}).keys())\n\n\n# ---- compile ops -> Action -----------------------------------------------------------------------------\nclass Compiler:\n    def __init__(self, W, H, table, pointer, box=None):\n        self.W, self.H, self.t = W, H, table\n        self.box = box or (0, 0, W, H)      # the 0-999 grid covers this box (the game area the model sees)\n        self.px, self.py = pointer if pointer else (W // 2, H // 2)\n        self.committed_ms = 0               # timed part of the last compiled program (not its open-ended hold)\n\n    def pix(self, xy):\n        x0, y0, x1, y1 = self.box\n        return (int(round(x0 + xy[0] * (x1 - x0 - 1) / 999)), int(round(y0 + xy[1] * (y1 - y0 - 1) / 999)))\n\n    def single(self, o):\n        \"\"\"One op as a plain tool, when that is enough (fewer moving parts, never refused for length).\"\"\"\n        t = self.t\n        if o['op'] == 'click' and t.has('click'):\n            x, y = self.pix(o['xy'])\n            p = {'x': x, 'y': y}\n            if o['b'] != 'left':\n                if 'button' not in t.props('click'):\n                    return None\n                p['button'] = o['b']\n            self.px, self.py = x, y\n            return Action('click', p)\n        if o['op'] == 'tap' and o['n'] == 1 and t.has('press_key'):\n            return Action('press_key', {'key': o['key']})\n        if o['op'] == 'move' and not o['ms'] and t.has('move'):\n            x, y = self.pix(o['xy'])\n            self.px, self.py = x, y\n            return Action('move', {'x': x, 'y': y})\n        if o['op'] == 'drag' and t.has('drag'):\n            props = t.props('drag')\n            (x1, y1), (x2, y2) = self.pix(o['xy']), self.pix(o['xy2'])\n            if V34_DRAG_FIX and (not props or {'x', 'y', 'x2', 'y2'} <= props):\n                self.px, self.py = x2, y2\n                dist_px = _math.hypot(x2 - x1, y2 - y1)\n                self.committed_ms = min(2500, int(dist_px / 20.0 * 55 + 150))\n                return Action('drag', {'x': x1, 'y': y1, 'x2': x2, 'y2': y2})\n            if {'x1', 'y1', 'x2', 'y2'} <= props:\n                self.px, self.py = x2, y2\n                return Action('drag', {'x1': x1, 'y1': y1, 'x2': x2, 'y2': y2})\n        if o['op'] == 'scroll' and t.has('scroll'):\n            if V34_DRAG_FIX and int(o['dy']) == 0:\n                return None\n            props = t.props('scroll')\n            req = set((t.schemas.get('scroll') or {}).get('required') or ())\n            x, y = self.pix(o['xy'])\n            p = {}\n            if not props or 'x' in props:\n                p['x'], p['y'] = x, y\n            if 'dy' in props:\n                p['dy'] = int(o['dy'])\n            elif not props or 'delta_y' in props:\n                p['delta_y'] = int(o['dy'])\n            if 'delta_x' in req:\n                p['delta_x'] = 0\n            elif 'dx' in req:\n                p['dx'] = 0\n            if p:\n                self.px, self.py = x, y\n                return Action('scroll', p)\n        return None\n\n    def sequence(self, ops, turn_mode=False):\n        steps, total, open_ms = [], 0, 0\n        cap = max(4, self.t.max_steps) - 1\n\n        def add(keys, buttons, ms, pos=None):\n            nonlocal total\n            if len(steps) >= cap:\n                return\n            if pos is not None:\n                self.px, self.py = pos\n            ms = int(_clamp(ms, 0, self.t.max_dur))\n            steps.append({'keys': list(keys), 'buttons': list(buttons), 'x': self.px, 'y': self.py,\n                          'duration_ms': ms})\n            total += ms\n\n        for i, o in enumerate(ops):\n            if total >= MAX_PROGRAM_MS or len(steps) >= cap:\n                break\n            last = i == len(ops) - 1\n            k = o['op']\n            if k == 'click':\n                add([], [], 20, self.pix(o['xy'])); add([], [o['b']], 50); add([], [], 40)\n            elif k == 'clicks':\n                add([], [], 20, self.pix(o['xy']))\n                for _ in range(o['n']):\n                    add([], ['left'], 30); add([], [], 30)\n            elif k == 'move':\n                add([], [], max(40, o['ms']), self.pix(o['xy']))\n            elif k == 'drag':\n                (x1, y1), (x2, y2) = self.pix(o['xy']), self.pix(o['xy2'])\n                nseg = int(_clamp(_math.hypot(x2 - x1, y2 - y1) / 35.0, 6, 16)) if V34_DRAG_FIX else 6\n                add([], [], 30, (x1, y1)); add([], ['left'], 60, (x1, y1))\n                for j in range(1, nseg + 1):\n                    add([], ['left'], 30, (x1 + (x2 - x1) * j // nseg, y1 + (y2 - y1) * j // nseg))\n                add([], ['left'], 60, (x2, y2)); add([], [], 30)\n            elif k == 'tap':\n                gap_ms = 140 if (V34_TURNS_V3 and turn_mode and (o['n'] > 1 or len(ops) > 1)) else 40\n                for _ in range(o['n']):\n                    add([o['key']], [], 70); add([], [], gap_ms)\n            elif k == 'hold':\n                ms = o['ms'] if o['ms'] is not None else (TRAIL_HOLD_MS if last else 300)\n                if last and o['ms'] is None:\n                    open_ms = ms                  # runs until the next reply: not part of the committed time\n                add(o['keys'], o['buttons'], ms, self.pix(o['xy']) if o['xy'] else None)\n            elif k == 'wait':\n                add([], [], o['ms'])\n            elif k == 'scroll':\n                add([], [], 30, self.pix(o['xy']))\n                skey = 'PageDown' if o['dy'] >= 0 else 'PageUp'\n                if not NAMED_KEYS or skey in NAMED_KEYS:\n                    add([skey], [], 60); add([], [], 30)\n            elif k == 'clear':\n                ctrl = 'Control' if (not NAMED_KEYS or 'Control' in NAMED_KEYS) else None\n                bs = 'Backspace' if (not NAMED_KEYS or 'Backspace' in NAMED_KEYS) else None\n                if ctrl and bs:\n                    add([ctrl, 'a'], [], 45); add([], [], 20); add([bs], [], 45); add([], [], 20)\n                if bs:\n                    for _ in range(8):\n                        add([bs], [], 25); add([], [], 15)\n            elif k == 'type':\n                for ch in o['text']:\n                    key = 'Space' if ch == ' ' else (ch.lower() if ch.isalpha() else ch)\n                    add([key], [], 50); add([], [], 30)\n        steps.append({'keys': [], 'buttons': [], 'x': self.px, 'y': self.py, 'duration_ms': 0})  # release all\n        self.committed_ms = max(0, total - open_ms)\n        if self.t.step_fields:\n            steps = [{k: v for k, v in s.items() if k in self.t.step_fields} for s in steps]\n        return Action('sequence', {'steps': steps})\n\n    def fallback(self, o):\n        \"\"\"Without `sequence`: the first op as the closest single tool.\"\"\"\n        a = self.single(o)\n        if a is not None:\n            return a\n        t = self.t\n        if o['op'] in ('click', 'clicks') and t.has('click'):\n            x, y = self.pix(o['xy'])\n            self.px, self.py = x, y\n            return Action('click', {'x': x, 'y': y})\n        if o['op'] == 'tap' and t.has('press_key'):\n            return Action('press_key', {'key': o['key']})\n        if o['op'] == 'hold' and o['keys']:\n            props = t.props('hold_keys')\n            if 'hold_keys' in t.schemas and 'keys' in props:\n                p = {'keys': o['keys']}\n                for name in ('duration_ms', 'ms', 'duration'):\n                    if name in props:\n                        p[name] = o['ms'] if o['ms'] is not None else TRAIL_HOLD_MS\n                return Action('hold_keys', p)\n            if t.has('press_key'):\n                return Action('press_key', {'key': o['keys'][0]})\n        if o['op'] == 'hold' and o['xy'] and t.has('click'):\n            x, y = self.pix(o['xy'])\n            return Action('click', {'x': x, 'y': y})\n        return Action('skip')\n\n    def compile(self, ops, use_sequence, turn_mode=False):\n        if not ops:\n            return Action('skip')\n        if len(ops) == 1:\n            a = self.single(ops[0])\n            if a is not None:\n                return a\n        if use_sequence and self.t.has('sequence'):\n            return self.sequence(ops, turn_mode=turn_mode)\n        return self.fallback(ops[0])\n\n\n# ---- perception scaffolds ------------------------------------------------------------------------------\ndef _font(size):\n    try:\n        return ImageFont.load_default(size=size)\n    except Exception:\n        return ImageFont.load_default()\n\n\n_GRID_CACHE = {}\n\n\ndef grid_overlay(img):\n    \"\"\"Faint lines every 100 units of the 0-999 action grid with edge labels (cached per resolution).\"\"\"\n    im = img.convert('RGBA')\n    w, h = im.size\n    layer = _GRID_CACHE.get((w, h))\n    if layer is None:\n        if len(_GRID_CACHE) >= 8:\n            _GRID_CACHE.pop(next(iter(_GRID_CACHE)))\n        layer = Image.new('RGBA', (w, h), (0, 0, 0, 0))\n        d = ImageDraw.Draw(layer)\n        fs = max(10, min(w, h) // 45)\n        font = _font(fs)\n        for v in range(100, 1000, 100):\n            x = round(v * (w - 1) / 999)\n            y = round(v * (h - 1) / 999)\n            d.line([(x, 0), (x, h)], fill=(255, 0, 255, 46), width=1)\n            d.line([(0, y), (w, y)], fill=(255, 0, 255, 46), width=1)\n            for (tx, ty) in ((x + 2, 1), (1, y + 1)):\n                d.rectangle([tx - 1, ty - 1, tx + 3 * fs * 0.62, ty + fs + 1], fill=(0, 0, 0, 120))\n                d.text((tx, ty), str(v), fill=(255, 255, 255, 220), font=font)\n        _GRID_CACHE[(w, h)] = layer\n    return Image.alpha_composite(im, layer).convert('RGB')\n\n\n# ---- pixels ------------------------------------------------------------------------------------------------\ndef _small(img):\n    return np.asarray(img.convert('L').resize((96, 54), Image.BILINEAR), dtype=np.float32) / 255.0\n\n\ndef _screen_key(small):\n    q = (small[::6, ::6] * 7).astype(np.uint8)   # coarse: robust to small HUD/timer changes\n    return hashlib.md5(q.tobytes()).hexdigest()[:12]\n\n\ndef _jpeg_of(item):\n    if isinstance(item, (bytes, bytearray)):\n        return bytes(item)\n    if isinstance(item, (tuple, list)):\n        for v in item:\n            if isinstance(v, (bytes, bytearray)):\n                return bytes(v)\n    for name in ('image', 'jpeg', 'data'):\n        v = getattr(item, name, None)\n        if isinstance(v, (bytes, bytearray)):\n            return bytes(v)\n    return None\n\n\ndef _refusal(last):\n    \"\"\"Error text if the previous reply was refused, else ''.\"\"\"\n    if last is None:\n        return ''\n    d = last if isinstance(last, dict) else _as_dict(last)\n    if not d:\n        s = str(last)\n        return s[:160] if re.search(r'refus|invalid|error', s, re.I) else ''\n    ok = d.get('ok', True)\n    err = d.get('error') or d.get('reason') or ''\n    if ok is False or err:\n        return str(err or 'refused')[:160]\n    return ''\n\n\n# deterministic probes for a screen that ignores the model's inputs (menus, focus, game-over)\nUNSTICK = [\n    'click 500 500', 'tap Enter', 'tap Space', 'click 500 620', 'click 500 760', 'tap ArrowDown; tap Enter',\n    'click 500 380', 'hold ArrowRight 600; tap ArrowUp', 'click 500 880', 'click 320 500',\n]\n\n\nfrom concurrent.futures import ThreadPoolExecutor\n\nCOACH_STALE_S = 75.0   # coach replies older than this (game time since the request started) are dropped\n\n\nclass BackgroundCoach:\n    \"\"\"One outstanding planner request across games (after lightningv08); the second server slot stays for the actor.\"\"\"\n\n    def __init__(self, client):\n        self.client = client\n        self.pool = ThreadPoolExecutor(max_workers=1)\n        self.current = None\n\n    def available(self):\n        return self.current is None or self.current.done()\n\n    def start(self, request):\n        if callable(request):\n            self.current = self.pool.submit(request)\n        else:\n            self.current = self.pool.submit(self.client.generate, *request)\n        return self.current\n\n\nBACKGROUND_COACH = BackgroundCoach(FlashNextBackend(FLASH_URL, SERVED_MODEL_NAME))\n\n\n# ---- v2 additions: game-area crop, program commit window, correct effect attribution -------------------\nCOMMIT_MAX_S = 1.5       # the timed part of a program (taps, clicks, waits, timed holds) runs to its end, up to this\nCROP = True              # send the model only the game area when the page around it is a flat colour\nCROP_TOL = 20            # colour distance (max over RGB, 0-255) still counted as the page colour\nCROP_MIN_CUT = 0.15      # crop only when that removes at least this share of the frame\nCROP_MIN_SIDE = 0.2      # ... and the game area is at least this share of each frame side\nCROP_MARGIN = 0.03       # margin kept around the game area, share of each frame side\nUPSCALE_TO = 448         # a game area smaller than this (long side) is enlarged by an integer factor (<= 3)\n\n\ndef content_box(frame):\n    \"\"\"Bounding box (frame px) of everything that differs from a flat page colour around the frame, or None\n    when the frame's border is not one flat colour (the game reaches the edge of the page).\"\"\"\n    fw, fh = frame.size\n    k = 4 if min(fw, fh) >= 400 else 1\n    a = np.asarray(frame.reduce(k) if k > 1 else frame, dtype=np.int16)\n    h, w, _ = a.shape\n    ring = np.concatenate([a[:2].reshape(-1, 3), a[-2:].reshape(-1, 3),\n                           a[:, :2].reshape(-1, 3), a[:, -2:].reshape(-1, 3)])\n    bg = np.median(ring, axis=0)\n    if (np.abs(ring - bg).max(1) > CROP_TOL).mean() > 0.03:\n        return None\n    mask = np.abs(a - bg).max(2) > CROP_TOL\n    rows = np.flatnonzero(mask.sum(1) >= 2)\n    cols = np.flatnonzero(mask.sum(0) >= 2)\n    if rows.size == 0 or cols.size == 0:\n        return (fw * 0.5, fh * 0.5, fw * 0.5, fh * 0.5)     # blank screen: an empty box\n    sx, sy = fw / w, fh / h\n    return (cols[0] * sx, rows[0] * sy, (cols[-1] + 1) * sx, (rows[-1] + 1) * sy)\n\n\nTURN_SETTLE_S = 1.2       # v32 default (v34 uses 0.6 when V34_TURNS_V3 is True)\nTURN_SETTLE_MAX_S = 4.0   # v32 default (v34 uses 2.5 when V34_TURNS_V3 is True)\nTURN_QUIET_S = 3.0        # motion later than this after a move, with no input, means the game is live\nTURN_LIVE_EPS = 0.008     # ... when the screen changes by more than this (mean |diff|, 0..1)\nMERGE_GAME_RE = re.compile(r'\\b(2048|merge|combine tiles|double|threes)\\b', re.I)\nTURN_BRIEF_RE = re.compile(r'\\b(turn[- ]based|turns?|dungeon|roguelike|puzzle|limited moves?|battery|'\n                           r'sokoban|chess|board|solitaire|card|golf|putt|word|riddle|type|minesweeper|sudoku)\\b', re.I)\n_SCORE_KW_RE = re.compile(\n    r'(?:score|points?|pts|dollars?|money|cash|gold|wave|solved|sum\\s+of\\s+levels|'\n    r'total\\s+levels?|holes?\\s+completed|cards?\\s+on\\s+foundations?|highscore|best)\\s*[:=≈~]?\\s*\\$?\\s*'\n    r'(-?\\d[\\d,]*(?:\\.\\d+)?)\\s*([KMB])?(?![a-zA-Z])', re.I)\n_SCORE_DOLLAR_RE = re.compile(r'\\$\\s*(-?\\d[\\d,]*(?:\\.\\d+)?)\\s*([KMB])?(?![a-zA-Z])', re.I)\n_SCORE_LEAD_RE = re.compile(r'^[~≈]?\\s*(-?\\d[\\d,]*(?:\\.\\d+)?)\\s*([KMB])?(?:\\s*(?:$|\\(|,|solved|cards?|holes?|pts|points?|kills?|waves?|laps?))', re.I)\n_SCORE_NOISE_RE = re.compile(\n    r'\\b(?:P\\d+/\\d+|(?:hole|stage|floor|level|lives?|hp|enemies|tacadas|strokes?)\\s*[:=]?\\s*\\d+(?:\\s*(?:of|/)\\s*\\d+)?)\\b', re.I)\n\n\ndef _parse_score_num(text):\n    \"\"\"Strictly extract primary numeric score from Coach SCORE line (ignores Hole 1 of 10, P6/6, Floor: 300).\"\"\"\n    if not text:\n        return None\n    s = str(text).strip()\n    if not s or s.startswith('?') or re.match(r'(?i)^(none|unknown|n/?a|-)$', s):\n        return None\n    def _val(m):\n        try:\n            v = float(m.group(1).replace(',', ''))\n        except ValueError:\n            return None\n        return v * {'k': 1e3, 'm': 1e6, 'b': 1e9}.get((m.group(2) or '').lower(), 1.0)\n    m = _SCORE_KW_RE.search(s)\n    if m:\n        return _val(m)\n    m = _SCORE_DOLLAR_RE.search(s)\n    if m:\n        return _val(m)\n    cleaned = _SCORE_NOISE_RE.sub('', s).strip(' ,;:-')\n    m = _SCORE_LEAD_RE.match(cleaned)\n    if m:\n        return _val(m)\n    return None\n\nJOURNAL_N = 8             # coach replies kept as the coach's memory of this game\nJOURNAL_FIELD_MAX = 400    # characters kept per field of a remembered reply\nJOURNAL_MAX_CHARS = 4000   # the remembered replies shown per coach request (oldest dropped first)\nJOURNAL_NOTE_MAX = 450     # characters per SCREEN / LEARNED / PLAN line in the actor's notes\n\nDIFF_EPS = 24            # CHANGES image: a pixel changed when a channel moved by more than this (0-255)\nDIFF_MIN_SHARE = 0.0005  # ... and the image is left out when fewer than this share of pixels changed\n\n\ndef _crop_scale_img(frame, fbox, max_side=IMG_SIDE):\n    im = frame.crop(fbox) if fbox else frame.copy()\n    side = max(im.size)\n    if side < UPSCALE_TO:\n        k = min(3, -(-UPSCALE_TO // max(1, side)))\n        im = im.resize((im.size[0] * k, im.size[1] * k), Image.NEAREST)\n    im.thumbnail((max_side, max_side))\n    return im\n\n\ndef _diff_raw_images(prev, cur):\n    try:\n        a = np.asarray(prev.convert('RGB'), dtype=np.int16)\n        b = np.asarray(cur.convert('RGB'), dtype=np.int16)\n        if a.shape != b.shape:\n            return None\n        mask = np.abs(a - b).max(axis=2) > DIFF_EPS\n        if mask.mean() < DIFF_MIN_SHARE:\n            return None\n        out = (b.mean(axis=2, keepdims=True).repeat(3, axis=2) * 0.18 + 12).astype(np.uint8)\n        out[mask] = b[mask].astype(np.uint8)\n        return Image.fromarray(out)\n    except Exception as e:\n        print('diff image error:', repr(e)[:120])\n        return None\n\n\nclass QwenAgent:\n    def __init__(self):\n        self.last_elapsed = float('inf')\n        self.desc = None\n        self.game_epoch = 0\n        self.table, self._tools_id = ToolTable([]), None\n        self._new_game()\n\n    def reset_game(self):\n        self.last_elapsed = float('inf')\n        self.desc = None\n        self._new_game()\n\n    # -- per-game state --------------------------------------------------------------------------------\n    def _new_game(self):\n        self.game_epoch = getattr(self, 'game_epoch', 0) + 1\n        print('coach thinking so far:', COACH_STATS)\n        self.steps = 0\n        self.notes = ''\n        self.reflections = deque(maxlen=REFLECT_KEEP)\n        self._reflect_dirty = False\n        self.big_before = None\n        self.convo = CoachConvo()\n        self.journal = []\n        self.turn_hold, self.turn_ops, self.turn_until, self.turn_t = False, None, None, 0.0\n        self.turn_live, self.turn_live_prev, self.turn_moves, self.turn_still = 0.0, 0.0, 0, 0\n        self.last_prog_s = 0.0\n        self.last_stall_frame_at = -float('inf')\n        self.plan_t = None\n        self.pending_plan = None\n        self.coach_request_frame = None\n        self.fresh_coach_move = None\n        self.actor_reply = ''\n        self.last_coach = ''\n        self.log = deque(maxlen=8)          # {'t', 'cmd', 'change', 'active', 'key', 'ops', 'commit'}\n        self.frames = deque(maxlen=48)      # (elapsed, jpeg bytes)\n        self.prev_small = None\n        self.frozen = 0\n        self.scores = deque(maxlen=6)\n        self.pointer = None\n        self.use_sequence = True\n        self.seq_refusals = 0\n        self.last_tool = None\n        self.noop = {}                      # screen_key -> set of commands that changed nothing there\n        self.unstick_i = 0\n        self.last_action = 'none'\n        self.thought_s = 0.0\n        self.mode = ''\n        self.run_entry = None               # log entry whose program ran during the last interval\n        self.next_entry = None              # sent last step; it starts at the next observation\n        self.commit_until = -1.0\n        self.lat_est = 0.4                  # game seconds from a model step to its program's start\n        self.win_active = 0.0               # largest change since the last model step\n        self.union, self.full = None, False\n        self.box = self.fbox = None         # crop box in screen px / frame px, None = whole frame\n        self.view_box = None\n        self.ctl = None                     # the coach's running controller (Controller) or None\n        self.ctl_cur = self.ctl_prev = None # controller views of this and the previous observation\n        self.ctl_note = ''                  # why the last controller was rejected or dropped (told to the coach)\n        self.ctl_events = []                # start / stop / reject events (diagnostic logs)\n        self.ctl_track = CtlTracker()       # objects of the game area: the player (s.me()), static pixels\n        self.ctl_vnow = None                # controller view of this observation (the tracker's)\n        self.ctl_hist = deque(maxlen=4)\n        self.skey_hist = deque(maxlen=16)\n        self.turn_pre_frame = None\n        self.best_score = None\n        self.best_score_str = ''\n        self.last_score_val = None\n        self.last_score_up_t = 0.0\n        self.flat_score_turns = 0\n\n    # -- public interface ------------------------------------------------------------------------------\n    def step(self, obs, tools):\n        t0 = time.time()\n        pad = T('ACT_SECONDS')\n        try:\n            action, pad = self._step(obs, tools)\n        except Exception as e:\n            print('agent error:', repr(e)[:300])\n            action = Action('skip')\n        self.thought_s = time.time() - t0\n        time.sleep(max(0.0, pad - self.thought_s))\n        return action\n\n    def on_reload(self, el):\n        \"\"\"Browser reload/relaunch: isolate stale pre-reload coach & turn/ctl state while keeping LEARNED + reflections.\"\"\"\n        self.game_epoch = getattr(self, 'game_epoch', 0) + 1\n        self.pending_plan = None\n        if self.ctl is not None and self.ctl.on:\n            self._ctl_stop('browser reload', el)\n        self.turn_hold, self.turn_ops, self.turn_until, self.turn_t = False, None, None, 0.0\n        self.turn_live = self.turn_live_prev = 0.0\n        self.turn_still = 0\n        self.pointer = None\n        self.run_entry = self.next_entry = None\n        self.commit_until = -1.0\n        self.coach_request_frame = None\n        self.fresh_coach_move = None\n        self.prev_small = None\n        self.frozen = 0\n        self.win_active = 0.0\n        self.big_before = None\n        self.union = self.box = self.fbox = None\n        self.full = False\n        self.ctl_cur = self.ctl_prev = None\n        self.ctl_hist.clear()\n        self.skey_hist.clear()\n        self.turn_pre_frame = None\n        self.ctl_track.reset()\n        # Keep only durable LEARNED rules across reload; drop stale SCREEN and PLAN\n        self.notes = '\\n'.join(s for s in self.notes.splitlines() if s.startswith('LEARNED:'))\n\n    # -- play decision (Action-First: executes BEFORE firing any new background coach job) -------------\n    def _decide_action(self, frame, info, el, delta, active, refused, W, H, small, skey):\n        # 1. Coach-written controller plays every 0.2s tick between model replies\n        if self.ctl is not None and self.ctl.on:\n            res = self._ctl_step(frame, el, delta, refused, W, H, skey)\n            if res is not None:\n                return res\n\n        # 2. Turns mode (0.399): the coach's ACT is the ONLY input until its next reply\n        if self.turn_hold and not (self.ctl is not None and self.ctl.on):\n            if el - self.turn_t > COACH_STALE_S + 15.0:\n                self.turn_hold, self.turn_ops, self.turn_until = False, None, None\n            elif self.turn_ops:\n                ops, self.turn_ops = self.turn_ops, None\n                self.mode = 'turn'\n                self.turn_moves += 1\n                if self.frames:\n                    self.turn_pre_frame = self.frames[-1]\n                act = self._send(ops, W, H, el, skey)\n                settle = 0.6 if V34_TURNS_V3 else TURN_SETTLE_S\n                self.turn_until = el + self.lat_est + self.last_prog_s + settle\n                return act, 0.0\n            else:\n                quiet_s = 1.5 if V34_TURNS_V3 else TURN_QUIET_S\n                if self.turn_until is not None and el >= self.turn_until + quiet_s:\n                    self.turn_live = max(self.turn_live, active)\n                    if V34_TURNS_V3 and active >= 0.015:\n                        self.turn_hold, self.turn_ops, self.turn_until = False, None, None\n                if self.turn_hold:\n                    self.mode = 'turn-wait'\n                    return Action('skip'), 0.0\n\n        # 3. Let the timed part of the running program finish (up to 1.5s)\n        if (self.run_entry is not None and el + self.lat_est < self.commit_until - 0.05\n                and delta <= BIG_CHANGE and not refused):\n            self.mode = 'commit'\n            return Action('skip'), 0.0\n\n        self.frozen = self.frozen + 1 if self.win_active < FROZEN_EPS else 0\n        self.win_active = 0.0\n\n        # 4. Guarded stall recovery (0.383 V6): try fresh, screen-verified Coach ACT once on stalls\n        if not refused and (self.frozen >= 3 or self._looping()):\n            move = self._take_stall_command(el, small, skey)\n            if move:\n                self.mode = 'coach-act'\n                return self._send(move, W, H, el, skey), T('ACT_SECONDS')\n\n        # 5. Scripted unstick probes (gated to menu / long freeze) or Fast Actor (with stall-only 2-frame)\n        if (self.frozen >= UNSTICK_AFTER and self.frozen % 2 == 0\n                and (coach_reads_menu(self.notes) or (self.frozen >= 60 and self.frozen % 8 == 0))):\n            self.mode = 'unstick'\n            text = UNSTICK[self.unstick_i % len(UNSTICK)]\n            self.unstick_i += 1\n        else:\n            self.mode = 'act'\n            try:\n                images, prompt = self._actor_inputs(frame, info, el, refused, skey)\n                text = MANAGER.generate(SYSTEM_ACT, images, prompt, '', T('ACT_MAX_TOKENS'), 'line')\n            except Exception as e:\n                print('actor error:', repr(e)[:160])\n                text = ''\n\n        ops = parse_program(text)\n        if self.mode == 'act':\n            self.actor_reply = text\n        if self.mode == 'act' and not ops and self.frozen < 3:\n            good = self._last_good()\n            if good:\n                ops, self.mode = good, 'repeat'\n        return self._send(ops, W, H, el, skey), T('ACT_SECONDS')\n\n    # -- core --------------------------------------------------------------------------------------------\n    def _step(self, obs, tools):\n        el = float(getattr(obs, 'elapsed_s', 0.0) or 0.0)\n        info = getattr(obs, 'info', None) or {}\n        desc = str(info.get('description', ''))\n        _la = getattr(obs, 'last_action', None) or {}\n        if el < self.last_elapsed - 0.5 or (el == self.last_elapsed and not _la and self.steps > 0) or (self.desc is not None and desc != self.desc):\n            self._new_game()\n        self.desc = desc\n        self.last_elapsed = el\n        if id(tools) != self._tools_id:\n            self.table, self._tools_id = ToolTable(tools), id(tools)\n\n        frame = Image.open(io.BytesIO(obs.image)).convert('RGB')\n        W = int(info.get('width') or frame.size[0])\n        H = int(info.get('height') or frame.size[1])\n\n        small = _small(frame)\n        delta = 1.0 if self.prev_small is None else float(np.abs(small - self.prev_small).mean())\n        motion = 0.0\n        recent = list(getattr(obs, 'frames', None) or [])\n        if len(recent) >= 2:\n            a, b = _jpeg_of(recent[0]), _jpeg_of(recent[-1])\n            if a and b:\n                motion = float(np.abs(_small(Image.open(io.BytesIO(b))) - _small(Image.open(io.BytesIO(a)))).mean())\n        active = max(delta, motion) if self.prev_small is not None else 1.0\n        if self.run_entry is not None and self.prev_small is not None:\n            e = self.run_entry\n            e['change'] = max(e['change'] or 0.0, delta)\n            e['active'] = max(e['active'], active)\n        ran = self.run_entry\n        if self.next_entry is not None:\n            self._finish(self.run_entry)\n            self.run_entry, self.next_entry = self.next_entry, None\n            self.lat_est = _clamp(0.7 * self.lat_est + 0.3 * (el - self.run_entry['t']), 0.2, 1.5)\n            self.commit_until = el + self.run_entry['commit']\n        self.win_active = max(self.win_active, active)\n        self.turn_still = self.turn_still + 1 if active < FROZEN_EPS else 0\n        self.prev_small = small\n        skey = _screen_key(small)\n\n        refused = _refusal(getattr(obs, 'last_action', None))\n        if refused and self.last_tool == 'sequence':\n            self.seq_refusals += 1\n            if self.seq_refusals >= 3:\n                self.use_sequence = False\n        elif self.last_tool == 'sequence':\n            self.seq_refusals = 0\n\n        self._update_crop(frame, W, H)\n        if delta > BIG_CHANGE and self.frames and self.steps > 2:\n            self.big_before = (self.frames[-1][0], self.frames[-1][1], el)\n            self.fresh_coach_move = None\n            # Drop stale SCREEN & PLAN on big scene transitions so live Actor reacts to what is on screen now\n            self.notes = '\\n'.join(s for s in self.notes.splitlines() if s.startswith('LEARNED:'))\n        self.frames.append((el, obs.image))\n        try:\n            held = ran['cmd'] if ran is not None and el - ran['t'] < 2.0 else None\n            self.ctl_vnow = ctl_view(frame, self.fbox)\n            if V34_CTL_V2:\n                self.ctl_hist.append((self.ctl_vnow, el))\n            self.ctl_track.update(self.ctl_vnow, el, held, scene_change=delta > BIG_CHANGE)\n        except Exception as e:\n            print('ctl tracker error:', repr(e)[:160])\n            self.ctl_vnow = None\n        self.steps += 1\n\n        if not MANAGER.ready():\n            self.mode = 'no-model'\n            ops = parse_program(UNSTICK[self.unstick_i % len(UNSTICK)])\n            self.unstick_i += 1\n            return self._send(ops, W, H, el, None), 1.0\n\n        # 1. Harvest finished background coach advice (protected by game_epoch & COACH_STALE_S)\n        if self.pending_plan is not None:\n            fut, fut_epoch, fut_t = self.pending_plan\n            if fut.done():\n                try:\n                    advice = fut.result()\n                except Exception as e:\n                    print('coach error:', repr(e)[:200])\n                    advice = ''\n                self.pending_plan = None\n                if fut_epoch == self.game_epoch and advice and el - fut_t <= COACH_STALE_S:\n                    self._read_advice(advice, fut_t)\n\n        # 2. Decide whether a new background coach request is due\n        since = None if self.plan_t is None else el - self.plan_t\n        need_plan = (since is None or since >= (CTL_PLAN_EVERY_S if self.ctl is not None and self.ctl.on\n                                               else T('PLAN_EVERY_S'))\n                     or (self.frozen >= 3 and since >= T('PLAN_MIN_GAP_S'))\n                     or (delta > BIG_CHANGE and since >= T('PLAN_MIN_GAP_S'))\n                     or (self._looping() and since >= T('PLAN_MIN_GAP_S')))\n        if self.turn_hold and not (self.ctl is not None and self.ctl.on):\n            still_req = 2 if V34_TURNS_V3 else 3\n            settle_max = 2.5 if V34_TURNS_V3 else TURN_SETTLE_MAX_S\n            need_plan = (self.turn_ops is None and self.turn_until is not None and el >= self.turn_until\n                         and (self.turn_still >= still_req or el >= self.turn_until + settle_max))\n\n        # 3. Action-First: execute ctl / turn / commit / stall-recover / act BEFORE firing Coach\n        was_turn_hold = self.turn_hold\n        action, pad = self._decide_action(frame, info, el, delta, active, refused, W, H, small, skey)\n        if was_turn_hold and not self.turn_hold:\n            need_plan = True   # turn_hold timed out back to live: wake Coach immediately\n\n        # 4. Launch background coach off-thread after this turn's action is ready (zero prefill contention)\n        if need_plan and self.pending_plan is None and BACKGROUND_COACH.available():\n            self.coach_request_frame = (el, self.box, small)\n            job = self._plan_request(info, el, refused)\n            self.pending_plan = (BACKGROUND_COACH.start(job), self.game_epoch, el)\n            self.plan_t = el\n\n        return action, pad\n\n    def _send(self, ops, W, H, el, skey):\n        comp = Compiler(W, H, self.table, self.pointer, self.box)\n        action = comp.compile(ops, self.use_sequence, turn_mode=(self.mode == 'turn'))\n        self.last_prog_s = comp.committed_ms / 1000.0\n        self.pointer = (comp.px, comp.py)\n        self.last_tool = action.tool\n        cmd = fmt_program(ops) or 'skip'\n        self.last_action = f'[{self.mode}] {cmd}'\n        if skey and ops and self.mode in ('act', 'repeat', 'coach-act', 'turn'):\n            self.skey_hist.append(skey)\n        commit_s = (min(comp.committed_ms / 1000.0, 2.5 if action.tool == 'drag' else COMMIT_MAX_S)\n                    if action.tool in ('sequence', 'drag') and comp.committed_ms > 0 else 0.0)\n        entry = {'t': el, 'cmd': cmd, 'change': None, 'active': 0.0, 'key': skey if ops else None,\n                 'ops': ops if self.mode in ('act', 'repeat') and ops else None,\n                 'commit': commit_s}\n        self.log.append(entry)\n        self.next_entry = entry\n        return action\n\n    def _finish(self, e):\n        \"\"\"A program was replaced: if the screen never moved while it ran, remember it did nothing here.\"\"\"\n        if e is not None and e['key'] and e['change'] is not None and e['active'] < FROZEN_EPS:\n            self.noop.setdefault(e['key'], set()).add(e['cmd'])\n\n    def _last_good(self):\n        for e in reversed(list(self.log)[-5:]):\n            if e['ops'] and e['change'] is not None and e['active'] >= FROZEN_EPS:\n                return e['ops']\n        return None\n\n    # -- game-area crop --------------------------------------------------------------------------------\n    def _update_crop(self, frame, W, H):\n        if not CROP or self.full:\n            self.box = self.fbox = None\n            return\n        b = content_box(frame)\n        if b is None:                          # the game reaches the page edge: whole frame for this game\n            self.full, self.box, self.fbox = True, None, None\n            return\n        u = self.union\n        self.union = b if u is None else (min(u[0], b[0]), min(u[1], b[1]), max(u[2], b[2]), max(u[3], b[3]))\n        fw, fh = frame.size\n        x0, y0, x1, y1 = self.union\n        x0, y0 = max(0.0, x0 - CROP_MARGIN * fw), max(0.0, y0 - CROP_MARGIN * fh)\n        x1, y1 = min(float(fw), x1 + CROP_MARGIN * fw), min(float(fh), y1 + CROP_MARGIN * fh)\n        if (x1 - x0 < CROP_MIN_SIDE * fw or y1 - y0 < CROP_MIN_SIDE * fh\n                or (x1 - x0) * (y1 - y0) > (1 - CROP_MIN_CUT) * fw * fh):\n            self.box = self.fbox = None\n            return\n        self.fbox = tuple(int(round(v)) for v in (x0, y0, x1, y1))\n        sx, sy = W / fw, H / fh\n        self.box = (int(round(x0 * sx)), int(round(y0 * sy)), int(round(x1 * sx)), int(round(y1 * sy)))\n\n    def _view(self, frame):\n        \"\"\"What the model sees: cropped game area, upscaled if small, with cached 0-999 grid.\"\"\"\n        im = _crop_scale_img(frame, self.fbox, IMG_SIDE)\n        self.view_box = self.box\n        return grid_overlay(im) if GRID_OVERLAY else im\n\n    def _looping(self):\n        if len(self.log) >= 4:\n            last = list(self.log)[-4:]\n            same = len({e['cmd'] for e in last}) == 1\n            changes = [e['change'] for e in last if e['change'] is not None]\n            if same and bool(changes) and max(changes) < 0.02:\n                return True\n            if V34_CYCLE_LOOP and len(self.log) >= 6:\n                cmds = [e['cmd'] for e in list(self.log)[-6:]]\n                if cmds[0] == cmds[2] == cmds[4] and cmds[1] == cmds[3] == cmds[5] and cmds[0] != cmds[1]:\n                    ch6 = [e['change'] for e in list(self.log)[-6:] if e['change'] is not None]\n                    if ch6 and max(ch6) < 0.05:\n                        return True\n        if V34_CYCLE_LOOP and len(self.skey_hist) >= 6:\n            sk = list(self.skey_hist)\n            if sk[-6:-4] == sk[-4:-2] == sk[-2:] and sk[-2] != sk[-1]:\n                return True\n            if sk[-6:-3] == sk[-3:] and len(set(sk[-3:])) >= 2:\n                return True\n        return False\n\n    # -- prompts ---------------------------------------------------------------------------------------\n    def _brief(self, info):\n        parts = []\n        for key in ('title', 'genre'):\n            if info.get(key):\n                parts.append(f'{key.capitalize()}: {info[key]}')\n        parts.append(f\"Brief: {info.get('description', '')}\")\n        parts.append(f\"Controls: {info.get('controls', '')}\")\n        return '\\n'.join(parts)\n\n    def _log_text(self, n):\n        rows = []\n        for e in list(self.log)[-n:]:\n            ch = 'not seen yet' if e['change'] is None else f\"{100 * e['change']:.1f}%\"\n            rows.append(f\"  t={e['t']:.0f}s: {e['cmd'][:90]} -> screen change while it ran: {ch}\")\n        return '\\n'.join(rows) if rows else '  (none yet)'\n\n    def _warnings(self, refused, skey):\n        w = []\n        if refused:\n            w.append(f'The game refused your previous input: {refused}')\n        if self.frozen >= 3:\n            w.append(f'The screen has not changed for {self.frozen} replies: your inputs are not working. '\n                     'Try something different (click a visible button, Enter, Space, other keys).')\n        if self._looping():\n            w.append('You repeated the same input 4 times with almost no effect. Change it.')\n        dead = sorted(self.noop.get(skey, ()))[:5]\n        if dead:\n            w.append('On this screen these inputs did nothing: ' + ' | '.join(d[:60] for d in dead))\n        return '\\n'.join(w)\n\n    def _time(self, info, el):\n        rem = info.get('remaining_s')\n        return f'Game time: {el:.0f} s played' + (f', {float(rem):.0f} s left.' if rem is not None else '.')\n\n    def _actor_inputs(self, frame, info, el, refused, skey):\n        \"\"\"Fast 1-frame Actor during live play; compact 384px prior frame ONLY when stalled (0.383 V6).\"\"\"\n        current = self._view(frame)\n        prompt = self._act_prompt(info, el, refused, skey)\n        if (refused or not (self.frozen >= 3 or self._looping()) or coach_reads_menu(self.notes)\n                or el - self.last_stall_frame_at < 5.0):\n            return [current], prompt\n        earlier = next(((t, j) for t, j in reversed(self.frames) if 1.5 <= el - t <= 5.0), None)\n        if earlier is None:\n            return [current], prompt\n        try:\n            t, jpeg = earlier\n            previous = Image.open(io.BytesIO(jpeg)).convert('RGB')\n            if self.fbox is not None:\n                previous = previous.crop(self.fbox)\n            previous.thumbnail((384, 384))\n            self.last_stall_frame_at = el\n            hint = (f'First image: {el - t:.1f} seconds ago. Second image: NOW. '\n                    'Use the second image for coordinates. Compare your last inputs with what visibly changed.')\n            return [previous, current], hint + '\\n' + prompt\n        except Exception as e:\n            print('stall prev frame error:', repr(e)[:120])\n            return [current], prompt\n\n    def _act_prompt(self, info, el, refused, skey):\n        text = [self._brief(info), self._time(info, el)]\n        if self.notes:\n            text.append('NOTES from your coach:\\n' + self.notes)\n        if self.reflections:\n            text.append('LESSONS from earlier failed tries in this game (apply the change): '\n                        + ' | '.join(r for _, r in self.reflections))\n        text.append('Recent inputs (oldest first):\\n' + self._log_text(4))\n        w = self._warnings(refused, skey)\n        if w:\n            text.append('WARNING: ' + w)\n        text.append('The screenshot is NOW. Your commands:')\n        return '\\n'.join(text)\n\n    def _plan_request(self, info, el, refused):\n        \"\"\"Snapshot state in <1 ms on main thread; decode full-1024px frames, build CHANGES diff & call SGLang off-thread.\"\"\"\n        frames_snap = list(self.frames)\n        fbox_snap = self.fbox\n        has_turns = bool(self.convo.turns)\n        head = ([] if has_turns else [self._brief(info)]) + [self._time(info, el)]\n        if not has_turns:\n            if self.journal:\n                head.append(self._journal_text(el))\n            elif self.notes:\n                head.append('Your previous notes:\\n' + self.notes)\n        turn_mode_now = bool(self.turn_hold and not (self.ctl is not None and self.ctl.on))\n        if self.scores:\n            s_line = 'Score readings so far: ' + ', '.join(f'{t:.0f}s: {s}' for t, s in self.scores)\n            if V34_SCORE_STAGNATION and self.best_score_str:\n                s_line += f' (best so far: {self.best_score_str})'\n            head.append(s_line)\n        score_stagnant = (V34_SCORE_STAGNATION and not turn_mode_now\n                          and self.flat_score_turns >= SCORE_STAGNANT_TURNS\n                          and self.last_score_val is not None and el - self.last_score_up_t >= SCORE_STAGNANT_S\n                          and not coach_reads_menu(self.notes))\n        if score_stagnant:\n            head.append(f'WARNING: SCORE STAGNANT for {el - self.last_score_up_t:.0f}s (stuck at '\n                        f'{self.scores[-1][1] if self.scores else \"?\"}, best {self.best_score_str or \"?\"}). '\n                        'Your current plan/controller is NOT raising the score! Diagnose why (missing upgrade/'\n                        'wave/tab button? wrong target colour? stuck loop? wrong mechanic?) and PIVOT strategy now.')\n        head.append('Recent inputs (oldest first):\\n' + self._log_text(8))\n        w = self._warnings(refused, _screen_key(self.prev_small) if self.prev_small is not None else '')\n        if w:\n            head.append('WARNING: ' + w)\n        if self.turn_hold:\n            t = (f'MODE turns: only your ACT lines play ({self.turn_moves} moves so far); nothing else touched '\n                 'the game since your last reply.')\n            if self.turn_live_prev >= TURN_LIVE_EPS:\n                t += (f' But with no input the screen kept changing by itself (up to '\n                      f'{100 * self.turn_live_prev:.1f}% a step): if things move on their own, the game is live.')\n            head.append(t)\n        head.append(self._ctl_brief(el))\n        bb = self.big_before\n        bb_due = bb is not None and (self.plan_t is None or bb[2] > self.plan_t)\n        scr = next((l for l in (self.notes or '').splitlines() if l.upper().startswith('SCREEN')), '')\n        if bb_due or DEATH_RE.search(scr):\n            head.append('If the run just ended (game over, lost life, reset or failed level), fill REFLECT: '\n                        'cause: <what ended the run>; change: <the one concrete change for the retry>.')\n        if bb_due:\n            self.big_before = None\n        trims_before = self.convo.trims\n        self._convo_trim(info, el)\n        trimmed = self.convo.trims > trims_before\n        if self.reflections and (not has_turns or trimmed or self._reflect_dirty):\n            head.append('LESSONS from your earlier failed tries in this game (keep applying the change):\\n'\n                        + '\\n'.join(f'- {r}' for _, r in self.reflections))\n            self._reflect_dirty = False\n        convo_ref = self.convo\n        max_tok = T('PLAN_MAX_TOKENS')\n        turn_pre_snap = self.turn_pre_frame if (V34_TURNS_V3 and turn_mode_now and has_turns) else None\n        deep_live = (not has_turns or bb_due or score_stagnant or self.frozen >= 3 or self._looping()\n                     or bool(self.ctl_note) or bool(refused))\n        # In MODE: turns, keep turns snappy (COACH_THINK_FAST=1300) after turn 1 unless big scene change!\n        routine_fast = (V34_ADAPTIVE_THINK and (\n            (turn_mode_now and self.convo.turns >= 1 and not bb_due)\n            or (not deep_live and self.ctl is not None and self.ctl.on)\n        ))\n        think_budget = COACH_THINK_FAST if routine_fast else COACH_THINK\n        if routine_fast:\n            head.append('Keep reasoning concise and decisive so you answer quickly.')\n\n        def _worker():\n            now_t, now_j = frames_snap[-1]\n            chosen = []\n            if V34_TURNS_V3 and turn_mode_now and has_turns:\n                ages_wanted = ()\n            else:\n                ages_wanted = (3.0,) if has_turns else (8.0, 3.0)\n            for age in ages_wanted:\n                older = [f for f in frames_snap[:-1] if f[0] <= el - age + 0.6]\n                if older and all(older[-1][0] != c[0] for c in chosen):\n                    chosen.append(older[-1])\n            raw_list = [(t, _crop_scale_img(Image.open(io.BytesIO(j)).convert('RGB'), fbox_snap, IMG_SIDE))\n                        for t, j in chosen + [(now_t, now_j)]]\n            lines = list(head)\n            if bb_due and all(abs(t - bb[0]) > 0.5 for t, _ in raw_list):\n                try:\n                    bb_im = _crop_scale_img(Image.open(io.BytesIO(bb[1])).convert('RGB'), fbox_snap, IMG_SIDE)\n                    raw_list = [(bb[0], bb_im)] + raw_list\n                    lines.append(f'The screen changed completely at t={bb[2]:.0f}s (a game over, a new level or a '\n                                 f'menu?). The FIRST image is the screen just before that, at t={bb[0]:.0f}s: '\n                                 'check it for what happened - what ended the run, or what was completed.')\n                except Exception as e:\n                    print('death frame error:', repr(e)[:120])\n            prev_for_diff = raw_list[-2][1] if len(raw_list) >= 2 else None\n            if prev_for_diff is None and turn_pre_snap is not None:\n                try:\n                    prev_for_diff = _crop_scale_img(Image.open(io.BytesIO(turn_pre_snap[1])).convert('RGB'), fbox_snap, IMG_SIDE)\n                except Exception:\n                    prev_for_diff = None\n            diff = _diff_raw_images(prev_for_diff, raw_list[-1][1]) if prev_for_diff is not None else None\n            ages = ', '.join(f'{el - t:.0f} s ago' for t, _ in raw_list[:-1])\n            out_imgs = [grid_overlay(im) if GRID_OVERLAY else im for _, im in raw_list]\n            if diff is not None:\n                out_imgs.append(grid_overlay(diff) if GRID_OVERLAY else diff)\n                lines.append(f'Screenshots: {ages + \", \" if ages else \"\"}NOW, then a CHANGES image: the pixels '\n                             'that changed from the previous state to NOW in their own colours, everything '\n                             'unchanged dark grey.')\n            else:\n                lines.append(f'Screenshots: {ages + \", \" if ages else \"\"}NOW (last).'\n                             + (' Nothing changed since before your last move.' if prev_for_diff is not None else ''))\n            sys_p = SYSTEM_PLAN if (V34_CTL_V2 or V34_TURNS_V3) else SYSTEM_PLAN_V32\n            return BACKGROUND_COACH.client.generate(\n                sys_p, out_imgs, '\\n'.join(lines), 'SCREEN:', max_tok, 'plan', think_budget, convo_ref)\n\n        return _worker\n\n    def _turn_advice(self, fields):\n        \"\"\"MODE: turns -> the coach's ACT is the only input until its next reply (turn-based games).\"\"\"\n        mode = re.sub(r'[^a-z]', ' ', fields.get('MODE', '').lower()).split()\n        ops = parse_program('ACT: ' + fields['ACT']) if fields.get('ACT') else []\n        busy = self.ctl is not None and self.ctl.on\n        self.turn_live_prev, self.turn_live = self.turn_live, 0.0\n        mouse = any(o.get('op') in ('click', 'clicks', 'drag') or (o.get('op') == 'hold' and o.get('buttons'))\n                    for o in ops)\n        kb_turn_ok = False\n        if V34_TURNS_V3 and not mouse and ops:\n            ctx_txt = (self.desc or '') + ' ' + fields.get('SCREEN', '') + ' ' + fields.get('LEARNED', '')\n            is_merge = bool(MERGE_GAME_RE.search(ctx_txt))\n            has_type = any(o.get('op') in ('type', 'clear') for o in ops)\n            kb_turn_ok = (not is_merge and self.turn_live_prev < TURN_LIVE_EPS\n                          and (has_type or bool(TURN_BRIEF_RE.search(ctx_txt))))\n        if mode and mode[0].startswith('turn') and ops and (mouse or kb_turn_ok) and not busy:\n            self.turn_hold, self.turn_ops, self.turn_until = True, ops, None\n            self.turn_t = self.last_elapsed\n        else:\n            self.turn_hold, self.turn_ops, self.turn_until = False, None, None\n\n    def _convo_trim(self, info, el):\n        \"\"\"Cut a long conversation back to its last exchanges (one prefill, then appends are cached again).\"\"\"\n        c = self.convo\n        if c.tokens < CONVO_TRIM_AT or len(c.messages) < 2 * (CONVO_KEEP_PAIRS + 1):\n            return\n        kept = [json.loads(json.dumps(m)) for m in c.messages[-2 * CONVO_KEEP_PAIRS:]]\n        for m in kept[:-2]:\n            if m['role'] == 'user' and isinstance(m['content'], list):\n                m['content'] = [p for p in m['content'] if p.get('type') == 'text']\n        head = (self._brief(info) + '\\n' + self._journal_text(el) + '\\n(The earlier turns of this game were '\n                'dropped to save memory; the replies listed above are yours from them.)\\n\\n')\n        first = kept[0]\n        if isinstance(first['content'], list):\n            for p in first['content']:\n                if p.get('type') == 'text':\n                    p['text'] = head + p['text']\n                    break\n        else:\n            first['content'] = head + str(first['content'])\n        c.messages, c.tokens = kept, 0\n        c.trims += 1\n        COACH_STATS['trims'] += 1\n\n    def _diff_image(self, prev, cur):\n        \"\"\"Changed pixels in colour on dark grey; None when (almost) nothing changed or sizes differ.\"\"\"\n        try:\n            a = np.asarray(prev.convert('RGB'), dtype=np.int16)\n            b = np.asarray(cur.convert('RGB'), dtype=np.int16)\n            if a.shape != b.shape:\n                return None\n            mask = np.abs(a - b).max(axis=2) > DIFF_EPS\n            if mask.mean() < DIFF_MIN_SHARE:\n                return None\n            out = (b.mean(axis=2, keepdims=True).repeat(3, axis=2) * 0.18 + 12).astype(np.uint8)\n            out[mask] = b[mask].astype(np.uint8)\n            return Image.fromarray(out)\n        except Exception as e:\n            print('diff image error:', repr(e)[:120])\n            return None\n\n    def _journal_text(self, el):\n        \"\"\"The coach's memory of this game: its last replies, oldest first, with their age.\"\"\"\n        rows = []\n        for t, f in self.journal:\n            parts = [f'{k}: {f[k]}' for k in ('SCREEN', 'SCORE', 'LEARNED', 'REFLECT', 'PLAN', 'MODE', 'ACT') if f.get(k)]\n            rows.append(f'[{max(0.0, el - t):.0f} s ago] ' + ' | '.join(parts))\n        while len(rows) > 1 and sum(len(r) + 1 for r in rows) > JOURNAL_MAX_CHARS:\n            rows.pop(0)\n        return ('Your replies so far in this game (oldest first; this is your memory of the game: build on '\n                'what you established, and change it where the screenshots now contradict it):\\n' + '\\n'.join(rows))\n\n    def _take_stall_command(self, elapsed, screen, screen_key):\n        \"\"\"Guarded stall recovery (0.383 V6): consume pending Coach ACT once if fresh, same crop/screen & not a known noop.\"\"\"\n        suggestion, self.fresh_coach_move = self.fresh_coach_move, None\n        if suggestion is None:\n            return None\n        (sent, crop, reference), move = suggestion\n        if (not 0 <= elapsed - sent <= 12 or crop != self.box\n                or reference.shape != screen.shape\n                or float(np.abs(reference - screen).mean()) >= 0.008\n                or fmt_program(move) in self.noop.get(screen_key, ())):\n            return None\n        return move\n\n    def _read_advice(self, out, el):\n        self.last_coach = out\n        fields = {}\n        for line in out.splitlines():\n            m = re.match(r'\\s*\\**\\s*(SCREEN|SCORE|LEARNED|REFLECT|PLAN|MODE|ACT)\\s*\\**\\s*:\\s*(.*)', line, re.I)\n            if m:\n                fields[m.group(1).upper()] = m.group(2).strip()\n        rf = fields.get('REFLECT', '').strip().strip('\"').strip(\"'\")\n        if rf and not re.match(r'(?i)^(none|n/?a|-|no\\b|nothing)', rf):\n            rf = rf[:REFLECT_MAX]\n            if all(rf != r for _, r in self.reflections):\n                self.reflections.append((el, rf))\n                self._reflect_dirty = True\n        else:\n            rf = ''\n        notes = [f'{k}: {fields[k][:JOURNAL_NOTE_MAX]}' for k in ('SCREEN', 'LEARNED', 'PLAN') if fields.get(k)]\n        kept = {k: fields[k][:JOURNAL_FIELD_MAX] for k in ('SCREEN', 'SCORE', 'LEARNED', 'PLAN', 'MODE', 'ACT')\n                if fields.get(k)}\n        if rf:\n            kept['REFLECT'] = rf\n        if kept:\n            self.journal.append((el, kept))\n            del self.journal[:-JOURNAL_N]\n        if notes:\n            self.notes = '\\n'.join(notes)\n        move = parse_program('ACT: ' + fields['ACT']) if fields.get('ACT') else []\n        self.fresh_coach_move = (self.coach_request_frame, move) if self.coach_request_frame is not None and move else None\n        self._ctl_advice(out)\n        self._turn_advice(fields)\n        sc = fields.get('SCORE', '').strip()\n        if sc and sc != '?':\n            self.scores.append((el, sc[:24]))\n            if V34_SCORE_STAGNATION:\n                val = _parse_score_num(sc)\n                if val is not None:\n                    if self.best_score is None or val > self.best_score:\n                        self.best_score, self.best_score_str = val, sc[:24]\n                    if self.last_score_val is None or val > self.last_score_val:\n                        self.last_score_up_t = el\n                        self.flat_score_turns = 0\n                    elif val == self.last_score_val:\n                        self.flat_score_turns += 1\n                    else:\n                        self.last_score_up_t = el\n                        self.flat_score_turns = 0\n                    self.last_score_val = val\n\n    # -- coach-written controllers (variant C) ---------------------------------------------------------\n    def _ctl_step(self, frame, el, delta, refused, W, H, skey):\n        \"\"\"One controller call; (action, pad) while it plays, None once it has handed back to the actor.\"\"\"\n        c = self.ctl\n        why = ('scene change' if delta > BIG_CHANGE else\n               'input refused: ' + refused[:60] if refused else\n               'not renewed by the coach' if el - c.renewed > CTL_MAX_S else '')\n        if not why:\n            self.ctl_prev, self.ctl_cur = self.ctl_cur, (self.ctl_vnow if self.ctl_vnow is not None\n                                                        else ctl_view(frame, self.fbox))\n            c.still = c.still + 1 if ctl_still(self.ctl_cur, self.ctl_prev) else 0\n            self.frozen, self.win_active = c.still, 0.0\n            if c.still >= CTL_STILL:\n                why = 'frozen screen'\n        if not why:\n            text, fail = c.call(self.ctl_cur, self.ctl_prev, el, self.ctl_track)\n            self.mode = 'ctl'\n            if fail:\n                if c.errors < CTL_MAX_ERR:\n                    self.last_action = '[ctl] error: ' + fail[:100]\n                    return Action('skip'), 0.0\n                why = 'error: ' + fail\n            elif text.upper().startswith('DONE'):\n                why = 'it returned DONE'\n            elif not text and el - max(c.t0, c.last_t) > 5.0:\n                why = 'no command for five seconds'\n            elif not text or (text == c.last and el - c.last_t < CTL_RESEND_S\n                              and text.lower().startswith(('hold ', 'keys ', 'move '))\n                              and len(parse_program(text)) == 1\n                              and parse_program(text)[0].get('ms') is None):\n                self.last_action = '[ctl] (keep) ' + c.last\n                return Action('skip'), 0.0\n            else:\n                ops = parse_program(text)\n                if ops:\n                    if text == c.last and self.run_entry and el + 0.20 < self.commit_until - 0.05:\n                        return Action('skip'), 0.0\n                    c.last, c.last_t = text, el\n                    return self._send(ops, W, H, el, skey), 0.0\n                c.errors += 1\n                c.err = 'unreadable command ' + repr(text[:60])\n                if c.errors < CTL_MAX_ERR:\n                    self.last_action = '[ctl] ' + c.err\n                    return Action('skip'), 0.0\n                why = 'error: ' + c.err\n        self._ctl_stop(why, el, drop=why.startswith('error'))\n        return None\n\n    def _ctl_stop(self, why, el, drop=False):\n        c = self.ctl\n        if c is None:\n            return\n        if c.on:\n            self.ctl_events.append(f'stop {el:.1f}s after {c.n} calls: {why}')\n        c.on, c.stopped, c.stop_t = False, why, el\n        self.ctl_cur = self.ctl_prev = None\n        if drop:\n            self.ctl_note = f'your last controller was dropped: {why}'\n            self.ctl = None\n\n    def _ctl_advice(self, out):\n        \"\"\"The coach's CODE field (or bare fenced `def control(s):`): none / keep / a new controller.\"\"\"\n        m = re.search(r'(?im)^[ \\t*#]*CODE[ \\t*]*:', out)\n        el = self.last_elapsed\n        if m:\n            rest = out[m.end():]\n        elif V34_CTL_V2 and 'def control' in out:\n            # Coach wrote a python block with def control(s): but omitted the CODE: label!\n            idx = out.find('```')\n            rest = out[idx:] if idx != -1 and 'def control' in out[idx:] else out[out.find('def control'):]\n        else:\n            return\n        head = rest.strip().lower()\n        if 'def control' not in rest:\n            if head.startswith('keep') and self.ctl is not None:\n                if not self.ctl.on:\n                    self.ctl_events.append(f'resume {el:.1f}s')\n                    self.ctl.still = 0\n                self.ctl.on, self.ctl.renewed, self.ctl.errors = True, el, 0\n            elif head.startswith(('none', 'no', 'stop', 'n/a', '-')) and self.ctl is not None:\n                self._ctl_stop('the coach said none', el)\n                self.ctl = None\n            return\n        code = ctl_source(rest)\n        fn, err = ctl_compile(code)\n        if fn is None:\n            self.ctl_note = f'your last controller was rejected: {err}'\n            self.ctl_events.append(f'reject {el:.1f}s: {err}\\n{code[:1500]}')\n            return\n        if self.ctl is not None and self.ctl.src == code:\n            if not self.ctl.on:\n                self.ctl_events.append(f'resume {el:.1f}s (same code)')\n                self.ctl.still = 0\n            self.ctl.on, self.ctl.renewed, self.ctl.errors = True, el, 0\n            return\n        trial_note = ''\n        if V34_CTL_V2 and self.ctl_hist:\n            err_t, sample_cmds = self._ctl_trial(fn)\n            if err_t:\n                self.ctl_note = f'your new controller failed pre-flight trial (kept previous): {err_t}'\n                self.ctl_events.append(f'trial-reject {el:.1f}s: {err_t}\\n{code[:1500]}')\n                return\n            trial_note = f' (trial ok: {sample_cmds})'\n        self.ctl = Controller(fn, code, el)\n        self.ctl_note = ''\n        self.ctl_cur = self.ctl_prev = None\n        self.ctl_events.append(f'start {el:.1f}s{trial_note}:\\n{code}')\n\n    def _ctl_trial(self, fn):\n        \"\"\"Dry-run candidate controller on up to 3 recent frames (<5 ms) before replacing self.ctl.\"\"\"\n        hist = list(self.ctl_hist)\n        if not hist:\n            return '', []\n        mem, cmds, last = {}, [], ''\n        start_i = max(0, len(hist) - 3)\n        for i in range(start_i, len(hist)):\n            cur, t_cur = hist[i]\n            prev = hist[i - 1][0] if i > 0 else None\n            s = CtlState(cur, prev, mem, max(0.0, t_cur - hist[start_i][1]), i - start_i, last, self.ctl_track)\n            t0 = _time.perf_counter()\n            try:\n                out = _limited(fn, (s,))\n            except BaseException as e:\n                return f'{type(e).__name__}: {str(e)[:100]}', cmds\n            dt = _time.perf_counter() - t0\n            if dt > CTL_SLOW_S:\n                return f'slow call ({dt * 1000:.0f} ms > {CTL_SLOW_S * 1000:.0f} ms)', cmds\n            if out is not None and not isinstance(out, str):\n                return f'returned {type(out).__name__}, not str', cmds\n            line = (out or '').strip().splitlines()[0].strip() if (out or '').strip() else ''\n            if line and not line.upper().startswith('DONE') and not parse_program(line):\n                return f'unreadable command {line[:60]!r}', cmds\n            last = line or last\n            cmds.append(line or '(keep)')\n        return '', cmds\n\n    def _ctl_brief(self, el):\n        \"\"\"Coach request text: colours and blobs of the game area now, and the controller's state.\"\"\"\n        parts = []\n        try:\n            tr = self.ctl_track\n            if tr.view is not None:\n                cur, prev = tr.view, tr.prev\n            else:\n                tr = None\n                fr = list(self.frames)\n                cur = ctl_view(Image.open(io.BytesIO(fr[-1][1])).convert('RGB'), self.fbox)\n                prev = ctl_view(Image.open(io.BytesIO(fr[-2][1])).convert('RGB'), self.fbox) if len(fr) >= 2 else None\n            parts.append('COLOURS now (approximate rgb, share of the game area, largest blobs as x,y wxh on the '\n                         '0-999 grid; static = unchanged for 5 s):\\n' + ctl_palette(cur, prev, tracker=tr))\n        except Exception as e:\n            print('ctl palette error:', repr(e)[:160])\n        if self.ctl is not None:\n            note_extra = f' | NOTE: {self.ctl_note}' if self.ctl_note else ''\n            parts.append('CONTROLLER: ' + self.ctl.status(el) + note_extra + '\\n' + self.ctl.src)\n        else:\n            parts.append('CONTROLLER: none' + (f' ({self.ctl_note})' if self.ctl_note else ''))\n        return '\\n'.join(parts)\n\n    def _plan_images(self, el):\n        \"\"\"Frames ~8 s and ~3 s ago and now, all cut to the CURRENT game area, so every image (and the\n        coordinates in the coach's notes) share one frame of reference with the actor's screenshot.\"\"\"\n        frames = list(self.frames)\n        now = frames[-1]\n        chosen = []\n        for age in (8.0, 3.0):\n            older = [f for f in frames[:-1] if f[0] <= el - age + 0.6]\n            if older and all(older[-1][0] != c[0] for c in chosen):\n                chosen.append(older[-1])\n        return [(t, self._view(Image.open(io.BytesIO(j)).convert('RGB'))) for t, j in chosen + [now]]\n","metadata":{"execution":{"iopub.execute_input":"2026-11-27T10:47:57.179889Z","iopub.status.busy":"2026-11-27T10:47:57.179782Z","iopub.status.idle":"2026-11-27T10:47:57.269535Z","shell.execute_reply":"2026-11-27T10:47:57.269237Z"},"papermill":{"duration":0.095777,"end_time":"2026-11-27T10:47:57.270657+00:00","exception":false,"start_time":"2026-11-27T10:47:57.17488+00:00","status":"completed"},"tags":[]},"outputs":[],"execution_count":null},{"id":"f12e72af","cell_type":"code","source":"Path('/kaggle/working/o1').mkdir(parents=True, exist_ok=True)   # the agent's modules are written here by the next cells\nsys.path.insert(0, '/kaggle/working/o1')\n","metadata":{"execution":{"iopub.execute_input":"2026-11-27T10:47:57.279608Z","iopub.status.busy":"2026-11-27T10:47:57.279413Z","iopub.status.idle":"2026-11-27T10:47:57.28115Z","shell.execute_reply":"2026-11-27T10:47:57.280973Z"},"papermill":{"duration":0.006744,"end_time":"2026-11-27T10:47:57.281736+00:00","exception":false,"start_time":"2026-11-27T10:47:57.274992+00:00","status":"completed"},"tags":[]},"outputs":[],"execution_count":null},{"id":"9a49a55e","cell_type":"code","source":"%%writefile /kaggle/working/o1/o1_perception.py\n\"\"\"Generic perception from pixels, with no model: one Scene per frame.\n\nA Scene is the frame reduced to GRID cells. From it, code answers four questions:\n  - did the screen change (colour_signature / signature_distance: scrolling keeps it, a new screen changes it);\n  - is this a known menu screen (ink_match: do the menu's non-background cells still show);\n  - where are the things that stand out (salient: rare-colour blobs);\n  - where is a named colour, and which way is it from the player (colour cells, direction_keys).\nIt knows no game and no object, only colours and positions.\n\"\"\"\nimport colorsys\nimport io\nfrom collections import Counter\n\nfrom PIL import Image\n\n# Tuning numbers, in one block.\nGRID = (96, 60)                # the frame is reduced to this many cells\nRARE_SHARE = 0.04              # a colour bucket covering less of the frame than this is \"rare\" (salient)\nCENTRE_HOLE = 0.06             # salient-near ignores blobs closer to the centre than this (the player itself)\nINK_SHARE = 0.10               # a colour bucket covering less of the frame than this is layout (\"ink\")\nMIN_INK = 0.01                 # a frame with less non-background than this has no layout to match\nPLAYER_HOLE = 0.06             # cells this close to the player are the player, when it shares the colour\nTOUCH = 0.025                  # closer than this to a colour counts as on it: no key is pressed\nAXIS_SHARE = 0.4               # an axis gets a key when its part of the direction is at least this share\n\nCOLOURS = (\"red\", \"orange\", \"yellow\", \"green\", \"cyan\", \"blue\", \"purple\", \"pink\", \"white\", \"black\")\n# hue limits as shares of the colour circle: orange from 15 degrees, yellow from 45, green from 68, cyan from 165 ...\n_HUES = ((0.042, \"red\"), (0.125, \"orange\"), (0.19, \"yellow\"), (0.46, \"green\"), (0.53, \"cyan\"), (0.70, \"blue\"),\n         (0.80, \"purple\"), (0.93, \"pink\"), (1.01, \"red\"))\n\n\ndef colour_name(r, g, b):\n    h, s, v = colorsys.rgb_to_hsv(r / 255, g / 255, b / 255)\n    if v < 0.16:\n        return \"black\"\n    if s < 0.18:\n        return \"white\" if v > 0.85 else None\n    if s < 0.35 or v < 0.3:\n        return None\n    return next(name for limit, name in _HUES if h < limit)\n\n\nclass Scene:\n    def __init__(self, jpeg):\n        image = Image.open(io.BytesIO(jpeg))\n        image.draft(\"RGB\", (GRID[0] * 4, GRID[1] * 4))      # the JPEG decoder does most of the shrinking\n        # NEAREST keeps a thin line's own colour; averaging would blend it into the background\n        self.pixels = list(image.convert(\"RGB\").resize(GRID, Image.NEAREST).getdata())\n        self.buckets = [(r >> 5, g >> 5, b >> 5) for r, g, b in self.pixels]\n        self._counts = Counter(self.buckets)\n        self.background = self._counts.most_common(1)[0][0]\n        self._signature = self._salient = self._colours = self._ink = None\n\n    # ---- did the screen change ----\n    def signature(self):\n        if self._signature is None:\n            counts = Counter((r >> 1, g >> 1, b >> 1) for r, g, b in self.buckets)    # 64 buckets\n            self._signature = {k: n / len(self.buckets) for k, n in counts.items()}\n        return self._signature\n\n    def distance(self, other):\n        a, b = self.signature(), other.signature()\n        return sum(abs(a.get(k, 0) - b.get(k, 0)) for k in set(a) | set(b)) / 2\n\n    # ---- is this a known menu screen ----\n    def ink(self):\n        \"\"\"The cells that make up the screen's layout: text, buttons, small objects. Large even areas\n        (the background, a page margin around the canvas) are left out: they stay when the menu goes.\"\"\"\n        if self._ink is None:\n            limit = INK_SHARE * len(self.buckets)\n            self._ink = [i for i, bucket in enumerate(self.buckets) if self._counts[bucket] < limit]\n        return self._ink\n\n    def ink_match(self, menu):\n        \"\"\"Share of `menu`'s non-background cells that this frame still shows; 0 when the menu has no layout.\"\"\"\n        ink = menu.ink()\n        if len(ink) < MIN_INK * len(menu.buckets):\n            return 0.0\n        return sum(self.buckets[i] == menu.buckets[i] for i in ink) / len(ink)\n\n    # ---- what stands out ----\n    def _blobs(self, wanted):\n        cols, rows = GRID\n        blobs, seen = [], set()\n        for start in range(len(wanted)):\n            if not wanted[start] or start in seen:\n                continue\n            stack, cells = [start], []\n            seen.add(start)\n            while stack:\n                cell = stack.pop()\n                cells.append(cell)\n                x, y = cell % cols, cell // cols\n                for nx, ny in ((x + 1, y), (x - 1, y), (x, y + 1), (x, y - 1)):\n                    neighbour = ny * cols + nx\n                    if 0 <= nx < cols and 0 <= ny < rows and wanted[neighbour] and neighbour not in seen:\n                        seen.add(neighbour)\n                        stack.append(neighbour)\n            blobs.append((len(cells), sum(c % cols + 0.5 for c in cells) / len(cells) / cols,\n                          sum(c // cols + 0.5 for c in cells) / len(cells) / rows))\n        return blobs\n\n    def salient(self):\n        \"\"\"{'salient-near': (x, y), 'salient-big': (x, y)} as frame fractions; {} when nothing stands out.\"\"\"\n        if self._salient is None:\n            limit = RARE_SHARE * len(self.buckets)\n            blobs = self._blobs([self._counts[b] < limit for b in self.buckets])\n            out = {}\n            if blobs:\n                out[\"salient-big\"] = max(blobs)[1:]\n                away = [(((x - 0.5) ** 2 + (y - 0.5) ** 2) ** 0.5, x, y) for _, x, y in blobs]\n                away = [blob for blob in away if blob[0] >= CENTRE_HOLE]\n                if away:\n                    out[\"salient-near\"] = min(away)[1:]\n            self._salient = out\n        return self._salient\n\n    # ---- named colours ----\n    def colours(self):\n        \"\"\"{colour name: [(x, y), ...]} cell centres as frame fractions; the background colour is left out.\"\"\"\n        if self._colours is None:\n            cols, rows = GRID\n            out = {}\n            for i, (pixel, bucket) in enumerate(zip(self.pixels, self.buckets)):\n                if bucket == self.background:\n                    continue\n                name = colour_name(*pixel)\n                if name:\n                    out.setdefault(name, []).append(((i % cols + 0.5) / cols, (i // cols + 0.5) / rows))\n            self._colours = out\n        return self._colours\n\n    def player(self, colour, previous):\n        \"\"\"The player's position: the cell of `colour` nearest where it was (the centre at first).\"\"\"\n        anchor = previous or (0.5, 0.5)\n        cells = self.colours().get(colour) if colour else None\n        if not cells:\n            return anchor\n        near = min(cells, key=lambda c: (c[0] - anchor[0]) ** 2 + (c[1] - anchor[1]) ** 2)\n        group = [c for c in cells if abs(c[0] - near[0]) < 0.04 and abs(c[1] - near[1]) < 0.06]\n        return (sum(c[0] for c in group) / len(group), sum(c[1] for c in group) / len(group))\n\n    def nearest(self, colour, origin, hole=0.0):\n        \"\"\"(distance, dx, dy) from `origin` to the nearest cell of `colour`, or None when it is not on screen.\n        Cells closer than `hole` are left out: the player's own cells, when it has that colour.\"\"\"\n        cells = self.colours().get(colour)\n        if cells and hole:\n            cells = [c for c in cells if (c[0] - origin[0]) ** 2 + (c[1] - origin[1]) ** 2 >= hole * hole]\n        if not cells:\n            return None\n        x, y = min(cells, key=lambda c: (c[0] - origin[0]) ** 2 + (c[1] - origin[1]) ** 2)\n        dx, dy = x - origin[0], y - origin[1]\n        return ((dx * dx + dy * dy) ** 0.5, dx, dy)\n\n\ndef direction_keys(dx, dy, keys4):\n    \"\"\"The direction keys for a move along (dx, dy); keys4 is (left, right, up, down).\"\"\"\n    length = (dx * dx + dy * dy) ** 0.5\n    if length < TOUCH:\n        return []\n    left, right, up, down = keys4\n    out = []\n    if abs(dx) >= AXIS_SHARE * length:\n        out.append(right if dx > 0 else left)\n    if abs(dy) >= AXIS_SHARE * length:\n        out.append(down if dy > 0 else up)\n    return out\n","metadata":{"execution":{"iopub.execute_input":"2026-11-27T10:47:57.290023Z","iopub.status.busy":"2026-11-27T10:47:57.289929Z","iopub.status.idle":"2026-11-27T10:47:57.293126Z","shell.execute_reply":"2026-11-27T10:47:57.292941Z"},"papermill":{"duration":0.008135,"end_time":"2026-11-27T10:47:57.293767+00:00","exception":false,"start_time":"2026-11-27T10:47:57.285632+00:00","status":"completed"},"tags":[]},"outputs":[],"execution_count":null},{"id":"03d0f2f0","cell_type":"code","source":"%%writefile /kaggle/working/o1/o1_actions.py\n\"\"\"The generic action library for the two-tier agent, and the input state that plays it.\n\nNothing here knows a game. An option is one line of a small fixed grammar:\n\n    wait                       let go of every key and button\n    hold K | hold K1+K2        keep these keys down (the mouse stays as it is)\n    tap K                      press K once (keys already held stay held)\n    aim T                      move the pointer to T, no button (the keys stay as they are)\n    fire T                     pointer at T with the left button held (the keys stay as they are)\n    click T                    one left click at T\n    toward C | away C          move toward / away from the nearest thing of colour C, with the direction\n                               keys the controls name (code finds the colour and the player in the frame)\n\n    T is a region (top-left, top, top-right, left, center, right, bottom-left, bottom, bottom-right),\n    a position \"X%,Y%\" (across, down), or a salient target found in the frame by code:\n    salient-near (the rare-colour blob nearest the screen centre) or salient-big (the largest one).\n    C is a colour name from o1_perception.COLOURS.\n\nKeys and mouse are two channels: a key option does not release the mouse and a mouse option does\nnot release the keys. That lets a picker that returns one option per step fly and fire at once.\nThe 255 options of the host's Drex Max starter are also built here, with the starter's own\nlabels and the starter's own actions, for the full-action-set arms.\n\"\"\"\nimport re\nfrom dataclasses import dataclass, field\n\nfrom gga.protocol import Action, normalize_key, valid_key\nfrom o1_perception import COLOURS, PLAYER_HOLE, direction_keys\n\nMAX_OPTIONS = 16\nREGIONS = {\n    \"top-left\": (1 / 6, 1 / 6), \"top\": (1 / 2, 1 / 6), \"top-right\": (5 / 6, 1 / 6),\n    \"left\": (1 / 6, 1 / 2), \"center\": (1 / 2, 1 / 2), \"right\": (5 / 6, 1 / 2),\n    \"bottom-left\": (1 / 6, 5 / 6), \"bottom\": (1 / 2, 5 / 6), \"bottom-right\": (5 / 6, 5 / 6),\n}\nSALIENT = (\"salient-near\", \"salient-big\")\nMOUSE_KINDS = (\"aim\", \"fire\", \"click\")\n\n@dataclass(frozen=True)\nclass Option:\n    label: str                 # the grammar line; this is what a picker sees\n    kind: str                  # wait | hold | tap | aim | fire | click | toward | away | starter_hold | starter_click\n    keys: tuple = ()\n    target: object = None      # (x_frac, y_frac), a SALIENT name, or a colour name for toward / away\n    note: str = \"\"             # the orchestrator's few words on what the option is for\n\n\n@dataclass\nclass Plan:\n    goal: str\n    options: list\n    source: str                       # which orchestrator wrote it, or \"default\" / \"fixed\"\n    latency_s: float = 0.0\n    raw: str = \"\"\n    rejected: list = field(default_factory=list)   # reply lines that are not in the library\n    screen: str = \"\"                  # the text the orchestrator read on the screen\n    phase: str = \"\"                   # menu | playing | gameover | \"\" (not said)\n    player: str = \"\"                  # the player's colour, \"\" when unknown\n    targets: dict = field(default_factory=dict)    # colour -> follow | take | avoid\n\n\ndef parse_option(line):\n    \"\"\"One grammar line -> Option, or None when the line is not in the library.\"\"\"\n    text = line.strip().strip(\"-*•`'\\\" \\t\")\n    text = re.sub(r\"^\\d+[.)]\\s*\", \"\", text)\n    note = \"\"\n    if \"|\" in text:\n        text, note = (part.strip() for part in text.split(\"|\", 1))\n    words = text.split(None, 1)\n    if not words:\n        return None\n    kind = words[0].lower().rstrip(\":\")\n    kind = {\"press\": \"tap\", \"move\": \"toward\", \"avoid\": \"away\", \"shoot\": \"fire\"}.get(kind, kind)\n    rest = words[1].strip() if len(words) > 1 else \"\"\n    if kind == \"wait\" and not rest:\n        return Option(\"wait\", \"wait\", note=note[:80])\n    if kind in (\"hold\", \"tap\"):\n        keys = [normalize_key(k) for k in re.split(r\"\\s*\\+\\s*|\\s+and\\s+|\\s*,\\s*\", rest) if k.strip()]\n        if not keys or len(keys) > (1 if kind == \"tap\" else 3) or not all(valid_key(k) for k in keys):\n            return None\n        if len(set(keys)) != len(keys):\n            return None\n        return Option(f\"{kind} {'+'.join(keys)}\", kind, keys=tuple(keys), note=note[:80])\n    if kind in (\"toward\", \"away\"):\n        colour = rest.lower().replace(\"the \", \"\").strip()\n        colour = {\"gray\": \"white\", \"grey\": \"white\", \"violet\": \"purple\", \"magenta\": \"pink\"}.get(colour, colour)\n        return Option(f\"{kind} {colour}\", kind, target=colour, note=note[:80]) if colour in COLOURS else None\n    if kind in MOUSE_KINDS:\n        target = rest.lower().replace(\" \", \"\")\n        if target in (\"centre\", \"middle\"):\n            target = \"center\"\n        if target in REGIONS or target in SALIENT:\n            return Option(f\"{kind} {target}\", kind, target=REGIONS.get(target, target), note=note[:80])\n        match = re.fullmatch(r\"(\\d{1,3})%?,(\\d{1,3})%?\", target)\n        if match:\n            x, y = (min(max(int(v), 2), 98) for v in match.groups())\n            return Option(f\"{kind} {x}%,{y}%\", kind, target=(x / 100, y / 100), note=note[:80])\n    return None\n\n\ndef parse_options(lines):\n    \"\"\"Grammar lines -> at most MAX_OPTIONS distinct options, in the order given.\"\"\"\n    seen, out = set(), []\n    for line in lines:\n        option = parse_option(line)\n        if option and option.label not in seen:\n            seen.add(option.label)\n            out.append(option)\n        if len(out) == MAX_OPTIONS:\n            break\n    return out\n\n\n# ---- the first list, before the orchestrator has answered: read from the controls text ----\n\n_KEY_WORDS = {\n    \"space\": [\"Space\"], \"spacebar\": [\"Space\"], \"enter\": [\"Enter\"], \"return\": [\"Enter\"],\n    \"shift\": [\"Shift\"], \"escape\": [\"Escape\"], \"tab\": [\"Tab\"], \"ctrl\": [\"Control\"], \"control\": [\"Control\"],\n}\n_DIRECTION_SETS = {\"arrow\": [\"ArrowLeft\", \"ArrowRight\", \"ArrowUp\", \"ArrowDown\"], \"wasd\": [\"a\", \"d\", \"w\", \"s\"]}\n\n\ndef default_options(controls):\n    \"\"\"The fallback option list, from the controls text alone (no model, no screenshot).\"\"\"\n    text = controls or \"\"\n    low = text.lower()\n    start, moves, mouse = [], [], []\n    for word, keys in _KEY_WORDS.items():\n        if re.search(rf\"\\b{word}\\b\", low):\n            start += [f\"tap {k}\" for k in keys]\n    if \"any key\" in low and \"tap Space\" not in start:\n        start.append(\"tap Space\")\n    # single keys named in capitals: \"press R\", \"Q, W, E or R\"\n    for letter in re.findall(r\"(?<![A-Za-z'])([A-Z])(?![A-Za-z'])\", text):\n        if letter not in \"AI\" or re.search(rf\"\\b(press|key)\\s+{letter}\\b\", text):\n            start.append(f\"tap {letter.lower()}\")\n    direction_sets = [keys for word, keys in _DIRECTION_SETS.items() if word in low]\n    if \"arrow\" in low and \"wasd\" in low:\n        direction_sets = direction_sets[:1]              # the brief offers either set: one is enough\n    for keys in direction_sets:\n        moves += [f\"hold {k}\" for k in keys]\n    has_mouse = bool(re.search(r\"\\b(click|mouse|pointer|hover|drag|cursor)\", low))\n    if has_mouse:\n        mouse += [\"click salient-big\", \"click center\"]\n        if re.search(r\"\\b(aim|fire|shoot|hold the left)\", low):\n            mouse += [\"fire salient-near\", \"fire left\", \"fire right\", \"fire top\", \"fire bottom\"]\n        else:\n            mouse += [\"click salient-near\", \"click left\", \"click right\", \"click top\", \"click bottom\"]\n    lines = start[:4] + moves + mouse + start[4:] + [\"wait\"]\n    if len(parse_options(lines)) < 3:                    # a brief that names nothing we recognise\n        lines = [\"tap Space\", \"tap Enter\", \"click center\", \"hold ArrowLeft\", \"hold ArrowRight\",\n                 \"hold ArrowUp\", \"hold ArrowDown\", \"wait\"]\n    options = parse_options(lines)\n    if options[-1].kind != \"wait\":                       # the cap must not cut the release option\n        options[-1] = Option(\"wait\", \"wait\")\n    return options\n\n\ndef movement_keys(controls):\n    \"\"\"(left, right, up, down) as the controls name them: WASD only when arrow keys are not offered.\"\"\"\n    low = (controls or \"\").lower()\n    if \"wasd\" in low and \"arrow\" not in low:\n        return (\"a\", \"d\", \"w\", \"s\")\n    return (\"ArrowLeft\", \"ArrowRight\", \"ArrowUp\", \"ArrowDown\")\n\n\n# Where a start button usually is: the centre column, swept from the top down, then the columns beside it.\n# Top down, because a menu lists its main button first. Measured on the cavebots title (PLAY, SETTINGS,\n# CREDITS): a click at the largest salient blob opened CREDITS; a sweep from the top reaches PLAY first.\nSTART_CLICK_GRID = [(x, y) for x in (50, 30, 70) for y in range(20, 93, 6)]\n\n\ndef start_candidates(controls):\n    \"\"\"Inputs that may start or restart a game, from the controls text alone, most likely first.\n\n    Keys the text ties to starting come first. Clicks follow when the text says to click: a sweep\n    down the middle of the screen, from the top (a start button's place is not in the text; the\n    orchestrator's reading of the screen replaces this guess when it arrives).\n    \"\"\"\n    text = controls or \"\"\n    lines = []\n    for sentence in re.split(r\"(?<=[.;])\\s+\", text):\n        low = sentence.lower()\n        if not re.search(r\"\\b(start|begin|play|restart|again|continue)\", low):\n            continue\n        for word, keys in _KEY_WORDS.items():\n            if re.search(rf\"\\b{word}\\b\", low):\n                lines += [f\"tap {k}\" for k in keys]\n        if \"any key\" in low:\n            lines.append(\"tap Space\")\n        for letter in re.findall(r\"(?<![A-Za-z'])([A-Z])(?![A-Za-z'])\", sentence):\n            lines.append(f\"tap {letter.lower()}\")\n        if \"click\" in low:\n            lines += [f\"click {x}%,{y}%\" for x, y in START_CLICK_GRID]\n    if not lines:\n        lines = [\"tap Space\", \"tap Enter\"] + [f\"click {x}%,{y}%\" for x, y in START_CLICK_GRID[:13]]\n    seen, out = set(), []\n    for line in lines:\n        option = parse_option(line)\n        if option and option.label not in seen:\n            seen.add(option.label)\n            out.append(option)\n    return out\n\n\n# ---- the host starter's 255 options, with its labels and its actions ----\n\nSTARTER_KEYS = [['Space'], ['Enter'], ['ArrowLeft'], ['ArrowRight'], ['ArrowUp'], ['ArrowDown'], ['w'], ['a'], ['s'],\n                ['d'], ['Shift'], ['Control'], ['Escape'], ['Tab'], ['Backspace'],\n                *[[k] for k in 'bcefghijklmnopqrtuvxyz0123456789'],\n                *[[v, h] for v in ['ArrowUp', 'ArrowDown'] for h in ['ArrowLeft', 'ArrowRight']],\n                *[[v, h] for v in 'ws' for h in 'ad'], *[[k, 'Space'] for k in ['ArrowLeft', 'ArrowRight', 'a', 'd']]]\nSTARTER_GRID = 15, 13\n\n\ndef starter_options():\n    cells = [((c + 0.5) / STARTER_GRID[0], (r + 0.5) / STARTER_GRID[1])\n             for r in range(STARTER_GRID[1]) for c in range(STARTER_GRID[0])]\n    options = [Option(\"wait\", \"wait\")]\n    options += [Option(\"hold \" + \" and \".join(keys), \"starter_hold\", keys=tuple(keys)) for keys in STARTER_KEYS]\n    options += [Option(f\"click {x:.0%} {y:.0%}\", \"starter_click\", target=(x, y)) for x, y in cells]\n    assert len(options) == 255\n    return options\n\n\n# ---- playing an option ----\n\nclass InputState:\n    \"\"\"What the agent holds: keys, mouse buttons and the pointer. One option changes one channel.\"\"\"\n\n    def __init__(self):\n        self.keys, self.buttons, self.pointer = [], [], None\n\n    def _step(self, width, height, duration_ms, keys=None, buttons=None):\n        step = {\"keys\": list(self.keys if keys is None else keys),\n                \"buttons\": list(self.buttons if buttons is None else buttons), \"duration_ms\": duration_ms}\n        if self.pointer is not None:\n            step[\"x\"] = round(self.pointer[0] * (width - 1))\n            step[\"y\"] = round(self.pointer[1] * (height - 1))\n        return step\n\n    def play(self, option, width, height, scene, world):\n        \"\"\"The harness Action for this option.\n\n        scene is the current frame's o1_perception.Scene. world is what the agent knows of the game:\n        {\"keys4\": (left, right, up, down), \"player\": colour or None, \"player_at\": (x, y) or None}.\n        \"\"\"\n        kind = option.kind\n        if kind == \"wait\":\n            self.keys, self.buttons = [], []\n            return Action(\"wait\", {\"duration_ms\": 1, \"release_inputs\": True})\n        if kind == \"starter_hold\":      # the starter: let go of everything for a frame, then hold these\n            self.keys, self.buttons = list(option.keys), []\n            return Action(\"sequence\", {\"steps\": [{\"keys\": [], \"duration_ms\": 50},\n                                                 {\"keys\": list(option.keys), \"duration_ms\": 0}]})\n        if kind == \"starter_click\":\n            x, y = option.target\n            return Action(\"click\", {\"x\": round(x * (width - 1)), \"y\": round(y * (height - 1))})\n        if kind == \"hold\":\n            self.keys = list(option.keys)\n            return Action(\"sequence\", {\"steps\": [self._step(width, height, 0)]})\n        if kind in (\"toward\", \"away\"):  # the colour is found now, in this frame; not on screen: keep the keys\n            found = scene.nearest(option.target, world[\"player_at\"] or (0.5, 0.5),\n                                  PLAYER_HOLE if option.target == world[\"player\"] else 0.0)\n            if found is not None:\n                sign = 1 if kind == \"toward\" else -1\n                dx, dy = sign * found[1] * width, sign * found[2] * height      # in pixels: cells are not square\n                scale = max(width, height)\n                if kind == \"away\":      # always move: the distance does not matter, only the direction\n                    scale = ((dx * dx + dy * dy) ** 0.5) or 1.0\n                    dx = dx or (scale if dy == 0 else 0.0)\n                self.keys = direction_keys(dx / scale, dy / scale, world[\"keys4\"])\n            return Action(\"sequence\", {\"steps\": [self._step(width, height, 0)]})\n        if kind == \"tap\":\n            key = option.keys[0]\n            others = [k for k in self.keys if k != key]\n            steps = [self._step(width, height, 100, keys=others + [key])]\n            if key in self.keys:        # already down: let go first, so the game sees a new press\n                steps.insert(0, self._step(width, height, 50, keys=others))\n            self.keys = others\n            return Action(\"sequence\", {\"steps\": steps + [self._step(width, height, 0)]})\n        # the mouse channel\n        target = option.target\n        if isinstance(target, str):\n            target = scene.salient().get(target)\n        if target is not None:\n            self.pointer = (min(max(target[0], 0.0), 1.0), min(max(target[1], 0.0), 1.0))\n        elif self.pointer is None:      # a salient option with nothing salient and no pointer yet\n            self.pointer = (0.5, 0.5)\n        if kind == \"aim\":\n            self.buttons = []\n            return Action(\"sequence\", {\"steps\": [self._step(width, height, 0)]})\n        if kind == \"fire\":\n            self.buttons = [\"left\"]\n            return Action(\"sequence\", {\"steps\": [self._step(width, height, 0)]})\n        if kind == \"click\":\n            self.buttons = []\n            return Action(\"sequence\", {\"steps\": [self._step(width, height, 50),\n                                                 self._step(width, height, 100, buttons=[\"left\"]),\n                                                 self._step(width, height, 0)]})\n        raise ValueError(f\"unknown option kind {kind!r}\")\n","metadata":{"execution":{"iopub.execute_input":"2026-11-27T10:47:57.30219Z","iopub.status.busy":"2026-11-27T10:47:57.302103Z","iopub.status.idle":"2026-11-27T10:47:57.306234Z","shell.execute_reply":"2026-11-27T10:47:57.306051Z"},"papermill":{"duration":0.009177,"end_time":"2026-11-27T10:47:57.306821+00:00","exception":false,"start_time":"2026-11-27T10:47:57.297644+00:00","status":"completed"},"tags":[]},"outputs":[],"execution_count":null},{"id":"bf601ee1","cell_type":"code","source":"%%writefile /kaggle/working/o1/o1_pickers.py\n\"\"\"Pickers: the fast tier. pick(options, context) returns the index of one option, every step.\n\ncontext is a dict: jpeg (the current frame), scene (its o1_perception.Scene), description, controls,\ngoal (None when no orchestrator runs), notes (text the orchestrator read on the screens), previous (the\nlabel played last step), static_steps (steps in a row the screen did not change), targets (colour ->\nfollow | take | avoid, from the orchestrator), player (its colour or None), player_at ((x, y) or None).\n\n    RandomPicker   uniform over the list\n    RulePicker     a code rule: play the orchestrator's first option, move down the list when the screen stalls\n    ColourRulePicker  a code rule on the orchestrator's colour targets and the blob positions: no model per step\n    DrexPicker     Drex Max: one forward pass gives every option a probability\n\"\"\"\nimport io\nimport random\nimport time\n\nfrom PIL import Image\n\nfrom o1_perception import PLAYER_HOLE\n\n# Tuning numbers, in one block.\nDREX_IMAGE_SIDE = 448          # for the short list. Measured on the RTX Pro 6000 (kernel gga-drex-latency v2, bf16,\n                               # median of 20): 16 options 263 ms at 768 px, 199 ms at 448, 195 ms at 256;\n                               # 255 options 1,009 / 946 / 917 ms. The option count sets the latency.\nSTARTER_IMAGE_SIDE = 768       # the host starter's frame size, for the 255-option arm\nRULE_STALL_STEPS = 10          # 2 s without a screen change: the rule moves to the next option\nRULE_HOLD_STEPS = 5            # the rule stays on an option at least this many steps\nAVOID_RADIUS = 0.12            # an \"avoid\" colour closer than this share of the frame: move away from it\nTAKE_RADIUS = 0.15             # a \"take\" colour closer than this: go and take it before following\n\nSTARTER_INSTRUCTIONS = (\n    'You are playing the video game in the image. Choose the input that best makes progress in the game. '\n    'hold X holds key X until your next choice, and choosing it again presses it again. '\n    'click X% Y% clicks X% across and Y% down the screen. wait lets go of every key and button.')\nLIST_INSTRUCTIONS = (\n    'You are playing the video game in the image. Choose the input that best makes progress toward the goal '\n    'right now. hold keeps keys down until another key option is chosen. tap presses a key once. '\n    'aim moves the mouse pointer, fire holds the left mouse button with the pointer there, click clicks once. '\n    'toward and away move with the direction keys relative to the nearest thing of that colour. '\n    'A key option leaves the mouse as it is and a mouse option leaves the keys as they are. '\n    'wait lets go of every key and button.')\n\n\nclass RandomPicker:\n    def __init__(self, seed=0):\n        self.seed = seed\n        self.rng = random.Random(seed)\n\n    def new_game(self):\n        self.rng = random.Random(self.seed)       # the same sequence in every game, as baselines/random_agent.py\n\n    def pick(self, options, context):\n        return self.rng.randrange(len(options))\n\n\nclass RulePicker:\n    \"\"\"No model. The orchestrator orders its list (start or restart input first), so the first\n    option is its best guess; when the screen has not changed for RULE_STALL_STEPS the rule tries the next.\"\"\"\n\n    def __init__(self):\n        self.new_game()\n\n    def new_game(self):\n        self.index, self.held, self.labels = 0, 0, None\n\n    def pick(self, options, context):\n        labels = [option.label for option in options]\n        if labels != self.labels:                 # a new list: start again from its first option\n            self.labels, self.index, self.held = labels, 0, 0\n        self.held += 1\n        if context[\"static_steps\"] >= RULE_STALL_STEPS and self.held >= RULE_HOLD_STEPS:\n            self.index, self.held = (self.index + 1) % len(options), 0\n        return self.index\n\n\nclass ColourRulePicker:\n    \"\"\"The orchestrator reads what each colour means once; this rule turns that into a move every step.\n\n    Order: move away from an \"avoid\" colour that is close; else go to a \"take\" colour that is close;\n    else move toward the \"follow\" colour; else toward any \"take\" colour on screen. With no colour\n    target known or on screen it falls back to RulePicker.\n    \"\"\"\n\n    def __init__(self):\n        self.fallback = RulePicker()\n\n    def new_game(self):\n        self.fallback.new_game()\n\n    def pick(self, options, context):\n        index = {option.label: i for i, option in enumerate(options)}\n        scene, origin = context[\"scene\"], context[\"player_at\"] or (0.5, 0.5)\n        found = {}\n        for colour, role in context[\"targets\"].items():\n            label = f\"{'away' if role == 'avoid' else 'toward'} {colour}\"\n            near = scene.nearest(colour, origin, PLAYER_HOLE if colour == context[\"player\"] else 0.0)\n            if near is not None and label in index:\n                found.setdefault(role, []).append((near[0], index[label]))\n        close_avoid = [hit for hit in found.get(\"avoid\", []) if hit[0] < AVOID_RADIUS]\n        if close_avoid:\n            return min(close_avoid)[1]\n        close_take = [hit for hit in found.get(\"take\", []) if hit[0] < TAKE_RADIUS]\n        if close_take:\n            return min(close_take)[1]\n        if found.get(\"follow\"):\n            return min(found[\"follow\"])[1]\n        if found.get(\"take\"):\n            return min(found[\"take\"])[1]\n        return self.fallback.pick(options, context)\n\n\nclass DrexPicker:\n    \"\"\"`model` is a drex_max.model.DecisionModel, or anything with its predict(rows) method.\n\n    With goal None, STARTER_INSTRUCTIONS and STARTER_IMAGE_SIDE the request is the host starter's request,\n    word for word. Every token costs time (about 3 ms per option), so the request carries the option\n    labels only: no per-option notes and no screen text beyond the one-line goal.\n    \"\"\"\n\n    def __init__(self, model, instructions=LIST_INSTRUCTIONS, image_side=DREX_IMAGE_SIDE):\n        self.model, self.instructions, self.image_side = model, instructions, image_side\n        self.probability, self.thought_s = 0.0, 0.0\n\n    def new_game(self):\n        pass\n\n    def pick(self, options, context):\n        start = time.time()\n        frame = Image.open(io.BytesIO(context[\"jpeg\"])).convert(\"RGB\")\n        frame.thumbnail((self.image_side, self.image_side))\n        state = f\"Brief: {context['description']}\\nControls: {context['controls']}\\n\"\n        if context[\"goal\"]:                       # the goal already carries what the orchestrator read on the screen\n            state += f\"Goal now: {context['goal']}\\n\"\n        state += f\"Previous action: {context['previous']}\"\n        question = {\"type\": \"choice\", \"instructions\": self.instructions,\n                    \"criteria\": {option.label: None for option in options}}      # labels only: text costs time\n        probabilities = self.model.predict([{\"state\": state, \"question\": question, \"images\": [frame]}])[0]\n        if len(probabilities) != len(options):\n            raise ValueError(f\"{len(probabilities)} probabilities for {len(options)} options\")\n        best = max(range(len(options)), key=probabilities.__getitem__)\n        self.probability, self.thought_s = probabilities[best], time.time() - start\n        return best\n","metadata":{"execution":{"iopub.execute_input":"2026-11-27T10:47:57.315017Z","iopub.status.busy":"2026-11-27T10:47:57.314921Z","iopub.status.idle":"2026-11-27T10:47:57.317646Z","shell.execute_reply":"2026-11-27T10:47:57.317472Z"},"papermill":{"duration":0.007558,"end_time":"2026-11-27T10:47:57.318239+00:00","exception":false,"start_time":"2026-11-27T10:47:57.310681+00:00","status":"completed"},"tags":[]},"outputs":[],"execution_count":null},{"id":"10753e0b","cell_type":"code","source":"%%writefile /kaggle/working/o1/o1_agent.py\n\"\"\"The two-tier agent (O1): a slow orchestrator reads the screen and writes the option list, a fast\npicker picks every step, and a start step in code gets the game off its menu.\n\n    TwoTierAgent(orchestrator, picker)                      the orchestrator's list, refreshed in a background thread\n    TwoTierAgent(None, picker, options=default_options)     a fixed list built from the controls text, no orchestrator\n    TwoTierAgent(None, picker, options=starter_options(), start=False)\n                                                            the host starter's 255 options, nothing else\n\nstep() never waits for the orchestrator. Until its first answer the list is default_options(controls);\nwhen it fails or is slow, the last list stays. There is no sleep: a reply goes out as soon as it is ready.\n\nThe start step. The first frame of a game is taken as its opening screen (title, rules, PLAY). While the\ncurrent frame still shows that screen's layout (Scene.ink_match), the agent plays start candidates, one\nevery START_EVERY steps: the input that left this screen last time, the orchestrator's first option for a\nmenu or game-over screen, then start_candidates(controls). The picker takes over on the first frame that\nno longer matches. A game that dies back to the same screen is caught on the first frame, with no model call.\nA screen the orchestrator labels menu or gameover is remembered as a menu screen too, on trial: if the\nstart candidates do not get the game off it within START_PATIENCE_S, it was not a menu (or not one we\ncan leave) and it is forgotten. The opening screen is never forgotten.\n\"\"\"\nimport json\nimport os\nimport sys\nimport time\nimport traceback\nfrom concurrent.futures import ThreadPoolExecutor\n\nfrom gga.protocol import Action\nfrom o1_actions import (MAX_OPTIONS, InputState, Plan, default_options, movement_keys, parse_option,\n                        start_candidates)\nfrom o1_perception import MIN_INK, Scene\n\n# Tuning numbers, in one block.\nREFRESH_S = 25.0               # game seconds between orchestrator requests when the screen is steady\nMIN_GAP_S = 4.0                # never ask more often than this, whatever the screen does\nCHANGE_DISTANCE = 0.30         # colour-signature distance from the planned-on frame that counts as a new screen\nSTATIC_DISTANCE = 0.004        # below this between two steps, the screen \"did not change\"\nSTALL_STEPS = 15               # 3 s without a screen change: ask the orchestrator to look again\nMENU_MATCH = 0.6               # share of a menu screen's layout still showing that counts as \"on that menu\"\nOPENING_WINDOW_S = 3.0         # the opening screen is the first frame with a layout inside this time\nSTART_EVERY = 2                # steps between start candidates (400 ms: time for the game to react)\nSTART_PATIENCE_S = 10.0        # after this long on a menu, the picker plays too and candidates come every 5th step\nMENU_STATIC_STEPS = 3          # a screen the orchestrator calls a menu is kept only if it stood still this long\nMAX_LEARNED_MENUS = 2          # menu screens taken from the orchestrator per game, beside the opening screen\nNOTES_CHARS = 600              # screen text kept for the prompts\n\n\nclass TwoTierAgent:\n    def __init__(self, orchestrator, picker, options=None, start=True):\n        self.orchestrator, self.picker, self.start = orchestrator, picker, start\n        self.fixed_options = options                # a list, a callable(controls) -> list, or None\n        self.pool = ThreadPoolExecutor(1, thread_name_prefix=\"orchestrator\") if orchestrator else None\n        self.trace_path = os.environ.get(\"O1_TRACE\")\n        self.last_elapsed = float(\"inf\")\n        self.step_s = 0.0                           # how long the last step() took\n        self.game = 0\n        self._new_game(None)\n\n    # ---- per-game state ----\n    def _new_game(self, info):\n        self.game += 1\n        self.inputs = InputState()\n        self.previous = \"none\"\n        self.steps = 0\n        self.static_steps = 0\n        self.last_scene = None\n        self.pending = None                         # (future, game, asked_at_elapsed_s, scene, screen stood still)\n        self.asked_at = None\n        self.retry = False                          # the last request failed: ask again after MIN_GAP_S\n        self.asked_on_menu = None\n        self.plan_scene = None\n        self.plan = None\n        self.menus = []                             # Scenes known to be menu screens; the opening screen first\n        self.learned = 0                            # how many of them came from the orchestrator, ever\n        self.menu_now = None                        # the menu Scene the current frame matches\n        self.opening = None                         # the opening screen's Scene\n        self.on_menu = False\n        self.menu_since = 0.0\n        self.start_index = 0\n        self.start_option = None                    # the orchestrator's input for a menu or game-over screen\n        self.worked = None                          # the start candidate played last before a menu went away\n        self.last_candidate = None\n        self.notes = \"\"\n        self.targets = {}\n        self.world = {\"keys4\": movement_keys(info[\"controls\"] if info else \"\"), \"player\": None, \"player_at\": None}\n        self.candidates = start_candidates(info[\"controls\"]) if info else []\n        if info is not None:\n            if callable(self.fixed_options):\n                options = self.fixed_options(info[\"controls\"])\n            else:\n                options = self.fixed_options or default_options(info[\"controls\"])\n            self.plan = Plan(None, options, \"fixed\" if self.fixed_options else \"default\")\n            self._trace({\"event\": \"plan\", \"t\": 0.0, \"source\": self.plan.source,\n                         \"options\": [o.label for o in options]})\n        self.picker.new_game()\n\n    def _trace(self, record):\n        if self.trace_path:\n            with open(self.trace_path, \"a\") as file:\n                file.write(json.dumps({\"game\": self.game, **record}) + \"\\n\")\n\n    # ---- the slow tier ----\n    def _take(self, plan, asked_scene, asked_static, t, asked_at):\n        \"\"\"A new plan: the list, the goal, and what the orchestrator read off the screen.\"\"\"\n        if plan.screen and plan.screen not in self.notes:\n            self.notes = (self.notes + \" / \" + plan.screen).strip(\" /\")[:NOTES_CHARS]\n        if plan.player:\n            self.world[\"player\"] = plan.player\n        self.targets.update(plan.targets)\n        if plan.phase in (\"menu\", \"gameover\"):\n            self.start_option = plan.options[0]\n            known = any(asked_scene.ink_match(menu) >= MENU_MATCH for menu in self.menus)\n            # a new menu screen is remembered only if the screen stood still when it was read: a wrong\n            # \"menu\" on a moving gameplay frame must not make the start step fire during play\n            if not known and asked_static and self.learned < MAX_LEARNED_MENUS \\\n                    and len(asked_scene.ink()) >= MIN_INK * len(asked_scene.buckets):\n                self.menus.append(asked_scene)\n                self.learned += 1\n                self._trace({\"event\": \"menu_learned\", \"t\": t})\n        labels = {option.label for option in plan.options}\n        extra = []                                  # the colour targets as options, right after the first option\n        for colour, role in self.targets.items():\n            option = parse_option(f\"{'away' if role == 'avoid' else 'toward'} {colour} | {role}\")\n            if option.label not in labels:\n                extra.append(option)\n        plan.options = (plan.options[:1] + extra + plan.options[1:])[:MAX_OPTIONS]\n        self.plan, self.plan_scene = plan, asked_scene\n        self._trace({\"event\": \"plan\", \"t\": t, \"asked_t\": round(asked_at, 2), \"source\": plan.source,\n                     \"latency_s\": round(plan.latency_s, 2), \"phase\": plan.phase, \"goal\": plan.goal,\n                     \"screen\": plan.screen, \"player\": plan.player, \"targets\": plan.targets,\n                     \"options\": [o.label for o in plan.options], \"rejected\": plan.rejected})\n\n    def _orchestrate(self, obs, scene):\n        t = round(obs.elapsed_s, 2)\n        if self.pending is not None:\n            future, game, asked_at, asked_scene, asked_static = self.pending\n            if not future.done():\n                return\n            self.pending = None\n            if game == self.game:                   # an answer for a game that is over is dropped\n                try:\n                    self._take(future.result(), asked_scene, asked_static, t, asked_at)\n                except Exception as exc:            # the last list stays; ask again MIN_GAP_S from now\n                    self.plan_scene = asked_scene\n                    self.asked_at, self.retry = obs.elapsed_s, True\n                    self._trace({\"event\": \"plan_failed\", \"t\": t, \"asked_t\": round(asked_at, 2),\n                                 \"error\": f\"{type(exc).__name__}: {exc}\"[:400]})\n        since = float(\"inf\") if self.asked_at is None else obs.elapsed_s - self.asked_at\n        why = None\n        if since >= REFRESH_S:\n            why = \"timer\"\n        elif since >= MIN_GAP_S:\n            if self.retry:\n                why = \"retry after a failure\"\n            elif self.asked_on_menu is not None and self.on_menu != self.asked_on_menu:\n                why = \"menu appeared\" if self.on_menu else \"menu left\"\n            elif self.plan_scene is not None and scene.distance(self.plan_scene) > CHANGE_DISTANCE:\n                why = \"screen changed\"\n            elif self.static_steps >= STALL_STEPS:\n                why = \"screen stalled\"\n        if why:\n            self.retry = False\n            self.asked_at, self.asked_on_menu = obs.elapsed_s, self.on_menu\n            future = self.pool.submit(self.orchestrator.propose, obs.info[\"description\"], obs.info[\"controls\"],\n                                      obs.image, self.plan.goal, self.notes)\n            self.pending = (future, self.game, obs.elapsed_s, scene, self.static_steps >= MENU_STATIC_STEPS)\n            self._trace({\"event\": \"ask\", \"t\": t, \"why\": why})\n\n    # ---- the start step ----\n    def _menu_state(self, obs, scene):\n        fast_start = getattr(self, '_fast_start', True)\n        need_static = 2 if fast_start else 0\n        win = 2.5 if fast_start else OPENING_WINDOW_S\n        if (not self.menus and obs.elapsed_s <= win and self.static_steps >= need_static\n                and len(scene.ink()) >= MIN_INK * len(scene.buckets)):\n            self.menus.append(scene)\n            self.opening = scene\n        self.menu_now = next((menu for menu in self.menus if scene.ink_match(menu) >= MENU_MATCH), None)\n        if self.menu_now is not None and self.menu_now is not self.opening and self.on_menu \\\n                and obs.elapsed_s - self.menu_since >= START_PATIENCE_S:\n            self.menus.remove(self.menu_now)        # a learned \"menu\" the start step could not leave: forget it\n            self.menu_now = None\n            self._trace({\"event\": \"menu_forgotten\", \"t\": round(obs.elapsed_s, 2)})\n        on_menu = self.menu_now is not None\n        if on_menu and not self.on_menu:\n            self.menu_since, self.start_index = obs.elapsed_s, 0\n            self._trace({\"event\": \"menu\", \"t\": round(obs.elapsed_s, 2)})\n        if self.on_menu and not on_menu:\n            self.worked = self.last_candidate\n            self._trace({\"event\": \"menu_left\", \"t\": round(obs.elapsed_s, 2), \"after_s\": round(\n                obs.elapsed_s - self.menu_since, 2), \"last_candidate\": self.worked.label if self.worked else None})\n        self.on_menu = on_menu\n\n    def _start_candidate(self, obs):\n        \"\"\"The start candidate due at this step, or None when it is not a candidate's turn.\"\"\"\n        waited = obs.elapsed_s - self.menu_since\n        if self.steps % (START_EVERY if waited < START_PATIENCE_S else 5):\n            return None\n        seen, ordered = set(), []\n        for option in [self.worked, self.start_option, *self.candidates]:\n            if option is not None and option.label not in seen:\n                seen.add(option.label)\n                ordered.append(option)\n        option = ordered[self.start_index % len(ordered)]\n        self.start_index += 1\n        self.last_candidate = option\n        return option\n\n    # ---- one decision ----\n    def step(self, obs, tools):\n        began = time.time()\n        if obs.elapsed_s < self.last_elapsed:       # the clock started again: a new game\n            self._new_game(obs.info)\n        self.last_elapsed = obs.elapsed_s\n        self.steps += 1\n        scene = Scene(obs.image)\n        if self.last_scene is not None and scene.distance(self.last_scene) < STATIC_DISTANCE:\n            self.static_steps += 1\n        else:\n            self.static_steps = 0\n        self.last_scene = scene\n        self._menu_state(obs, scene)\n        if self.orchestrator is not None:\n            self._orchestrate(obs, scene)\n        if self.world[\"player\"]:\n            self.world[\"player_at\"] = scene.player(self.world[\"player\"], self.world[\"player_at\"])\n        options = self.plan.options\n        mode, option = \"pick\", None\n        if self.start and self.on_menu:\n            option = self._start_candidate(obs)\n            mode = \"start\" if option else \"pick\"\n            if option is None and obs.elapsed_s - self.menu_since < START_PATIENCE_S:\n                mode = \"hold\"                       # between two candidates: let the last one take effect\n        if mode == \"pick\":\n            try:\n                index = self.picker.pick(options, {\n                    \"jpeg\": obs.image, \"scene\": scene, \"description\": obs.info[\"description\"],\n                    \"controls\": obs.info[\"controls\"], \"goal\": self.plan.goal, \"notes\": self.notes,\n                    \"previous\": self.previous, \"static_steps\": self.static_steps, \"targets\": self.targets,\n                    \"player\": self.world[\"player\"], \"player_at\": self.world[\"player_at\"]})\n            except Exception:                       # a picker failure must not cost the step: play the first option\n                print(traceback.format_exc(), file=sys.stderr, flush=True)\n                self._trace({\"event\": \"pick_failed\", \"t\": round(obs.elapsed_s, 2),\n                             \"error\": traceback.format_exc()[-400:]})\n                index = 0\n            option = options[index]\n        if option is None:\n            action, label = Action(\"skip\"), \"skip\"\n        else:\n            action = self.inputs.play(option, obs.info[\"width\"], obs.info[\"height\"], scene, self.world)\n            label = self.previous = option.label\n        last = obs.last_action or {}\n        self._trace({\"event\": \"step\", \"t\": round(obs.elapsed_s, 2), \"mode\": mode, \"pick\": label, \"n\": len(options),\n                     \"menu\": self.on_menu, \"ms\": round(1000 * (time.time() - began), 1), \"last_ok\": last.get(\"ok\"),\n                     \"last_error\": last.get(\"error\"), \"lat\": last.get(\"wall_latency_s\")})\n        self.step_s = time.time() - began\n        return action\n","metadata":{"execution":{"iopub.execute_input":"2026-11-27T10:47:57.326543Z","iopub.status.busy":"2026-11-27T10:47:57.326463Z","iopub.status.idle":"2026-11-27T10:47:57.330226Z","shell.execute_reply":"2026-11-27T10:47:57.330059Z"},"papermill":{"duration":0.008682,"end_time":"2026-11-27T10:47:57.330809+00:00","exception":false,"start_time":"2026-11-27T10:47:57.322127+00:00","status":"completed"},"tags":[]},"outputs":[],"execution_count":null},{"id":"8e5830db","cell_type":"code","source":"MODEL_AGENT = QwenAgent   # any agent with step(obs, tools), last_action, thought_s\n\nimport time\nfrom o1_actions import InputState, starter_options\nfrom o1_agent import START_PATIENCE_S, STATIC_DISTANCE, TwoTierAgent\nfrom o1_perception import Scene\n\n\nclass _NoPicker:   # TwoTierAgent calls new_game() on its picker; model agent decides in step() instead\n    def new_game(self):\n        pass\n\n\nclass Agent(TwoTierAgent):\n    \"\"\"The start step from o1_agent in front of MODEL_AGENT (with reload & turn_hold safety).\"\"\"\n    def __init__(self):\n        super().__init__(None, _NoPicker(), options=starter_options())\n        self.gemma = MODEL_AGENT()   # the model slot\n        self.player = self.gemma\n\n    def reset_game(self):\n        self.last_elapsed = float('inf')\n        self._new_game(None)\n\n    def _new_game(self, info):\n        super()._new_game(info)\n        self.menu_tries_here = 0\n        self.menu_was_on = False\n        if getattr(self, 'gemma', None) is not None:\n            if hasattr(self.gemma, 'reset_game'):\n                self.gemma.reset_game()\n            else:\n                self.gemma.last_action = 'none'\n\n    def step(self, obs, tools):\n        began = time.time()\n        last = getattr(obs, 'last_action', None) or {}\n        drops = last.get('dropped', []) if isinstance(last, dict) else []\n        reloaded = any(isinstance(d, dict) and d.get('code') in ('reload', 'relaunch') for d in drops)\n        new_game = (obs.elapsed_s < self.last_elapsed\n                    or (obs.elapsed_s == self.last_elapsed and not last and self.steps > 0))\n        if new_game:\n            self._new_game(obs.info)\n        elif reloaded:\n            self.inputs = InputState()\n            self.previous = 'none'\n            self.static_steps = 0\n            self.last_scene = None\n            self.menus = []\n            self.learned = 0\n            self.menu_now = None\n            self.opening = None\n            self.on_menu = False\n            self.menu_since = obs.elapsed_s\n            self.start_index = 0\n            self.worked = None\n            self.last_candidate = None\n            self.menu_tries_here = 0\n            self.menu_was_on = False\n            if hasattr(self.gemma, 'on_reload'):\n                self.gemma.on_reload(obs.elapsed_s)\n        self.last_elapsed = obs.elapsed_s\n        self.steps += 1\n        scene = Scene(obs.image)\n        self.static_steps = self.static_steps + 1 if (self.last_scene is not None and\n                                                      scene.distance(self.last_scene) < STATIC_DISTANCE) else 0\n        self.last_scene = scene\n        self._fast_start = bool(globals().get('V34_FAST_START', True))\n        self._menu_state(obs, scene)\n        if self.on_menu and not getattr(self, 'menu_was_on', False):\n            self.menu_tries_here = 0\n        self.menu_was_on = self.on_menu\n        ctl = getattr(self.gemma, 'ctl', None)\n        notes = getattr(self.gemma, 'notes', '')\n        if self._fast_start:\n            # Hard anti-hijack rules (fixes progress_knight 90-step Pause click & pulsegrid 328-step loop!):\n            # 1) Past 10s, ONLY run start step if Coach explicitly calls the screen a menu/game-over.\n            # 2) Never run more than 5 tries on initial menu (2.0s) or 2 tries on repeat menu (0.8s).\n            allow_window = (obs.elapsed_s <= 10.0) or coach_reads_menu(notes)\n            max_tries = 2 if self.worked is not None else 5\n            patience = 0.8 if self.worked is not None else 2.2\n            can_probe = (self.on_menu and allow_window and not (ctl is not None and ctl.on)\n                         and not getattr(self.gemma, 'turn_hold', False)\n                         and self.menu_tries_here < max_tries\n                         and obs.elapsed_s - self.menu_since < patience)\n        else:\n            patience = START_PATIENCE_S\n            can_probe = (self.on_menu and not (ctl is not None and ctl.on)\n                         and not getattr(self.gemma, 'turn_hold', False)\n                         and (obs.elapsed_s <= PROBE_OPEN_S or coach_reads_menu(notes)))\n        if can_probe:\n            option = self._start_candidate(obs)\n            if option is not None:\n                self.menu_tries_here = getattr(self, 'menu_tries_here', 0) + 1\n                self.previous = option.label\n                self.step_s = time.time() - began\n                w = int((obs.info or {}).get('width') or 640)\n                h = int((obs.info or {}).get('height') or 640)\n                return self.inputs.play(option, w, h, scene, self.world)\n            if obs.elapsed_s - self.menu_since < patience:\n                self.step_s = time.time() - began\n                return Action('skip')\n        action = self.gemma.step(obs, tools)\n        self.previous = self.gemma.last_action\n        self.step_s = time.time() - began\n        return action\n\n    # what the Play cell prints\n    last_action = property(lambda self: self.previous)\n    thought_s = property(lambda self: self.step_s)\n","metadata":{"execution":{"iopub.execute_input":"2026-11-27T10:47:57.337342Z","iopub.status.busy":"2026-11-27T10:47:57.337211Z","iopub.status.idle":"2026-11-27T10:47:57.347374Z","shell.execute_reply":"2026-11-27T10:47:57.347188Z"},"papermill":{"duration":0.013755,"end_time":"2026-11-27T10:47:57.347956+00:00","exception":false,"start_time":"2026-11-27T10:47:57.334201+00:00","status":"completed"},"tags":[]},"outputs":[],"execution_count":null},{"id":"9db10bfc","cell_type":"markdown","source":"## Scripted solvers (sample games)\n\nEach solver reads only the screenshot (numpy and PIL) and answers in milliseconds; each scores at or near 1.0 across\nseeds in local 10-minute runs.\n\n| File | Game |\n|---|---|\n| `dispatch.py` | Picks the solver for a game, or the fallback agent for any other game |\n| `asteroid_capitalist.py` | Shooter: dodges by simulating the ship's physics, leads its shots, recognises and fits the boss |\n| `blarglike.py` | Grid dungeon: reads the tiles and battery, plans flower catches over their random steps |\n| `cavebots.py` | Seals the Core in a pocket whose attack stop cells stay on the grass, rebuilds the plug, flees a breach |\n| `off_line.py` | Plans arrow-key moves around the falling squares, its speed rule checked against measured falls |\n| `generic.py` | Fallback when no other agent is given (local runs) |\n| `scripted_agent.py` | The scripted solvers alone, as an agent file for the smoke play |","metadata":{"papermill":{"duration":0.00263,"end_time":"2026-11-27T10:47:57.353301+00:00","exception":false,"start_time":"2026-11-27T10:47:57.350671+00:00","status":"completed"},"tags":[]}},{"id":"531471ab","cell_type":"code","source":"os.makedirs('/kaggle/working/solvers', exist_ok=True)\nsys.path.insert(0, '/kaggle/working')\n","metadata":{"execution":{"iopub.execute_input":"2026-11-27T10:47:57.359164Z","iopub.status.busy":"2026-11-27T10:47:57.358965Z","iopub.status.idle":"2026-11-27T10:47:57.36071Z","shell.execute_reply":"2026-11-27T10:47:57.360528Z"},"papermill":{"duration":0.005282,"end_time":"2026-11-27T10:47:57.361232+00:00","exception":false,"start_time":"2026-11-27T10:47:57.35595+00:00","status":"completed"},"tags":[]},"outputs":[],"execution_count":null},{"id":"5e5b7a58","cell_type":"code","source":"%%writefile /kaggle/working/solvers/dispatch.py\n\"\"\"Plays the sample games with their scripted solvers and every other game with `fallback`.\"\"\"\nfrom __future__ import annotations\n\nimport importlib\n\nfrom gga.protocol import Action, Observation, ToolSpec\n\nSOLVERS = {\n    \"asteroid_capitalist\": \"solvers.asteroid_capitalist\",\n    \"blarglike\": \"solvers.blarglike\",\n    \"cavebots\": \"solvers.cavebots\",\n    \"off_line\": \"solvers.off_line\",\n}\n# The sample games' briefs (games.json description), in case an observation lacks game_id\nBRIEFS = {\n    \"asteroid_capitalist\": \"Fly home through a lawless solar system\",\n    \"blarglike\": \"Traverse a turn-based dungeon, gathering nutrients\",\n    \"cavebots\": \"Dig out from your Core's tunnel\",\n    \"off_line\": \"Stay on the green line to preserve health\",\n}\nRESTARTS = (\"reload\", \"relaunch\")\n\n\ndef game_of(obs: Observation) -> str | None:\n    \"\"\"The sample game this observation is from, or None for any other game.\"\"\"\n    game_id = obs.info.get(\"game_id\")\n    if game_id in SOLVERS:\n        return game_id\n    description = obs.info.get(\"description\") or \"\"\n    return next((g for g, brief in BRIEFS.items() if description.startswith(brief)), None)\n\n\nclass Agent:\n    def __init__(self, fallback=None) -> None:\n        # fallback: an agent with step(obs, tools) for unknown games (one instance plays all of\n        # them); None plays solvers.generic\n        self.fallback = fallback\n        self.last_elapsed = float(\"inf\")\n        self.solver = None\n\n    def _new_solver(self, obs: Observation):\n        name = SOLVERS.get(game_of(obs))\n        if name is None:\n            return self.fallback or importlib.import_module(\"solvers.generic\").Solver()\n        try:\n            return importlib.import_module(name).Solver()\n        except Exception as e:  # a broken solver must not cost the game\n            print(f\"solver {name} failed to load: {e!r}\", flush=True)\n            return self.fallback or importlib.import_module(\"solvers.generic\").Solver()\n\n    def step(self, obs: Observation, tools: list[ToolSpec]) -> Action:\n        restarted = any(d.get(\"code\") in RESTARTS for d in (obs.last_action or {}).get(\"dropped\", []))\n        new_game = (self.solver is None or obs.elapsed_s < self.last_elapsed\n                    or (obs.elapsed_s == self.last_elapsed and not obs.last_action))\n        if new_game or (restarted and self.solver is not self.fallback):\n            self.solver = self._new_solver(obs)\n        self.last_elapsed = obs.elapsed_s\n        try:\n            return self.solver.step(obs, tools)\n        except Exception as e:\n            print(f\"solver step failed: {e!r}\", flush=True)\n            return Action(\"skip\", {})\n","metadata":{"execution":{"iopub.execute_input":"2026-11-27T10:47:57.367075Z","iopub.status.busy":"2026-11-27T10:47:57.366964Z","iopub.status.idle":"2026-11-27T10:47:57.369189Z","shell.execute_reply":"2026-11-27T10:47:57.368998Z"},"papermill":{"duration":0.005801,"end_time":"2026-11-27T10:47:57.369708+00:00","exception":false,"start_time":"2026-11-27T10:47:57.363907+00:00","status":"completed"},"tags":[]},"outputs":[],"execution_count":null},{"id":"3c556072","cell_type":"code","source":"%%writefile /kaggle/working/solvers/__init__.py\n\"\"\"Scripted solvers for the GGA sample games, and the dispatcher that picks one.\"\"\"\n","metadata":{"execution":{"iopub.execute_input":"2026-11-27T10:47:57.375829Z","iopub.status.busy":"2026-11-27T10:47:57.375653Z","iopub.status.idle":"2026-11-27T10:47:57.377418Z","shell.execute_reply":"2026-11-27T10:47:57.377233Z"},"papermill":{"duration":0.005455,"end_time":"2026-11-27T10:47:57.377858+00:00","exception":false,"start_time":"2026-11-27T10:47:57.372403+00:00","status":"completed"},"tags":[]},"outputs":[],"execution_count":null},{"id":"cc7f74de","cell_type":"code","source":"%%writefile /kaggle/working/solvers/asteroid_capitalist.py\n\"\"\"Asteroid Capitalist: hold fire, aim at the nearest enemy with lead, steer by a short-horizon threat model.\n\nScreen = game / 1.2 (the 1920x1080 game is drawn into the top 1600x900 of the viewport).\nRed ships are enemies, blue lasers are enemy bullets, the large green blob below the HUD is us.\n\"\"\"\nfrom __future__ import annotations\n\nimport io\nimport math\nimport os\n\nimport numpy as np\nfrom PIL import Image\n\nfrom gga.protocol import Action\n\nSCALE = 1 / 1.2                 # game px -> screen px\nW, H = 1600, 900                # playfield on screen\nLO, HI_X, HI_Y = 50 * SCALE, W - 50 * SCALE, H - 50 * SCALE   # the game clamps the ship 50 game px from edges\nACC, VMAX, DRAG = 1.5, 7.5, 0.005    # per 60 Hz game frame, game px\nBULLET_V = 15 * 60 * SCALE      # our laser, screen px/s\nENEMY_V = -3 * 60 * SCALE       # enemies drift left\nR_SHIP, R_ENEMY, R_BULLET, R_BOSS = 35 * SCALE, 35 * SCALE, 5 * SCALE, 100 * SCALE\nPLAY = (800, 625)\nRESPAWN = (100 * SCALE, 300 * SCALE)\nHOME_X = 190\n# the boss: one red sprite part far wider than any ship (its wing is ~168 px, a ship ~50, two\n# touching ships ~104), seen on BOSS_SEEN turns in a row; then tracked by position\nBOSS_W, BOSS_CELLS, BOSS_SEEN, BOSS_R = 140, 60, 3, 170\nPOWERUP_TURNS = 5               # a yellow pickup sits still; explosions flash and fade\nSTANDOFF = float(os.environ.get(\"AC_STANDOFF\", 0.05))\nSTANDOFF_PX = float(os.environ.get(\"AC_STANDOFF_PX\", 200))\nHOME_W = float(os.environ.get(\"AC_HOME_W\", 0.001))\nBOSS_GAP = 650                  # how far left of the boss to sit while fighting it\nDT = 1 / 60\nTURN = 0.2\nDEBUG = os.environ.get(\"AC_DEBUG\")    # a directory: dump frames and a trace\nCELL = 4                        # cells of 4x4 half-res px = 8 screen px\n\nDIRS = {(0, 0): [], (0, -1): [\"w\"], (0, 1): [\"s\"], (-1, 0): [\"a\"], (1, 0): [\"d\"],\n        (-1, -1): [\"w\", \"a\"], (1, -1): [\"w\", \"d\"], (-1, 1): [\"s\", \"a\"], (1, 1): [\"s\", \"d\"]}\n\n\ndef _decode(jpeg):\n    img = Image.open(io.BytesIO(jpeg))\n    img.draft(\"RGB\", (800, 500))                  # DCT-scaled decode at half size\n    a = np.asarray(img.convert(\"RGB\"), dtype=np.int16)\n    if a.shape[1] != 800:\n        a = np.asarray(img.convert(\"RGB\").resize((800, 500)), dtype=np.int16)\n    return a[:450]                                 # the playfield\n\n\ndef _components(mask, min_cells=1, merge=1):\n    \"\"\"Connected blobs on a CELL grid: list of (x, y, cells, w, h) in screen px.\"\"\"\n    h, w = mask.shape\n    g = mask[: h - h % CELL, : w - w % CELL].reshape(h // CELL, CELL, w // CELL, CELL).sum((1, 3)) >= 2\n    ys, xs = np.nonzero(g)\n    occupied = set(zip(ys.tolist(), xs.tolist()))\n    blobs = []\n    while occupied:\n        start = occupied.pop()\n        stack, cells = [start], [start]\n        while stack:\n            cy, cx = stack.pop()\n            for dy in range(-merge, merge + 1):\n                for dx in range(-merge, merge + 1):\n                    n = (cy + dy, cx + dx)\n                    if n in occupied:\n                        occupied.remove(n)\n                        stack.append(n)\n                        cells.append(n)\n        if len(cells) >= min_cells:\n            cy = np.array([c[0] for c in cells])\n            cx = np.array([c[1] for c in cells])\n            k = 2 * CELL                             # cell -> screen px\n            blobs.append(((cx.mean() + 0.5) * k, (cy.mean() + 0.5) * k, len(cells),\n                          (cx.max() - cx.min() + 1) * k, (cy.max() - cy.min() + 1) * k))\n    return blobs\n\n\ndef _merge(blobs, within):\n    \"\"\"Join blobs closer than `within` (a ship's red wings come out as two blobs).\"\"\"\n    blobs = [list(b) for b in blobs]\n    merged = True\n    while merged:\n        merged = False\n        for i in range(len(blobs)):\n            for j in range(i + 1, len(blobs)):\n                a, b = blobs[i], blobs[j]\n                if math.hypot(a[0] - b[0], a[1] - b[1]) < within:\n                    n = a[2] + b[2]\n                    x0 = min(a[0] - a[3] / 2, b[0] - b[3] / 2)\n                    x1 = max(a[0] + a[3] / 2, b[0] + b[3] / 2)\n                    y0 = min(a[1] - a[4] / 2, b[1] - b[4] / 2)\n                    y1 = max(a[1] + a[4] / 2, b[1] + b[4] / 2)\n                    blobs[i] = [(a[0] * a[2] + b[0] * b[2]) / n, (a[1] * a[2] + b[1] * b[2]) / n, n,\n                                x1 - x0, y1 - y0]\n                    del blobs[j]\n                    merged = True\n                    break\n            if merged:\n                break\n    return [tuple(b) for b in blobs]\n\n\ndef _masks(a):\n    R, G, B = a[..., 0], a[..., 1], a[..., 2]\n    red = (R > 150) & (G < 100) & (B < 100) & (R - G > 100)\n    blue = (B > 200) & (G > 140) & (R < 120)\n    green = (G > 160) & (R < 150) & (B < 110) & (G - R > 50)\n    return red, blue, green\n\n\ndef _boss_and_powerups(a, red):\n    R, G, B = a[..., 0], a[..., 1], a[..., 2]\n    dark = (R > 70) & (R < 160) & (G < 50) & (B < 55) & (R - G > 45)   # red ships tinted while hit\n    reds = [b for b in _components(dark | red, 1, merge=1) if b[2] >= 3]\n    yellow = (R > 220) & (G > 170) & (B < 70)\n    return reds, [b for b in _components(yellow, 1, merge=1) if b[2] >= 5]\n\n\ndef _perceive(jpeg):\n    a = _decode(jpeg)\n    red, blue, green = _masks(a)\n    life = bool(green[5:20, 3:23].sum() > 10)         # first life icon at (25, 25)\n    green[:23, :280] = False                           # life icons\n    enemies = _merge(_components(red, 2), 45)\n    bullets = _components(blue, 1, merge=1)\n    greens = _components(green, 1, merge=2)\n    ships = [b for b in greens if b[2] >= 6]\n    reds, powerups = _boss_and_powerups(a, red)\n    return enemies, bullets, ships, life, reds, powerups\n\n\ndef _match(now, before, dt, lo, hi, default):\n    \"\"\"Velocity per blob in `now` from its nearest neighbour in `before`.\"\"\"\n    out = []\n    for x, y, n, w, h in now:\n        best, v = None, default\n        for px, py, *_ in before:\n            d = math.hypot(x - px, y - py)\n            if lo <= d <= hi and (best is None or d < best):\n                best, v = d, ((x - px) / dt, (y - py) / dt)\n        out.append((x, y, v[0] if v else None, v[1] if v else None, max(w, h)))\n    return out\n\n\ndef _sim(pos, vel, plan):\n    \"\"\"Ship positions every 1/60 s under `plan` [(direction, seconds), ...]; game physics in screen px.\"\"\"\n    x, y = pos[0] / SCALE, pos[1] / SCALE\n    vx, vy = vel[0] / SCALE / 60, vel[1] / SCALE / 60\n    out = []\n    for (dx, dy), secs in plan:\n        for _ in range(int(round(secs * 60))):\n            ax, ay = ACC * dx, ACC * dy\n            sp = math.hypot(vx, vy)\n            if sp > 0:\n                ax -= DRAG * sp * vx\n                ay -= DRAG * sp * vy\n            vx, vy = vx + ax, vy + ay\n            sp = math.hypot(vx, vy)\n            if sp > VMAX:\n                vx, vy = vx * VMAX / sp, vy * VMAX / sp\n            if vx * vx + vy * vy < 0.5:\n                vx = vy = 0.0\n            x = min(max(x + vx, 50), 1920 - 50)\n            y = min(max(y + vy, 50), 1080 - 50)\n            out.append((x * SCALE, y * SCALE, vx * SCALE * 60, vy * SCALE * 60))\n    return out\n\n\nclass Solver:\n    def __init__(self):\n        self.pos = (W / 2, H / 2)\n        self.vel = (0.0, 0.0)\n        self.cmd = (0, 0)\n        self.no_life = 0\n        self.turn = 0\n        self.lost = 0\n        self.home_x, self.powerups = HOME_X, []\n        self.boss_hist = []\n        self.boss_seen = 0                  # consecutive turns showing the boss's wide sprite\n        self.boss_last = None               # where the boss was last seen, once confirmed\n        self.boss_missing = 0\n        self.yellow_hist = []               # yellow blobs of recent turns\n\n    def step(self, obs, tools):\n        self.turn += 1\n        enemies, bullets, ships, life, reds, powerups = _perceive(obs.image)\n        self.now = obs.elapsed_s\n        if not life:\n            self.no_life += 1\n            if self.no_life >= 2 and self.turn % 3 == 0:       # the menu: Play again\n                self.pos, self.vel, self.cmd = (W / 2, H / 2), (0.0, 0.0), (0, 0)\n                self.boss_seen, self.boss_last, self.boss_hist = 0, None, []\n                return Action(\"click\", {\"x\": PLAY[0], \"y\": PLAY[1]})\n            return Action(\"skip\", {})\n        self.no_life = 0\n\n        # where the ship is now: the model's prediction, corrected by what we see\n        near = [b for b in ships if math.hypot(b[0] - self.pos[0], b[1] - self.pos[1]) < 120]\n        if self.lost <= 6 and near:                            # the biggest green blob near where we should be\n            ship = max(near, key=lambda b: b[2])\n        else:\n            ship = max((b for b in ships if b[2] >= 12), key=lambda b: b[2], default=None)\n        if ship is not None:\n            sx, sy = ship[0], ship[1]\n            px, py = self.pos\n            if math.hypot(sx - px, sy - py) > 150:              # respawned or lost track\n                self.vel = (0.0, 0.0)\n            self.pos = (sx, sy)\n            self.lost = 0\n        else:\n            self.lost += 1\n            if self.lost > 6:                                   # dead for a while: assume the respawn point\n                self.pos, self.vel = RESPAWN, (0.0, 0.0)\n\n        # threat velocities from earlier frames of this turn\n        frames = obs.frames or []\n        if len(frames) >= 2:\n            a = _decode(frames[-2][1])\n            red_b, blue_b, _ = _masks(a)\n            bullets_v = _match(bullets, _components(blue_b, 1, merge=1), 0.05, 10, 70, None)\n        else:\n            bullets_v = [(x, y, None, None, max(w, h)) for x, y, n, w, h in bullets]\n        bullets_v = [b if b[2] is not None else self._aimed(b) for b in bullets_v]\n        if len(frames) >= 4:\n            a = _decode(frames[0][1])\n            red_b, _, _ = _masks(a)\n            enemies_v = _match(enemies, _merge(_components(red_b, 2), 45), 0.15, 3, 60, (ENEMY_V, 0.0))\n        else:\n            enemies_v = [(x, y, ENEMY_V, 0.0, max(w, h)) for x, y, n, w, h in enemies]\n\n        boss = self._find_boss(reds)\n        if boss is not None:\n            enemies_v = [e for e in enemies_v if math.hypot(e[0] - boss[0], e[1] - boss[1]) > BOSS_R]\n            self.boss_hist = [h for h in self.boss_hist if obs.elapsed_s - h[0] < 12] + [(obs.elapsed_s, boss[0], boss[1])]\n            bx, by, bvx, bvy = self._boss_predict(obs.elapsed_s)\n            enemies_v.append((bx, by, bvx, bvy, 200))\n        elif self.boss_last is None:\n            self.boss_hist = []\n        self.home_x = HOME_X if boss is None else min(max(HOME_X, boss[0] - BOSS_GAP), W / 2)\n        self.powerups = self._still(powerups)\n        cmd = self._choose(enemies_v, bullets_v)\n        # the committed command plays for the coming turn; advance the model by it\n        traj = _sim(self.pos, self.vel, [(self.cmd, TURN)])\n        self.cmd = cmd\n        self.pos, self.vel = (traj[-1][0], traj[-1][1]), (traj[-1][2], traj[-1][3])\n\n        aim = self._aim(enemies_v, (traj[-1][0], traj[-1][1]))\n        keys = DIRS[cmd]\n        if DEBUG:\n            if self.turn % (1 if os.environ.get(\"AC_DEBUG_ALL\") else 5) == 0:\n                open(f\"{DEBUG}/{self.turn:05d}.jpg\", \"wb\").write(obs.image)\n            print(f\"t={obs.elapsed_s:.1f} ship={ship and (int(ship[0]), int(ship[1]))} e={len(enemies)} \"\n                  f\"b={len(bullets)} cmd={cmd} aim={int(aim[0]), int(aim[1])}\", flush=True)\n        return Action(\"sequence\", {\"steps\": [{\"keys\": keys, \"buttons\": [\"left\"],\n                                              \"x\": int(aim[0]), \"y\": int(aim[1]), \"duration_ms\": 0}]})\n\n    def _find_boss(self, reds):\n        \"\"\"The boss's centre, from its look: a red part wider than any ship, on BOSS_SEEN turns\n        running; once confirmed, all red near where it was (its two wings, or one tinted body).\"\"\"\n        wide = [b for b in reds if b[3] >= BOSS_W and b[2] >= BOSS_CELLS]\n        self.boss_seen = self.boss_seen + 1 if wide else 0\n        if self.boss_last is None:\n            if self.boss_seen < BOSS_SEEN:\n                return None\n            self.boss_last = max(wide, key=lambda b: b[2])[:2]\n        near = [b for b in reds if math.hypot(b[0] - self.boss_last[0], b[1] - self.boss_last[1]) < BOSS_R]\n        if not near:\n            self.boss_missing += 1\n            if self.boss_missing > 10:                       # destroyed (or gone): stop tracking\n                self.boss_last, self.boss_hist = None, []\n            return None\n        self.boss_missing = 0\n        n = sum(b[2] for b in near)\n        boss = (sum(b[0] * b[2] for b in near) / n, sum(b[1] * b[2] for b in near) / n, n, 200, 200)\n        self.boss_last = boss[:2]\n        return boss\n\n    def _still(self, yellows):\n        \"\"\"Yellow blobs that have sat in the same place for POWERUP_TURNS turns: pickups.\"\"\"\n        self.yellow_hist = (self.yellow_hist + [yellows])[-POWERUP_TURNS:]\n        if len(self.yellow_hist) < POWERUP_TURNS:\n            return []\n        return [p for p in yellows\n                if all(any(math.hypot(p[0] - q[0], p[1] - q[1]) < 12 for q in past) for past in self.yellow_hist)]\n\n    def _boss_predict(self, now):\n        \"\"\"Boss position and velocity now: x drifts as measured, y bobs on c + a sin(wt) + b cos(wt).\"\"\"\n        hist = self.boss_hist\n        x = hist[-1][1]\n        recent = [h for h in hist if now - h[0] < 1.5]\n        vx = 0.0\n        if len(recent) >= 4 and recent[-1][0] > recent[0][0]:\n            vx = (recent[-1][1] - recent[0][1]) / (recent[-1][0] - recent[0][0])\n            vx = min(max(vx, 2 * ENEMY_V), 0.0) if abs(vx) > 30 else 0.0\n        if len(hist) < 8:\n            return x, hist[-1][2], vx, 0.0\n        t = np.array([h[0] for h in hist])\n        y = np.array([h[2] for h in hist])\n        best = None\n        for w in (0.54, 0.57, 0.6, 0.63, 0.66):\n            A = np.stack([np.ones_like(t), np.sin(w * t), np.cos(w * t)], 1)\n            coef, *_ = np.linalg.lstsq(A, y, rcond=None)\n            res = float(((A @ coef - y) ** 2).sum())\n            if best is None or res < best[0]:\n                best = (res, w, coef)\n        _, w, (c, a, b) = best\n        py = c + a * math.sin(w * now) + b * math.cos(w * now)\n        vy = w * (a * math.cos(w * now) - b * math.sin(w * now))\n        return x, py, vx, vy\n\n    def _aimed(self, b):\n        \"\"\"An unmatched enemy laser: assume it was fired at where we are.\"\"\"\n        x, y, _, _, size = b\n        dx, dy = self.pos[0] - x, self.pos[1] - y\n        n = math.hypot(dx, dy) or 1.0\n        return (x, y, dx / n * BULLET_V, dy / n * BULLET_V, size)\n\n    def _aim(self, enemies, me):\n        best, target = None, None\n        for x, y, vx, vy, size in enemies:\n            # where it will be when our reply lands\n            x, y = x + vx * TURN, y + vy * TURN\n            if x < me[0] - 40 or x > W + 20:\n                continue\n            d = math.hypot(x - me[0], y - me[1])\n            if best is None or d < best:\n                best, target = d, (x, y, vx, vy)\n        if target is None:\n            return (min(me[0] + 600, W - 50), me[1])\n        x, y, vx, vy = target\n        t = 0.0\n        if self.boss_hist and len(self.boss_hist) >= 8 and best > 300 and abs(x - self.boss_hist[-1][1]) < 120:\n            for _ in range(4):                               # the boss: follow its fitted bobbing\n                tx, ty, _, _ = self._boss_predict(self.now + TURN + t)\n                t = math.hypot(tx - me[0], ty - me[1]) / BULLET_V\n            tx, ty, _, _ = self._boss_predict(self.now + TURN + t)\n        else:\n            for _ in range(3):                               # intercept by fixed-point iteration\n                t = math.hypot(x + vx * t - me[0], y + vy * t - me[1]) / BULLET_V\n            tx, ty = x + vx * t, y + vy * t\n        # the crosshair is clamped 50 game px from the edges; aim along the same ray\n        dx, dy = tx - me[0], ty - me[1]\n        n = math.hypot(dx, dy) or 1.0\n        for r in (n, 300, 200, 120):\n            ax, ay = me[0] + dx / n * r, me[1] + dy / n * r\n            if LO <= ax <= HI_X and LO <= ay <= HI_Y:\n                return (ax, ay)\n        return (min(max(tx, LO), HI_X), min(max(ty, LO), HI_Y))\n\n    def _choose(self, enemies, bullets):\n        threats = []\n        for x, y, vx, vy, size in bullets:\n            threats.append((x, y, vx, vy, R_BULLET + R_SHIP, 6.0, 25.0, 0.0))\n        for x, y, vx, vy, size in enemies:\n            r = R_BOSS if size > 120 else R_ENEMY\n            threats.append((x, y, vx, vy, r + R_SHIP, 10.0, 60.0, 0.0 if size > 120 else 1.0))\n        best, choice = None, self.cmd\n        for d in DIRS:\n            costs = []\n            for tail in ((d, 0.6), ((0, 0), 0.6)):\n                traj = _sim(self.pos, self.vel, [(self.cmd, TURN), (d, TURN), tail])\n                costs.append(self._cost(traj, threats))\n            cost = min(costs)\n            x, y = traj[11][0], traj[11][1]\n            if self.powerups:\n                px, py = min(self.powerups, key=lambda p: math.hypot(p[0] - x, p[1] - y))[:2]\n                cost += 0.002 * math.hypot(px - x, py - y)\n            else:\n                cost += HOME_W * (abs(x - self.home_x) + 0.25 * abs(y - H / 2))\n            if d != self.cmd:\n                cost += 0.01\n            if best is None or cost < best:\n                best, choice = cost, d\n        return choice\n\n    @staticmethod\n    def _cost(traj, threats):\n        cost = 0.0\n        for i in range(2, len(traj), 3):\n            t = (i + 1) * DT\n            x, y = traj[i][0], traj[i][1]\n            w = 1.0 / (1.0 + 2.0 * t)\n            edge = min(x - LO, HI_X - x, y - LO, HI_Y - y)\n            if edge < 80:\n                cost += 0.02 * w * (80 - edge) / 80\n            far = i % 12 == 11                       # every 0.2 s: keep shooters at a distance\n            for tx, ty, vx, vy, r, m0, mt, ship in threats:\n                d = math.hypot(tx + vx * t - x, ty + vy * t - y) - r\n                if far and ship:\n                    cost += STANDOFF * w * math.exp(-max(d, 0.0) / STANDOFF_PX)\n                d -= m0 + mt * t\n                if d < 40:\n                    cost += w * math.exp(-max(d, 0.0) / 12.0) * (3.0 if d < 0 else 1.0)\n        return cost\n","metadata":{"execution":{"iopub.execute_input":"2026-11-27T10:47:57.383747Z","iopub.status.busy":"2026-11-27T10:47:57.383664Z","iopub.status.idle":"2026-11-27T10:47:57.387989Z","shell.execute_reply":"2026-11-27T10:47:57.387808Z"},"papermill":{"duration":0.007889,"end_time":"2026-11-27T10:47:57.388426+00:00","exception":false,"start_time":"2026-11-27T10:47:57.380537+00:00","status":"completed"},"tags":[]},"outputs":[],"execution_count":null},{"id":"90263e38","cell_type":"code","source":"%%writefile /kaggle/working/solvers/blarglike.py\n\"\"\"Blarglike: parse the 30x20 grid from pixels, plan a battery-aware tour of flowers and\nbatteries, then take the exit.\n\nThe game canvas (1024x704, 32 px tiles, map offset 32,32) is scaled to fit the\nviewport height and centred. A move animates in 2 frames and presses every 2\nframes all register, so each decision sends up to MAX_MOVES moves as one timed\nprogram and skips until it has played out; the frame after it shows the settled\ngrid. Every move (a wall bump too) costs 1 battery, so battery, not time, limits\nthe run. Flowers (\"enemies\" in the code) step randomly after every player move;\nwalking into one collects it. The battery is read from the HUD; at 0, R restarts.\n\"\"\"\nfrom __future__ import annotations\n\nimport io\nfrom collections import deque\n\nimport numpy as np\nfrom PIL import Image\n\nfrom gga.protocol import Action\n\nCOLS, ROWS = 30, 20\nMAX_MOVES = 8\nBATTERY_MAX = 50\nBATTERY_GAIN = 5            # recharge per battery (a flower gives twice that)\nFLOWER_GAIN = 10\nRESERVE = 20                # battery to carry into the next floor\nCHASE = 2                   # extra moves to expect when catching a wandering flower\nPURSUIT = 6                 # from this distance on, chase a flower move by move (expectimax)\nGLYPHS = {      # the HUD font at the 1600x1000 viewport: 10x16 cells, 1 bit per pixel, packed\n    \" \": \"0000000000000000000000000000000000000000\",\n    \"/\": \"0000000000000040300806010040200804010080\",\n    \"0\": \"0000000000000001c0c823084210842108c32070\",\n    \"1\": \"0000000000000001c0f00c0300c0300c0300c0fc\",\n    \"2\": \"0000000000000001c0880300c020180c060301fc\",\n    \"3\": \"0000000000000001e088030080c01803004430f0\",\n    \"4\": \"0000000000000000603816058260987f0180603c\",\n    \"5\": \"0000000000000003e080200803e08c01004031f0\",\n    \"6\": \"0000000000000000f060300803e0cc2108433078\",\n    \"7\": \"0000000000000003f00402008060100403008020\",\n    \"8\": \"0000000000000001e08c2108c1c08c2108423078\",\n    \"9\": \"0000000000000001c0882308c2307403008060e0\",\n    \"|\": \"0000000000080200802008020080200802008020\",\n}\nTEMPLATES = {ch: np.unpackbits(np.frombuffer(bytes.fromhex(h), np.uint8))[:160].reshape(16, 10).astype(bool)\n             for ch, h in GLYPHS.items()}\nKEYS = {(0, -1): \"ArrowUp\", (0, 1): \"ArrowDown\", (-1, 0): \"ArrowLeft\", (1, 0): \"ArrowRight\"}\n\n\nclass Grid:\n    \"\"\"Per-tile sample indices for the map rectangle found on screen.\"\"\"\n\n    def __init__(self, left, top, tile_w, tile_h, width, height):\n        self.box = (left, top, tile_w, tile_h)\n        k = np.linspace(0.12, 0.88, 12)\n        xs = np.array([[left + (c + f) * tile_w for f in k] for c in range(COLS)])\n        ys = np.array([[top + (r + f) * tile_h for f in k] for r in range(ROWS)])\n        self.xi = np.clip(xs.round().astype(int), 0, width - 1)      # (COLS, 12)\n        self.yi = np.clip(ys.round().astype(int), 0, height - 1)     # (ROWS, 12)\n\n    @classmethod\n    def find(cls, rgb):\n        \"\"\"The map's 30x20 tiles from the frame: the rectangle of navy/blue pixels (map\n        floors and walls; the canvas around it is black, the HUD text white), or None.\"\"\"\n        h, w, _ = rgb.shape\n        r, b = rgb[..., 0].astype(np.int16), rgb[..., 2].astype(np.int16)\n        mask = (b > 40) & (r < 160)\n        cols = np.nonzero(mask.mean(0) > 0.5)[0]\n        rows = np.nonzero(mask.mean(1) > 0.5)[0]\n        if len(cols) < COLS * 4 or len(rows) < ROWS * 4:\n            return None\n        x0, x1, y0, y1 = cols[0], cols[-1] + 1, rows[0], rows[-1] + 1\n        tw, th = (x1 - x0) / COLS, (y1 - y0) / ROWS\n        if not 0.85 < tw / th < 1.15:\n            return None\n        return cls(x0, y0, tw, th, w, h)\n\n    def parse(self, rgb):\n        t = rgb[self.yi[:, None, :, None], self.xi[None, :, None, :]]    # (ROWS, COLS, 12, 12, 3)\n        t = t.reshape(ROWS, COLS, -1, 3).astype(np.int16)\n        r, g, b = t[..., 0], t[..., 1], t[..., 2]\n        n = t.shape[2]\n        yel = ((r > 200) & (g > 180) & (b < 140)).sum(-1) / n\n        red = (r > 180) & (g > 80) & (g < 170)\n        nred = red.sum(-1) / n\n        redb = np.where(red, b, 0).sum(-1) / np.maximum(red.sum(-1), 1)\n        lite = ((b > 200) & (r > 130)).sum(-1) / n\n        blue = (b > 130).sum(-1) / n\n        grid = np.full((ROWS, COLS), \".\")\n        grid[blue > 0.3] = \"#\"\n        grid[lite > 0.25] = \"X\"\n        grid[(nred > 0.03) & (redb <= 100)] = \"A\"\n        grid[(nred > 0.03) & (redb > 100)] = \"E\"\n        player = None\n        if yel.max() > 0.04:\n            player = tuple(int(v) for v in np.unravel_index(yel.argmax(), yel.shape)[::-1])  # (x, y)\n            grid[player[1], player[0]] = \"@\"\n        return grid, player\n\n\ndef read_hud(gray, box):\n    \"\"\"The HUD's \"Battery: 40 / 50\" as (40, 50), or None when it cannot be read.\n\n    The text is drawn at canvas (10, 10) in 7 px cells, one map tile left of and above the\n    map (the map sits at canvas (32, 32)); the glyph templates fit the 1600x1000 viewport's\n    scale only, so other scales read nothing (the solver then estimates its battery).\"\"\"\n    left, top, tw, th = box\n    s = tw / 32\n    if abs(s - 1000 / 704) > 0.02:\n        return None\n    cx, cy = left - 32 * s, top - 32 * s          # the canvas origin, give or take a pixel\n    best = None\n    for dy in (-1, 0, 1):\n        for dx in (-2, -1, 0, 1, 2):\n            y0 = int(round(cy + 10 * s)) - 8 + dy\n            text, total = \"\", 0\n            for i in range(9, 17):\n                x0 = int(round(cx + (10 + 7 * i) * s)) - 3 + dx\n                cell = gray[max(y0, 0):y0 + 16, max(x0, 0):x0 + 10] > 110\n                if cell.shape != (16, 10):\n                    return None\n                ch, err = min(((c, int((t != cell).sum())) for c, t in TEMPLATES.items()), key=lambda e: e[1])\n                text, total = text + ch, total + err\n            if best is None or total < best[0]:\n                best = (total, text)\n    total, text = best\n    if total > 8 * 10:\n        return None\n    parts = text.split(\"/\")\n    if len(parts) < 2 or not parts[0].strip().isdigit():\n        return None\n    top_part = parts[1].strip().split(\" \")[0]\n    return int(parts[0].strip()), (int(top_part) if top_part.isdigit() and len(top_part) >= 2 else None)\n\n\ndef bfs(grid, start):\n    \"\"\"Distances and parents over non-wall tiles; the exit is a goal, never passed through.\"\"\"\n    dist = {start: 0}\n    parent = {}\n    q = deque([start])\n    while q:\n        x, y = q.popleft()\n        if grid[y, x] == \"X\" and (x, y) != start:\n            continue\n        for dx, dy in KEYS:\n            nx, ny = x + dx, y + dy\n            if 0 <= nx < COLS and 0 <= ny < ROWS and grid[ny, nx] != \"#\" and (nx, ny) not in dist:\n                dist[(nx, ny)] = dist[(x, y)] + 1\n                parent[(nx, ny)] = (x, y)\n                q.append((nx, ny))\n    return dist, parent\n\n\ndef path_to(parent, start, goal):\n    path = [goal]\n    while path[-1] != start:\n        path.append(parent[path[-1]])\n    return path[::-1][1:]\n\n\ndef chase(grid, me, fl, depth=3):\n    \"\"\"The move that catches a wandering flower soonest in expectation.\n\n    Expectimax over my move and the flower's reply: after each player move (a wall bump\n    leaves the player in place) the flower steps uniformly to a free neighbouring floor\n    tile, if it has one; moving into it catches it. Leaves are scored by the distance\n    left, plus one when it is even (an even distance cannot close without a bump).\"\"\"\n    dists = {}\n\n    def d(a, b):\n        if b not in dists:\n            dists[b] = bfs(grid, b)[0]\n        return dists[b].get(a, 99)\n\n    def free(p, me):\n        x, y = p\n        return 0 <= x < COLS and 0 <= y < ROWS and grid[y, x] in \".@\" and p != me\n\n    def value(me, fl, depth):\n        if depth == 0:\n            h = d(me, fl)\n            return h + (h % 2 == 0)\n        best = None\n        for dx, dy in KEYS:\n            nxt = (me[0] + dx, me[1] + dy)\n            if nxt == fl:\n                return 1\n            if not (0 <= nxt[0] < COLS and 0 <= nxt[1] < ROWS) or grid[nxt[1], nxt[0]] == \"#\":\n                nxt = me\n            elif grid[nxt[1], nxt[0]] == \"X\":\n                continue\n            moves = [(fl[0] + ex, fl[1] + ey) for ex, ey in KEYS if free((fl[0] + ex, fl[1] + ey), nxt)]\n            v = 1 + sum(value(nxt, f, depth - 1) for f in moves or [fl]) / max(len(moves), 1)\n            best = v if best is None else min(best, v)\n        return best if best is not None else 99\n\n    def score(k):\n        dx, dy = k\n        nxt = (me[0] + dx, me[1] + dy)\n        if nxt == fl:\n            return -1\n        if not (0 <= nxt[0] < COLS and 0 <= nxt[1] < ROWS) or grid[nxt[1], nxt[0]] == \"#\":\n            nxt = me\n        elif grid[nxt[1], nxt[0]] == \"X\":\n            return 999\n        moves = [(fl[0] + ex, fl[1] + ey) for ex, ey in KEYS if free((fl[0] + ex, fl[1] + ey), nxt)]\n        return sum(value(nxt, f, depth - 1) for f in moves or [fl]) / max(len(moves), 1)\n\n    return min(KEYS, key=score)\n\n\nclass Solver:\n    def __init__(self):\n        self.grid = None\n        self.candidate = None       # a map rectangle seen once, adopted when seen again\n        self.turn = 0\n        self.idle = 0               # consecutive settled observations without a move to make\n        self.battery = None         # read from the HUD, else estimated from the moves made\n        self.bmax = BATTERY_MAX\n        self.gap = 1                # frames between key presses; widened if presses get dropped\n        self.sent = None            # (start, expected end, whether the moves change position)\n        self.stalls = 0\n\n    def step(self, obs, tools):\n        self.turn += 1\n        if self.turn == 1:\n            return Action(\"press_key\", {\"key\": \"Space\"})\n        if obs.program_left_s > 0.05:\n            return Action(\"skip\", {})\n        img = Image.open(io.BytesIO(obs.image))\n        rgb = np.asarray(img.convert(\"RGB\"))\n        if self.grid is None:\n            found = Grid.find(rgb)\n            if found and self.candidate and all(abs(a - b) <= 1 for a, b in zip(found.box, self.candidate.box)):\n                self.grid = found\n            self.candidate = found\n            if self.grid is None:\n                return self._idle(None)\n        hud = read_hud(np.asarray(img.convert(\"L\")), self.grid.box)\n        if hud:\n            self.battery = hud[0]\n            self.bmax = hud[1] or self.bmax\n        grid, player = self.grid.parse(rgb)\n        self._check(player)\n        if player is None or self.battery == 0 or (hud is None and self.stalls >= 3):\n            return self._idle(hud)\n        b = self.battery if self.battery is not None else self.bmax\n        moves = self._plan(grid, player, b)\n        if not moves:\n            return self._idle(hud)\n        self.idle = 0\n        end, moved = player, False\n        for dx, dy in moves:\n            nxt = (end[0] + dx, end[1] + dy)\n            if not (0 <= nxt[0] < COLS and 0 <= nxt[1] < ROWS) or grid[nxt[1], nxt[0]] in \"#E\":\n                break               # a bump, or a flower: catching one leaves the player in place\n            end, moved = nxt, True\n        self.sent = (player, end, moved)\n        if hud is None and self.battery is not None:\n            self.battery = max(self.battery - len(moves), 0)\n        steps = []\n        for dx, dy in moves:\n            steps.append({\"keys\": [KEYS[(dx, dy)]], \"duration_frames\": 1})\n            steps.append({\"keys\": [], \"duration_frames\": self.gap})\n        steps.append({\"keys\": [], \"duration_frames\": 0})\n        return Action(\"sequence\", {\"steps\": steps}, {\"battery\": b, \"player\": list(player), \"gap\": self.gap})\n\n    def _check(self, player):\n        \"\"\"Compare where the last program should have left the player with where it is: still\n        at the start means its presses were dropped (press slower) or the run is over.\"\"\"\n        if self.sent is None:\n            return\n        start, end, moved = self.sent\n        self.sent = None\n        if player == start and moved:\n            self.stalls += 1\n            if self.stalls >= 2:\n                self.gap = min(self.gap + 1, 4)\n        elif player is not None:\n            self.stalls = 0\n\n    def _idle(self, hud):\n        \"\"\"The title screen (\"any key\"), a finished run (R restarts it) or a transition.\"\"\"\n        self.idle += 1\n        if self.idle % 5 == 1 and self.turn > 2:\n            over = self.battery == 0 or self.stalls >= 3\n            if over and self.idle > 1:\n                self.stalls = 0\n                self.battery = None\n            return Action(\"press_key\", {\"key\": \"r\" if over else \"Space\"})\n        return Action(\"skip\", {})\n\n    def _plan(self, grid, player, b):\n        dist, parent = bfs(grid, player)\n        exits = [p for p in dist if grid[p[1], p[0]] == \"X\"]\n        items = [p for p in dist if grid[p[1], p[0]] in \"EA\"]\n        if not exits and not items:\n            return []\n        goal = self._tour(grid, player, b, dist, items, min(exits, key=dist.get) if exits else None)\n        flower = grid[goal[1], goal[0]] == \"E\"\n        if flower and dist[goal] <= PURSUIT:\n            return [chase(grid, player, goal)]\n        path = path_to(parent, player, goal)\n        n = max(1, dist[goal] - 3) if flower else MAX_MOVES   # it wanders: close in, then step by step\n        moves = []\n        prev = player\n        for p in path[:n]:\n            moves.append((p[0] - prev[0], p[1] - prev[1]))\n            prev = p\n        return moves\n\n    @staticmethod\n    def _walls_near(grid, x, y):\n        return sum(not (0 <= x + dx < COLS and 0 <= y + dy < ROWS) or grid[y + dy, x + dx] == \"#\"\n                   for dx, dy in KEYS)\n\n    def _tour(self, grid, player, b, dist, items, ex):\n        \"\"\"The first item of the best order to visit a subset of items and then the exit.\n\n        Plans are ranked by (battery left at the exit capped at RESERVE, flowers taken, battery\n        left): keep enough charge for the next floor, then take every flower that fits.\"\"\"\n        n = len(items)\n        flower = [grid[p[1], p[0]] == \"E\" for p in items]\n        # a flower at an even distance needs a wall bump first; a wandering one costs a few extra moves\n        extra = [(1 + CHASE) if flower[i] and dist[p] % 2 == 0 else (CHASE if flower[i] else 0)\n                 for i, p in enumerate(items)]\n        from_item = [bfs(grid, p)[0] for p in items]\n        big = 10 ** 6\n\n        def d(a, j):                       # a: -1 for the player, else an item index\n            src = dist if a < 0 else from_item[a]\n            return src.get(items[j], big) + extra[j]\n\n        def collect(h, k, j):              # battery after walking k moves into item j\n            h -= k - 1\n            if h <= 0:\n                return None\n            g = FLOWER_GAIN if flower[j] else BATTERY_GAIN\n            return (self.bmax if h + g >= self.bmax else h + g + 1) - 1\n\n        best = {}                          # (mask, last) -> battery\n        frontier = {(0, -1): b}\n        first = {(0, -1): None}\n        plans = []\n        while frontier:\n            nxt = {}\n            for (mask, last), h in frontier.items():\n                end = (dist if last < 0 else from_item[last]).get(ex, big) if ex else big\n                nf = sum(flower[i] for i in range(n) if mask >> i & 1)\n                left = h - end\n                if left >= 1:\n                    plans.append(((min(left, RESERVE), nf, left), first[(mask, last)]))\n                else:\n                    plans.append(((left - big, nf, 0), first[(mask, last)]))\n                for j in range(n):\n                    if mask >> j & 1:\n                        continue\n                    h2 = collect(h, d(last, j), j)\n                    if h2 is None:\n                        continue\n                    key = (mask | 1 << j, j)\n                    if h2 > nxt.get(key, -1) and h2 > best.get(key, -1):\n                        nxt[key] = best[key] = h2\n                        first[key] = first[(mask, last)] if last >= 0 else j\n            frontier = nxt\n        _, j = max(plans, key=lambda e: e[0])\n        if j is None:\n            return ex if ex else min(items, key=dist.get)\n        return items[j]\n","metadata":{"execution":{"iopub.execute_input":"2026-11-27T10:47:57.39432Z","iopub.status.busy":"2026-11-27T10:47:57.394239Z","iopub.status.idle":"2026-11-27T10:47:57.398174Z","shell.execute_reply":"2026-11-27T10:47:57.397999Z"},"papermill":{"duration":0.007491,"end_time":"2026-11-27T10:47:57.398616+00:00","exception":false,"start_time":"2026-11-27T10:47:57.391125+00:00","status":"completed"},"tags":[]},"outputs":[],"execution_count":null},{"id":"e59a1f63","cell_type":"code","source":"%%writefile /kaggle/working/solvers/cavebots.py\n\"\"\"Cavebots: seal the Core into a dug pocket behind a barricade so mutants can never reach it.\n\nThe game (quasilyte/cavebots-game, Ebitengine) scores how long the Core survives. Mutants path with\nA* over the 32 px cave grid; buildings block their cell. So the Core digs a short pocket off a flat\n(\"hard\") cell next to the starting tunnel, walks to its far end, and a barricade built on the flat\ncell cuts the pocket off. Attackers then stop at the reachable cell closest to the Core, which the\npocket keeps two cells away with rock in between (no melee reach, no line of fire).\n\nScreen geometry (1600x900 viewport, 960x540 world camera, so 5/3 px per world px): the camera\ncentres on the spawn cell, so world x 768 is screen x 0 and the tunnel row is found from pixels.\nThe 4 iron that pays for the barricade lies next to the Core; the harvester bot that carries it is\nalways the first cell the game revealed below the tunnel, found by replaying the reveal order.\n\"\"\"\nfrom __future__ import annotations\n\nimport io\nimport os\n\nimport numpy as np\nfrom PIL import Image\n\nfrom gga.protocol import Action\n\nSCALE = 5 / 3\nCELL = 32 * SCALE                  # 53.33 screen px per cell\nCAM_X = 768                        # world x at screen x 0 (spawn x 1248 - 480)\nNEUTRAL = (1200, 150)              # a grass point: no tooltip, far from the edge-pan border\nTUNNEL = list(range(39, 31, -1))   # the initial tunnel's cells, in the game's order\n\n# mean cell colours (RGB) of each terrain kind as rendered\nKINDS = {\n    \"hidden\": (47, 52, 74), \"base\": (96, 104, 149), \"weak\": (83, 89, 123),\n    \"iron\": (151, 146, 167), \"unit\": (87, 126, 94), \"flat\": (67, 55, 122),\n    \"rocky\": (120, 83, 90), \"mud\": (40, 40, 71), \"hard\": (63, 57, 98), \"hard\": (63, 57, 98), \"outer\": (130, 125, 119), \"grass\": (2, 80, 2),\n}\nMOUNTAIN = {\"hidden\", \"base\", \"weak\", \"iron\", \"unit\", \"flat\", \"rocky\"}\nSAFE_UNTIL = 48.0                  # battle seconds the Core may leave R: the first attack is ordered at 50 s or later,\n                                   # and one sent while the Core is in the branch lodges mutants in the tunnel by the plug\nLOG = os.environ.get(\"CAVEBOTS_LOG\")\nDUMP = os.environ.get(\"CAVEBOTS_DUMP\")\nDUMP = os.environ.get(\"CAVEBOTS_DUMP\")\n\n\ndef cell_xy(cx, cy, ytop, r):\n    \"\"\"Screen centre of grid cell (cx, cy) given the tunnel row r's top screen y.\"\"\"\n    return int((cx * 32 + 16 - CAM_X) * SCALE), int(ytop + (cy - r + 0.5) * CELL)\n\n\nclass Solver:\n    def __init__(self):\n        self.t0 = None\n        self.battle_since = None\n        self.plan = None\n        self.step_i = 0\n        self.wait_until = 0.0\n        self.last_try = -99.0\n        self.seal_cell = None\n        self.last_seal = -99.0\n        self.confirm = 0\n        self.stood = False\n        self.presses = 0\n        self.branch, self.dug_branch, self.burst_since, self.down, self.fled = None, 0, None, 0, False\n        self.battles = 0\n        self.scene = None\n\n    # ---------- perception ----------\n    def log(self, t, msg):\n        if LOG:\n            with open(LOG, \"a\") as f:\n                f.write(f\"{t:7.2f} {msg}\\n\")\n\n    @staticmethod\n    def detect_scene(im):\n        grass = im[60:780:60, 1000:1580:60].reshape(-1, 3)\n        if (np.mean((grass[:, 1] > 60) & (grass[:, 0] < 40)) > 0.5):\n            return \"battle\"\n        def cyan(y0, y1):\n            band = im[y0:y1, 600:1000].reshape(-1, 3)\n            return np.mean((band[:, 2] > 150) & (band[:, 0] < 150))\n        if cyan(250, 300) > 0.01:\n            return \"results\"\n        if cyan(110, 170) > 0.01:\n            return \"menu\"\n        if cyan(70, 125) > 0.01:\n            return \"settings\"\n        return \"other\"\n\n    def cell_mean(self, im, cx, cy):\n        x, y = cell_xy(cx, cy, self.ytop, self.r)\n        return im[y - 15:y + 15, x - 15:x + 15].reshape(-1, 3).mean(0)\n\n    def classify(self, im, cx, cy):\n        c = self.cell_mean(im, cx, cy)\n        return min(KINDS, key=lambda k: float(np.sum((c - np.array(KINDS[k])) ** 2)))\n\n    def find_tunnel(self, im):\n        \"\"\"Top screen y of the tunnel row: the gap in the beige outer column (cell x 39).\"\"\"\n        x = int((39 * 32 + 16 - CAM_X) * SCALE)\n        col = im[:800, x - 10:x + 10].mean(1)\n        beige = (np.abs(col - np.array(KINDS[\"outer\"])).sum(1) < 60)\n        gap = np.where(~beige)[0]\n        if len(gap) < 30:\n            return None\n        # the gap is one cell tall; its centre is the row centre\n        runs = np.split(gap, np.where(np.diff(gap) > 1)[0] + 1)\n        run = max(runs, key=len)\n        centre = (run[0] + run[-1]) / 2\n        return centre - CELL / 2\n\n    # ---------- planning ----------\n    def infer_harvester(self, kinds, r):\n        \"\"\"Replay the game's reveal order (randIterate over the tunnel) to find the seq-0 cell.\n        Fixed loot: seq 0 harvester, 3 flat, 6 iron, 8 patrol, 11 generator bot.\"\"\"\n        need = {0: \"unit\", 3: \"flat\", 6: \"iron\", 8: \"unit\", 11: \"unit\"}\n        found = set()\n        for start in range(8):\n            for inc in (True, False):\n                seen, order, i = set(), [], start\n                for _ in range(8):\n                    x = TUNNEL[i]\n                    for c in ((x + 1, r), (x, r + 1), (x - 1, r), (x, r - 1)):\n                        if c in kinds and c not in seen:\n                            seen.add(c)\n                            order.append(c)\n                    i = (i + 1) % 8 if inc else (i - 1) % 8\n                if all(s < len(order) and kinds[order[s]] == k for s, k in need.items()):\n                    found.add((order[0], order[6]))\n        return found\n\n    def make_plan(self, im):\n        r = self.r\n        kinds = {}\n        for x in range(32, 39):\n            for dy in (-1, 1):\n                kinds[(x, r + dy)] = self.classify(im, x, r + dy)\n        kinds[(31, r)] = self.classify(im, 31, r)\n        found = self.infer_harvester(kinds, r)\n        if len(found) == 1:\n            (h, _), = found\n            harv = {h}\n            options = [{h}, set()]\n        else:\n            harv = {c for c, k in kinds.items() if k == \"unit\" and c[1] != r}\n            options = [harv, set()]\n        flats = [c for c, k in kinds.items() if k == \"flat\"]\n        best = None\n        # the harvester carries the barricade's iron; a plan without it only if none fits with it\n        for hs in options:\n            for f in flats:\n                plan = self.plan_pocket(f, hs, kinds)\n                if plan and (best is None or plan[0] < best[0]):\n                    best = plan\n            if best:\n                break\n        self.log(0, f\"r={r} kinds={kinds} harv={harv} flats={flats} best={best}\")\n        if best is None:\n            return None\n        cost, steps, f = best\n        return steps\n\n    def plan_pocket(self, f, harv, kinds):\n        \"\"\"BFS a pocket from flat cell f through rock to a resting cell P for the Core.\n\n        Attack orders aim at the Core's position, 40% of the time offset by up to 64 px (2 cells).\n        The A* then stops at the reachable cell nearest that target, so for every target within\n        2 cells of P the nearest reachable cells must sit 2+ cells from both P and the plug f.\"\"\"\n        r = self.r\n        if any(max(abs(h[0] - f[0]), abs(h[1] - f[1])) <= 1 for h in harv):\n            return None\n        open_ = {(x, r) for x in range(32, 40)} | set(harv)\n\n        def reachable(c):\n            return c in open_ or c[0] >= 40\n\n        def ok_cell(c):\n            x, y = c\n            if not (1 <= x <= 38 and r - 8 <= y <= r + 8) or c == f or reachable(c):\n                return False\n            return not any(reachable((x + dx, y + dy)) for dx, dy in ((1, 0), (-1, 0), (0, 1), (0, -1)))\n\n        def cheb(a, b):\n            return max(abs(a[0] - b[0]), abs(a[1] - b[1]))\n\n        cands = [(x, y) for x in range(28, 44) for y in range(r - 11, r + 12) if reachable((x, y))]\n\n        def nearest(p):\n            d = min(abs(x - p[0]) + abs(y - p[1]) for x, y in cands)\n            return [c for c in cands if abs(c[0] - p[0]) + abs(c[1] - p[1]) == d]\n\n        # cells mutants reach from the forest without passing next to the plug\n        clear = {c for c in cands if c[0] >= 40}\n        todo = list(clear)\n        while todo:\n            x, y = todo.pop()\n            for n in ((x + 1, y), (x - 1, y), (x, y + 1), (x, y - 1)):\n                if n in open_ and n not in clear and cheb(n, f) >= 2:\n                    clear.add(n)\n                    todo.append(n)\n\n        def safe(p):\n            if any(cheb(n, p) < 2 for n in nearest(p)):\n                return False\n            for dx in range(-2, 3):\n                for dy in range(-2, 3):\n                    if any(n not in clear for n in nearest((p[0] + dx, p[1] + dy))):\n                        return False\n            return True\n\n        start = [c for c in ((f[0] + 1, f[1]), (f[0] - 1, f[1]), (f[0], f[1] + 1), (f[0], f[1] - 1))\n                 if ok_cell(c)]\n        prev = {c: None for c in start}\n        frontier = list(start)\n        best = None\n        while frontier and best is None:\n            nxt = []\n            for c in frontier:\n                if safe(c):\n                    path = []\n                    p = c\n                    while p is not None:\n                        path.append(p)\n                        p = prev[p]\n                    path.reverse()\n                    if len(path) >= 2 and (best is None or len(path) < len(best)):\n                        best = path\n                for dx, dy in ((1, 0), (-1, 0), (0, 1), (0, -1)):\n                    n = (c[0] + dx, c[1] + dy)\n                    if n not in prev and ok_cell(n):\n                        prev[n] = c\n                        nxt.append(n)\n            frontier = nxt\n        if best is None:\n            return None\n        path = best\n        steps = [(\"dig\", h) for h in sorted(harv, key=lambda h: (kinds.get(h) != \"unit\", abs(h[0] - 36)))]\n        steps += [(\"dig\", f), (\"dig\", path[0]), (\"dig\", path[1]), (\"seal\", f)]\n        steps += [(\"dig\", c) for c in path[2:]] + [(\"move\", path[-1])]\n        return len(harv) + 1 + len(path), steps, f\n\n    # ---------- acting ----------\n    def click(self, x, y, button=\"left\"):\n        nx, ny = NEUTRAL\n        return Action(\"sequence\", {\"steps\": [\n            {\"x\": x, \"y\": y, \"duration_frames\": 1},\n            {\"x\": x, \"y\": y, \"buttons\": [button], \"duration_frames\": 2},\n            {\"x\": x, \"y\": y, \"duration_frames\": 1},\n            {\"x\": nx, \"y\": ny, \"duration_frames\": 0},\n        ]})\n\n    def press_at(self, x, y, key):\n        nx, ny = NEUTRAL\n        return Action(\"sequence\", {\"steps\": [\n            {\"x\": x, \"y\": y, \"duration_frames\": 2},\n            {\"x\": x, \"y\": y, \"keys\": [key], \"duration_frames\": 2},\n            {\"x\": x, \"y\": y, \"duration_frames\": 1},\n            {\"x\": nx, \"y\": ny, \"duration_frames\": 0},\n        ]})\n\n    def walled(self, im, c):\n        \"\"\"A barricade's bright outline covers ~40% of its cell; a bare flat cell has none.\"\"\"\n        x, y = cell_xy(c[0], c[1], self.ytop, self.r)\n        a = im[y - 18:y + 18, x - 18:x + 18].reshape(-1, 3).astype(int)\n        return float(np.mean(a.sum(1) > 350)) > 0.25\n\n    def branch_cells(self):\n        \"\"\"A 1-wide serpentine off the Core's resting cell R = (38, row): along R's row, then rows 2 and\n        4 cells toward the tunnel, between columns 26 and 36, cut at the first cell that would touch\n        open ground other than its predecessor or come within 2 cells of anything mutants reach.\"\"\"\n        kind, rest = self.plan[-1]\n        if kind != \"move\" or rest[0] != 38:\n            return []\n        r, y0 = self.r, rest[1]\n        s = 1 if y0 > r else -1                 # the pocket's side of the tunnel\n        rows = [y0, y0 - 2 * s, y0 - 4 * s]\n        cells = [(37, y0)]\n        for i, y in enumerate(rows):\n            xs = range(36, 25, -1) if i % 2 == 0 else range(26, 37)\n            cells += [(x, y) for x in xs]\n            if i + 1 < len(rows):\n                cells.append((cells[-1][0], y - s))\n        digs = {c for k, c in self.plan if k == \"dig\"}\n        open_ = {(x, r) for x in range(32, 40)} | digs\n        reach = {(x, r) for x in range(32, 40)} | {c for c in digs if abs(c[1] - r) <= 1 and c != self.seal_cell}\n        out, prev = [], rest\n        for c in cells:\n            nbrs = [(c[0] + dx, c[1] + dy) for dx, dy in ((1, 0), (-1, 0), (0, 1), (0, -1))]\n            x, y = cell_xy(c[0], c[1], self.ytop, r)\n            if (c in open_ or not (40 <= y <= 770 and x >= 40)\n                    or any(n in open_ and n != prev for n in nbrs)\n                    or min(max(abs(c[0] - q[0]), abs(c[1] - q[1])) for q in reach) < 2\n                    or max(abs(c[0] - self.seal_cell[0]), abs(c[1] - self.seal_cell[1])) < 2):\n                break\n            out.append(c)\n            open_.add(c)\n            prev = c\n        return out\n\n    def extend(self, im, t):\n        \"\"\"After sealing, until SAFE_UNTIL: dig a retreat branch while energy lasts, then return to R\n        (attacks aim where the Core is, and R's nearest reachable cell is the grass). When the plug\n        falls, run to the branch's far end: mutants must then walk the whole branch.\"\"\"\n        if self.branch is None:\n            self.branch = self.branch_cells()\n            self.dug_branch = 0\n            self.log(t, f\"branch {len(self.branch)} cells: {self.branch[:3]}...\")\n        if not self.branch:\n            return Action(\"skip\", {})\n        rest = self.plan[-1][1]\n        walled = self.walled(im, self.seal_cell)\n        self.down = 0 if walled else self.down + 1\n        if self.stood and self.down >= 10 and self.dug_branch and not self.fled:\n            self.fled = True\n            end = self.branch[self.dug_branch - 1]\n            self.log(t, f\"plug down: fleeing to {end}\")\n            self.burst_since, self.last_try, self.confirm = t, t, 0\n            x, y = cell_xy(end[0], end[1], self.ytop, self.r)\n            return self.click(x, y, \"right\")\n        # after fleeing, keep digging the branch ahead of the mutants with the energy saved all game\n        early = t - self.battle_since < SAFE_UNTIL or self.fled\n        if self.burst_since is None:\n            if early and self.dug_branch < len(self.branch):\n                self.burst_since, self.last_try, self.confirm = t, -99.0, 0\n            return Action(\"skip\", {})\n        if self.dug_branch >= len(self.branch):\n            return Action(\"skip\", {})\n        c = self.branch[self.dug_branch]\n        k = self.classify(im, *c)\n        self.confirm = self.confirm + 1 if k not in MOUNTAIN and t - self.last_seal > 2.0 else 0\n        if self.confirm >= 3:\n            self.confirm = 0\n            self.dug_branch += 1\n            self.log(t, f\"branch dug {c} -> {k} ({self.dug_branch}/{len(self.branch)})\")\n            self.last_try = -99.0\n            if self.dug_branch < len(self.branch):\n                return Action(\"skip\", {})\n        elif early and (self.last_try < 0 or t - self.last_try < 4.0 or self.fled):\n            if self.last_try < 0 or (self.fled and t - self.last_try > 3.0):\n                self.last_try = t\n                x, y = cell_xy(c[0], c[1], self.ytop, self.r)\n                return self.click(x, y)\n            return Action(\"skip\", {})\n        if self.fled:\n            return Action(\"skip\", {})\n        # out of energy (no dig within 4 s) or branch done: back to R\n        self.burst_since = None\n        x, y = cell_xy(rest[0], rest[1], self.ytop, self.r)\n        return self.click(x, y, \"right\")\n\n    def step(self, obs, tools):\n        t = obs.elapsed_s\n        im = np.asarray(Image.open(io.BytesIO(obs.image)).convert(\"RGB\"))\n        scene = self.detect_scene(im)\n        if DUMP and int(t * 5) % 10 == 0:\n            Image.fromarray(im).save(f\"{DUMP}/t{t:06.1f}.jpg\")\n        if scene != self.scene:\n            self.log(t, f\"scene {scene}\")\n            self.scene = scene\n        if scene != \"battle\":\n            self.battle_since = None\n            if t < self.wait_until:\n                return Action(\"skip\", {})\n            self.wait_until = t + 1.0\n            if scene == \"results\":\n                return self.click(800, 595)\n            if scene == \"menu\":\n                return self.click(800, 335)\n            if scene == \"settings\":\n                return self.click(800, 770)\n            return Action(\"skip\", {})\n\n        if self.battle_since is None:\n            self.battle_since = t\n            self.plan, self.step_i, self.seal_cell, self.last_seal = None, 0, None, -99.0\n            self.stood, self.presses = False, 0\n            self.branch, self.dug_branch, self.burst_since, self.down, self.fled = None, 0, None, 0, False\n            self.battles += 1\n            self.log(t, f\"battle {self.battles} starts\")\n        if t - self.battle_since < 0.6:\n            return Action(\"skip\", {})\n        if self.plan is None:\n            ytop = self.find_tunnel(im)\n            if ytop is None:\n                return Action(\"skip\", {})\n            self.ytop = ytop\n            self.r = 0\n            self.plan = self.make_plan(im) or []\n            self.log(t, f\"plan {self.plan}\")\n        # once sealing starts, keep pressing W on the plug: refused without iron, a no-op once\n        # built, a rebuild if mutants break it\n        if self.seal_cell and self.walled(im, self.seal_cell):\n            self.stood = True\n        elif self.seal_cell and t - self.last_seal > 2.5 and not self.fled:\n            self.last_seal = t\n            sx, sy = cell_xy(self.seal_cell[0], self.seal_cell[1], self.ytop, self.r)\n            # once the barricade (W: 3 iron) has stood and fallen, iron is short: alternate with a\n            # generator (Q: 1 iron + 6 stone), a weaker plug but one the leftover iron still buys\n            self.presses += 1\n            key = \"q\" if self.stood and self.presses % 2 == 0 else \"w\"\n            return self.press_at(sx, sy, key)\n        if self.step_i >= len(self.plan):\n            return self.extend(im, t)\n\n        kind, c = self.plan[self.step_i]\n        if kind == \"seal\":\n            self.seal_cell = c\n            self.log(t, f\"sealing {c}\")\n            self.step_i += 1\n            return self.step(obs, tools)\n        x, y = cell_xy(c[0], c[1], self.ytop, self.r)\n        if kind == \"dig\":\n            k = self.classify(im, *c)\n            # the \"not enough iron\" text that a refused build floats over the pocket can pass\n            # for an open cell: trust only 3 frames in a row, clear of recent build presses\n            self.confirm = self.confirm + 1 if k not in MOUNTAIN and t - self.last_seal > 2.0 else 0\n            if self.confirm >= 3:\n                self.confirm = 0\n                self.log(t, f\"dug {c} -> {k}\")\n                self.step_i += 1\n                self.last_try = -99\n                return self.step(obs, tools) if self.step_i < len(self.plan) else Action(\"skip\", {})\n            if t - self.last_try > 2.0:\n                self.last_try = t\n                return self.click(x, y)\n            return Action(\"skip\", {})\n        if kind == \"move\":\n            if self.last_try < 0:\n                self.last_try = t\n                return self.click(x, y, \"right\")\n            if t - self.last_try > 2.0:\n                self.step_i += 1\n                self.last_try = -99\n            return Action(\"skip\", {})\n        return Action(\"skip\", {})\n","metadata":{"execution":{"iopub.execute_input":"2026-11-27T10:47:57.404528Z","iopub.status.busy":"2026-11-27T10:47:57.404445Z","iopub.status.idle":"2026-11-27T10:47:57.408839Z","shell.execute_reply":"2026-11-27T10:47:57.408668Z"},"papermill":{"duration":0.007986,"end_time":"2026-11-27T10:47:57.409279+00:00","exception":false,"start_time":"2026-11-27T10:47:57.401293+00:00","status":"completed"},"tags":[]},"outputs":[],"execution_count":null},{"id":"412f9906","cell_type":"code","source":"%%writefile /kaggle/working/solvers/generic.py\n\"\"\"Fallback for unseen games: the starter template's opener, then hold right.\"\"\"\nfrom gga.protocol import Action\n\nOPENING = (\"Space\", \"Enter\", \"click\")\n\n\nclass Solver:\n    def __init__(self):\n        self.turn = 0\n\n    def step(self, obs, tools):\n        self.turn += 1\n        if self.turn <= len(OPENING):\n            opener = OPENING[self.turn - 1]\n            if opener == \"click\":\n                return Action(\"click\", {\"x\": obs.info[\"width\"] // 2, \"y\": obs.info[\"height\"] // 2})\n            return Action(\"press_key\", {\"key\": opener})\n        return Action(\"sequence\", {\"steps\": [{\"keys\": [\"ArrowRight\"], \"duration_ms\": 0}]})\n","metadata":{"execution":{"iopub.execute_input":"2026-11-27T10:47:57.415059Z","iopub.status.busy":"2026-11-27T10:47:57.414914Z","iopub.status.idle":"2026-11-27T10:47:57.416601Z","shell.execute_reply":"2026-11-27T10:47:57.416435Z"},"papermill":{"duration":0.005088,"end_time":"2026-11-27T10:47:57.417041+00:00","exception":false,"start_time":"2026-11-27T10:47:57.411953+00:00","status":"completed"},"tags":[]},"outputs":[],"execution_count":null},{"id":"96f8e62b","cell_type":"code","source":"%%writefile /kaggle/working/solvers/off_line.py\n\"\"\"Off Line: stay on the line, dodge orange squares, collect blue ones.\n\nRules from the game's source: a 512x512 canvas, a 32 px player moving 4 px a\ngame tick per held arrow, a 5 px line, squares falling speed px a tick\n(truncated to whole px) with speed = 4 * 1.0001**ticks since the attempt\nbegan. When and where is perceived, not assumed: the canvas and the line from\nthe pixels, the attempt's start from where the Space press landed\n(last_action), game ticks per frame from the player's measured step, and the\ndelay until a reply lands from last_action. The speed rule predicts the\nsquares' fall and is checked every turn against their fall measured between\nobs.frames: after consistent disagreement it is re-anchored (its tick count\ninverted from the measured speed), or replaced by the measurement if nothing\nfits. Each decision detects the squares and the player, then plans the next\nframes by dynamic programming over a lattice of player positions one step\napart, scoring health lost (squares: 1 a tick, off the line: 0.2 a tick),\nscore lost off the line and health gained from blue squares.\n\"\"\"\nfrom __future__ import annotations\n\nimport io\nfrom collections import deque\n\nimport numpy as np\nfrom PIL import Image\n\nfrom gga.protocol import Action\n\nW = 512                   # canvas px\nPLAYER = 32\nPLAYER_TICK = 4           # player px per tick per held arrow\nLINE_HW = 2.5             # the line's half-width\nSPEED0, GROWTH = 4.0, 1.0001   # squares' speed at an attempt's start and its growth a tick\nMISMATCHES = 3            # consecutive disagreements before the speed rule is re-anchored\nNAVAJO = (255, 222, 173)  # the canvas background\nHORIZON = 24              # planned frames after that\nREACH = 16                # lattice half-width in steps\n# the controller keeps one axis: the last arrow pressed zeroes the other, so no diagonals\nACTIONS = [(0, 0), (-1, 0), (1, 0), (0, -1), (0, 1)]\nKEYS = {(-1, 0): [\"ArrowLeft\"], (1, 0): [\"ArrowRight\"], (0, -1): [\"ArrowUp\"], (0, 1): [\"ArrowDown\"], (0, 0): []}\n\n\ndef components(mask: np.ndarray) -> list[tuple[int, int, int, int]]:\n    \"\"\"Bounding boxes (x0, y0, x1, y1), exclusive ends, of 4-connected blobs.\"\"\"\n    h, w = mask.shape\n    seen = np.zeros_like(mask, dtype=bool)\n    boxes = []\n    for y, x in zip(*np.nonzero(mask)):\n        if seen[y, x]:\n            continue\n        seen[y, x] = True\n        q = deque([(y, x)])\n        x0 = x1 = x\n        y0 = y1 = y\n        while q:\n            cy, cx = q.popleft()\n            x0, x1, y0, y1 = min(x0, cx), max(x1, cx), min(y0, cy), max(y1, cy)\n            for ny, nx in ((cy + 1, cx), (cy - 1, cx), (cy, cx + 1), (cy, cx - 1)):\n                if 0 <= ny < h and 0 <= nx < w and mask[ny, nx] and not seen[ny, nx]:\n                    seen[ny, nx] = True\n                    q.append((ny, nx))\n        boxes.append((x0, y0, x1 + 1, y1 + 1))\n    return boxes\n\n\ndef decode(jpeg: bytes) -> np.ndarray:\n    return np.asarray(Image.open(io.BytesIO(jpeg)).convert(\"RGB\"), dtype=np.int16)\n\n\ndef orange_boxes(c: np.ndarray) -> list[tuple[int, int, int, int]]:\n    \"\"\"Orange squares in a W x W canvas crop, canvas px.\"\"\"\n    s = c[::2, ::2]\n    r2, g2, b2 = s[..., 0], s[..., 1], s[..., 2]\n    orange = (r2 > 200) & (g2 > 125) & (g2 < 205) & (b2 < 100)\n    return [(2 * x0, 2 * y0, 2 * x1, 2 * y1) for x0, y0, x1, y1 in components(orange)\n            if (x1 - x0) >= 6]                    # particles are at most 8 px\n\n\nclass Solver:\n    def __init__(self):\n        self.start_frame = None      # episode frame the current attempt began\n        self.space_frame = -999      # when Space was last sent\n        self.plan = {}               # episode frame -> (dx, dy) the running program holds\n        self.player = None           # last seen (x, y), canvas coords\n        self.ticks = 3.0             # game ticks per frame; measured from the player's step\n        self.steps_seen = []         # measured player px per frame per held arrow\n        self.gap = 4                 # frames until a reply lands; measured from last_action\n        self.sent_frame = None       # observation frame of the last sequence sent\n        self.prev = None             # (frame, x, y) of the player at the last observation\n        self.space_land = None       # frame the last Space press landed\n        self.tick0 = 0.0             # the speed rule's ticks at start_frame (re-anchoring moves it)\n        self.mismatch = 0            # consecutive turns the rule disagreed with the measurement\n        self.anchors = 0             # re-anchorings this attempt\n        self.measured = None         # the squares' measured fall per frame, smoothed\n        self.rule_ok = True          # False: the rule does not fit this build; use the measurement\n        self.canvas = None           # (x0, y0, size) of the canvas in the image\n        self.line_cx = 256.0\n\n    @property\n    def step_px(self):\n        return PLAYER_TICK * self.ticks\n\n    def find_canvas(self, img):\n        nav = ((np.abs(img[..., 0] - NAVAJO[0]) < 14) & (np.abs(img[..., 1] - NAVAJO[1]) < 14)\n               & (np.abs(img[..., 2] - NAVAJO[2]) < 18))\n        cols, rows = np.nonzero(nav.any(axis=0))[0], np.nonzero(nav.any(axis=1))[0]\n        if len(cols) < 64 or len(rows) < 64:\n            return self.canvas\n        return int(cols[0]), int(rows[0]), int(max(cols[-1] + 1 - cols[0], rows[-1] + 1 - rows[0]))\n\n    def crop(self, img):\n        \"\"\"The canvas, resampled to W x W canvas px (nearest pixel) if it is drawn scaled.\"\"\"\n        x0, y0, size = self.canvas\n        c = img[y0:y0 + W, x0:x0 + W]\n        if abs(size - W) <= 2 and c.shape[:2] == (W, W):\n            return c\n        idx = (np.arange(W) * size / W).astype(int)\n        return img[np.clip(y0 + idx, 0, img.shape[0] - 1)][:, np.clip(x0 + idx, 0, img.shape[1] - 1)]\n\n    # -- perception ---------------------------------------------------------------\n    def perceive(self, img):\n        c = self.crop(img)\n        green = (c[..., 1] > 170) & (c[..., 0] > 110) & (c[..., 0] < 200) & (c[..., 2] < 110)\n        slate = (c[..., 2] > 170) & (c[..., 0] < 140) & (c[..., 1] < 120)\n        line_cols = (green | slate).mean(axis=0)     # the line runs the canvas's full height\n        hits = np.nonzero(line_cols > 0.5)[0]\n        playing = len(hits) > 0\n        if playing:\n            self.line_cx = float(hits.mean() + 0.5)\n        s = c[::2, ::2]\n        r2, g2, b2 = s[..., 0], s[..., 1], s[..., 2]\n        blue = (b2 > 190) & (r2 < 110) & (g2 > 100) & (g2 < 190)\n        slatep = (b2 > 170) & (r2 > 70) & (r2 < 140) & (g2 > 60) & (g2 < 120)\n        black = (r2 < 70) & (g2 < 70) & (b2 < 70)\n        obstacles = orange_boxes(c)\n        body = blue | slatep | black\n        lc = int(self.line_cx) // 2\n        body[:, lc - 2:lc + 2] = False                   # the line, which can be slateblue\n        body[:32, :100] = False                          # the score text\n        boxes = components(body)\n        player = None\n        big = [bx for bx in boxes if (bx[3] - bx[1]) >= 11]\n        # merge the player's halves split by the line columns\n        if big:\n            merged = []\n            for bx in sorted(big):\n                if merged and bx[0] - merged[-1][2] <= 6 and bx[1] < merged[-1][3] and bx[3] > merged[-1][1]:\n                    m = merged[-1]\n                    merged[-1] = (min(m[0], bx[0]), min(m[1], bx[1]), max(m[2], bx[2]), max(m[3], bx[3]))\n                else:\n                    merged.append(bx)\n            cands = [m for m in merged if 12 <= m[2] - m[0] <= 22 and 12 <= m[3] - m[1] <= 22]\n            if cands:\n                if self.player is not None:\n                    px, py = self.player\n                    m = min(cands, key=lambda m: abs(m[0] + m[2] - 16 - px) + abs(m[1] + m[3] - 16 - py))\n                else:\n                    m = max(cands, key=lambda m: m[3])\n                cx, cy = (m[0] + m[2]), (m[1] + m[3])          # centre in canvas px (2x)\n                player = (cx - 16.0, cy - 16.0)\n                inner_rows = (blue | slatep)[m[1]:m[3], m[0]:m[2]].any(axis=1).sum() * 2\n                self.health = float(min(32, inner_rows))\n        potions = []\n        for x0, y0, x1, y1 in components(blue):\n            w_, h_ = x1 - x0, y1 - y0\n            if 6 <= w_ <= 10 and h_ <= 10 and not (y0 < 30 and x0 < 100):\n                bx = (2 * x0, 2 * y0, 2 * x1, 2 * y1)\n                if player is None or not (bx[0] >= player[0] - 4 and bx[2] <= player[0] + 36\n                                          and bx[1] >= player[1] - 4 and bx[3] <= player[1] + 36):\n                    potions.append(bx)\n        return playing, player, obstacles, potions\n\n    # -- measuring ----------------------------------------------------------------\n    def measure_fall(self, obs, obstacles):\n        \"\"\"The squares' fall per frame: the same squares (same columns) in the oldest of obs.frames.\"\"\"\n        fps = obs.info.get(\"fps\", 20)\n        if len(obs.frames) < 2 or not obstacles:\n            return None\n        (t0, jpeg), t1 = obs.frames[0], obs.frames[-1][0]\n        dt = (t1 - t0) * fps\n        if dt < 0.5:\n            return None\n        before = orange_boxes(self.crop(decode(jpeg)))\n        shifts = []\n        for a in obstacles:\n            best = None\n            for b in before:\n                if abs(a[0] - b[0]) > 2 or abs(a[2] - b[2]) > 2:\n                    continue\n                if a[3] < W - 2 and b[3] < W - 2:\n                    d = a[3] - b[3]                     # bottoms are whole unless leaving\n                elif a[1] > 0 and b[1] > 0:\n                    d = a[1] - b[1]                     # tops are whole unless entering\n                else:\n                    continue\n                if d >= -1 and (best is None or d < best):\n                    best = d\n            if best is not None:\n                shifts.append(best)\n        if not shifts:\n            return None\n        return max(0.0, float(np.median(shifts))) / dt\n\n    def learn(self, obs, f, player):\n        \"\"\"The landing delay of our last reply, and ticks per frame from the player's step.\"\"\"\n        la = obs.last_action or {}\n        if self.sent_frame is not None and la.get(\"tool\") == \"sequence\" and la.get(\"ok\") and la.get(\"frame\") is not None:\n            self.gap = max(1, int(la[\"frame\"]) - self.sent_frame)\n        if player is not None and self.prev is not None:\n            pf, ppx, ppy = self.prev\n            held = [self.plan.get(k, (0, 0)) for k in range(pf, f)]\n            nx, ny = sum(m[0] for m in held), sum(m[1] for m in held)\n            hi = W - PLAYER\n            # only one-way moves of at least 2 frames along one axis, away from the walls\n            xs, ys = [m[0] for m in held if m[0]], [m[1] for m in held if m[1]]\n            if abs(nx) >= 2 and not ys and abs(nx) == len(xs) and 2 < player[0] < hi - 2 and 2 < ppx < hi - 2:\n                self.steps_seen.append((player[0] - ppx) / nx)\n            if abs(ny) >= 2 and not xs and abs(ny) == len(ys) and 2 < player[1] < hi - 2 and 2 < ppy < hi - 2:\n                self.steps_seen.append((player[1] - ppy) / ny)\n            self.steps_seen = [s_ for s_ in self.steps_seen if 1.0 <= s_ <= 80.0][-21:]\n            if len(self.steps_seen) >= 5:\n                t = float(np.median(self.steps_seen)) / PLAYER_TICK\n                self.ticks = float(round(t)) if abs(t - round(t)) < 0.25 and round(t) >= 1 else t\n        self.prev = (f, player[0], player[1]) if player is not None else None\n\n    def speed_at(self, frame):\n        \"\"\"The rule's squares' speed (px a tick, before truncation) at an episode frame.\"\"\"\n        return SPEED0 * GROWTH ** (self.tick0 + max(0, frame - (self.start_frame or frame)) * self.ticks)\n\n    def check_rule(self, f, fall):\n        \"\"\"Compare the measured fall with the rule's truncated speed; re-anchor the rule's\n        tick count after consistent disagreement, or give it up if nothing fits.\"\"\"\n        per_tick = fall / self.ticks\n        self.mismatch = self.mismatch + 1 if abs(per_tick - int(self.speed_at(f))) > 0.5 else 0\n        if self.mismatch < MISMATCHES:\n            return\n        self.mismatch, self.anchors = 0, self.anchors + 1\n        k = round(per_tick)\n        if per_tick < SPEED0 - 0.5 or self.anchors > 4:\n            self.rule_ok = False\n            return\n        # a whole-px speed is truncated: it has just reached k; otherwise invert it as it is\n        target = k if abs(per_tick - k) < 0.3 else per_tick\n        ticks = np.log(max(target, SPEED0) / SPEED0) / np.log(GROWTH)\n        self.tick0 = ticks - max(0, f - self.start_frame) * self.ticks\n\n    # -- acting -------------------------------------------------------------------\n    def step(self, obs, tools):\n        f = obs.frame if obs.frame is not None else round(obs.elapsed_s * obs.info.get(\"fps\", 20))\n        img = decode(obs.image)\n        self.canvas = self.find_canvas(img)\n        if self.canvas is None:\n            return Action(\"skip\", {})\n        playing, player, obstacles, potions = self.perceive(img)\n        la = obs.last_action or {}\n        if la.get(\"tool\") == \"press_key\" and la.get(\"ok\") and la.get(\"frame\") is not None:\n            self.space_land = int(la[\"frame\"])\n        if not playing:\n            self.start_frame = None\n            self.plan = {}\n            self.player = self.prev = self.sent_frame = None\n            if f - self.space_frame >= 2 * obs.info.get(\"grid_frames\", 4):\n                self.space_frame = f\n                return Action(\"press_key\", {\"key\": \"Space\"})\n            return Action(\"skip\", {})\n        if self.start_frame is None:            # a new attempt: it began where Space landed\n            known = self.space_land is not None and self.space_land <= f\n            self.start_frame = self.space_land if known else f\n            self.tick0, self.mismatch, self.anchors, self.rule_ok = 0.0, 0, 0, True\n        self.learn(obs, f, player)\n        fall = self.measure_fall(obs, obstacles)\n        if fall is not None:\n            self.measured = fall if self.measured is None else 0.5 * self.measured + 0.5 * fall\n            self.check_rule(f, fall)\n        if player is None:\n            player = self.player if self.player is not None else (W / 2 - PLAYER / 2, W - 2 * PLAYER)\n        # the running program moves the player until our reply lands\n        hi = W - PLAYER\n        px, py = player\n        for k in range(f, f + self.gap):\n            dx, dy = self.plan.get(k, (0, 0))\n            px = min(hi, max(0.0, px + dx * self.step_px))\n            py = min(hi, max(0.0, py + dy * self.step_px))\n        self.player = player\n        health = getattr(self, \"health\", 32.0)\n        moves = self.solve(f + self.gap, px, py, obstacles, potions, health)\n        self.plan.update({f + self.gap + i: m for i, m in enumerate(moves)})\n        self.sent_frame = f\n        for k in [k for k in self.plan if k < f - 64]:\n            del self.plan[k]\n        steps, i = [], 0\n        while i < len(moves):\n            j = i\n            while j < len(moves) and moves[j] == moves[i]:\n                j += 1\n            steps.append({\"keys\": KEYS[moves[i]], \"duration_frames\": j - i})\n            i = j\n        steps.append({\"keys\": [], \"duration_frames\": 0})\n        return Action(\"sequence\", {\"steps\": steps})\n\n    def solve(self, f0, px, py, obstacles, potions, health):\n        n = 2 * REACH + 1\n        STEP, TICKS, GAP, hi = self.step_px, self.ticks, self.gap, W - PLAYER\n        offs = (np.arange(n) - REACH) * STEP\n        X = np.clip(px + offs[None, :], 0, hi) * np.ones((n, 1))      # [iy, ix]\n        Y = np.clip(py + offs[:, None], 0, hi) * np.ones((1, n))\n        valid = ((px + offs[None, :] > -STEP) & (px + offs[None, :] < hi + STEP)\n                 & (py + offs[:, None] > -STEP) & (py + offs[:, None] < hi + STEP))\n        wh = 32.0 / max(health, 3.0)       # health matters more as it runs low\n        # frames seen so far: the image is frame f0 - GAP\n        costs = []\n        fall = 0.0\n        rate = (self.speed_at if self.rule_ok or self.measured is None\n                else lambda frame: self.measured / TICKS)   # px a tick\n        speed0 = rate(f0 - GAP)\n        for k in range(GAP):\n            fall += speed0 * TICKS\n        for t in range(HORIZON):\n            sp = rate(f0 + t)\n            fall += sp * TICKS\n            cost = np.zeros((n, n))\n            pcx, pcy = X + 16, Y + 16\n            off = np.abs(pcx - self.line_cx) >= PLAYER / 2 + LINE_HW\n            cost += off * (0.2 * TICKS * wh + 1.0)\n            for x0, y0, x1, y1 in obstacles:\n                hw, hh = (x1 - x0) / 2, max(y1 - y0, 16) / 2\n                ocx = (x0 + x1) / 2\n                ocy = (y1 - hh) + fall                     # bottom edge is reliable when entering\n                hit = (np.abs(pcx - ocx) < 16 + hw + 2) & (np.abs(pcy - ocy) < 16 + hh + 2)\n                cost += hit * (1.0 * TICKS * wh * 1.5)\n            for x0, y0, x1, y1 in potions:\n                ocx, ocy = (x0 + x1) / 2, (y1 - 8) + fall\n                got = (np.abs(pcx - ocx) < 24) & (np.abs(pcy - ocy) < 24)\n                cost -= got * min(8.0, 32.0 - health) * wh * 0.5 / 3   # spread over ~3 frames of contact\n            cost += np.maximum(0, hi * 0.75 - Y) * 0.01              # stay low: see what comes\n            cost[~valid] = 1e6\n            costs.append(cost)\n        # backward DP over the lattice; a move shifts the lattice index by (dy, dx)\n        V = np.zeros((n, n))\n        best = []\n        for t in range(HORIZON - 1, -1, -1):\n            cands = []\n            for dx, dy in ACTIONS:\n                sh = np.full((n, n), 1e7)\n                ys = slice(max(0, -dy), n - max(0, dy))\n                yd = slice(max(0, dy), n - max(0, -dy))\n                xs = slice(max(0, -dx), n - max(0, dx))\n                xd = slice(max(0, dx), n - max(0, -dx))\n                sh[ys, xs] = (costs[t] + V)[yd, xd]\n                cands.append(sh + 0.01 * (dx != 0 or dy != 0))\n            cands = np.stack(cands)\n            best.append(cands.argmin(axis=0))\n            V = cands.min(axis=0)\n        best.reverse()\n        iy = ix = REACH\n        moves = []\n        for t in range(HORIZON):\n            a = ACTIONS[best[t][iy, ix]]\n            moves.append(a)\n            ix = min(n - 1, max(0, ix + a[0]))\n            iy = min(n - 1, max(0, iy + a[1]))\n        return moves\n","metadata":{"execution":{"iopub.execute_input":"2026-11-27T10:47:57.422905Z","iopub.status.busy":"2026-11-27T10:47:57.422825Z","iopub.status.idle":"2026-11-27T10:47:57.427085Z","shell.execute_reply":"2026-11-27T10:47:57.426905Z"},"papermill":{"duration":0.00779,"end_time":"2026-11-27T10:47:57.427505+00:00","exception":false,"start_time":"2026-11-27T10:47:57.419715+00:00","status":"completed"},"tags":[]},"outputs":[],"execution_count":null},{"id":"491dc41a","cell_type":"code","source":"%%writefile /kaggle/working/scripted_agent.py\n\"\"\"Submission agent for local runs: scripted solvers for the sample games, solvers.generic otherwise.\"\"\"\nimport os\nimport sys\n\nsys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))\n\nfrom solvers.dispatch import Agent  # noqa: E402,F401\n","metadata":{"execution":{"iopub.execute_input":"2026-11-27T10:47:57.433502Z","iopub.status.busy":"2026-11-27T10:47:57.43342Z","iopub.status.idle":"2026-11-27T10:47:57.435055Z","shell.execute_reply":"2026-11-27T10:47:57.434877Z"},"papermill":{"duration":0.005249,"end_time":"2026-11-27T10:47:57.435481+00:00","exception":false,"start_time":"2026-11-27T10:47:57.430232+00:00","status":"completed"},"tags":[]},"outputs":[],"execution_count":null},{"id":"50b12342","cell_type":"markdown","source":"## The agent\n\nThe router: sample games to their solver, every other game to the start step + model agent.\n","metadata":{"papermill":{"duration":0.002684,"end_time":"2026-11-27T10:47:57.440926+00:00","exception":false,"start_time":"2026-11-27T10:47:57.438242+00:00","status":"completed"},"tags":[]}},{"id":"65c73575","cell_type":"code","source":"from solvers.dispatch import Agent as Dispatch, game_of\nfrom gga.protocol import Action as _Action\n\nStartStepAgent = Agent\n\n# Which games this submission plays (everything else gets skip = 0 points):\n#   'all'          sample games -> scripted solvers, hidden games -> start step + model (normal entry)\n#   'hidden_only'  hidden part alone: LB x 16/12 = mean per hidden game (= what carries to private)\n#   'samples_only' sample solvers only (no model needed)\nMODE = 'all'\nassert MODE in ('all', 'hidden_only', 'samples_only'), MODE\nprint('MODE =', MODE)\n\n\nclass Agent(Dispatch):\n    \"\"\"Sample games -> scripted solver; every other game -> start step + MODEL_AGENT (filtered by MODE).\"\"\"\n    def __init__(self):\n        super().__init__(fallback=StartStepAgent())\n\n    def step(self, obs, tools):\n        sample = game_of(obs) is not None\n        if (MODE == 'hidden_only' and sample) or (MODE == 'samples_only' and not sample):\n            return _Action('skip', {})\n        return super().step(obs, tools)\n","metadata":{"execution":{"iopub.execute_input":"2026-11-27T10:47:57.446746Z","iopub.status.busy":"2026-11-27T10:47:57.446668Z","iopub.status.idle":"2026-11-27T10:47:57.449236Z","shell.execute_reply":"2026-11-27T10:47:57.449065Z"},"papermill":{"duration":0.006004,"end_time":"2026-11-27T10:47:57.449669+00:00","exception":false,"start_time":"2026-11-27T10:47:57.443665+00:00","status":"completed"},"tags":[]},"outputs":[],"execution_count":null},{"id":"e650478e","cell_type":"markdown","source":"## 6. Submit","metadata":{"papermill":{"duration":0.002666,"end_time":"2026-11-27T10:47:57.455053+00:00","exception":false,"start_time":"2026-11-27T10:47:57.452387+00:00","status":"completed"},"tags":[]}},{"id":"3386fe37","cell_type":"code","source":"# From GGA: QwenFN agent by nihilisticneuralnet (Version 4): https://www.kaggle.com/code/nihilisticneuralnet/gga-qwenfn-agent?scriptVersionId=373376666\n# 6. Serve. Waits for the model up to SERVE_AT_S after notebook start (15 min is the hard limit), then serves anyway:\n#    until the model answers the agent plays cheap scripted probes.\nfrom kaggle_evaluation.gga.gga_inference_server import GGAInferenceServer\n\nif chromium.wait():\n    print('warning: Chromium install returned an error')\nif RERUN or FULL_COMMIT:\n    MANAGER.wait_until(SERVE_AT_S)\nprint(f'serving at {time.time() - NOTEBOOK_START_TIME:.0f}s, model={MANAGER.state}')\nPath('/kaggle/working/agent.py').write_text('from __main__ import Agent\\n')\nGGAInferenceServer().run()\n","metadata":{"execution":{"iopub.execute_input":"2026-11-27T10:47:57.460857Z","iopub.status.busy":"2026-11-27T10:47:57.460754Z","iopub.status.idle":"2026-11-27T10:56:12.92377Z","shell.execute_reply":"2026-11-27T10:56:12.923432Z"},"papermill":{"duration":495.46663,"end_time":"2026-11-27T10:56:12.924393+00:00","exception":false,"start_time":"2026-11-27T10:47:57.457763+00:00","status":"completed"},"tags":[]},"outputs":[],"execution_count":null},{"cell_type":"code","execution_count":null,"metadata":{},"outputs":[],"source":"if not RERUN:\n    # 1. Fast unit verification of all Variant 1 (v32) components before GPU smoke play\n    _ua = QwenAgent()\n    _ua.coach_request_frame = (10.0, None, np.zeros((54, 96), np.float32))\n    _ua._read_advice(\n        \"SCREEN: Puzzle board with 4 tiles\\nSCORE: 120\\nLEARNED: Click pairs to clear.\\n\"\n        \"REFLECT: cause: misclicked edge; change: aim at tile center\\n\"\n        \"PLAN: Click tile A then tile B.\\nMODE: turns\\nACT: click 320 410; click 610 410\\nCODE: none\", 10.0)\n    assert _ua.turn_hold is True and len(_ua.turn_ops) == 2\n    assert len(_ua.reflections) == 1 and 'misclicked edge' in _ua.reflections[0][1]\n    assert 'LESSONS from earlier failed tries' in _ua._act_prompt({'description': 'd', 'controls': 'c'}, 11.0, '', 'k')\n\n    # Mouse-guard: keyboard-only ACT stays live even if Coach says MODE: turns (e.g. 2048!)\n    _ua._read_advice(\n        \"SCREEN: 2048 grid\\nSCORE: 512\\nLEARNED: Arrow keys slide.\\nREFLECT: none\\n\"\n        \"PLAN: Alternate down/left.\\nMODE: turns\\nACT: tap ArrowDown; tap ArrowLeft\\nCODE: none\", 15.0)\n    assert _ua.turn_hold is False and _ua.turn_ops is None\n\n    # Sandbox: dict.fromkeys, Point(x,y), helper def, set/str all allowed; class/while blocked\n    _src_ok = ctl_source(\"```python\\ndef _clamp_x(v): return max(100, min(900, v))\\n\"\n                         \"def control(s):\\n    keys = list(dict.fromkeys(['a', 'a', 'w']))\\n\"\n                         \"    seen = set(); seen.add('ok'.replace('k', 'K'))\\n\"\n                         \"    p = Point(_clamp_x(500), 400)\\n    return f'hold {keys[0]}+Mouse {p.x} {p.y}'\\n```\")\n    _fn, _err = ctl_compile(_src_ok)\n    assert _fn is not None and not _err, _err\n    _fn_bad, _err_bad = ctl_compile(\"class P: pass\\ndef control(s): return ''\")\n    assert _fn_bad is None and 'ClassDef' in _err_bad\n\n    # Commands: scroll & clear+type\n    _ops = parse_program(\"click 500 500; clear; type HELLO; tap Enter\")\n    assert [o['op'] for o in _ops] == ['click', 'clear', 'type', 'tap']\n    _sops = parse_program(\"scroll 400 600 -300\")\n    _tt = ToolTable([{'name': 'scroll', 'parameters': {'properties': {'x': {}, 'y': {}, 'delta_x': {}, 'delta_y': {}}, 'required': ['x', 'y', 'delta_y']}},\n                     {'name': 'sequence', 'parameters': {'properties': {'steps': {'maxItems': 200, 'items': {'properties': {'keys': {}, 'buttons': {}, 'x': {}, 'y': {}, 'duration_ms': {}}, 'maximum': 10000}}}}}])\n    _act_sc = Compiler(1600, 1000, _tt, None).compile(_sops, True)\n    assert _act_sc.tool == 'scroll' and _act_sc.params['delta_y'] == -300\n    # v34 checks: native drag, strict score parser, bare code fence parse, skills (dodge/steer/rot_steer), trial rollback\n    _tt2 = ToolTable([\n        {'name': 'drag', 'parameters': {'properties': {'x': {}, 'y': {}, 'x2': {}, 'y2': {}}}},\n        {'name': 'scroll', 'parameters': {'properties': {'x': {}, 'y': {}, 'dy': {}}, 'required': ['x', 'y', 'dy']}},\n        {'name': 'sequence', 'parameters': {'properties': {'steps': {'maxItems': 200, 'items': {'properties': {'keys': {}, 'buttons': {}, 'x': {}, 'y': {}, 'duration_ms': {}}, 'maximum': 10000}}}}},\n    ])\n    _cmp = Compiler(1600, 1000, _tt2, None)\n    _ad = _cmp.compile(parse_program('drag 100 500 600 500'), True)\n    assert _ad.tool == 'drag' and set(_ad.params) == {'x', 'y', 'x2', 'y2'} and _cmp.committed_ms >= 500\n    assert _cmp.single({'op': 'scroll', 'xy': (500, 500), 'dy': 0}) is None\n    assert _parse_score_num('Floor: 300, Score: 2') == 2.0\n    assert _parse_score_num('Hole 1 of 10, 0 strokes') is None\n    assert _parse_score_num('lap 1 fraction, P6/6') is None\n    assert _parse_score_num('$1,250') == 1250.0 and _parse_score_num('Wave 4/20') == 4.0\n    _img = np.zeros((160, 256, 3), dtype=np.int16)\n    _img[70:86, 120:136] = (40, 210, 50)\n    _st = CtlState(_img, _img.copy(), {}, 1.0, 1, '')\n    assert len(_st.color('green')) == 1 and _st.steer((500, 500), (700, 500)) == 'd'\n    assert _st.dodge([(560, 500)], (500, 500), r=150) == 'a'\n    assert _st.rot_steer((500, 500), (0, -1), (700, 400)) == 'ArrowUp+ArrowRight'\n    _ua.ctl_hist.append((_img, 1.0)); _ua.ctl_hist.append((_img, 1.2))\n    _ua._ctl_advice('MODE: live\\nACT: hold d\\n```python\\ndef control(s):\\n    return \"hold d\"\\n```')\n    assert _ua.ctl is not None and _ua.ctl.on\n    _prev_ctl = _ua.ctl\n    _ua._ctl_advice('CODE: ```python\\ndef control(s):\\n    return str(1/0)\\n```')\n    assert _ua.ctl is _prev_ctl and 'failed pre-flight trial' in _ua.ctl_note\n    print('V34_UNIT_CHECKS_OK', flush=True)\n\n    # 2. Live GPU smoke & telemetry check on asteroid_capitalist (generalist path, bypassing sample solver)\n    if FULL_COMMIT:\n        from gga.game import Game\n        from collections import Counter\n\n        assert MANAGER.wait_until(1200), MANAGER.state\n        game = Game('asteroid_capitalist')\n        pilot = StartStepAgent()\n        agent = pilot.gemma\n        steps, replies = [], []\n        matched = 0\n        try:\n            game.initialize({'minutes': 1.2})\n            tools = game.tools()\n            while not game.is_terminal():\n                obs = game.get_observation()\n                prev = agent.pointer\n                old_steps = agent.steps\n                action = pilot.step(obs, tools)\n                game.handle_tool(action.tool, action.params)\n                mode = agent.mode if agent.steps != old_steps else 'opening'\n                row = dict(t=obs.elapsed_s, seconds=round(pilot.step_s, 4), mode=mode,\n                           command=pilot.previous, tool=action.tool, params=action.params)\n                if mode == 'act':\n                    ops = parse_program(agent.actor_reply)\n                    if ops and action.tool != 'skip':\n                        expected = Compiler(obs.info['width'], obs.info['height'], agent.table,\n                                            prev, agent.box).compile(ops, agent.use_sequence)\n                        valid = (expected.tool, expected.params) == (action.tool, action.params)\n                        row.update(response=agent.actor_reply, matched=valid)\n                        matched += int(valid)\n                if agent.last_coach and (not replies or replies[-1]['text'] != agent.last_coach):\n                    replies.append(dict(t=obs.elapsed_s, text=agent.last_coach))\n                if matched == 1 and row.get('matched'):\n                    Path('first-model-input.jpg').write_bytes(obs.image)\n                if mode == 'ctl' and action.tool != 'skip' and not Path('first-controller-input.jpg').exists():\n                    Path('first-controller-input.jpg').write_bytes(obs.image)\n                steps.append(row)\n        finally:\n            game.stop()\n        normalized = game.get_score()\n        raw_score = getattr(game, 'best_value', None)\n        summary = dict(\n            game='asteroid_capitalist', raw_score=raw_score, normalized_score=normalized,\n            decisions=dict(Counter(r['mode'] for r in steps)), matched_actor_actions=matched,\n            coach_replies=len(replies), reflections=len(agent.reflections),\n            responses_with_function=sum('def control(' in r['text'] for r in replies),\n            executed_controller_actions=sum(t['mode'] == 'ctl' and t['tool'] != 'skip' for t in steps),\n        )\n        Path('game-trace.json').write_text(json.dumps(dict(\n            summary=summary, turns=steps, coach=replies, events=agent.ctl_events,\n            reflections=list(agent.reflections), server=COACH_STATS), default=str))\n        print(summary, flush=True)\n        print('coach thinking so far:', COACH_STATS, flush=True)\n        assert matched and any('PLAN:' in r['text'] for r in replies), summary\n\n        # 3. Quick sample solver dispatch sanity check on off_line (3s)\n        d_agent = Agent()\n        g2 = Game('off_line')\n        d_steps = 0\n        try:\n            g2.initialize({'minutes': 0.05})\n            t2 = g2.tools()\n            while not g2.is_terminal():\n                o2 = g2.get_observation()\n                a2 = d_agent.step(o2, t2)\n                g2.handle_tool(a2.tool, a2.params)\n                d_steps += 1\n        finally:\n            g2.stop()\n        print(f'Dispatch sample solver check (off_line): {d_steps} steps, score={g2.get_score()}', flush=True)\n"}]}
```


## [Output] agent.py  (27 bytes)

```
from __main__ import Agent

```


## [Output] first-controller-input.jpg  (32729 bytes)

_(binary or large file, not inlined)_


## [Output] first-model-input.jpg  (133678 bytes)

_(binary or large file, not inlined)_


## [Output] game-trace.json  (67992 bytes)

```
{"summary": {"game": "asteroid_capitalist", "raw_score": null, "normalized_score": null, "decisions": {"act": 62, "ctl": 137}, "matched_actor_actions": 62, "coach_replies": 2, "reflections": 0, "responses_with_function": 2, "executed_controller_actions": 134}, "turns": [{"t": 0.2, "seconds": 0.4399, "mode": "act", "command": "[act] click 433 658", "tool": "click", "params": {"x": 791, "y": 619}, "response": "click 433 658", "matched": true}, {"t": 0.8, "seconds": 6.9701, "mode": "act", "command": "[act] click 433 658", "tool": "click", "params": {"x": 791, "y": 619}, "response": "click 433 658", "matched": true}, {"t": 8.0, "seconds": 0.7438, "mode": "act", "command": "[act] hold Mouse 500 450", "tool": "sequence", "params": {"steps": [{"keys": [], "buttons": ["left"], "x": 800, "y": 450, "duration_ms": 1600}, {"keys": [], "buttons": [], "x": 800, "y": 450, "duration_ms": 0}]}, "response": "hold Mouse 500 450", "matched": true}, {"t": 9.0, "seconds": 0.4126, "mode": "act", "command": "[act] hold Mouse 458 365", "tool": "sequence", "params": {"steps": [{"keys": [], "buttons": ["left"], "x": 733, "y": 365, "duration_ms": 1600}, {"keys": [], "buttons": [], "x": 733, "y": 365, "duration_ms": 0}]}, "response": "hold Mouse 458 365", "matched": true}, {"t": 9.6, "seconds": 0.3468, "mode": "act", "command": "[act] hold Mouse 500 450", "tool": "sequence", "params": {"steps": [{"keys": [], "buttons": ["left"], "x": 800, "y": 450, "duration_ms": 1600}, {"keys": [], "buttons": [], "x": 800, "y": 450, "duration_ms": 0}]}, "response": "hold Mouse 500 450", "matched": true}, {"t": 10.2, "seconds": 0.3718, "mode": "act", "command": "[act] hold Mouse 480 400", "tool": "sequence", "params": {"steps": [{"keys": [], "buttons": ["left"], "x": 768, "y": 400, "duration_ms": 1600}, {"keys": [], "buttons": [], "x": 768, "y": 400, "duration_ms": 0}]}, "response": "hold Mouse 480 400", "matched": true}, {"t": 10.8, "seconds": 0.3756, "mode": "act", "command": "[act] hold Mouse 480 420", "tool": "sequence", "params": {"steps": [{"keys": [], "buttons": ["left"], "x": 768, "y": 420, "duration_ms": 1600}, {"keys": [], "buttons": [], "x": 768, "y": 420, "duration_ms": 0}]}, "response": "hold Mouse 480 420", "matched": true}, {"t": 11.4, "seconds": 0.4166, "mode": "act", "command": "[act] hold Mouse 480 420", "tool": "sequence", "params": {"steps": [{"keys": [], "buttons": ["left"], "x": 768, "y": 420, "duration_ms": 1600}, {"keys": [], "buttons": [], "x": 768, "y": 420, "duration_ms": 0}]}, "response": "hold Mouse 480 420", "matched": true}, {"t": 12.0, "seconds": 0.334, "mode": "act", "command": "[act] hold Mouse 400 300", "tool": "sequence", "params": {"steps": [{"keys": [], "buttons": ["left"], "x": 640, "y": 300, "duration_ms": 1600}, {"keys": [], "buttons": [], "x": 640, "y": 300, "duration_ms": 0}]}, "response": "hold Mouse 400 300", "matched": true}, {"t": 12.4, "seconds": 0.3583, "mode": "act", "command": "[act] hold Mouse 450 350", "tool": "sequence", "params": {"steps": [{"keys": [], "buttons": ["left"], "x": 720, "y": 350, "duration_ms": 1600}, {"keys": [], "buttons": [], "x": 720, "y": 350, "duration_ms": 0}]}, "response": "hold Mouse 450 350", "matched": true}, {"t": 13.0, "seconds": 0.5035, "mode": "act", "command": "[act] move 380 280; hold Mouse 380 280", "tool": "sequence", "params": {"steps": [{"keys": [], "buttons": [], "x": 608, "y": 280, "duration_ms": 40}, {"keys": [], "buttons": ["left"], "x": 608, "y": 280, "duration_ms": 1600}, {"keys": [], "buttons": [], "x": 608, "y": 280, "duration_ms": 0}]}, "response": "move 380 280; hold Mouse 380 280", "matched": true}, {"t": 13.6, "seconds": 0.3928, "mode": "act", "command": "[act] hold Mouse 350 250", "tool": "sequence", "params": {"steps": [{"keys": [], "buttons": ["left"], "x": 560, "y": 250, "duration_ms": 1600}, {"keys": [], "buttons": [], "x": 560, "y": 250, "duration_ms": 0}]}, "response": "hold Mouse 350 250", "matched": true}, {"t": 14.2, "seconds": 0.4157, "mode": "act", "command": "[act] move 380 280; hold Mouse 380 280", "tool": "sequence", "params": {"steps": [{"keys": [], "buttons": [], "x": 608, "y": 280, "duration_ms": 40}, {"keys": [], "buttons": ["left"], "x": 608, "y": 280, "duration_ms": 1600}, {"keys": [], "buttons": [], "x": 608, "y": 280, "duration_ms": 0}]}, "response": "move 380 280; hold Mouse 380 280", "matched": true}, {"t": 14.8, "seconds": 0.4061, "mode": "act", "command": "[act] move 650 300; hold Mouse 650 300", "tool": "sequence", "params": {"steps": [{"keys": [], "buttons": [], "x": 1040, "y": 300, "duration_ms": 40}, {"keys": [], "buttons": ["left"], "x": 1040, "y": 300, "duration_ms": 1600}, {"keys": [], "buttons": [], "x": 1040, "y": 300, "duration_ms": 0}]}, "response": "move 650 300; hold Mouse 650 300", "matched": true}, {"t": 15.4, "seconds": 0.4108, "mode": "act", "command": "[act] move 650 300; hold Mouse 650 300", "tool": "sequence", "params": {"steps": [{"keys": [], "buttons": [], "x": 1040, "y": 300, "duration_ms": 40}, {"keys": [], "buttons": ["left"], "x": 1040, "y": 300, "duration_ms": 1600}, {"keys": [], "buttons": [], "x": 1040, "y": 300, "duration_ms": 0}]}, "response": "move 650 300; hold Mouse 650 300", "matched": true}, {"t": 16.0, "seconds": 0.418, "mode": "act", "command": "[act] move 650 300; hold Mouse 650 300", "tool": "sequence", "params": {"steps": [{"keys": [], "buttons": [], "x": 1040, "y": 300, "duration_ms": 40}, {"keys": [], "buttons": ["left"], "x": 1040, "y": 300, "duration_ms": 1600}, {"keys": [], "buttons": [], "x": 1040, "y": 300, "duration_ms": 0}]}, "response": "move 650 300; hold Mouse 650 300", "matched": true}, {"t": 16.6, "seconds": 0.4069, "mode": "act", "command": "[act] move 620 380; hold Mouse 620 380", "tool": "sequence", "params": {"steps": [{"keys": [], "buttons": [], "x": 992, "y": 380, "duration_ms": 40}, {"keys": [], "buttons": ["left"], "x": 992, "y": 380, "duration_ms": 1600}, {"keys": [], "buttons": [], "x": 992, "y": 380, "duration_ms": 0}]}, "response": "move 620 380; hold Mouse 620 380", "matched": true}, {"t": 17.2, "seconds": 0.3935, "mode": "act", "command": "[act] move 650 300; hold Mouse 650 300", "tool": "sequence", "params": {"steps": [{"keys": [], "buttons": [], "x": 1040, "y": 300, "duration_ms": 40}, {"keys": [], "buttons": ["left"], "x": 1040, "y": 300, "duration_ms": 1600}, {"keys": [], "buttons": [], "x": 1040, "y": 300, "duration_ms": 0}]}, "response": "move 650 300; hold Mouse 650 300", "matched": true}, {"t": 17.8, "seconds": 0.3992, "mode": "act", "command": "[act] move 560 400; hold Mouse 560 400", "tool": "sequence", "params": {"steps": [{"keys": [], "buttons": [], "x": 896, "y": 400, "duration_ms": 40}, {"keys": [], "buttons": ["left"], "x": 896, "y": 400, "duration_ms": 1600}, {"keys": [], "buttons": [], "x": 896, "y": 400, "duration_ms": 0}]}, "response": "move 560 400; hold Mouse 560 400", "matched": true}, {"t": 18.4, "seconds": 0.4105, "mode": "act", "command": "[act] move 500 450; hold Mouse 500 450", "tool": "sequence", "params": {"steps": [{"keys": [], "buttons": [], "x": 800, "y": 450, "duration_ms": 40}, {"keys": [], "buttons": ["left"], "x": 800, "y": 450, "duration_ms": 1600}, {"keys": [], "buttons": [], "x": 800, "y": 450, "duration_ms": 0}]}, "response": "move 500 450; hold Mouse 500 450", "matched": true}, {"t": 19.0, "seconds": 0.3836, "mode": "act", "command": "[act] move 560 450; hold Mouse 560 450", "tool": "sequence", "params": {"steps": [{"keys": [], "buttons": [], "x": 896, "y": 450, "duration_ms": 40}, {"keys": [], "buttons": ["left"], "x": 896, "y": 450, "duration_ms": 1600}, {"keys": [], "buttons": [], "x": 896, "y": 450, "duration_ms": 0}]}, "response": "move 560 450; hold Mouse 560 450", "matched": true}, {"t": 19.6, "seconds": 0.3718, "mode": "act", "command": "[act] hold Mouse 450 450", "tool": "sequence", "params": {"steps": [{"keys": [], "buttons": ["left"], "x": 720, "y": 450, "duration_ms": 1600}, {"keys": [], "buttons": [], "x": 720, "y": 450, "duration_ms": 0}]}, "response": "hold Mouse 450 450", "matched": true}, {"t": 20.2, "seconds": 0.391, "mode": "act", "command": "[act] move 300 400; hold Mouse 300 400", "tool": "sequence", "params": {"steps": [{"keys": [], "buttons": [], "x": 480, "y": 400, "duration_ms": 40}, {"keys": [], "buttons": ["left"], "x": 480, "y": 400, "duration_ms": 1600}, {"keys": [], "buttons": [], "x": 480, "y": 400, "duration_ms": 0}]}, "response": "move 300 400; hold Mouse 300 400", "matched": true}, {"t": 20.8, "seconds": 0.4265, "mode": "act", "command": "[act] move 200 350; hold Mouse 200 350", "tool": "sequence", "params": {"steps": [{"keys": [], "buttons": [], "x": 320, "y": 350, "duration_ms": 40}, {"keys": [], "buttons": ["left"], "x": 320, "y": 350, "duration_ms": 1600}, {"keys": [], "buttons": [], "x": 320, "y": 350, "duration_ms": 0}]}, "response": "move 200 350; hold Mouse 200 350", "matched": true}, {"t": 21.4, "seconds": 0.3779, "mode": "act", "command": "[act] move 160 370; hold Mouse 160 370", "tool": "sequence", "params": {"steps": [{"keys": [], "buttons": [], "x": 256, "y": 370, "duration_ms": 40}, {"keys": [], "buttons": ["left"], "x": 256, "y": 370, "duration_ms": 1600}, {"keys": [], "buttons": [], "x": 256, "y": 370, "duration_ms": 0}]}, "response": "move 160 370; hold Mouse 160 370", "matched": true}, {"t": 22.0, "seconds": 0.4102, "mode": "act", "command": "[act] move 160 370; hold Mouse 160 370", "tool": "sequence", "params": {"steps": [{"keys": [], "buttons": [], "x": 256, "y": 370, "duration_ms": 40}, {"keys": [], "buttons": ["left"], "x": 256, "y": 370, "duration_ms": 1600}, {"keys": [], "buttons": [], "x": 256, "y": 370, "duration_ms": 0}]}, "response": "move 160 370; hold Mouse 160 370", "matched": true}, {"t": 22.6, "seconds": 0.3809, "mode": "act", "command": "[act] move 160 370; hold Mouse 160 370", "tool": "sequence", "params": {"steps": [{"keys": [], "buttons": [], "x": 256, "y": 370, "duration_ms": 40}, {"keys": [], "buttons": ["left"], "x": 256, "y": 370, "duration_ms": 1600}, {"keys": [], "buttons": [], "x": 256, "y": 370, "duration_ms": 0}]}, "response": "move 160 370; hold Mouse 160 370", "matched": true}, {"t": 23.2, "seconds": 0.4019, "mode": "act", "command": "[act] move 160 370; hold Mouse 160 370", "tool": "sequence", "params": {"steps": [{"keys": [], "buttons": [], "x": 256, "y": 370, "duration_ms": 40}, {"keys": [], "buttons": ["left"], "x": 256, "y": 370, "duration_ms": 1600}, {"keys": [], "buttons": [], "x": 256, "y": 370, "duration_ms": 0}]}, "response": "move 160 370; hold Mouse 160 370", "matched": true}, {"t": 23.8, "seconds": 0.4146, "mode": "act", "command": "[act] move 680 280; hold Mouse 680 280", "tool": "sequence", "params": {"steps": [{"keys": [], "buttons": [], "x": 1088, "y": 280, "duration_ms": 40}, {"keys": [], "buttons": ["left"], "x": 1088, "y": 280, "duration_ms": 1600}, {"keys": [], "buttons": [], "x": 1088, "y": 280, "duration_ms": 0}]}, "response": "move 680 280; hold Mouse 680 280", "matched": true}, {"t": 24.4, "seconds": 0.4016, "mode": "act", "command": "[act] move 620 400; hold Mouse 620 400", "tool": "sequence", "params": {"steps": [{"keys": [], "buttons": [], "x": 992, "y": 400, "duration_ms": 40}, {"keys": [], "buttons": ["left"], "x": 992, "y": 400, "duration_ms": 1600}, {"keys": [], "buttons": [], "x": 992, "y": 400, "duration_ms": 0}]}, "response": "move 620 400; hold Mouse 620 400", "matched": true}, {"t": 25.0, "seconds": 0.3831, "mode": "act", "command": "[act] move 660 320; hold Mouse 660 320", "tool": "sequence", "params": {"steps": [{"keys": [], "buttons": [], "x": 1056, "y": 320, "duration_ms": 40}, {"keys": [], "buttons": ["left"], "x": 1056, "y": 320, "duration_ms": 1600}, {"keys": [], "buttons": [], "x": 1056, "y": 320, "duration_ms": 0}]}, "response": "move 660 320; hold Mouse 660 320", "matched": true}, {"t": 25.6, "seconds": 0.3805, "mode": "act", "command": "[act] move 610 470; hold Mouse 610 470", "tool": "sequence", "params": {"steps": [{"keys": [], "buttons": [], "x": 976, "y": 470, "duration_ms": 40}, {"keys": [], "buttons": ["left"], "x": 976, "y": 470, "duration_ms": 1600}, {"keys": [], "buttons": [], "x": 976, "y": 470, "duration_ms": 0}]}, "response": "move 610 470; hold Mouse 610 470", "matched": true}, {"t": 26.2, "seconds": 0.3953, "mode": "act", "command": "[act] move 550 600; hold Mouse 550 600", "tool": "sequence", "params": {"steps": [{"keys": [], "buttons": [], "x": 880, "y": 600, "duration_ms": 40}, {"keys": [], "buttons": ["left"], "x": 880, "y": 600, "duration_ms": 1600}, {"keys": [], "buttons": [], "x": 880, "y": 600, "duration_ms": 0}]}, "response": "move 550 600; hold Mouse 550 600", "matched": true}, {"t": 26.8, "seconds": 0.3763, "mode": "act", "command": "[act] move 400 480; hold Mouse 400 480", "tool": "sequence", "params": {"steps": [{"keys": [], "buttons": [], "x": 640, "y": 480, "duration_ms": 40}, {"keys": [], "buttons": ["left"], "x": 640, "y": 480, "duration_ms": 1600}, {"keys": [], "buttons": [], "x": 640, "y": 480, "duration_ms": 0}]}, "response": "move 400 480; hold Mouse 400 480", "matched": true}, {"t": 27.4, "seconds": 0.3975, "mode": "act", "command": "[act] move 810 380; hold Mouse 810 380", "tool": "sequence", "params": {"steps": [{"keys": [], "buttons": [], "x": 1296, "y": 380, "duration_ms": 40}, {"keys": [], "buttons": ["left"], "x": 1296, "y": 380, "duration_ms": 1600}, {"keys": [], "buttons": [], "x": 1296, "y": 380, "duration_ms": 0}]}, "response": "move 810 380; hold Mouse 810 380", "matched": true}, {"t": 28.0, "seconds": 0.3976, "mode": "act", "command": "[act] move 750 480; hold Mouse 750 480", "tool": "sequence", "params": {"steps": [{"keys": [], "buttons": [], "x": 1200, "y": 480, "duration_ms": 40}, {"keys": [], "buttons": ["left"], "x": 1200, "y": 480, "duration_ms": 1600}, {"keys": [], "buttons": [], "x": 1200, "y": 480, "duration_ms": 0}]}, "response": "move 750 480; hold Mouse 750 480", "matched": true}, {"t": 28.6, "seconds": 0.3998, "mode": "act", "command": "[act] move 700 480; hold Mouse 700 480", "tool": "sequence", "params": {"steps": [{"keys": [], "buttons": [], "x": 1120, "y": 480, "duration_ms": 40}, {"keys": [], "buttons": ["left"], "x": 1120, "y": 480, "duration_ms": 1600}, {"keys": [], "buttons": [], "x": 1120, "y": 480, "duration_ms": 0}]}, "response": "move 700 480; hold Mouse 700 480", "matched": true}, {"t": 29.2, "seconds": 0.345, "mode": "act", "command": "[act] hold Mouse 645 480", "tool": "sequence", "params": {"steps": [{"keys": [], "buttons": ["left"], "x": 1032, "y": 480, "duration_ms": 1600}, {"keys": [], "buttons": [], "x": 1032, "y": 480, "duration_ms": 0}]}, "response": "hold Mouse 645 480", "matched": true}, {"t": 29.8, "seconds": 0.3783, "mode": "act", "command": "[act] move 590 480; hold Mouse 590 480", "tool": "sequence", "params": {"steps": [{"keys": [], "buttons": [], "x": 944, "y": 480, "duration_ms": 40}, {"keys": [], "buttons": ["left"], "x": 944, "y": 480, "duration_ms": 1600}, {"keys": [], "buttons": [], "x": 944, "y": 480, "duration_ms": 0}]}, "response": "move 590 480; hold Mouse 590 480", "matched": true}, {"t": 30.4, "seconds": 0.3972, "mode": "act", "command": "[act] move 530 480; hold Mouse 530 480", "tool": "sequence", "params": {"steps": [{"keys": [], "buttons": [], "x": 848, "y": 480, "duration_ms": 40}, {"keys": [], "buttons": ["left"], "x": 848, "y": 480, "duration_ms": 1600}, {"keys": [], "buttons": [], "x": 848, "y": 480, "duration_ms": 0}]}, "response": "move 530 480; hold Mouse 530 480", "matched": true}, {"t": 31.0, "seconds": 0.3925, "mode": "act", "command": "[act] move 500 480; hold Mouse 500 480", "tool": "sequence", "params": {"steps": [{"keys": [], "buttons": [], "x": 800, "y": 480, "duration_ms": 40}, {"keys": [], "buttons": ["left"], "x": 800, "y": 480, "duration_ms": 1600}, {"keys": [], "buttons": [], "x": 800, "y": 480, "duration_ms": 0}]}, "response": "move 500 480; hold Mouse 500 480", "matched": true}, {"t": 31.6, "seconds": 0.3831, "mode": "act", "command": "[act] move 420 500; hold Mouse 420 500", "tool": "sequence", "params": {"steps": [{"keys": [], "buttons": [], "x": 672, "y": 500, "duration_ms": 40}, {"keys": [], "buttons": ["left"], "x": 672, "y": 500, "duration_ms": 1600}, {"keys": [], "buttons": [], "x": 672, "y": 500, "duration_ms": 0}]}, "response": "move 420 500; hold Mouse 420 500", "matched": true}, {"t": 32.2, "seconds": 0.3857, "mode": "act", "command": "[act] move 360 500; hold Mouse 360 500", "tool": "sequence", "params": {"steps": [{"keys": [], "buttons": [], "x": 576, "y": 500, "duration_ms": 40}, {"keys": [], "buttons": ["left"], "x": 576, "y": 500, "duration_ms": 1600}, {"keys": [], "buttons": [], "x": 576, "y": 500, "duration_ms": 0}]}, "response": "move 360 500; hold Mouse 360 500", "matched": true}, {"t": 32.8, "seconds": 0.3769, "mode": "act", "command": "[act] move 300 500; hold Mouse 300 500", "tool": "sequence", "params": {"steps": [{"keys": [], "buttons": [], "x": 480, "y": 500, "duration_ms": 40}, {"keys": [], "buttons": ["left"], "x": 480, "y": 500, "duration_ms": 1600}, {"keys": [], "buttons": [], "x": 480, "y": 500, "duration_ms": 0}]}, "response": "move 300 500; hold Mouse 300 500", "matched": true}, {"t": 33.4, "seconds": 0.3878, "mode": "act", "command": "[act] move 250 500; hold Mouse 250 500", "tool": "sequence", "params": {"steps": [{"keys": [], "buttons": [], "x": 400, "y": 500, "duration_ms": 40}, {"keys": [], "buttons": ["left"], "x": 400, "y": 500, "duration_ms": 1600}, {"keys": [], "buttons": [], "x": 400, "y": 500, "duration_ms": 0}]}, "response": "move 250 500; hold Mouse 250 500", "matched": true}, {"t": 34.0, "seconds": 0.3817, "mode": "act", "command": "[act] move 190 490; hold Mouse 190 490", "tool": "sequence", "params": {"steps": [{"keys": [], "buttons": [], "x": 304, "y": 490, "duration_ms": 40}, {"keys": [], "buttons": ["left"], "x": 304, "y": 490, "duration_ms": 1600}, {"keys": [], "buttons": [], "x": 304, "y": 490, "duration_ms": 0}]}, "response": "move 190 490; hold Mouse 190 490", "matched": true}, {"t": 34.6, "seconds": 0.4019, "mode": "act", "command": "[act] move 150 490; hold Mouse 150 490", "tool": "sequence", "params": {"steps": [{"keys": [], "buttons": [], "x": 240, "y": 490, "duration_ms": 40}, {"keys": [], "buttons": ["left"], "x": 240, "y": 490, "duration_ms": 1600}, {"keys": [], "buttons": [], "x": 240, "y": 490, "duration_ms": 0}]}, "response": "move 150 490; hold Mouse 150 490", "matched": true}, {"t": 35.2, "seconds": 0.3891, "mode": "act", "command": "[act] move 200 450; hold Mouse 200 450", "tool": "sequence", "params": {"steps": [{"keys": [], "buttons": [], "x": 320, "y": 450, "duration_ms": 40}, {"keys": [], "buttons": ["left"], "x": 320, "y": 450, "duration_ms": 1600}, {"keys": [], "buttons": [], "x": 320, "y": 450, "duration_ms": 0}]}, "response": "move 200 450; hold Mouse 200 450", "matched": true}, {"t": 35.8, "seconds": 0.4079, "mode": "act", "command": "[act] move 200 450; hold Mouse 200 450", "tool": "sequence", "params": {"steps": [{"keys": [], "buttons": [], "x": 320, "y": 450, "duration_ms": 40}, {"keys": [], "buttons": ["left"], "x": 320, "y": 450, "duration_ms": 1600}, {"keys": [], "buttons": [], "x": 320, "y": 450, "duration_ms": 0}]}, "response": "move 200 450; hold Mouse 200 450", "matched": true}, {"t": 36.4, "seconds": 0.3836, "mode": "act", "command": "[act] move 600 150; hold Mouse 600 150", "tool": "sequence", "params": {"steps": [{"keys": [], "buttons": [], "x": 960, "y": 150, "duration_ms": 40}, {"keys": [], "buttons": ["left"], "x": 960, "y": 150, "duration_ms": 1600}, {"keys": [], "buttons": [], "x": 960, "y": 150, "duration_ms": 0}]}, "response": "move 600 150; hold Mouse 600 150", "matched": true}, {"t": 37.0, "seconds": 0.4034, "mode": "act", "command": "[act] move 600 150; hold Mouse 600 150", "tool": "sequence", "params": {"steps": [{"keys": [], "buttons": [], "x": 960, "y": 150, "duration_ms": 40}, {"keys": [], "buttons": ["left"], "x": 960, "y": 150, "duration_ms": 1600}, {"keys": [], "buttons": [], "x": 960, "y": 150, "duration_ms": 0}]}, "response": "move 600 150; hold Mouse 600 150", "matched": true}, {"t": 37.6, "seconds": 0.3959, "mode": "act", "command": "[act] move 500 150; hold Mouse 500 150", "tool": "sequence", "params": {"steps": [{"keys": [], "buttons": [], "x": 800, "y": 150, "duration_ms": 40}, {"keys": [], "buttons": ["left"], "x": 800, "y": 150, "duration_ms": 1600}, {"keys": [], "buttons": [], "x": 800, "y": 150, "duration_ms": 0}]}, "response": "move 500 150; hold Mouse 500 150", "matched": true}, {"t": 38.2, "seconds": 0.361, "mode": "act", "command": "[act] move 500 150; hold Mouse 500 150", "tool": "sequence", "params": {"steps": [{"keys": [], "buttons": [], "x": 800, "y": 150, "duration_ms": 40}, {"keys": [], "buttons": ["left"], "x": 800, "y": 150, "duration_ms": 1600}, {"keys": [], "buttons": [], "x": 800, "y": 150, "duration_ms": 0}]}, "response": "move 500 150; hold Mouse 500 150", "matched": true}, {"t": 38.8, "seconds": 0.3813, "mode": "act", "command": "[act] move 500 150; hold Mouse 500 150", "tool": "sequence", "params": {"steps": [{"keys": [], "buttons": [], "x": 800, "y": 150, "duration_ms": 40}, {"keys": [], "buttons": ["left"], "x": 800, "y": 150, "duration_ms": 1600}, {"keys": [], "buttons": [], "x": 800, "y": 150, "duration_ms": 0}]}, "response": "move 500 150; hold Mouse 500 150", "matched": true}, {"t": 39.4, "seconds": 0.3668, "mode": "act", "command": "[act] move 500 150; hold Mouse 500 150", "tool": "sequence", "params": {"steps": [{"keys": [], "buttons": [], "x": 800, "y": 150, "duration_ms": 40}, {"keys": [], "buttons": ["left"], "x": 800, "y": 150, "duration_ms": 1600}, {"keys": [], "buttons": [], "x": 800, "y": 150, "duration_ms": 0}]}, "response": "move 500 150; hold Mouse 500 150", "matched": true}, {"t": 40.0, "seconds": 0.8413, "mode": "act", "command": "[act] move 500 150; hold Mouse 500 150", "tool": "sequence", "params": {"steps": [{"keys": [], "buttons": [], "x": 800, "y": 150, "duration_ms": 40}, {"keys": [], "buttons": ["left"], "x": 800, "y": 150, "duration_ms": 1600}, {"keys": [], "buttons": [], "x": 800, "y": 150, "duration_ms": 0}]}, "response": "move 500 150; hold Mouse 500 150", "matched": true}, {"t": 41.0, "seconds": 0.3939, "mode": "act", "command": "[act] move 500 150; hold Mouse 500 150", "tool": "sequence", "params": {"steps": [{"keys": [], "buttons": [], "x": 800, "y": 150, "duration_ms": 40}, {"keys": [], "buttons": ["left"], "x": 800, "y": 150, "duration_ms": 1600}, {"keys": [], "buttons": [], "x": 800, "y": 150, "duration_ms": 0}]}, "response": "move 500 150; hold Mouse 500 150", "matched": true}, {"t": 41.6, "seconds": 0.41, "mode": "act", "command": "[act] move 480 330; hold Mouse 480 330", "tool": "sequence", "params": {"steps": [{"keys": [], "buttons": [], "x": 768, "y": 330, "duration_ms": 40}, {"keys": [], "buttons": ["left"], "x": 768, "y": 330, "duration_ms": 1600}, {"keys": [], "buttons": [], "x": 768, "y": 330, "duration_ms": 0}]}, "response": "move 480 330; hold Mouse 480 330", "matched": true}, {"t": 42.2, "seconds": 0.3911, "mode": "act", "command": "[act] move 450 250; hold Mouse 450 250", "tool": "sequence", "params": {"steps": [{"keys": [], "buttons": [], "x": 720, "y": 250, "duration_ms": 40}, {"keys": [], "buttons": ["left"], "x": 720, "y": 250, "duration_ms": 1600}, {"keys": [], "buttons": [], "x": 720, "y": 250, "duration_ms": 0}]}, "response": "move 450 250; hold Mouse 450 250", "matched": true}, {"t": 42.8, "seconds": 0.3949, "mode": "act", "command": "[act] move 500 160; hold Mouse 500 160", "tool": "sequence", "params": {"steps": [{"keys": [], "buttons": [], "x": 800, "y": 160, "duration_ms": 40}, {"keys": [], "buttons": ["left"], "x": 800, "y": 160, "duration_ms": 1600}, {"keys": [], "buttons": [], "x": 800, "y": 160, "duration_ms": 0}]}, "response": "move 500 160; hold Mouse 500 160", "matched": true}, {"t": 43.4, "seconds": 0.3913, "mode": "act", "command": "[act] move 450 250; hold Mouse 450 250", "tool": "sequence", "params": {"steps": [{"keys": [], "buttons": [], "x": 720, "y": 250, "duration_ms": 40}, {"keys": [], "buttons": ["left"], "x": 720, "y": 250, "duration_ms": 1600}, {"keys": [], "buttons": [], "x": 720, "y": 250, "duration_ms": 0}]}, "response": "move 450 250; hold Mouse 450 250", "matched": true}, {"t": 44.0, "seconds": 0.3897, "mode": "act", "command": "[act] move 600 380; hold Mouse 600 380", "tool": "sequence", "params": {"steps": [{"keys": [], "buttons": [], "x": 960, "y": 380, "duration_ms": 40}, {"keys": [], "buttons": ["left"], "x": 960, "y": 380, "duration_ms": 1600}, {"keys": [], "buttons": [], "x": 960, "y": 380, "duration_ms": 0}]}, "response": "move 600 380; hold Mouse 600 380", "matched": true}, {"t": 44.6, "seconds": 0.0537, "mode": "ctl", "command": "[ctl] click 433 658", "tool": "click", "params": {"x": 693, "y": 658}}, {"t": 44.8, "seconds": 0.0343, "mode": "ctl", "command": "[ctl] hold w+Mouse 500 500", "tool": "sequence", "params": {"steps": [{"keys": ["w"], "buttons": ["left"], "x": 800, "y": 500, "duration_ms": 1600}, {"keys": [], "buttons": [], "x": 800, "y": 500, "duration_ms": 0}]}}, {"t": 45.0, "seconds": 0.0338, "mode": "ctl", "command": "[ctl] hold d+Mouse 500 500", "tool": "sequence", "params": {"steps": [{"keys": ["d"], "buttons": ["left"], "x": 800, "y": 500, "duration_ms": 1600}, {"keys": [], "buttons": [], "x": 800, "y": 500, "duration_ms": 0}]}}, {"t": 45.2, "seconds": 0.0345, "mode": "ctl", "command": "[ctl] hold s+Mouse 500 500", "tool": "sequence", "params": {"steps": [{"keys": ["s"], "buttons": ["left"], "x": 800, "y": 500, "duration_ms": 1600}, {"keys": [], "buttons": [], "x": 800, "y": 500, "duration_ms": 0}]}}, {"t": 45.4, "seconds": 0.0344, "mode": "ctl", "command": "[ctl] hold a+Mouse 500 500", "tool": "sequence", "params": {"steps": [{"keys": ["a"], "buttons": ["left"], "x": 800, "y": 500, "duration_ms": 1600}, {"keys": [], "buttons": [], "x": 800, "y": 500, "duration_ms": 0}]}}, {"t": 45.6, "seconds": 0.0361, "mode": "ctl", "command": "[ctl] hold Mouse 361 583", "tool": "sequence", "params": {"steps": [{"keys": [], "buttons": ["left"], "x": 578, "y": 583, "duration_ms": 1600}, {"keys": [], "buttons": [], "x": 578, "y": 583, "duration_ms": 0}]}}, {"t": 45.8, "seconds": 0.0351, "mode": "ctl", "command": "[ctl] hold Mouse 360 592", "tool": "sequence", "params": {"steps": [{"keys": [], "buttons": ["left"], "x": 576, "y": 592, "duration_ms": 1600}, {"keys": [], "buttons": [], "x": 576, "y": 592, "duration_ms": 0}]}}, {"t": 46.0, "seconds": 0.0357, "mode": "ctl", "command": "[ctl] hold Mouse 362 585", "tool": "sequence", "params": {"steps": [{"keys": [], "buttons": ["left"], "x": 579, "y": 585, "duration_ms": 1600}, {"keys": [], "buttons": [], "x": 579, "y": 585, "duration_ms": 0}]}}, {"t": 46.2, "seconds": 0.0361, "mode": "ctl", "command": "[ctl] hold Mouse 361 591", "tool": "sequence", "params": {"steps": [{"keys": [], "buttons": ["left"], "x": 578, "y": 591, "duration_ms": 1600}, {"keys": [], "buttons": [], "x": 578, "y": 591, "duration_ms": 0}]}}, {"t": 46.4, "seconds": 0.0352, "mode": "ctl", "command": "[ctl] hold a+w+Mouse 611 577", "tool": "sequence", "params": {"steps": [{"keys": ["a", "w"], "buttons": ["left"], "x": 978, "y": 577, "duration_ms": 1600}, {"keys": [], "buttons": [], "x": 978, "y": 577, "duration_ms": 0}]}}, {"t": 46.6, "seconds": 0.0369, "mode": "ctl", "command": "[ctl] hold w+Mouse 133 374", "tool": "sequence", "params": {"steps": [{"keys": ["w"], "buttons": ["left"], "x": 213, "y": 374, "duration_ms": 1600}, {"keys": [], "buttons": [], "x": 213, "y": 374, "duration_ms": 0}]}}, {"t": 46.8, "seconds": 0.0359, "mode": "ctl", "command": "[ctl] hold w+Mouse 109 331", "tool": "sequence", "params": {"steps": [{"keys": ["w"], "buttons": ["left"], "x": 174, "y": 331, "duration_ms": 1600}, {"keys": [], "buttons": [], "x": 174, "y": 331, "duration_ms": 0}]}}, {"t": 47.0, "seconds": 0.0338, "mode": "ctl", "command": "[ctl] hold w+Mouse 500 500", "tool": "sequence", "params": {"steps": [{"keys": ["w"], "buttons": ["left"], "x": 800, "y": 500, "duration_ms": 1600}, {"keys": [], "buttons": [], "x": 800, "y": 500, "duration_ms": 0}]}}, {"t": 47.2, "seconds": 0.0345, "mode": "ctl", "command": "[ctl] hold d+Mouse 500 500", "tool": "sequence", "params": {"steps": [{"keys": ["d"], "buttons": ["left"], "x": 800, "y": 500, "duration_ms": 1600}, {"keys": [], "buttons": [], "x": 800, "y": 500, "duration_ms": 0}]}}, {"t": 47.4, "seconds": 0.0348, "mode": "ctl", "command": "[ctl] hold s+Mouse 500 500", "tool": "sequence", "params": {"steps": [{"keys": ["s"], "buttons": ["left"], "x": 800, "y": 500, "duration_ms": 1600}, {"keys": [], "buttons": [], "x": 800, "y": 500, "duration_ms": 0}]}}, {"t": 47.6, "seconds": 0.0342, "mode": "ctl", "command": "[ctl] hold a+Mouse 500 500", "tool": "sequence", "params": {"steps": [{"keys": ["a"], "buttons": ["left"], "x": 800, "y": 500, "duration_ms": 1600}, {"keys": [], "buttons": [], "x": 800, "y": 500, "duration_ms": 0}]}}, {"t": 47.8, "seconds": 0.0353, "mode": "ctl", "command": "[ctl] hold a+w+Mouse 559 552", "tool": "sequence", "params": {"steps": [{"keys": ["a", "w"], "buttons": ["left"], "x": 895, "y": 552, "duration_ms": 1600}, {"keys": [], "buttons": [], "x": 895, "y": 552, "duration_ms": 0}]}}, {"t": 48.0, "seconds": 0.0363, "mode": "ctl", "command": "[ctl] (keep) hold a+w+Mouse 559 552", "tool": "skip", "params": {}}, {"t": 48.2, "seconds": 0.0413, "mode": "ctl", "command": "[ctl] hold a+w+Mouse 581 573", "tool": "sequence", "params": {"steps": [{"keys": ["a", "w"], "buttons": ["left"], "x": 930, "y": 573, "duration_ms": 1600}, {"keys": [], "buttons": [], "x": 930, "y": 573, "duration_ms": 0}]}}, {"t": 48.4, "seconds": 0.0419, "mode": "ctl", "command": "[ctl] hold d+s+Mouse 463 465", "tool": "sequence", "params": {"steps": [{"keys": ["d", "s"], "buttons": ["left"], "x": 741, "y": 465, "duration_ms": 1600}, {"keys": [], "buttons": [], "x": 741, "y": 465, "duration_ms": 0}]}}, {"t": 48.6, "seconds": 0.042, "mode": "ctl", "command": "[ctl] hold d+s+Mouse 472 473", "tool": "sequence", "params": {"steps": [{"keys": ["d", "s"], "buttons": ["left"], "x": 755, "y": 473, "duration_ms": 1600}, {"keys": [], "buttons": [], "x": 755, "y": 473, "duration_ms": 0}]}}, {"t": 48.8, "seconds": 0.0433, "mode": "ctl", "command": "[ctl] hold a+w+Mouse 551 584", "tool": "sequence", "params": {"steps": [{"keys": ["a", "w"], "buttons": ["left"], "x": 882, "y": 584, "duration_ms": 1600}, {"keys": [], "buttons": [], "x": 882, "y": 584, "duration_ms": 0}]}}, {"t": 49.0, "seconds": 0.0436, "mode": "ctl", "command": "[ctl] hold a+w+Mouse 559 565", "tool": "sequence", "params": {"steps": [{"keys": ["a", "w"], "buttons": ["left"], "x": 895, "y": 565, "duration_ms": 1600}, {"keys": [], "buttons": [], "x": 895, "y": 565, "duration_ms": 0}]}}, {"t": 49.2, "seconds": 0.0435, "mode": "ctl", "command": "[ctl] hold w+Mouse 554 594", "tool": "sequence", "params": {"steps": [{"keys": ["w"], "buttons": ["left"], "x": 887, "y": 594, "duration_ms": 1600}, {"keys": [], "buttons": [], "x": 887, "y": 594, "duration_ms": 0}]}}, {"t": 49.4, "seconds": 0.0434, "mode": "ctl", "command": "[ctl] hold d+s+Mouse 460 468", "tool": "sequence", "params": {"steps": [{"keys": ["d", "s"], "buttons": ["left"], "x": 736, "y": 468, "duration_ms": 1600}, {"keys": [], "buttons": [], "x": 736, "y": 468, "duration_ms": 0}]}}, {"t": 49.6, "seconds": 0.0428, "mode": "ctl", "command": "[ctl] hold d+s+Mouse 433 436", "tool": "sequence", "params": {"steps": [{"keys": ["d", "s"], "buttons": ["left"], "x": 693, "y": 436, "duration_ms": 1600}, {"keys": [], "buttons": [], "x": 693, "y": 436, "duration_ms": 0}]}}, {"t": 49.8, "seconds": 0.0417, "mode": "ctl", "command": "[ctl] hold d+Mouse 433 439", "tool": "sequence", "params": {"steps": [{"keys": ["d"], "buttons": ["left"], "x": 693, "y": 439, "duration_ms": 1600}, {"keys": [], "buttons": [], "x": 693, "y": 439, "duration_ms": 0}]}}, {"t": 50.0, "seconds": 0.044, "mode": "ctl", "command": "[ctl] hold d+s+Mouse 441 455", "tool": "sequence", "params": {"steps": [{"keys": ["d", "s"], "buttons": ["left"], "x": 706, "y": 455, "duration_ms": 1600}, {"keys": [], "buttons": [], "x": 706, "y": 455, "duration_ms": 0}]}}, {"t": 50.2, "seconds": 0.0422, "mode": "ctl", "command": "[ctl] hold d+s+Mouse 428 450", "tool": "sequence", "params": {"steps": [{"keys": ["d", "s"], "buttons": ["left"], "x": 685, "y": 450, "duration_ms": 1600}, {"keys": [], "buttons": [], "x": 685, "y": 450, "duration_ms": 0}]}}, {"t": 50.4, "seconds": 0.0431, "mode": "ctl", "command": "[ctl] hold d+s+Mouse 423 437", "tool": "sequence", "params": {"steps": [{"keys": ["d", "s"], "buttons": ["left"], "x": 677, "y": 437, "duration_ms": 1600}, {"keys": [], "buttons": [], "x": 677, "y": 437, "duration_ms": 0}]}}, {"t": 50.6, "seconds": 0.043, "mode": "ctl", "command": "[ctl] hold d+s+Mouse 434 450", "tool": "sequence", "params": {"steps": [{"keys": ["d", "s"], "buttons": ["left"], "x": 695, "y": 450, "duration_ms": 1600}, {"keys": [], "buttons": [], "x": 695, "y": 450, "duration_ms": 0}]}}, {"t": 50.8, "seconds": 0.0419, "mode": "ctl", "command": "[ctl] hold a+w+Mouse 603 609", "tool": "sequence", "params": {"steps": [{"keys": ["a", "w"], "buttons": ["left"], "x": 965, "y": 609, "duration_ms": 1600}, {"keys": [], "buttons": [], "x": 965, "y": 609, "duration_ms": 0}]}}, {"t": 51.0, "seconds": 0.0413, "mode": "ctl", "command": "[ctl] hold Mouse 682 688", "tool": "sequence", "params": {"steps": [{"keys": [], "buttons": ["left"], "x": 1092, "y": 688, "duration_ms": 1600}, {"keys": [], "buttons": [], "x": 1092, "y": 688, "duration_ms": 0}]}}, {"t": 51.2, "seconds": 0.0403, "mode": "ctl", "command": "[ctl] hold Mouse 673 681", "tool": "sequence", "params": {"steps": [{"keys": [], "buttons": ["left"], "x": 1077, "y": 681, "duration_ms": 1600}, {"keys": [], "buttons": [], "x": 1077, "y": 681, "duration_ms": 0}]}}, {"t": 51.4, "seconds": 0.0415, "mode": "ctl", "command": "[ctl] hold Mouse 394 425", "tool": "sequence", "params": {"steps": [{"keys": [], "buttons": ["left"], "x": 631, "y": 425, "duration_ms": 1600}, {"keys": [], "buttons": [], "x": 631, "y": 425, "duration_ms": 0}]}}, {"t": 51.6, "seconds": 0.0411, "mode": "ctl", "command": "[ctl] hold Mouse 327 353", "tool": "sequence", "params": {"steps": [{"keys": [], "buttons": ["left"], "x": 523, "y": 353, "duration_ms": 1600}, {"keys": [], "buttons": [], "x": 523, "y": 353, "duration_ms": 0}]}}, {"t": 51.8, "seconds": 0.0417, "mode": "ctl", "command": "[ctl] hold a+w+Mouse 281 304", "tool": "sequence", "params": {"steps": [{"keys": ["a", "w"], "buttons": ["left"], "x": 450, "y": 304, "duration_ms": 1600}, {"keys": [], "buttons": [], "x": 450, "y": 304, "duration_ms": 0}]}}, {"t": 52.0, "seconds": 0.0405, "mode": "ctl", "command": "[ctl] hold Mouse 20 22", "tool": "sequence", "params": {"steps": [{"keys": [], "buttons": ["left"], "x": 32, "y": 22, "duration_ms": 1600}, {"keys": [], "buttons": [], "x": 32, "y": 22, "duration_ms": 0}]}}, {"t": 52.2, "seconds": 0.0415, "mode": "ctl", "command": "[ctl] hold Mouse 34 26", "tool": "sequence", "params": {"steps": [{"keys": [], "buttons": ["left"], "x": 54, "y": 26, "duration_ms": 1600}, {"keys": [], "buttons": [], "x": 54, "y": 26, "duration_ms": 0}]}}, {"t": 52.4, "seconds": 0.041, "mode": "ctl", "command": "[ctl] hold d+s+Mouse 24 28", "tool": "sequence", "params": {"steps": [{"keys": ["d", "s"], "buttons": ["left"], "x": 38, "y": 28, "duration_ms": 1600}, {"keys": [], "buttons": [], "x": 38, "y": 28, "duration_ms": 0}]}}, {"t": 52.6, "seconds": 0.0409, "mode": "ctl", "command": "[ctl] hold d+s+Mouse 25 34", "tool": "sequence", "params": {"steps": [{"keys": ["d", "s"], "buttons": ["left"], "x": 40, "y": 34, "duration_ms": 1600}, {"keys": [], "buttons": [], "x": 40, "y": 34, "duration_ms": 0}]}}, {"t": 52.8, "seconds": 0.0406, "mode": "ctl", "command": "[ctl] hold d+s+Mouse 30 42", "tool": "sequence", "params": {"steps": [{"keys": ["d", "s"], "buttons": ["left"], "x": 48, "y": 42, "duration_ms": 1600}, {"keys": [], "buttons": [], "x": 48, "y": 42, "duration_ms": 0}]}}, {"t": 53.0, "seconds": 0.041, "mode": "ctl", "command": "[ctl] hold d+s+Mouse 93 92", "tool": "sequence", "params": {"steps": [{"keys": ["d", "s"], "buttons": ["left"], "x": 149, "y": 92, "duration_ms": 1600}, {"keys": [], "buttons": [], "x": 149, "y": 92, "duration_ms": 0}]}}, {"t": 53.2, "seconds": 0.04, "mode": "ctl", "command": "[ctl] hold Mouse 93 93", "tool": "sequence", "params": {"steps": [{"keys": [], "buttons": ["left"], "x": 149, "y": 93, "duration_ms": 1600}, {"keys": [], "buttons": [], "x": 149, "y": 93, "duration_ms": 0}]}}, {"t": 53.4, "seconds": 0.0394, "mode": "ctl", "command": "[ctl] hold w+Mouse 500 500", "tool": "sequence", "params": {"steps": [{"keys": ["w"], "buttons": ["left"], "x": 800, "y": 500, "duration_ms": 1600}, {"keys": [], "buttons": [], "x": 800, "y": 500, "duration_ms": 0}]}}, {"t": 53.6, "seconds": 0.0335, "mode": "ctl", "command": "[ctl] hold d+Mouse 500 500", "tool": "sequence", "params": {"steps": [{"keys": ["d"], "buttons": ["left"], "x": 800, "y": 500, "duration_ms": 1600}, {"keys": [], "buttons": [], "x": 800, "y": 500, "duration_ms": 0}]}}, {"t": 53.8, "seconds": 0.0336, "mode": "ctl", "command": "[ctl] hold s+Mouse 500 500", "tool": "sequence", "params": {"steps": [{"keys": ["s"], "buttons": ["left"], "x": 800, "y": 500, "duration_ms": 1600}, {"keys": [], "buttons": [], "x": 800, "y": 500, "duration_ms": 0}]}}, {"t": 54.0, "seconds": 0.0336, "mode": "ctl", "command": "[ctl] hold a+Mouse 500 500", "tool": "sequence", "params": {"steps": [{"keys": ["a"], "buttons": ["left"], "x": 800, "y": 500, "duration_ms": 1600}, {"keys": [], "buttons": [], "x": 800, "y": 500, "duration_ms": 0}]}}, {"t": 54.2, "seconds": 0.0343, "mode": "ctl", "command": "[ctl] hold a+Mouse 659 502", "tool": "sequence", "params": {"steps": [{"keys": ["a"], "buttons": ["left"], "x": 1055, "y": 502, "duration_ms": 1600}, {"keys": [], "buttons": [], "x": 1055, "y": 502, "duration_ms": 0}]}}, {"t": 54.4, "seconds": 0.0343, "mode": "ctl", "command": "[ctl] hold s+Mouse 499 343", "tool": "sequence", "params": {"steps": [{"keys": ["s"], "buttons": ["left"], "x": 799, "y": 343, "duration_ms": 1600}, {"keys": [], "buttons": [], "x": 799, "y": 343, "duration_ms": 0}]}}, {"t": 54.6, "seconds": 0.0362, "mode": "ctl", "command": "[ctl] (keep) hold s+Mouse 499 343", "tool": "skip", "params": {}}, {"t": 54.8, "seconds": 0.035, "mode": "ctl", "command": "[ctl] hold d+s+Mouse 458 411", "tool": "sequence", "params": {"steps": [{"keys": ["d", "s"], "buttons": ["left"], "x": 733, "y": 411, "duration_ms": 1600}, {"keys": [], "buttons": [], "x": 733, "y": 411, "duration_ms": 0}]}}, {"t": 55.0, "seconds": 0.0352, "mode": "ctl", "command": "[ctl] hold d+s+Mouse 544 566", "tool": "sequence", "params": {"steps": [{"keys": ["d", "s"], "buttons": ["left"], "x": 871, "y": 566, "duration_ms": 1600}, {"keys": [], "buttons": [], "x": 871, "y": 566, "duration_ms": 0}]}}, {"t": 55.2, "seconds": 0.0354, "mode": "ctl", "command": "[ctl] hold a+w+Mouse 544 566", "tool": "sequence", "params": {"steps": [{"keys": ["a", "w"], "buttons": ["left"], "x": 871, "y": 566, "duration_ms": 1600}, {"keys": [], "buttons": [], "x": 871, "y": 566, "duration_ms": 0}]}}, {"t": 55.4, "seconds": 0.0399, "mode": "ctl", "command": "[ctl] hold s+Mouse 573 403", "tool": "sequence", "params": {"steps": [{"keys": ["s"], "buttons": ["left"], "x": 917, "y": 403, "duration_ms": 1600}, {"keys": [], "buttons": [], "x": 917, "y": 403, "duration_ms": 0}]}}, {"t": 55.6, "seconds": 0.041, "mode": "ctl", "command": "[ctl] hold a+s+Mouse 550 468", "tool": "sequence", "params": {"steps": [{"keys": ["a", "s"], "buttons": ["left"], "x": 880, "y": 468, "duration_ms": 1600}, {"keys": [], "buttons": [], "x": 880, "y": 468, "duration_ms": 0}]}}, {"t": 55.8, "seconds": 0.0406, "mode": "ctl", "command": "[ctl] hold s+Mouse 467 345", "tool": "sequence", "params": {"steps": [{"keys": ["s"], "buttons": ["left"], "x": 747, "y": 345, "duration_ms": 1600}, {"keys": [], "buttons": [], "x": 747, "y": 345, "duration_ms": 0}]}}, {"t": 56.0, "seconds": 0.0403, "mode": "ctl", "command": "[ctl] hold d+w+Mouse 486 612", "tool": "sequence", "params": {"steps": [{"keys": ["d", "w"], "buttons": ["left"], "x": 778, "y": 612, "duration_ms": 1600}, {"keys": [], "buttons": [], "x": 778, "y": 612, "duration_ms": 0}]}}, {"t": 56.2, "seconds": 0.0395, "mode": "ctl", "command": "[ctl] hold d+w+Mouse 414 577", "tool": "sequence", "params": {"steps": [{"keys": ["d", "w"], "buttons": ["left"], "x": 663, "y": 577, "duration_ms": 1600}, {"keys": [], "buttons": [], "x": 663, "y": 577, "duration_ms": 0}]}}, {"t": 56.4, "seconds": 0.0409, "mode": "ctl", "command": "[ctl] hold s+Mouse 467 345", "tool": "sequence", "params": {"steps": [{"keys": ["s"], "buttons": ["left"], "x": 747, "y": 345, "duration_ms": 1600}, {"keys": [], "buttons": [], "x": 747, "y": 345, "duration_ms": 0}]}}, {"t": 56.6, "seconds": 0.0408, "mode": "ctl", "command": "[ctl] hold a+Mouse 601 512", "tool": "sequence", "params": {"steps": [{"keys": ["a"], "buttons": ["left"], "x": 962, "y": 512, "duration_ms": 1600}, {"keys": [], "buttons": [], "x": 962, "y": 512, "duration_ms": 0}]}}, {"t": 56.8, "seconds": 0.0409, "mode": "ctl", "command": "[ctl] hold a+w+Mouse 610 568", "tool": "sequence", "params": {"steps": [{"keys": ["a", "w"], "buttons": ["left"], "x": 976, "y": 568, "duration_ms": 1600}, {"keys": [], "buttons": [], "x": 976, "y": 568, "duration_ms": 0}]}}, {"t": 57.0, "seconds": 0.0407, "mode": "ctl", "command": "[ctl] hold a+Mouse 640 518", "tool": "sequence", "params": {"steps": [{"keys": ["a"], "buttons": ["left"], "x": 1024, "y": 518, "duration_ms": 1600}, {"keys": [], "buttons": [], "x": 1024, "y": 518, "duration_ms": 0}]}}, {"t": 57.2, "seconds": 0.0408, "mode": "ctl", "command": "[ctl] hold a+Mouse 100 694", "tool": "sequence", "params": {"steps": [{"keys": ["a"], "buttons": ["left"], "x": 160, "y": 694, "duration_ms": 1600}, {"keys": [], "buttons": [], "x": 160, "y": 694, "duration_ms": 0}]}}, {"t": 57.4, "seconds": 0.0401, "mode": "ctl", "command": "[ctl] hold a+s+Mouse 120 636", "tool": "sequence", "params": {"steps": [{"keys": ["a", "s"], "buttons": ["left"], "x": 192, "y": 636, "duration_ms": 1600}, {"keys": [], "buttons": [], "x": 192, "y": 636, "duration_ms": 0}]}}, {"t": 57.6, "seconds": 0.0397, "mode": "ctl", "command": "[ctl] hold d+s+Mouse 22 643", "tool": "sequence", "params": {"steps": [{"keys": ["d", "s"], "buttons": ["left"], "x": 35, "y": 643, "duration_ms": 1600}, {"keys": [], "buttons": [], "x": 35, "y": 643, "duration_ms": 0}]}}, {"t": 57.8, "seconds": 0.0389, "mode": "ctl", "command": "[ctl] hold a+Mouse 172 749", "tool": "sequence", "params": {"steps": [{"keys": ["a"], "buttons": ["left"], "x": 275, "y": 749, "duration_ms": 1600}, {"keys": [], "buttons": [], "x": 275, "y": 749, "duration_ms": 0}]}}, {"t": 58.0, "seconds": 0.0383, "mode": "ctl", "command": "[ctl] hold d+Mouse 183 617", "tool": "sequence", "params": {"steps": [{"keys": ["d"], "buttons": ["left"], "x": 293, "y": 617, "duration_ms": 1600}, {"keys": [], "buttons": [], "x": 293, "y": 617, "duration_ms": 0}]}}, {"t": 58.2, "seconds": 0.0386, "mode": "ctl", "command": "[ctl] hold d+w+Mouse 8 740", "tool": "sequence", "params": {"steps": [{"keys": ["d", "w"], "buttons": ["left"], "x": 13, "y": 740, "duration_ms": 1600}, {"keys": [], "buttons": [], "x": 13, "y": 740, "duration_ms": 0}]}}, {"t": 58.4, "seconds": 0.0383, "mode": "ctl", "command": "[ctl] hold a+Mouse 113 661", "tool": "sequence", "params": {"steps": [{"keys": ["a"], "buttons": ["left"], "x": 181, "y": 661, "duration_ms": 1600}, {"keys": [], "buttons": [], "x": 181, "y": 661, "duration_ms": 0}]}}, {"t": 58.6, "seconds": 0.0378, "mode": "ctl", "command": "[ctl] hold s+Mouse 115 653", "tool": "sequence", "params": {"steps": [{"keys": ["s"], "buttons": ["left"], "x": 184, "y": 653, "duration_ms": 1600}, {"keys": [], "buttons": [], "x": 184, "y": 653, "duration_ms": 0}]}}, {"t": 58.8, "seconds": 0.0353, "mode": "ctl", "command": "[ctl] hold w+Mouse 500 500", "tool": "sequence", "params": {"steps": [{"keys": ["w"], "buttons": ["left"], "x": 800, "y": 500, "duration_ms": 1600}, {"keys": [], "buttons": [], "x": 800, "y": 500, "duration_ms": 0}]}}, {"t": 59.0, "seconds": 0.037, "mode": "ctl", "command": "[ctl] hold d+Mouse 500 500", "tool": "sequence", "params": {"steps": [{"keys": ["d"], "buttons": ["left"], "x": 800, "y": 500, "duration_ms": 1600}, {"keys": [], "buttons": [], "x": 800, "y": 500, "duration_ms": 0}]}}, {"t": 59.2, "seconds": 0.0371, "mode": "ctl", "command": "[ctl] hold s+Mouse 500 500", "tool": "sequence", "params": {"steps": [{"keys": ["s"], "buttons": ["left"], "x": 800, "y": 500, "duration_ms": 1600}, {"keys": [], "buttons": [], "x": 800, "y": 500, "duration_ms": 0}]}}, {"t": 59.4, "seconds": 0.0366, "mode": "ctl", "command": "[ctl] hold a+Mouse 500 500", "tool": "sequence", "params": {"steps": [{"keys": ["a"], "buttons": ["left"], "x": 800, "y": 500, "duration_ms": 1600}, {"keys": [], "buttons": [], "x": 800, "y": 500, "duration_ms": 0}]}}, {"t": 59.6, "seconds": 0.0383, "mode": "ctl", "command": "[ctl] hold s+Mouse 487 462", "tool": "sequence", "params": {"steps": [{"keys": ["s"], "buttons": ["left"], "x": 779, "y": 462, "duration_ms": 1600}, {"keys": [], "buttons": [], "x": 779, "y": 462, "duration_ms": 0}]}}, {"t": 59.8, "seconds": 0.0407, "mode": "ctl", "command": "[ctl] hold s+Mouse 396 436", "tool": "sequence", "params": {"steps": [{"keys": ["s"], "buttons": ["left"], "x": 634, "y": 436, "duration_ms": 1600}, {"keys": [], "buttons": [], "x": 634, "y": 436, "duration_ms": 0}]}}, {"t": 60.0, "seconds": 0.0418, "mode": "ctl", "command": "[ctl] hold s+Mouse 560 401", "tool": "sequence", "params": {"steps": [{"keys": ["s"], "buttons": ["left"], "x": 896, "y": 401, "duration_ms": 1600}, {"keys": [], "buttons": [], "x": 896, "y": 401, "duration_ms": 0}]}}, {"t": 60.2, "seconds": 0.0399, "mode": "ctl", "command": "[ctl] hold d+Mouse 458 552", "tool": "sequence", "params": {"steps": [{"keys": ["d"], "buttons": ["left"], "x": 733, "y": 552, "duration_ms": 1600}, {"keys": [], "buttons": [], "x": 733, "y": 552, "duration_ms": 0}]}}, {"t": 60.4, "seconds": 0.0399, "mode": "ctl", "command": "[ctl] hold d+s+Mouse 455 508", "tool": "sequence", "params": {"steps": [{"keys": ["d", "s"], "buttons": ["left"], "x": 728, "y": 508, "duration_ms": 1600}, {"keys": [], "buttons": [], "x": 728, "y": 508, "duration_ms": 0}]}}, {"t": 60.6, "seconds": 0.0409, "mode": "ctl", "command": "[ctl] hold d+s+Mouse 453 431", "tool": "sequence", "params": {"steps": [{"keys": ["d", "s"], "buttons": ["left"], "x": 725, "y": 431, "duration_ms": 1600}, {"keys": [], "buttons": [], "x": 725, "y": 431, "duration_ms": 0}]}}, {"t": 60.8, "seconds": 0.0414, "mode": "ctl", "command": "[ctl] hold w+Mouse 567 538", "tool": "sequence", "params": {"steps": [{"keys": ["w"], "buttons": ["left"], "x": 908, "y": 538, "duration_ms": 1600}, {"keys": [], "buttons": [], "x": 908, "y": 538, "duration_ms": 0}]}}, {"t": 61.0, "seconds": 0.0407, "mode": "ctl", "command": "[ctl] hold a+Mouse 544 471", "tool": "sequence", "params": {"steps": [{"keys": ["a"], "buttons": ["left"], "x": 871, "y": 471, "duration_ms": 1600}, {"keys": [], "buttons": [], "x": 871, "y": 471, "duration_ms": 0}]}}, {"t": 61.2, "seconds": 0.0405, "mode": "ctl", "command": "[ctl] (keep) hold a+Mouse 544 471", "tool": "skip", "params": {}}, {"t": 61.4, "seconds": 0.0344, "mode": "ctl", "command": "[ctl] hold s+Mouse 422 402", "tool": "sequence", "params": {"steps": [{"keys": ["s"], "buttons": ["left"], "x": 675, "y": 402, "duration_ms": 1600}, {"keys": [], "buttons": [], "x": 675, "y": 402, "duration_ms": 0}]}}, {"t": 61.6, "seconds": 0.04, "mode": "ctl", "command": "[ctl] hold w+Mouse 489 544", "tool": "sequence", "params": {"steps": [{"keys": ["w"], "buttons": ["left"], "x": 783, "y": 544, "duration_ms": 1600}, {"keys": [], "buttons": [], "x": 783, "y": 544, "duration_ms": 0}]}}, {"t": 61.8, "seconds": 0.0395, "mode": "ctl", "command": "[ctl] hold a+s+Mouse 553 469", "tool": "sequence", "params": {"steps": [{"keys": ["a", "s"], "buttons": ["left"], "x": 885, "y": 469, "duration_ms": 1600}, {"keys": [], "buttons": [], "x": 885, "y": 469, "duration_ms": 0}]}}, {"t": 62.0, "seconds": 0.04, "mode": "ctl", "command": "[ctl] hold d+Mouse 425 525", "tool": "sequence", "params": {"steps": [{"keys": ["d"], "buttons": ["left"], "x": 680, "y": 525, "duration_ms": 1600}, {"keys": [], "buttons": [], "x": 680, "y": 525, "duration_ms": 0}]}}, {"t": 62.2, "seconds": 0.0402, "mode": "ctl", "command": "[ctl] hold d+Mouse 607 447", "tool": "sequence", "params": {"steps": [{"keys": ["d"], "buttons": ["left"], "x": 972, "y": 447, "duration_ms": 1600}, {"keys": [], "buttons": [], "x": 972, "y": 447, "duration_ms": 0}]}}, {"t": 62.4, "seconds": 0.0354, "mode": "ctl", "command": "[ctl] hold a+s+Mouse 547 473", "tool": "sequence", "params": {"steps": [{"keys": ["a", "s"], "buttons": ["left"], "x": 876, "y": 473, "duration_ms": 1600}, {"keys": [], "buttons": [], "x": 876, "y": 473, "duration_ms": 0}]}}, {"t": 62.6, "seconds": 0.0352, "mode": "ctl", "command": "[ctl] hold a+s+Mouse 538 473", "tool": "sequence", "params": {"steps": [{"keys": ["a", "s"], "buttons": ["left"], "x": 861, "y": 473, "duration_ms": 1600}, {"keys": [], "buttons": [], "x": 861, "y": 473, "duration_ms": 0}]}}, {"t": 62.8, "seconds": 0.0344, "mode": "ctl", "command": "[ctl] hold a+s+Mouse 538 480", "tool": "sequence", "params": {"steps": [{"keys": ["a", "s"], "buttons": ["left"], "x": 861, "y": 480, "duration_ms": 1600}, {"keys": [], "buttons": [], "x": 861, "y": 480, "duration_ms": 0}]}}, {"t": 63.0, "seconds": 0.0345, "mode": "ctl", "command": "[ctl] hold d+w+Mouse 437 557", "tool": "sequence", "params": {"steps": [{"keys": ["d", "w"], "buttons": ["left"], "x": 699, "y": 557, "duration_ms": 1600}, {"keys": [], "buttons": [], "x": 699, "y": 557, "duration_ms": 0}]}}, {"t": 63.2, "seconds": 0.035, "mode": "ctl", "command": "[ctl] hold w+Mouse 388 541", "tool": "sequence", "params": {"steps": [{"keys": ["w"], "buttons": ["left"], "x": 621, "y": 541, "duration_ms": 1600}, {"keys": [], "buttons": [], "x": 621, "y": 541, "duration_ms": 0}]}}, {"t": 63.4, "seconds": 0.0351, "mode": "ctl", "command": "[ctl] hold a+w+Mouse 456 538", "tool": "sequence", "params": {"steps": [{"keys": ["a", "w"], "buttons": ["left"], "x": 730, "y": 538, "duration_ms": 1600}, {"keys": [], "buttons": [], "x": 730, "y": 538, "duration_ms": 0}]}}, {"t": 63.6, "seconds": 0.0361, "mode": "ctl", "command": "[ctl] hold d+w+Mouse 438 560", "tool": "sequence", "params": {"steps": [{"keys": ["d", "w"], "buttons": ["left"], "x": 701, "y": 560, "duration_ms": 1600}, {"keys": [], "buttons": [], "x": 701, "y": 560, "duration_ms": 0}]}}, {"t": 63.8, "seconds": 0.0348, "mode": "ctl", "command": "[ctl] hold d+w+Mouse 467 539", "tool": "sequence", "params": {"steps": [{"keys": ["d", "w"], "buttons": ["left"], "x": 747, "y": 539, "duration_ms": 1600}, {"keys": [], "buttons": [], "x": 747, "y": 539, "duration_ms": 0}]}}, {"t": 64.0, "seconds": 0.0355, "mode": "ctl", "command": "[ctl] hold d+w+Mouse 442 561", "tool": "sequence", "params": {"steps": [{"keys": ["d", "w"], "buttons": ["left"], "x": 707, "y": 561, "duration_ms": 1600}, {"keys": [], "buttons": [], "x": 707, "y": 561, "duration_ms": 0}]}}, {"t": 64.2, "seconds": 0.041, "mode": "ctl", "command": "[ctl] hold d+w+Mouse 448 562", "tool": "sequence", "params": {"steps": [{"keys": ["d", "w"], "buttons": ["left"], "x": 717, "y": 562, "duration_ms": 1600}, {"keys": [], "buttons": [], "x": 717, "y": 562, "duration_ms": 0}]}}, {"t": 64.4, "seconds": 0.0404, "mode": "ctl", "command": "[ctl] hold d+Mouse 352 498", "tool": "sequence", "params": {"steps": [{"keys": ["d"], "buttons": ["left"], "x": 563, "y": 498, "duration_ms": 1600}, {"keys": [], "buttons": [], "x": 563, "y": 498, "duration_ms": 0}]}}, {"t": 64.6, "seconds": 0.041, "mode": "ctl", "command": "[ctl] hold d+Mouse 411 488", "tool": "sequence", "params": {"steps": [{"keys": ["d"], "buttons": ["left"], "x": 658, "y": 488, "duration_ms": 1600}, {"keys": [], "buttons": [], "x": 658, "y": 488, "duration_ms": 0}]}}, {"t": 64.8, "seconds": 0.0407, "mode": "ctl", "command": "[ctl] hold d+w+Mouse 469 577", "tool": "sequence", "params": {"steps": [{"keys": ["d", "w"], "buttons": ["left"], "x": 751, "y": 577, "duration_ms": 1600}, {"keys": [], "buttons": [], "x": 751, "y": 577, "duration_ms": 0}]}}, {"t": 65.0, "seconds": 0.0392, "mode": "ctl", "command": "[ctl] hold w+Mouse 481 564", "tool": "sequence", "params": {"steps": [{"keys": ["w"], "buttons": ["left"], "x": 770, "y": 564, "duration_ms": 1600}, {"keys": [], "buttons": [], "x": 770, "y": 564, "duration_ms": 0}]}}, {"t": 65.2, "seconds": 0.0399, "mode": "ctl", "command": "[ctl] hold d+w+Mouse 458 576", "tool": "sequence", "params": {"steps": [{"keys": ["d", "w"], "buttons": ["left"], "x": 733, "y": 576, "duration_ms": 1600}, {"keys": [], "buttons": [], "x": 733, "y": 576, "duration_ms": 0}]}}, {"t": 65.4, "seconds": 0.0415, "mode": "ctl", "command": "[ctl] hold d+Mouse 465 574", "tool": "sequence", "params": {"steps": [{"keys": ["d"], "buttons": ["left"], "x": 744, "y": 574, "duration_ms": 1600}, {"keys": [], "buttons": [], "x": 744, "y": 574, "duration_ms": 0}]}}, {"t": 65.6, "seconds": 0.0414, "mode": "ctl", "command": "[ctl] hold d+Mouse 463 568", "tool": "sequence", "params": {"steps": [{"keys": ["d"], "buttons": ["left"], "x": 741, "y": 568, "duration_ms": 1600}, {"keys": [], "buttons": [], "x": 741, "y": 568, "duration_ms": 0}]}}, {"t": 65.8, "seconds": 0.0425, "mode": "ctl", "command": "[ctl] hold d+w+Mouse 463 574", "tool": "sequence", "params": {"steps": [{"keys": ["d", "w"], "buttons": ["left"], "x": 741, "y": 574, "duration_ms": 1600}, {"keys": [], "buttons": [], "x": 741, "y": 574, "duration_ms": 0}]}}, {"t": 66.0, "seconds": 0.0406, "mode": "ctl", "command": "[ctl] hold d+w+Mouse 468 562", "tool": "sequence", "params": {"steps": [{"keys": ["d", "w"], "buttons": ["left"], "x": 749, "y": 562, "duration_ms": 1600}, {"keys": [], "buttons": [], "x": 749, "y": 562, "duration_ms": 0}]}}, {"t": 66.2, "seconds": 0.0416, "mode": "ctl", "command": "[ctl] hold d+w+Mouse 462 553", "tool": "sequence", "params": {"steps": [{"keys": ["d", "w"], "buttons": ["left"], "x": 739, "y": 553, "duration_ms": 1600}, {"keys": [], "buttons": [], "x": 739, "y": 553, "duration_ms": 0}]}}, {"t": 66.4, "seconds": 0.0413, "mode": "ctl", "command": "[ctl] hold Mouse 479 680", "tool": "sequence", "params": {"steps": [{"keys": [], "buttons": ["left"], "x": 767, "y": 680, "duration_ms": 1600}, {"keys": [], "buttons": [], "x": 767, "y": 680, "duration_ms": 0}]}}, {"t": 66.6, "seconds": 0.042, "mode": "ctl", "command": "[ctl] hold Mouse 499 680", "tool": "sequence", "params": {"steps": [{"keys": [], "buttons": ["left"], "x": 799, "y": 680, "duration_ms": 1600}, {"keys": [], "buttons": [], "x": 799, "y": 680, "duration_ms": 0}]}}, {"t": 66.8, "seconds": 0.0347, "mode": "ctl", "command": "[ctl] hold d+w+Mouse 461 553", "tool": "sequence", "params": {"steps": [{"keys": ["d", "w"], "buttons": ["left"], "x": 738, "y": 553, "duration_ms": 1600}, {"keys": [], "buttons": [], "x": 738, "y": 553, "duration_ms": 0}]}}, {"t": 67.0, "seconds": 0.0552, "mode": "ctl", "command": "[ctl] hold Mouse 478 800", "tool": "sequence", "params": {"steps": [{"keys": [], "buttons": ["left"], "x": 765, "y": 800, "duration_ms": 1600}, {"keys": [], "buttons": [], "x": 765, "y": 800, "duration_ms": 0}]}}, {"t": 67.2, "seconds": 0.0397, "mode": "ctl", "command": "[ctl] hold d+w+Mouse 464 571", "tool": "sequence", "params": {"steps": [{"keys": ["d", "w"], "buttons": ["left"], "x": 743, "y": 571, "duration_ms": 1600}, {"keys": [], "buttons": [], "x": 743, "y": 571, "duration_ms": 0}]}}, {"t": 67.4, "seconds": 0.0423, "mode": "ctl", "command": "[ctl] hold d+w+Mouse 462 555", "tool": "sequence", "params": {"steps": [{"keys": ["d", "w"], "buttons": ["left"], "x": 739, "y": 555, "duration_ms": 1600}, {"keys": [], "buttons": [], "x": 739, "y": 555, "duration_ms": 0}]}}, {"t": 67.6, "seconds": 0.0402, "mode": "ctl", "command": "[ctl] hold s+Mouse 470 596", "tool": "sequence", "params": {"steps": [{"keys": ["s"], "buttons": ["left"], "x": 752, "y": 596, "duration_ms": 1600}, {"keys": [], "buttons": [], "x": 752, "y": 596, "duration_ms": 0}]}}, {"t": 67.8, "seconds": 0.0397, "mode": "ctl", "command": "[ctl] hold s+Mouse 463 567", "tool": "sequence", "params": {"steps": [{"keys": ["s"], "buttons": ["left"], "x": 741, "y": 567, "duration_ms": 1600}, {"keys": [], "buttons": [], "x": 741, "y": 567, "duration_ms": 0}]}}, {"t": 68.0, "seconds": 0.0394, "mode": "ctl", "command": "[ctl] hold d+w+Mouse 656 180", "tool": "sequence", "params": {"steps": [{"keys": ["d", "w"], "buttons": ["left"], "x": 1050, "y": 180, "duration_ms": 1600}, {"keys": [], "buttons": [], "x": 1050, "y": 180, "duration_ms": 0}]}}, {"t": 68.2, "seconds": 0.0404, "mode": "ctl", "command": "[ctl] hold d+w+Mouse 678 180", "tool": "sequence", "params": {"steps": [{"keys": ["d", "w"], "buttons": ["left"], "x": 1085, "y": 180, "duration_ms": 1600}, {"keys": [], "buttons": [], "x": 1085, "y": 180, "duration_ms": 0}]}}, {"t": 68.4, "seconds": 0.0401, "mode": "ctl", "command": "[ctl] hold d+w+Mouse 683 188", "tool": "sequence", "params": {"steps": [{"keys": ["d", "w"], "buttons": ["left"], "x": 1093, "y": 188, "duration_ms": 1600}, {"keys": [], "buttons": [], "x": 1093, "y": 188, "duration_ms": 0}]}}, {"t": 68.6, "seconds": 0.0402, "mode": "ctl", "command": "[ctl] hold s+Mouse 622 314", "tool": "sequence", "params": {"steps": [{"keys": ["s"], "buttons": ["left"], "x": 996, "y": 314, "duration_ms": 1600}, {"keys": [], "buttons": [], "x": 996, "y": 314, "duration_ms": 0}]}}, {"t": 68.8, "seconds": 0.0396, "mode": "ctl", "command": "[ctl] hold s+Mouse 691 177", "tool": "sequence", "params": {"steps": [{"keys": ["s"], "buttons": ["left"], "x": 1106, "y": 177, "duration_ms": 1600}, {"keys": [], "buttons": [], "x": 1106, "y": 177, "duration_ms": 0}]}}, {"t": 69.0, "seconds": 0.0405, "mode": "ctl", "command": "[ctl] hold s+Mouse 622 213", "tool": "sequence", "params": {"steps": [{"keys": ["s"], "buttons": ["left"], "x": 996, "y": 213, "duration_ms": 1600}, {"keys": [], "buttons": [], "x": 996, "y": 213, "duration_ms": 0}]}}, {"t": 69.2, "seconds": 0.0403, "mode": "ctl", "command": "[ctl] hold d+Mouse 753 142", "tool": "sequence", "params": {"steps": [{"keys": ["d"], "buttons": ["left"], "x": 1205, "y": 142, "duration_ms": 1600}, {"keys": [], "buttons": [], "x": 1205, "y": 142, "duration_ms": 0}]}}, {"t": 69.4, "seconds": 0.0399, "mode": "ctl", "command": "[ctl] hold d+s+Mouse 822 204", "tool": "sequence", "params": {"steps": [{"keys": ["d", "s"], "buttons": ["left"], "x": 1316, "y": 204, "duration_ms": 1600}, {"keys": [], "buttons": [], "x": 1316, "y": 204, "duration_ms": 0}]}}, {"t": 69.6, "seconds": 0.0405, "mode": "ctl", "command": "[ctl] hold d+s+Mouse 816 204", "tool": "sequence", "params": {"steps": [{"keys": ["d", "s"], "buttons": ["left"], "x": 1306, "y": 204, "duration_ms": 1600}, {"keys": [], "buttons": [], "x": 1306, "y": 204, "duration_ms": 0}]}}, {"t": 69.8, "seconds": 0.0429, "mode": "ctl", "command": "[ctl] hold s+Mouse 869 240", "tool": "sequence", "params": {"steps": [{"keys": ["s"], "buttons": ["left"], "x": 1391, "y": 240, "duration_ms": 1600}, {"keys": [], "buttons": [], "x": 1391, "y": 240, "duration_ms": 0}]}}, {"t": 70.0, "seconds": 0.0396, "mode": "ctl", "command": "[ctl] hold w+Mouse 500 500", "tool": "sequence", "params": {"steps": [{"keys": ["w"], "buttons": ["left"], "x": 800, "y": 500, "duration_ms": 1600}, {"keys": [], "buttons": [], "x": 800, "y": 500, "duration_ms": 0}]}}, {"t": 70.2, "seconds": 0.0336, "mode": "ctl", "command": "[ctl] hold d+Mouse 500 500", "tool": "sequence", "params": {"steps": [{"keys": ["d"], "buttons": ["left"], "x": 800, "y": 500, "duration_ms": 1600}, {"keys": [], "buttons": [], "x": 800, "y": 500, "duration_ms": 0}]}}, {"t": 70.4, "seconds": 0.0334, "mode": "ctl", "command": "[ctl] hold s+Mouse 500 500", "tool": "sequence", "params": {"steps": [{"keys": ["s"], "buttons": ["left"], "x": 800, "y": 500, "duration_ms": 1600}, {"keys": [], "buttons": [], "x": 800, "y": 500, "duration_ms": 0}]}}, {"t": 70.6, "seconds": 0.0337, "mode": "ctl", "command": "[ctl] hold a+Mouse 500 500", "tool": "sequence", "params": {"steps": [{"keys": ["a"], "buttons": ["left"], "x": 800, "y": 500, "duration_ms": 1600}, {"keys": [], "buttons": [], "x": 800, "y": 500, "duration_ms": 0}]}}, {"t": 70.8, "seconds": 0.0342, "mode": "ctl", "command": "[ctl] hold Mouse 409 727", "tool": "sequence", "params": {"steps": [{"keys": [], "buttons": ["left"], "x": 655, "y": 727, "duration_ms": 1600}, {"keys": [], "buttons": [], "x": 655, "y": 727, "duration_ms": 0}]}}, {"t": 71.0, "seconds": 0.035, "mode": "ctl", "command": "[ctl] hold Mouse 7 377", "tool": "sequence", "params": {"steps": [{"keys": [], "buttons": ["left"], "x": 11, "y": 377, "duration_ms": 1600}, {"keys": [], "buttons": [], "x": 11, "y": 377, "duration_ms": 0}]}}, {"t": 71.2, "seconds": 0.0341, "mode": "ctl", "command": "[ctl] hold Mouse 883 563", "tool": "sequence", "params": {"steps": [{"keys": [], "buttons": ["left"], "x": 1413, "y": 563, "duration_ms": 1600}, {"keys": [], "buttons": [], "x": 1413, "y": 563, "duration_ms": 0}]}}, {"t": 71.4, "seconds": 0.0347, "mode": "ctl", "command": "[ctl] hold Mouse 882 569", "tool": "sequence", "params": {"steps": [{"keys": [], "buttons": ["left"], "x": 1412, "y": 569, "duration_ms": 1600}, {"keys": [], "buttons": [], "x": 1412, "y": 569, "duration_ms": 0}]}}, {"t": 71.6, "seconds": 0.0345, "mode": "ctl", "command": "[ctl] hold Mouse 875 568", "tool": "sequence", "params": {"steps": [{"keys": [], "buttons": ["left"], "x": 1401, "y": 568, "duration_ms": 1600}, {"keys": [], "buttons": [], "x": 1401, "y": 568, "duration_ms": 0}]}}, {"t": 71.8, "seconds": 0.0356, "mode": "ctl", "command": "[ctl] hold Mouse 864 569", "tool": "sequence", "params": {"steps": [{"keys": [], "buttons": ["left"], "x": 1383, "y": 569, "duration_ms": 1600}, {"keys": [], "buttons": [], "x": 1383, "y": 569, "duration_ms": 0}]}}], "coach": [{"t": 44.6, "text": "SCREEN: Title/menu screen for Asteroid Capitalist with story text and a PLAY button.\nSCORE: ?\nLEARNED: Game is a top-down space shooter: WASD/arrows move, mouse aims, hold left mouse to fire. Score is dollars from kills. Menu returns after death; click Play to restart.\nREFLECT: none\nPLAN: Click Play, then continuously move to dodge hazards while aiming/firing at the nearest moving enemy blob.\nMODE: live\nACT: click 433 658\nCODE:\n```python\ndef control(s):\n    if not s.mem.get('started'):\n        s.mem['started'] = True\n        return 'click 433 658'\n    p = s.me()\n    if not p:\n        if not s.mem.get('probe'):\n            s.mem['probe'] = 1\n            return 'hold w+Mouse 500 500'\n        elif s.mem['probe'] == 1:\n            s.mem['probe'] = 2\n            return 'hold d+Mouse 500 500'\n        elif s.mem['probe'] == 2:\n            s.mem['probe'] = 3\n            return 'hold s+Mouse 500 500'\n        elif s.mem['probe'] == 3:\n            s.mem['probe'] = 4\n            return 'hold a+Mouse 500 500'\n        p = (500, 500)\n    else:\n        s.mem['probe'] = 0\n    foes = [b for b in s.moving() if s.dist(b, p) > 35 and b[2] < 80 and b[3] < 80]\n    if not foes:\n        foes = [b for b in s.color('red') + s.color('orange') + s.color('yellow') if s.dist(b, p) > 35]\n    if foes:\n        f = s.nearest(foes, p[0], p[1])\n        ix, iy = s.lead(f, p)\n        mv = s.dodge(foes, p)\n        return f'hold {mv}+Mouse {ix} {iy}' if mv else f'hold Mouse {ix} {iy}'\n    mv = s.dodge([], p)\n    return f'hold {mv}+Mouse 500 500' if mv else 'hold Mouse 500 500'\n```"}, {"t": 67.0, "text": "SCREEN: In-game space shooter. Player ship near top center, red enemy ships, asteroids, green bullets/projectiles, HUD money and lives.\nSCORE: $630\nLEARNED: Game started. Red ships are enemies, asteroids are hazards, green projectiles are likely enemy fire. Player is small white ship; s.me() may not identify without movement. Need keep firing at nearest red enemy while dodging asteroids and bullets.\nREFLECT: none\nPLAN: Replace controller with a shooter controller: estimate player from small white moving blob if needed, target nearest red enemy, dodge red/orange/green hazards, keep firing continuously.\nMODE: live\nACT: move 500 500\nCODE:\n```python\ndef control(s):\n    p = s.me()\n    if not p:\n        whites = [b for b in s.color('white') if b[1] > 60 and 12 < b[2] < 55 and 12 < b[3] < 65 and not b[6]]\n        if whites:\n            p = min(whites, key=lambda b: s.dist(b, (500, 500)))\n        else:\n            p = s.mem.get('p', (500, 500))\n    s.mem['p'] = p\n    reds = s.color('red')\n    ast = s.color('orange') + s.color('gray') + s.color('blue')\n    bullets = s.color('green')\n    foes = [b for b in reds if s.dist(b, p) > 25]\n    haz = reds + ast + bullets\n    if p[0] < 70 or p[0] > 930 or p[1] < 70 or p[1] > 830:\n        mv = s.steer(p, (500, 500))\n    else:\n        mv = s.dodge(haz, p, 170)\n    if foes:\n        f = s.nearest(foes, p[0], p[1])\n        ix, iy = s.lead(f, p)\n        return f'hold {mv}+Mouse {ix} {iy}' if mv else f'hold Mouse {ix} {iy}'\n    return f'hold {mv}+Mouse 500 500' if mv else 'hold Mouse 500 500'\n```"}], "events": ["start 44.6s (trial ok: ['click 433 658', 'hold w+Mouse 500 500', 'hold d+Mouse 500 500']):\ndef control(s):\n    if not s.mem.get('started'):\n        s.mem['started'] = True\n        return 'click 433 658'\n    p = s.me()\n    if not p:\n        if not s.mem.get('probe'):\n            s.mem['probe'] = 1\n            return 'hold w+Mouse 500 500'\n        elif s.mem['probe'] == 1:\n            s.mem['probe'] = 2\n            return 'hold d+Mouse 500 500'\n        elif s.mem['probe'] == 2:\n            s.mem['probe'] = 3\n            return 'hold s+Mouse 500 500'\n        elif s.mem['probe'] == 3:\n            s.mem['probe'] = 4\n            return 'hold a+Mouse 500 500'\n        p = (500, 500)\n    else:\n        s.mem['probe'] = 0\n    foes = [b for b in s.moving() if s.dist(b, p) > 35 and b[2] < 80 and b[3] < 80]\n    if not foes:\n        foes = [b for b in s.color('red') + s.color('orange') + s.color('yellow') if s.dist(b, p) > 35]\n    if foes:\n        f = s.nearest(foes, p[0], p[1])\n        ix, iy = s.lead(f, p)\n        mv = s.dodge(foes, p)\n        return f'hold {mv}+Mouse {ix} {iy}' if mv else f'hold Mouse {ix} {iy}'\n    mv = s.dodge([], p)\n    return f'hold {mv}+Mouse 500 500' if mv else 'hold Mouse 500 500'", "trial-reject 67.0s: IndexError: tuple index out of range\ndef control(s):\n    p = s.me()\n    if not p:\n        whites = [b for b in s.color('white') if b[1] > 60 and 12 < b[2] < 55 and 12 < b[3] < 65 and not b[6]]\n        if whites:\n            p = min(whites, key=lambda b: s.dist(b, (500, 500)))\n        else:\n            p = s.mem.get('p', (500, 500))\n    s.mem['p'] = p\n    reds = s.color('red')\n    ast = s.color('orange') + s.color('gray') + s.color('blue')\n    bullets = s.color('green')\n    foes = [b for b in reds if s.dist(b, p) > 25]\n    haz = reds + ast + bullets\n    if p[0] < 70 or p[0] > 930 or p[1] < 70 or p[1] > 830:\n        mv = s.steer(p, (500, 500))\n    else:\n        mv = s.dodge(haz, p, 170)\n    if foes:\n        f = s.nearest(foes, p[0], p[1])\n        ix, iy = s.lead(f, p)\n        return f'hold {mv}+Mouse {ix} {iy}' if mv else f'hold Mouse {ix} {iy}'\n    return f'hold {mv}+Mouse 500 500' if mv else 'hold Mouse 500 500'"], "reflections": [], "server": {"calls": 2, "fallbacks": 2, "think_chars": 19255, "seconds": 66.26263809204102, "prompt_tokens": 16142, "cached_tokens": 0, "trims": 0, "errors": 0, "think_in_content": 0}}
```


## [Output] notebook47bfca4f36.log  (11744 bytes)

```
[{"stream_name":"stderr","time":4.389608563,"data":"0.00s - Debugger warning: It seems that frozen modules are being used, which may\n"}
,{"stream_name":"stderr","time":4.389640043,"data":"0.00s - make the debugger miss breakpoints. Please pass -Xfrozen_modules=off\n"}
,{"stream_name":"stderr","time":4.389642083,"data":"0.00s - to python to disable frozen modules.\n"}
,{"stream_name":"stderr","time":4.389643203,"data":"0.00s - Note: Debugging will proceed. Set PYDEVD_DISABLE_FILE_VALIDATION=1 to disable this validation.\n"}
,{"stream_name":"stderr","time":4.683901201,"data":"0.00s - Debugger warning: It seems that frozen modules are being used, which may\n"}
,{"stream_name":"stderr","time":4.683919081,"data":"0.00s - make the debugger miss breakpoints. Please pass -Xfrozen_modules=off\n"}
,{"stream_name":"stderr","time":4.683920681,"data":"0.00s - to python to disable frozen modules.\n"}
,{"stream_name":"stderr","time":4.683921751,"data":"0.00s - Note: Debugging will proceed. Set PYDEVD_DISABLE_FILE_VALIDATION=1 to disable this validation.\n"}
,{"stream_name":"stdout","time":7.357472849,"data":"rerun=False\n"}
,{"stream_name":"stdout","time":7.357493399,"data":"wheelhouse=/kaggle/input/pennyroyal-v253\n"}
,{"stream_name":"stdout","time":7.357495169,"data":"flash=/kaggle/input/models/dfranzen/intel-qwen3.8-flash-next-w4a16-autoround/transformers/default/1\n"}
,{"stream_name":"stdout","time":7.357496239,"data":"draft=/kaggle/input/models/dfranzen/albucino-qwen3-8-flash-next-drafter/transformers/default/1\n"}
,{"stream_name":"stdout","time":9.824441801,"data":"common setup done at 4s\n"}
,{"stream_name":"stdout","time":10.036670849,"data":"server interpreter: /usr/bin/python3.12 (3, 12, True)\n"}
,{"stream_name":"stdout","time":10.036689539,"data":"Precaching: Started...\n"}
,{"stream_name":"stdout","time":13.296951694,"data":"Precaching: loaded 211 files (6.70 GB) in 3.12 seconds.\n"}
,{"stream_name":"stdout","time":13.296969084,"data":"\n"}
,{"stream_name":"stdout","time":13.296970694,"data":"=== extracting prebuilt SGLang + SM120 cache from /kaggle/input/gga-sglang-cache-builder/sgl-intel-prebuilt.tar ===\n"}
,{"stream_name":"stdout","time":44.719029773,"data":"=== extracted in 31.4s ===\n"}
,{"stream_name":"stdout","time":44.719051303,"data":"Matching offline bundle already installed at /tmp/sgl-intel/venv\n"}
,{"stream_name":"stdout","time":44.719053263,"data":"$ /tmp/sgl-intel/venv/lib/python3.12/site-packages/nvidia/cu13/bin/nvcc --version\n"}
,{"stream_name":"stdout","time":44.719054603000004,"data":"nvcc: NVIDIA (R) Cuda compiler driver\n"}
,{"stream_name":"stdout","time":44.719055713,"data":"Copyright (c) 2005-2025 NVIDIA Corporation\n"}
,{"stream_name":"stdout","time":44.719056663,"data":"Built on Wed_Aug_20_01:58:59_PM_PDT_2025\n"}
,{"stream_name":"stdout","time":44.719057673,"data":"Cuda compilation tools, release 13.0, V13.0.88\n"}
,{"stream_name":"stdout","time":44.719058693,"data":"Build cuda_13.0.r13.0/compiler.36424714_0\n"}
,{"stream_name":"stdout","time":44.719059733,"data":"Host compiler: g++-13\n"}
,{"stream_name":"stdout","time":44.719060893,"data":"$ /tmp/sgl-intel/venv/bin/python -c 'import sglang, torch; print('\"'\"'sglang'\"'\"', sglang.__version__, '\"'\"'| torch'\"'\"', torch.__version__); assert torch.cuda.is_available(), '\"'\"'CUDA unavailable'\"'\"'; print('\"'\"'GPU:'\"'\"', torch.cuda.get_device_name(0), '\"'\"'capability:'\"'\"', torch.cuda.get_device_capability(0))'\n"}
,{"stream_name":"stdout","time":55.37940621,"data":"sglang 0.5.19+gd00d88efc8d6 | torch 2.13.0+cu130\n"}
,{"stream_name":"stdout","time":55.37943326,"data":"GPU: NVIDIA RTX PRO 6000 Blackwell Server Edition capability: (12, 0)\n"}
,{"stream_name":"stdout","time":55.729737304,"data":"Target: /kaggle/input/models/dfranzen/intel-qwen3.8-flash-next-w4a16-autoround/transformers/default/1 | shards: 38 | PLE dtype: checkpoint default (typically BF16)\n"}
,{"stream_name":"stdout","time":55.729756474,"data":"Draft source: /kaggle/input/models/dfranzen/albucino-qwen3-8-flash-next-drafter/transformers/default/1\n"}
,{"stream_name":"stdout","time":55.729758084,"data":"SGLang draft view: /tmp/sgl-intel/draft-view-746747f37bf36968 (2 linked weight shards)\n"}
,{"stream_name":"stdout","time":55.827611387,"data":"\n"}
,{"stream_name":"stdout","time":55.827626767,"data":"/tmp/sgl-intel/venv/bin/sglang serve --model-path /kaggle/input/models/dfranzen/intel-qwen3.8-flash-next-w4a16-autoround/transformers/default/1 --load-format safetensors --model-loader-extra-config '{\"enable_multithread_load\":false}' --served-model-name flashnext --host 127.0.0.1 --port 8001 --tensor-parallel-size 1 --dtype bfloat16 --quantization auto-round --kv-cache-dtype fp8_e4m3 --mem-fraction-static 0.94 --context-length 65536 --page-size 64 --max-running-requests 2 --chunked-prefill-size 8192 --max-prefill-tokens 16384 --cuda-graph-max-bs-decode 2 --cuda-graph-bs-decode 1 2 --mamba-ssm-dtype bfloat16 --max-mamba-cache-size 16 --mamba-radix-cache-strategy extra_buffer --mamba-track-interval 64 --mamba-backend flashinfer --linear-attn-decode-backend flashinfer --linear-attn-prefill-backend flashinfer --moe-runner-backend auto --ple-offload-embedding --trust-remote-code --mm-feature-transport cpu --image-processor-backend pil --reasoning-parser qwen3 --tool-call-parser qwen3_coder --default-chat-template-kwargs '{\"preserve_thinking\":true}' --watchdog-timeout 1800 --schedule-policy lpm --warmups structured_output --enable-cache-report --enable-metrics --enable-request-time-stats-logging --weight-loader-prefetch-checkpoints --weight-loader-drop-cache-after-load --chat-template /kaggle/input/models/dfranzen/intel-qwen3.8-flash-next-w4a16-autoround/transformers/default/1/chat_template.jinja --gdn-mtp-cache-mode none --speculative-algorithm NEXTN --speculative-num-steps 3 --speculative-eagle-topk 1 --speculative-num-draft-tokens 4 --speculative-draft-model-path /tmp/sgl-intel/draft-view-746747f37bf36968 --speculative-draft-model-quantization compressed-tensors --speculative-moe-runner-backend auto --speculative-draft-kv-cache-dtype fp8_e4m3 --speculative-accept-threshold-single 1.0 --speculative-accept-threshold-acc 1.0 --speculative-token-map /kaggle/input/pennyroyal-v253/hot_tokens_64k.pt\n"}
,{"stream_name":"stdout","time":55.827633277,"data":"Precaching: Started...\n"}
,{"stream_name":"stdout","time":55.827634087,"data":"\n"}
,{"stream_name":"stdout","time":55.827634877,"data":"SGLang pid 437 -\u003e /kaggle/working/serve.log (launched at 50s)\n"}
,{"stream_name":"stdout","time":56.29265987,"data":"Writing /kaggle/working/o1/o1_perception.py\n"}
,{"stream_name":"stdout","time":56.304550616,"data":"Writing /kaggle/working/o1/o1_actions.py\n"}
,{"stream_name":"stdout","time":56.315027613,"data":"Writing /kaggle/working/o1/o1_pickers.py\n"}
,{"stream_name":"stdout","time":56.32669278,"data":"Writing /kaggle/working/o1/o1_agent.py\n"}
,{"stream_name":"stdout","time":56.375346707,"data":"Writing /kaggle/working/solvers/dispatch.py\n"}
,{"stream_name":"stdout","time":56.384854774,"data":"Writing /kaggle/working/solvers/__init__.py\n"}
,{"stream_name":"stdout","time":56.397256121,"data":"Writing /kaggle/working/solvers/asteroid_capitalist.py\n"}
,{"stream_name":"stdout","time":56.409232638,"data":"Writing /kaggle/working/solvers/blarglike.py\n"}
,{"stream_name":"stdout","time":56.421887164,"data":"Writing /kaggle/working/solvers/cavebots.py\n"}
,{"stream_name":"stdout","time":56.431493832,"data":"Writing /kaggle/working/solvers/generic.py\n"}
,{"stream_name":"stdout","time":56.443627168,"data":"Writing /kaggle/working/solvers/off_line.py\n"}
,{"stream_name":"stdout","time":56.453359226,"data":"Writing /kaggle/working/scripted_agent.py\n"}
,{"stream_name":"stdout","time":56.47188816,"data":"MODE = all\n"}
,{"stream_name":"stdout","time":677.681414788,"data":"Precaching: loaded 62 files (185.40 GB) in 621.61 seconds.\n"}
,{"stream_name":"stdout","time":677.681451828,"data":"\n"}
,{"stream_name":"stdout","time":709.261590547,"data":"Flash-Next ready at notebook 702s\n"}
,{"stream_name":"stdout","time":709.261613517,"data":"serving at 704s, model=ready\n"}
,{"stream_name":"stdout","time":709.261615707,"data":"coach thinking so far: {'calls': 0, 'fallbacks': 0, 'think_chars': 0, 'seconds': 0.0, 'prompt_tokens': 0, 'cached_tokens': 0, 'trims': 0, 'errors': 0, 'think_in_content': 0}\n"}
,{"stream_name":"stdout","time":709.261617197,"data":"[GGA InferenceServer] Loaded agent: Agent\n"}
,{"stream_name":"stdout","time":709.268571017,"data":"[GGA InferenceServer] Not a rerun; wrote placeholder /kaggle/working/submission.parquet so this notebook version can be submitted. The scored submission is written by the gateway during the competition rerun.\n"}
,{"stream_name":"stdout","time":709.31537549,"data":"coach thinking so far: {'calls': 0, 'fallbacks': 0, 'think_chars': 0, 'seconds': 0.0, 'prompt_tokens': 0, 'cached_tokens': 0, 'trims': 0, 'errors': 0, 'think_in_content': 0}\n"}
,{"stream_name":"stdout","time":709.31538057,"data":"V34_UNIT_CHECKS_OK\n"}
,{"stream_name":"stdout","time":709.46882996,"data":"coach thinking so far: {'calls': 0, 'fallbacks': 0, 'think_chars': 0, 'seconds': 0.0, 'prompt_tokens': 0, 'cached_tokens': 0, 'trims': 0, 'errors': 0, 'think_in_content': 0}\n"}
,{"stream_name":"stdout","time":729.344782867,"data":"coach thinking so far: {'calls': 0, 'fallbacks': 0, 'think_chars': 0, 'seconds': 0.0, 'prompt_tokens': 0, 'cached_tokens': 0, 'trims': 0, 'errors': 0, 'think_in_content': 0}\n"}
,{"stream_name":"stdout","time":729.344814517,"data":"coach thinking so far: {'calls': 0, 'fallbacks': 0, 'think_chars': 0, 'seconds': 0.0, 'prompt_tokens': 0, 'cached_tokens': 0, 'trims': 0, 'errors': 0, 'think_in_content': 0}\n"}
,{"stream_name":"stdout","time":801.11414484,"data":"{'game': 'asteroid_capitalist', 'raw_score': None, 'normalized_score': None, 'decisions': {'act': 62, 'ctl': 137}, 'matched_actor_actions': 62, 'coach_replies': 2, 'reflections': 0, 'responses_with_function': 2, 'executed_controller_actions': 134}\n"}
,{"stream_name":"stdout","time":801.11446848,"data":"coach thinking so far: {'calls': 2, 'fallbacks': 2, 'think_chars': 19255, 'seconds': 66.26263809204102, 'prompt_tokens': 16142, 'cached_tokens': 0, 'trims': 0, 'errors': 0, 'think_in_content': 0}\n"}
,{"stream_name":"stdout","time":801.310721827,"data":"coach thinking so far: {'calls': 2, 'fallbacks': 2, 'think_chars': 19255, 'seconds': 66.26263809204102, 'prompt_tokens': 16142, 'cached_tokens': 0, 'trims': 0, 'errors': 0, 'think_in_content': 0}\n"}
,{"stream_name":"stdout","time":820.160018803,"data":"Dispatch sample solver check (off_line): 14 steps, score=None\n"}
,{"stream_name":"stderr","time":824.410530617,"data":"/usr/local/lib/python3.13/dist-packages/mistune.py:435: SyntaxWarning: invalid escape sequence '\\|'\n"}
,{"stream_name":"stderr","time":824.410561767,"data":"  cells[i][c] = re.sub('\\\\\\\\\\|', '|', cell)\n"}
,{"stream_name":"stderr","time":824.553552093,"data":"/usr/local/lib/python3.13/dist-packages/nbconvert/filters/filter_links.py:36: SyntaxWarning: invalid escape sequence '\\_'\n"}
,{"stream_name":"stderr","time":824.553563093,"data":"  text = re.sub(r'_', '\\_', text) # Escape underscores in display text\n"}
,{"stream_name":"stderr","time":825.064789261,"data":"[NbConvertApp] Converting notebook __notebook__.ipynb to notebook\n"}
,{"stream_name":"stderr","time":825.110171903,"data":"[NbConvertApp] Writing 427980 bytes to __notebook__.ipynb\n"}
,{"stream_name":"stderr","time":826.325948437,"data":"[NbConvertApp] Converting notebook __notebook__.ipynb to html\n"}
,{"stream_name":"stderr","time":827.325075223,"data":"[NbConvertApp] Writing 2012429 bytes to __results__.html\n"}
]
```


## [Output] scripted_agent.py  (245 bytes)

```
"""Submission agent for local runs: scripted solvers for the sample games, solvers.generic otherwise."""
import os
import sys

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))

from solvers.dispatch import Agent  # noqa: E402,F401

```


## [Output] serve.log  (102977 bytes)

```
[transformers] Unrecognized keys in `rope_parameters` for 'rope_type'='default': {'mrope_section', 'mrope_interleaved'}
[transformers] Unrecognized keys in `rope_parameters` for 'rope_type'='default': {'mrope_section', 'mrope_interleaved'}
[2026-12-06 04:14:55] Breakable CUDA graph is incompatible with multimodal model; disabling prefill CUDA graph.
[2026-12-06 04:14:55] Setting page size to 64 for compressed QSA (full//ratio compressed addressing).
[2026-12-06 04:14:55] Attention backend not specified. Use flashinfer backend by default.
[2026-12-06 04:14:55] Successfully imported FlashInfer mamba module
[transformers] Unrecognized keys in `rope_parameters` for 'rope_type'='default': {'mrope_section', 'mrope_interleaved'}
[transformers] Unrecognized keys in `rope_parameters` for 'rope_type'='default': {'mrope_section', 'mrope_interleaved'}
[2026-12-06 04:14:55] DeepSeek MTP does not require setting speculative_draft_model_path.
[2026-12-06 04:14:56] server_args={'model_path': '/kaggle/input/models/dfranzen/intel-qwen3.8-flash-next-w4a16-autoround/transformers/default/1', 'tokenizer_path': '/kaggle/input/models/dfranzen/intel-qwen3.8-flash-next-w4a16-autoround/transformers/default/1', 'tokenizer_mode': 'auto', 'tokenizer_backend': 'huggingface', 'tokenizer_worker_num': 1, 'detokenizer_worker_num': 1, 'skip_tokenizer_init': False, 'load_format': 'safetensors', 'model_loader_extra_config': '{"enable_multithread_load":false}', 'trust_remote_code': True, 'context_length': 65536, 'is_embedding': False, 'enable_multimodal': None, 'revision': None, 'model_impl': 'auto', 'model_config_parser': 'auto', 'json_model_override_args': '{}', 'dtype': 'bfloat16', 'quantization': 'auto-round', 'quantization_param_path': None, 'kv_cache_dtype': 'fp8_e4m3', 'enable_fp32_lm_head': False, 'modelopt_quant': None, 'modelopt_checkpoint_restore_path': None, 'modelopt_checkpoint_save_path': None, 'modelopt_export_path': None, 'quantize_and_serve': False, 'rl_quant_profile': None, 'enable_tf32_matmul': False, 'mem_fraction_static': 0.94, 'max_running_requests': 2, 'max_queued_requests': None, 'max_total_tokens': None, 'chunked_prefill_size': 8192, 'prefill_decode_interval': 0, 'enable_dynamic_chunking': False, 'max_prefill_tokens': 16384, 'prefill_max_requests': None, 'schedule_policy': 'lpm', 'enable_priority_scheduling': False, 'disable_priority_preemption': False, 'default_priority_value': None, 'abort_on_priority_when_disabled': False, 'schedule_low_priority_values_first': False, 'priority_scheduling_preemption_threshold': 10, 'retraction_policy': 'length', 'schedule_conservativeness': 1.0, 'page_size': 64, 'c128_page_size': 16, 'swa_full_tokens_ratio': 0.8, 'disable_hybrid_swa_memory': False, 'radix_eviction_policy': 'lru', 'prefill_only_disable_kv_cache': False, 'disable_radix_cache': False, 'enable_page_major_kv_layout': False, 'enable_unified_memory': False, 'disable_chunked_prefix_cache': False, 'disable_overlap_schedule': False, 'num_continuous_decode_steps': 1, 'scheduler_recv_interval': 1, 'enable_mixed_chunk': False, 'nccl_port': None, 'dist_timeout': None, 'dist_init_addr': None, 'gated_launch_port': None, 'nnodes': 1, 'node_rank': 0, 'tp_size': 1, 'dcp_size': 1, 'pp_size': 1, 'pp_max_micro_batch_size': None, 'pp_async_batch_depth': 0, 'dp_size': 1, 'load_balance_method': 'round_robin', 'attn_cp_size': 1, 'moe_dp_size': 1, 'dwdp_size': 1, 'dcp_comm_backend': 'ag_rs', 'dcp_replicate_q_proj': None, 'enable_prefill_cp': False, 'cp_strategy': None, 'enable_dsa_cache_layer_split': False, 'enable_dsa_prefill_context_parallel': False, 'dsa_prefill_cp_mode': 'round-robin-split', 'enable_prefill_context_parallel': False, 'prefill_cp_mode': 'in-seq-split', 'enable_cp_decode_attn_tp': False, 'enable_dp_attention': False, 'enable_dp_attention_local_control_broadcast': False, 'enable_dp_lm_head': False, 'enable_tp_lm_head_all_to_all': False, 'enable_attn_tp_input_scattered': False, 'enable_shared_experts_attn_tp': False, 'enable_dense_mlp_attn_tp': False, 'disable_attn_tp_gather': False, 'enable_p2p_check': False, 'device': 'cuda', 'base_gpu_id': 0, 'gpu_id_step': 1, 'random_seed': 548977780, 'mlx_enable_sampling': False, 'watchdog_timeout': 1800.0, 'soft_watchdog_timeout': None, 'sleep_on_idle': False, 'use_ray': False, 'custom_sigquit_handler': None, 'numa_node': None, 'gc_threshold': None, 'host': '127.0.0.1', 'port': 8001, 'fastapi_root_path': '', 'smg_grpc_mode': False, 'grpc_mode': False, 'grpc_port': None, 'sidecar': None, 'sidecar_args': None, 'skip_server_warmup': False, 'warmups': 'structured_output', 'enable_http2': False, 'http2_max_concurrent_streams': 200, 'ssl_keyfile': None, 'ssl_certfile': None, 'ssl_ca_certs': None, 'ssl_keyfile_password': None, 'enable_ssl_refresh': False, 'api_key': None, 'admin_api_key': None, 'served_model_name': 'flashnext', 'weight_version': 'default', 'chat_template': '/kaggle/input/models/dfranzen/intel-qwen3.8-flash-next-w4a16-autoround/transformers/default/1/chat_template.jinja', 'hf_chat_template_name': None, 'completion_template': None, 'file_storage_path': 'sglang_storage', 'enable_cache_report': True, 'reasoning_parser': 'qwen3', 'default_chat_template_kwargs': {'preserve_thinking': True}, 'strip_thinking_cache': False, 'enable_strict_thinking': False, 'tool_call_parser': 'qwen3_coder', 'tool_server': None, 'sampling_defaults': 'model', 'asr_max_buffer_seconds': 60, 'asr_max_concurrent_sessions': 32, 'preferred_sampling_params': None, 'allow_auto_truncate': False, 'stream_interval': 1, 'batch_notify_size': 16, 'stream_response_default_include_usage': False, 'incremental_streaming_output': False, 'enable_streaming_session': False, 'enable_session_radix_cache': False, 'log_level': 'info', 'log_level_http': None, 'log_requests': False, 'log_requests_level': 2, 'log_requests_format': 'text', 'log_requests_target': None, 'uvicorn_access_log_exclude_prefixes': [], 'crash_dump_folder': None, 'show_time_cost': False, 'enable_metrics': True, 'smg_http_sidecar_port': None, 'enable_mfu_metrics': False, 'enable_metrics_for_all_schedulers': False, 'load_snapshot_publish_interval': 15, 'tokenizer_metrics_custom_labels_header': 'x-custom-labels', 'tokenizer_metrics_allowed_custom_labels': None, 'extra_metric_labels': None, 'bucket_time_to_first_token': None, 'bucket_inter_token_latency': None, 'bucket_e2e_request_latency': None, 'prompt_tokens_buckets': None, 'generation_tokens_buckets': None, 'gc_warning_threshold_secs': 0.0, 'decode_log_interval': 40, 'enable_request_time_stats_logging': True, 'kv_events_config': None, 'enable_forward_pass_metrics': False, 'forward_pass_metrics_worker_id': '', 'forward_pass_metrics_ipc_name': None, 'enable_trace': False, 'trace_modules': 'request', 'otlp_traces_endpoint': 'localhost:4317', 'export_metrics_to_file': False, 'export_metrics_to_file_dir': None, 'stat_loggers': None, 'constrained_json_whitespace_pattern': None, 'constrained_json_disable_any_whitespace': False, 'attention_backend': 'flashinfer', 'decode_attention_backend': None, 'prefill_attention_backend': None, 'sampling_backend': 'flashinfer', 'grammar_backend': 'xgrammar', 'radix_cache_backend': None, 'mm_attention_backend': None, 'fp8_gemm_runner_backend': 'auto', 'fp4_gemm_runner_backend': 'auto', 'bf16_gemm_backend': 'auto', 'dsa_prefill_backend': None, 'dsv4_prefill_backend': 'auto', 'dsa_decode_backend': None, 'dsa_paged_mqa_logits_backend': 'auto', 'dsa_topk_backend': 'sgl-kernel', 'disable_flashinfer_autotune': False, 'flashinfer_autotune_skip_ops': None, 'mamba_backend': 'flashinfer', 'cuda_graph_config': {'decode': {'backend': 'full', 'max_bs': 2, 'bs': [1, 2], 'tc_compiler': 'eager', 'full_prefill_max_req': None, 'full_prefill_prefix_chunk_tokens': None}, 'prefill': {'backend': 'disabled', 'max_bs': 8192, 'bs': [4, 8, 12, 16, 20, 24, 28, 32, 48, 64, 80, 96, 112, 128, 144, 160, 176, 192, 208, 224, 240, 256, 288, 320, 352, 384, 416, 448, 480, 512, 576, 640, 704, 768, 832, 896, 960, 1024, 1280, 1536, 1792, 2048, 2304, 2560, 2816, 3072, 3328, 3584, 3840, 4096, 4608, 5120, 5632, 6144, 6656, 7168, 7680, 8192], 'tc_compiler': 'eager', 'full_prefill_max_req': None, 'full_prefill_prefix_chunk_tokens': None}}, 'cuda_graph_backend_decode': None, 'cuda_graph_backend_prefill': None, 'cuda_graph_max_bs_decode': 2, 'cuda_graph_max_bs_prefill': None, 'cuda_graph_bs_decode': [1, 2], 'cuda_graph_bs_prefill': None, 'cuda_graph_tc_compiler': None, 'disable_prefill_cuda_graph': False, 'disable_decode_cuda_graph': False, 'disable_cuda_graph': False, 'disable_cuda_graph_padding': False, 'enable_profile_cuda_graph': False, 'enable_cudagraph_gc': False, 'debug_cuda_graph': False, 'enable_layerwise_nvtx_marker': False, 'enable_nccl_nvls': False, 'enable_symm_mem': False, 'triton_attention_reduce_in_fp32': False, 'triton_attention_num_kv_splits': 8, 'triton_attention_split_tile_size': None, 'flashinfer_mla_disable_ragged': False, 'enable_fused_qk_norm_rope': False, 'enable_precise_embedding_interpolation': False, 'enable_fused_moe_sum_all_reduce': False, 'enable_deepseek_v4_fp4_indexer': False, 'disable_custom_all_reduce': False, 'enable_mscclpp': False, 'enable_torch_symm_mem': False, 'enable_scattered_sconv': False, 'pre_warm_nccl': False, 'enable_quant_communications': False, 'enable_flashinfer_allreduce_fusion': False, 'enforce_disable_flashinfer_allreduce_fusion': False, 'flashinfer_allreduce_fusion_backend': None, 'enable_aiter_allreduce_fusion': False, 'enable_torch_compile': False, 'enable_torch_compile_debug_mode': False, 'torch_compile_max_bs': 32, 'speculative_algorithm': 'EAGLE', 'speculative_draft_model_path': '/tmp/sgl-intel/draft-view-746747f37bf36968', 'speculative_draft_model_revision': 'main', 'speculative_draft_model_override_args': None, 'speculative_draft_load_format': None, 'speculative_num_steps': 3, 'speculative_eagle_topk': 1, 'speculative_num_draft_tokens': 4, 'speculative_dflash_block_size': None, 'speculative_dspark_block_size': None, 'speculative_dspark_sps_table_path': None, 'speculative_dspark_confidence_sts_path': None, 'speculative_dspark_align_verify_tokens_to_graph_tier': False, 'speculative_accept_threshold_single': 1.0, 'speculative_accept_threshold_acc': 1.0, 'speculative_use_rejection_sampling': False, 'speculative_token_map': '/kaggle/input/pennyroyal-v253/hot_tokens_64k.pt', 'speculative_attention_mode': 'prefill', 'speculative_draft_attention_backend': None, 'speculative_dsa_topk_backend': 'sgl-kernel', 'speculative_draft_kv_cache_dtype': 'fp8_e4m3', 'speculative_draft_window_size': None, 'speculative_moe_runner_backend': 'auto', 'speculative_moe_a2a_backend': None, 'speculative_draft_model_quantization': 'compressed-tensors', '_speculative_draft_quantization_explicitly_set': True, 'speculative_skip_dp_mlp_sync': False, 'enable_multi_layer_eagle': False, 'speculative_adaptive': False, 'speculative_adaptive_config': None, 'decoupled_spec_bind_endpoint': None, 'decoupled_spec_connect_endpoints': None, 'decoupled_spec_rank': None, 'decoupled_spec_role': 'null', 'spec_trace_dir': None, 'speculative_ngram_min_bfs_breadth': 1, 'speculative_ngram_max_bfs_breadth': 10, 'speculative_ngram_match_type': 'BFS', 'speculative_ngram_max_trie_depth': 18, 'speculative_ngram_capacity': 10000000, 'speculative_ngram_external_corpus_path': None, 'speculative_ngram_external_sam_budget': 0, 'speculative_ngram_external_corpus_max_tokens': 10000000, 'ep_size': 1, 'moe_a2a_backend': 'none', 'enable_w4a4_mxfp4_megamoe': False, 'moe_runner_backend': 'auto', 'flashinfer_mxfp4_moe_precision': 'default', 'deepep_mode': 'auto', 'fuseep_mode': 2, 'deepep_dispatcher_output_dtype': 'auto', 'ep_num_redundant_experts': 0, 'ep_dispatch_algorithm': None, 'init_expert_location': 'trivial', 'enable_eplb': False, 'eplb_algorithm': 'auto', 'eplb_rebalance_num_iterations': 1000, 'eplb_rebalance_layers_per_chunk': None, 'eplb_min_rebalancing_utilization_threshold': 1.0, 'expert_distribution_recorder_mode': None, 'expert_distribution_recorder_buffer_size': 1000, 'expert_balancedness_report_mode': 'off', 'deepep_config': None, 'moe_dense_tp_size': None, 'elastic_ep_backend': None, 'enable_elastic_expert_backup': False, 'mooncake_ib_device': None, 'enable_waterfill': False, 'ep_join_mode': None, 'ep_join_rank_offset': 0, 'elastic_ep_initial_size': None, 'max_ep_size': None, 'elastic_ep_scale_timeout': 600, 'elastic_ep_rejoin': False, 'disable_flashinfer_cutlass_moe_fp4_allgather': False, 'disable_shared_experts_fusion': False, 'enforce_shared_experts_fusion': False, 'max_mamba_cache_size': 16, 'mamba_ssm_dtype': 'bfloat16', 'mamba_max_states_per_path': -1, 'enable_mamba_cache_stochastic_rounding': False, 'mamba_cache_philox_rounds': 0, 'mamba_full_memory_ratio': 0.9, 'mamba_radix_cache_strategy': 'extra_buffer', 'uses_mamba_radix_cache': True, 'mamba_track_interval': 64, 'gdn_mtp_cache_mode': 'none', 'enable_int8_mamba_checkpoint': False, 'int8_mamba_ckpt_size': None, 'linear_attn_backend': 'triton', 'linear_attn_decode_backend': 'flashinfer', 'linear_attn_prefill_backend': 'flashinfer', 'ple_offload_embedding': True, 'linear_attn_verify_backend': None, 'enable_linear_replayssm': False, 'linear_replayssm_cache_len': 16, 'enable_linear_replayssm_spec': False, 'enable_hierarchical_cache': False, 'hicache_host_memory_mode': 'cache', 'hicache_ratio': 2.0, 'hicache_size': 0, 'hicache_write_policy': 'write_through', 'hicache_io_backend': 'kernel', 'hicache_mem_layout': 'page_first', 'hicache_storage_backend': None, 'hicache_storage_prefetch_policy': 'timeout', 'hicache_storage_backend_extra_config': None, 'enable_hisparse': False, 'hisparse_config': None, 'enable_broadcast_mm_inputs_process': False, 'enable_prefix_mm_cache': False, 'mm_enable_dp_encoder': False, 'mm_process_config': {}, 'mm_processor_worker_num': 0, 'mm_io_worker_num': 0, 'allowed_media_domains': [], 'media_url_max_file_size_mb': 64, 'mm_preprocess_cache_size_mb': None, 'trust_mm_content_hashes': False, 'limit_mm_data_per_request': None, 'enable_mm_global_cache': False, 'image_processor_backend': 'pil', 'mm_global_cache_backend': 'mooncake', 'disable_fast_image_processor': False, 'mm_feature_transport': 'cpu', 'keep_mm_feature_on_device': False, 'enable_lora': None, 'enable_lora_overlap_loading': None, 'max_lora_rank': None, 'lora_target_modules': None, 'lora_paths': None, 'max_loaded_loras': None, 'max_loras_per_batch': 8, 'lora_eviction_policy': 'lru', 'lora_backend': 'csgmv', 'max_lora_chunk_size': 16, 'experts_shared_outer_loras': None, 'lora_use_virtual_experts': False, 'lora_strict_loading': False, 'lora_drain_wait_threshold': 0.0, 'enable_two_batch_overlap': False, 'enable_single_batch_overlap': False, 'tbo_token_distribution_threshold': 0.48, 'cpu_offload_gb': 0, 'offload_group_size': -1, 'offload_num_in_group': 1, 'offload_prefetch_step': 1, 'offload_mode': 'cpu', 'enable_lmcache': False, 'lmcache_config_file': None, 'enable_flexkv': False, 'flexkv_config_file': None, 'kt_weight_path': None, 'kt_method': 'AMXINT4', 'kt_cpuinfer': None, 'kt_threadpool_count': 2, 'kt_num_gpu_experts': None, 'kt_max_deferred_experts_per_token': None, 'dllm_algorithm': None, 'dllm_algorithm_config': None, 'dllm_fdfo': True, 'disaggregation_mode': 'null', 'disaggregation_transfer_backend': 'mooncake', 'disaggregation_bootstrap_port': 8998, 'disaggregation_ib_device': None, 'disaggregation_decode_enable_radix_cache': False, 'disaggregation_decode_enable_offload_kvcache': False, 'disaggregation_decode_retraction_backup': None, 'num_reserved_decode_tokens': 512, 'disaggregation_decode_extra_slots': None, 'disaggregation_decode_polling_interval': 1, 'optimistic_prefill_attempts': 0, 'encoder_only': False, 'language_only': False, 'language_model_only': False, 'encoder_transfer_backend': 'zmq_to_scheduler', 'encoder_urls': [], 'encoder_bootstrap_port': 8997, 'encoder_register_urls': [], 'enable_adaptive_dispatch_to_encoder': False, 'enable_pdmux': False, 'pdmux_config_path': None, 'sm_group_num': 8, 'startup_weight_load_mode': 'serial', 'custom_weight_loader': [], 'weight_loader_disable_mmap': False, 'weight_loader_prefetch_checkpoints': True, 'weight_loader_prefetch_num_threads': 4, 'weight_loader_drop_cache_after_load': True, 'remote_instance_weight_loader_seed_instance_ip': None, 'remote_instance_weight_loader_seed_instance_service_port': None, 'remote_instance_weight_loader_send_weights_group_ports': None, 'remote_instance_weight_loader_backend': 'nccl', 'remote_instance_weight_loader_start_seed_via_transfer_engine': False, 'engine_info_bootstrap_port': 6789, 'modelexpress_config': None, 'download_dir': None, 'model_checksum': None, 'delete_ckpt_after_loading': False, 'decrypted_config_file': None, 'decrypted_draft_config_file': None, 'checkpoint_engine_wait_weights_before_ready': False, 'enable_prefill_delayer': False, 'prefill_delayer_max_delay_passes': 30, 'prefill_delayer_token_usage_low_watermark': None, 'prefill_delayer_forward_passes_buckets': None, 'prefill_delayer_wait_seconds_buckets': None, 'prefill_delayer_queue_min_ratio': None, 'prefill_delayer_max_delay_ms': None, 'min_free_slots_delay': None, 'enable_deterministic_inference': False, 'rl_on_policy_target': None, 'kv_canary': 'none', 'kv_canary_real_data': 'none', 'kv_canary_sweep_interval': 0, 'enable_dynamic_batch_tokenizer': False, 'dynamic_batch_tokenizer_batch_size': 32, 'dynamic_batch_tokenizer_batch_timeout': 0.002, 'enable_tokenizer_batch_encode': False, 'disable_tokenizer_batch_decode': False, 'debug_tensor_dump_output_folder': None, 'debug_tensor_dump_layers': None, 'debug_tensor_dump_input_file': None, 'enable_memory_saver': False, 'enable_weights_cpu_backup': False, 'enable_draft_weights_cpu_backup': False, 'enable_custom_logit_processor': False, 'enable_return_hidden_states': False, 'return_hidden_states_mode': None, 'enable_return_routed_experts': False, 'enable_return_indexer_topk': False, 'disable_outlines_disk_cache': False, 'enable_mis': False, 'weight_cache_mode': 'off', 'weight_cache_socket': None, 'weight_cache_timeout': 1800, 'forward_hooks': None, 'msprobe_dump_config': None}
[transformers] Unrecognized keys in `rope_parameters` for 'rope_type'='default': {'mrope_section', 'mrope_interleaved'}
[transformers] Unrecognized keys in `rope_parameters` for 'rope_type'='default': {'mrope_section', 'mrope_interleaved'}
[transformers] Unrecognized keys in `rope_parameters` for 'rope_type'='default': {'mrope_section', 'mrope_interleaved'}
[transformers] Unrecognized keys in `rope_parameters` for 'rope_type'='default': {'mrope_section', 'mrope_interleaved'}
[2026-12-06 04:15:03] Multimodal data loading enabled with 16 worker threads (auto).
[2026-12-06 04:15:03] SM120 low-M BF16 GEMM path enabled
[transformers] Unrecognized keys in `rope_parameters` for 'rope_type'='default': {'mrope_section', 'mrope_interleaved'}
[transformers] Unrecognized keys in `rope_parameters` for 'rope_type'='default': {'mrope_section', 'mrope_interleaved'}
[2026-12-06 04:15:03] Init torch distributed begin.
[2026-12-06 04:15:03] Init torch distributed ends. elapsed=0.05 s, mem usage=0.09 GB
[2026-12-06 04:15:04] Load weight begin. avail mem=94.17 GB
[2026-12-06 04:15:04] Multimodal attention backend not set. Use triton_attn.
[2026-12-06 04:15:04] Using triton_attn as multimodal attention backend.
[2026-12-06 04:15:04] AutoRound GPTQ config does not specify lm_head_quantized, desc_act, dynamic, checkpoint_format, true_sequential, static_groups; using SGLang defaults {'lm_head_quantized': False, 'desc_act': False, 'dynamic': {}, 'checkpoint_format': '', 'true_sequential': False, 'static_groups': False}.
[2026-12-06 04:15:04] FlashInfer TRTLLM MoE deferred finalize is disabled (moe_runner_backend=auto, quant_method=GPTQMarlinMoEMethod).
[transformers] Unrecognized keys in `rope_parameters` for 'rope_type'='default': {'mrope_section', 'mrope_interleaved'}
[transformers] Unrecognized keys in `rope_parameters` for 'rope_type'='default': {'mrope_section', 'mrope_interleaved'}
[transformers] Unrecognized keys in `rope_parameters` for 'rope_type'='default': {'mrope_section', 'mrope_interleaved'}
[2026-12-06 04:15:08] Multimodal data loading enabled with 16 worker threads (auto).
[2026-12-06 04:15:10] Multimodal processor concurrency enabled with 2 isolated worker threads (auto).
[2026-12-06 04:15:10] Loading chat template from argument: /kaggle/input/models/dfranzen/intel-qwen3.8-flash-next-w4a16-autoround/transformers/default/1/chat_template.jinja
[2026-12-06 04:15:10] Detected user specified Jinja chat template with content format: openai
[2026-12-06 04:15:10] Auto-detected template features: reasoning_config=ReasoningToggleConfig(toggle_param='enable_thinking', default_enabled=True, special_case=None, effort_kwarg=None), reasoning_parser=qwen3, tool_call_parser=qwen3_coder
[2026-12-06 04:15:13] using attn output gate!

Loading safetensors checkpoint shards:   0% Completed | 0/38 [00:00<?, ?it/s][2026-12-06 04:15:15] Checkpoint prefetch: one-shard lookahead in loader order (38 shards, up to 4 range-reader threads per shard)

Loading safetensors checkpoint shards:   3% Completed | 1/38 [00:00<00:36,  1.01it/s]
Loading safetensors checkpoint shards:   5% Completed | 2/38 [00:02<00:48,  1.34s/it]
Loading safetensors checkpoint shards:   8% Completed | 3/38 [00:18<04:47,  8.22s/it]
Loading safetensors checkpoint shards:  11% Completed | 4/38 [00:37<06:57, 12.27s/it]
Loading safetensors checkpoint shards:  13% Completed | 5/38 [00:55<07:53, 14.34s/it]
Loading safetensors checkpoint shards:  16% Completed | 6/38 [01:13<08:13, 15.43s/it]
Loading safetensors checkpoint shards:  18% Completed | 7/38 [01:30<08:20, 16.15s/it]
Loading safetensors checkpoint shards:  21% Completed | 8/38 [01:48<08:16, 16.54s/it]
Loading safetensors checkpoint shards:  24% Completed | 9/38 [02:06<08:13, 17.03s/it]
Loading safetensors checkpoint shards:  26% Completed | 10/38 [02:24<08:04, 17.29s/it]
Loading safetensors checkpoint shards:  29% Completed | 11/38 [02:43<08:03, 17.91s/it]
Loading safetensors checkpoint shards:  32% Completed | 12/38 [03:00<07:38, 17.64s/it]
Loading safetensors checkpoint shards:  34% Completed | 13/38 [03:17<07:17, 17.52s/it]
Loading safetensors checkpoint shards:  37% Completed | 14/38 [03:34<06:54, 17.28s/it]
Loading safetensors checkpoint shards:  39% Completed | 15/38 [03:37<05:00, 13.06s/it]
Loading safetensors checkpoint shards:  42% Completed | 16/38 [03:53<05:08, 14.01s/it]
Loading safetensors checkpoint shards:  45% Completed | 17/38 [04:09<05:04, 14.49s/it]
Loading safetensors checkpoint shards:  47% Completed | 18/38 [04:24<04:55, 14.79s/it]
Loading safetensors checkpoint shards:  50% Completed | 19/38 [04:42<04:56, 15.61s/it]
Loading safetensors checkpoint shards:  53% Completed | 20/38 [04:57<04:38, 15.48s/it]
Loading safetensors checkpoint shards:  55% Completed | 21/38 [05:13<04:24, 15.55s/it]
Loading safetensors checkpoint shards:  58% Completed | 22/38 [05:29<04:09, 15.62s/it]
Loading safetensors checkpoint shards:  61% Completed | 23/38 [05:44<03:55, 15.67s/it]
Loading safetensors checkpoint shards:  63% Completed | 24/38 [06:00<03:37, 15.57s/it]
Loading safetensors checkpoint shards:  66% Completed | 25/38 [06:17<03:29, 16.15s/it]
Loading safetensors checkpoint shards:  68% Completed | 26/38 [06:32<03:10, 15.85s/it]
Loading safetensors checkpoint shards:  71% Completed | 27/38 [06:48<02:52, 15.71s/it]
Loading safetensors checkpoint shards:  74% Completed | 28/38 [07:04<02:39, 15.91s/it]
Loading safetensors checkpoint shards:  76% Completed | 29/38 [07:22<02:27, 16.38s/it]
Loading safetensors checkpoint shards:  79% Completed | 30/38 [07:37<02:09, 16.22s/it]
Loading safetensors checkpoint shards:  82% Completed | 31/38 [07:53<01:52, 16.05s/it]
Loading safetensors checkpoint shards:  84% Completed | 32/38 [08:09<01:35, 15.97s/it]
Loading safetensors checkpoint shards:  87% Completed | 33/38 [08:24<01:19, 15.86s/it]
Loading safetensors checkpoint shards:  89% Completed | 34/38 [08:40<01:03, 15.86s/it]
Loading safetensors checkpoint shards:  92% Completed | 35/38 [08:56<00:47, 15.87s/it]
Loading safetensors checkpoint shards:  95% Completed | 36/38 [09:12<00:31, 15.85s/it]
Loading safetensors checkpoint shards:  97% Completed | 37/38 [09:17<00:12, 12.50s/it]
Loading safetensors checkpoint shards: 100% Completed | 38/38 [09:35<00:00, 14.22s/it]
Loading safetensors checkpoint shards: 100% Completed | 38/38 [09:35<00:00, 15.14s/it]
[2026-12-06 04:24:53] Using FP8 KV cache but no scaling factors provided. Defaulting to scaling factors of 1.0. This may lead to less accurate results!
[2026-12-06 04:24:53] Load weight end. elapsed=589.54 s, type=Qwen4ExpForConditionalGeneration, quant=auto-round, bits=4, avail mem=24.32 GB, mem usage=69.85 GB.
[transformers] Unrecognized keys in `rope_parameters` for 'rope_type'='default': {'mrope_section', 'mrope_interleaved'}
[transformers] Unrecognized keys in `rope_parameters` for 'rope_type'='default': {'mrope_section', 'mrope_interleaved'}
[2026-12-06 04:24:55] Init torch distributed begin.
[2026-12-06 04:24:55] Init torch distributed ends. elapsed=0.00 s, mem usage=0.00 GB
[2026-12-06 04:24:55] Load weight begin. avail mem=24.32 GB
[2026-12-06 04:24:55] Acceleration for non-quantized schemes is not supported by Compressed Tensors. Falling back to UnquantizedLinearMethod
[2026-12-06 04:24:55] Using CompressedTensorsWNA16MarlinMoEMethod

Loading safetensors checkpoint shards:   0% Completed | 0/2 [00:00<?, ?it/s][2026-12-06 04:24:55] Checkpoint prefetch: one-shard lookahead in loader order (2 shards, up to 4 range-reader threads per shard)

Loading safetensors checkpoint shards:  50% Completed | 1/2 [00:05<00:05,  5.02s/it]
Loading safetensors checkpoint shards: 100% Completed | 2/2 [00:10<00:00,  5.30s/it]
Loading safetensors checkpoint shards: 100% Completed | 2/2 [00:10<00:00,  5.26s/it]
[2026-12-06 04:25:06] Using FP8 KV cache but no scaling factors provided. Defaulting to scaling factors of 1.0. This may lead to less accurate results!
[2026-12-06 04:25:06] Load weight end. elapsed=10.64 s, type=Qwen4ExpForCausalLMMTP, quant=compressed-tensors, avail mem=20.53 GB, mem usage=3.79 GB.
[2026-12-06 04:25:06] Reserving 0.10 GB of the KV budget for post-sizing multimodal allocations (feature-transport pools + embedding cache).
[2026-12-06 04:25:06] Mamba Cache is allocated (gdn_mtp_cache_mode=none). max_mamba_cache_size: 16, conv_state size: 0.04GB, ssm_state size: 0.90GB intermediate_ssm_state_cache size: 0.00GB intermediate_conv_window_cache size: 0.01GB 
[2026-12-06 04:25:07] KV Cache is allocated. dtype: torch.float8_e4m3fn, #tokens: 1051072, K size: 6.01 GB, V size: 6.01 GB
[2026-12-06 04:25:07] Memory pool end. avail mem=6.80 GB
[2026-12-06 04:25:07] KV Cache is allocated. dtype: torch.float8_e4m3fn, #tokens: 1051072, K size: 0.50 GB, V size: 0.50 GB
[2026-12-06 04:25:07] Memory pool end. avail mem=5.75 GB
[2026-12-06 04:25:07] Linear attention kernel backend: decode=flashinfer, prefill=flashinfer, verify=flashinfer
[2026-12-06 04:25:07] Using hybrid linear attention backend for hybrid GDN models.
[2026-12-06 04:25:07] FlashInfer GDN kernels loaded successfully
[2026-12-06 04:25:07] Using FlashInfer GDN kernels
[2026-12-06 04:25:07] GDN kernel dispatcher: decode=FlashInferGDNKernel, extend=FlashInferGDNKernel, verify=FlashInferGDNKernel (none-mode WY output-only) packed_decode=False
[2026-12-06 04:25:07] Using QSA for sparse full-attention layers.
[2026-12-06 04:25:07] Linear attention kernel backend: decode=flashinfer, prefill=flashinfer, verify=flashinfer
[2026-12-06 04:25:07] Using hybrid linear attention backend for hybrid GDN models.
[2026-12-06 04:25:07] Using FlashInfer GDN kernels
[2026-12-06 04:25:07] GDN kernel dispatcher: decode=FlashInferGDNKernel, extend=FlashInferGDNKernel, verify=FlashInferGDNKernel (none-mode WY output-only) packed_decode=False
[2026-12-06 04:25:07] Using QSA for sparse full-attention layers.
[2026-12-06 04:25:07] QSA MTP index sharing enabled: draft decode steps reuse the draft-extend selection for layers [0]
[2026-12-06 04:25:07] Disable prefill CUDA graph because cuda_graph_config resolved prefill.backend='disabled' (e.g. via --cuda-graph-backend-prefill=disabled or auto-disable rules).
[2026-12-06 04:25:07] Capture target verify CUDA graph begin. backend=full, num_tokens_per_req=4, bs=[1, 2], avail mem=7.34 GB

  0%|          | 0/2 [00:00<?, ?it/s]
Capturing batches (bs=2 avail_mem=7.34 GB):   0%|          | 0/2 [00:00<?, ?it/s]
                                                                                 

Capturing batches (bs=2 avail_mem=7.34 GB):   0%|          | 0/2 [00:02<?, ?it/s][04:25:11] : Warning: Data race detected: `Logits(bx, position)`is written by multiple threads in loop (token,), Example:
  batch = 1
  bx = 0
  by = 0
  context_len = 1
  group = 0
  max_pages = 1
  position = 0
  token = 1
  token_OTHER_ = 0
  tx = 0
If you believe this is a false positive, pass `PassKey.TL_DISABLE_DATA_RACE_CHECK` to pass key to disable this check.

                                                                                 

Capturing batches (bs=2 avail_mem=7.34 GB):   0%|          | 0/2 [00:06<?, ?it/s]2026-12-06 04:25:10  [TileLang:tilelang.jit.kernel:INFO] (kernel.py:129): TileLang begins to compile kernel `kernel` with `out_idx=None`
2026-12-06 04:25:14  [TileLang:tilelang.jit.kernel:INFO] (kernel.py:137): TileLang completes to compile kernel `kernel`

Capturing batches (bs=2 avail_mem=7.34 GB):  50%|█████     | 1/2 [00:07<00:07,  7.46s/it]
Capturing batches (bs=1 avail_mem=7.10 GB):  50%|█████     | 1/2 [00:07<00:07,  7.46s/it]
Capturing batches (bs=1 avail_mem=7.10 GB): 100%|██████████| 2/2 [00:07<00:00,  3.19s/it]
Capturing batches (bs=1 avail_mem=7.10 GB): 100%|██████████| 2/2 [00:07<00:00,  3.83s/it]
[2026-12-06 04:25:16] Capture target verify CUDA graph end. elapsed=8.49 s, mem usage=0.24 GB, avail mem=7.10 GB.
[2026-12-06 04:25:18] [gdn_recovery] captured 2 recovery cuda graphs (buckets=[1, 2], boundary=True)
[2026-12-06 04:25:18] Disable prefill CUDA graph because cuda_graph_config resolved prefill.backend='disabled' (e.g. via --cuda-graph-backend-prefill=disabled or auto-disable rules).
[2026-12-06 04:25:18] Capture draft decode CUDA graph begin. backend=full, num_tokens_per_req=1, bs=[1, 2], avail mem=7.09 GB

  0%|          | 0/2 [00:00<?, ?it/s]
Capturing batches (bs=2 avail_mem=7.09 GB):   0%|          | 0/2 [00:00<?, ?it/s]
Capturing batches (bs=2 avail_mem=7.09 GB):  50%|█████     | 1/2 [00:01<00:01,  1.83s/it]
Capturing batches (bs=1 avail_mem=6.79 GB):  50%|█████     | 1/2 [00:01<00:01,  1.83s/it]
Capturing batches (bs=1 avail_mem=6.79 GB): 100%|██████████| 2/2 [00:02<00:00,  1.12it/s]
Capturing batches (bs=1 avail_mem=6.79 GB): 100%|██████████| 2/2 [00:02<00:00,  1.03s/it]
[2026-12-06 04:25:21] Capture draft decode CUDA graph end. elapsed=2.89 s, mem usage=0.30 GB, avail mem=6.79 GB.
[2026-12-06 04:25:21] Capture draft extend CUDA graph begin. backend=full, num_tokens_per_req=4, bs=[1, 2], avail mem=6.79 GB

  0%|          | 0/2 [00:00<?, ?it/s]
Capturing batches (bs=2 avail_mem=6.79 GB):   0%|          | 0/2 [00:00<?, ?it/s]
Capturing batches (bs=1 avail_mem=6.61 GB):   0%|          | 0/2 [00:00<?, ?it/s]
Capturing batches (bs=1 avail_mem=6.61 GB): 100%|██████████| 2/2 [00:00<00:00, 87.29it/s]
[2026-12-06 04:25:22] Capture draft extend CUDA graph end. elapsed=0.85 s, mem usage=0.18 GB, avail mem=6.61 GB.
[2026-12-06 04:25:22] max_total_num_tokens=1051072, chunked_prefill_size=8192, max_prefill_tokens=16384, max_running_requests=2, context_len=65536, available_gpu_mem=6.61 GB
[2026-12-06 04:25:22] Mamba sparse-prefill v2: one cold-start branch plus final checkpoint
[2026-12-06 04:25:22] Mamba LRU: refresh checkpoint before final device unlock
[2026-12-06 04:25:22] Init Unified Radix Cache. Components: (<ComponentType.FULL: 0>, <ComponentType.MAMBA: 2>). Tree Core: UnifiedTreeCore
[2026-12-06 04:25:22] Tree cache initialized: source=default impl=UnifiedRadixCache hybrid_swa=False hybrid_ssm=True hicache_attached=False streaming_wrapped=False
[2026-12-06 04:25:22] Engine startup timings (s): load_weight=600.19, kv_cache_allocation=1.14, scheduler_e2e=620.81, cuda_graph={prefill=0.00, decode=0.00, target_verify=8.49, draft_prefill=0.00, draft_decode=2.89, draft_extend=0.85}, tokenizer_e2e=625.86
[2026-12-06 04:25:22] INFO:     Started server process [437]
[2026-12-06 04:25:22] INFO:     Waiting for application startup.
[2026-12-06 04:25:22] Using default chat sampling params from model generation config: {'temperature': 1.0, 'top_k': 20, 'top_p': 0.95}
[2026-12-06 04:25:22] Running warmup structured_output
[2026-12-06 04:25:29] Prefill batch, #new-seq: 1, #new-token: 64, #cached-token: 0, full token usage: 0.00, mamba usage: 0.19, #running-req: 0, #queue-req: 0, #pending-token: 0, cuda graph: False, input throughput (token/s): 8.58
[2026-12-06 04:25:29] ReqTimeStats(rid=26d72c1f9e28460e8d867963776acb1a, input_len=10, cached_input_len=0, output_len=35, attempts=0, type=unified): queue_duration=3.10ms, initial_prefill_elapsed=6794.90ms, post_prefill_elapsed=161.93ms, forward_duration=6956.83ms, entry_time=1796531122.866
[2026-12-06 04:25:29] Structured-output warmup completed for the built-in JSON schema.
[2026-12-06 04:25:29] Warmup ended
[2026-12-06 04:25:29] INFO:     Application startup complete.
[2026-12-06 04:25:29] INFO:     Uvicorn running on http://127.0.0.1:8001 (Press CTRL+C to quit)
[2026-12-06 04:25:30] INFO:     127.0.0.1:33096 - "GET /model_info HTTP/1.1" 200 OK
/tmp/sgl-intel/venv/lib/python3.12/site-packages/flashinfer/api_logging.py:2333: RuntimeWarning: CP delta rule heuristic matched but CP dispatch is unavailable: CP delta rule does not support state checkpointing yet; falling back to non-CP delta rule.
  return _inner(*args, **kwargs)
[2026-12-06 04:25:31] INFO:     127.0.0.1:33122 - "GET /health HTTP/1.1" 503 Service Unavailable
[2026-12-06 04:25:34] Prefill batch, #new-seq: 1, #new-token: 128, #cached-token: 0, full token usage: 0.00, mamba usage: 0.25, #running-req: 0, #queue-req: 0, #pending-token: 0, cuda graph: False, input throughput (token/s): 26.79
[2026-12-06 04:25:34] ReqTimeStats(rid=74806cdcf3ef4b2d94cafb75d11c907e, input_len=122, cached_input_len=0, output_len=8, attempts=0, type=unified): queue_duration=0.48ms, initial_prefill_elapsed=3529.09ms, post_prefill_elapsed=31.59ms, forward_duration=3560.67ms, entry_time=1796531130.914
[2026-12-06 04:25:34] INFO:     127.0.0.1:33112 - "POST /v1/chat/completions HTTP/1.1" 200 OK
[2026-12-06 04:25:34] Freezing GC in Tokenizer Manager process. gen0: 472->0, gen1: 2324->0, gen2: 987495->0
[2026-12-06 04:25:34] INFO:     127.0.0.1:33138 - "POST /freeze_gc HTTP/1.1" 200 OK
[2026-12-06 04:25:34] The server is fired up and ready to roll!
[2026-12-06 04:25:34] Freezing GC in Scheduler process. gen0: 3042->0, gen1: 2887->0, gen2: 1121553->0
[2026-12-06 04:25:34] Freezing GC in Detokenizer Manager process. gen0: 451->0, gen1: 1121->0, gen2: 805749->0
[2026-12-06 04:25:35] ReqTimeStats(rid=HEALTH_CHECK_fbbe19404b734f4ebc3fe939dc985524, input_len=1, cached_input_len=0, output_len=1, attempts=0, type=unified): queue_duration=0.43ms, initial_prefill_elapsed=83.60ms, post_prefill_elapsed=0.20ms, forward_duration=83.80ms, entry_time=1796531135.544
[2026-12-06 04:25:35] Prefill batch, #new-seq: 1, #new-token: 64, #cached-token: 0, full token usage: 0.00, mamba usage: 0.00, #running-req: 0, #queue-req: 0, #pending-token: 0, cuda graph: False, input throughput (token/s): 54.00
[2026-12-06 04:25:36] INFO:     127.0.0.1:33144 - "GET /health HTTP/1.1" 200 OK
[2026-12-06 04:25:36] Prefill batch, #new-seq: 1, #new-token: 704, #cached-token: 0, full token usage: 0.00, mamba usage: 0.25, #running-req: 0, #queue-req: 0, #pending-token: 0, cuda graph: False, input throughput (token/s): 594.14
[2026-12-06 04:25:36] ReqTimeStats(rid=c518973d5daa405e8f5e003269738ef4, input_len=667, cached_input_len=0, output_len=5, attempts=0, type=unified): queue_duration=0.49ms, initial_prefill_elapsed=190.10ms, post_prefill_elapsed=15.70ms, forward_duration=205.80ms, entry_time=1796531136.623
[2026-12-06 04:25:36] INFO:     127.0.0.1:33154 - "POST /v1/chat/completions HTTP/1.1" 200 OK
[2026-12-06 04:25:36] Prefill batch, #new-seq: 1, #new-token: 640, #cached-token: 0, full token usage: 0.00, mamba usage: 0.25, #running-req: 0, #queue-req: 0, #pending-token: 0, cuda graph: False, input throughput (token/s): 3619.76
[2026-12-06 04:25:37] ReqTimeStats(rid=028aaae515a042668831c7e85a154e67, input_len=603, cached_input_len=0, output_len=5, attempts=0, type=unified): queue_duration=0.30ms, initial_prefill_elapsed=121.75ms, post_prefill_elapsed=15.53ms, forward_duration=137.28ms, entry_time=1796531136.868
[2026-12-06 04:25:37] INFO:     127.0.0.1:33166 - "POST /v1/chat/completions HTTP/1.1" 200 OK
[2026-12-06 04:25:37] Prefill batch, #new-seq: 1, #new-token: 2048, #cached-token: 0, full token usage: 0.00, mamba usage: 0.25, #running-req: 0, #queue-req: 0, #pending-token: 0, cuda graph: False, input throughput (token/s): 6385.85
[2026-12-06 04:25:37] ReqTimeStats(rid=d1eec8058e1044939eda0c8131a4e0b6, input_len=1987, cached_input_len=0, output_len=16, attempts=0, type=unified): queue_duration=0.43ms, initial_prefill_elapsed=197.19ms, post_prefill_elapsed=138.35ms, forward_duration=335.54ms, entry_time=1796531137.113
[2026-12-06 04:25:37] INFO:     127.0.0.1:33180 - "POST /v1/chat/completions HTTP/1.1" 200 OK
[2026-12-06 04:25:57] Prefill batch, #new-seq: 1, #new-token: 1600, #cached-token: 0, full token usage: 0.00, mamba usage: 0.25, #running-req: 0, #queue-req: 0, #pending-token: 0, cuda graph: False, input throughput (token/s): 77.81
[2026-12-06 04:25:57] ReqTimeStats(rid=c172480cbfb44023ad53df6a12df15db, input_len=1547, cached_input_len=0, output_len=13, attempts=0, type=unified): queue_duration=0.58ms, initial_prefill_elapsed=190.35ms, post_prefill_elapsed=92.58ms, forward_duration=282.93ms, entry_time=1796531157.682
[2026-12-06 04:25:57] INFO:     127.0.0.1:41242 - "POST /v1/chat/completions HTTP/1.1" 200 OK
/tmp/sgl-intel/venv/lib/python3.12/site-packages/flashinfer/api_logging.py:2333: RuntimeWarning: CP delta rule heuristic matched but CP dispatch is unavailable: CP delta rule does not support state checkpointing yet; falling back to non-CP delta rule.
  return _inner(*args, **kwargs)
[2026-12-06 04:26:03] Prefill batch, #new-seq: 1, #new-token: 4352, #cached-token: 0, full token usage: 0.00, mamba usage: 0.44, #running-req: 0, #queue-req: 0, #pending-token: 0, cuda graph: False, input throughput (token/s): 712.40
[2026-12-06 04:26:04] Prefill batch, #new-seq: 1, #new-token: 704, #cached-token: 0, full token usage: 0.01, mamba usage: 0.50, #running-req: 1, #queue-req: 0, #pending-token: 863, cuda graph: False, input throughput (token/s): 950.16
[2026-12-06 04:26:05] Prefill batch, #new-seq: 1, #new-token: 896, #cached-token: 0, full token usage: 0.01, mamba usage: 0.50, #running-req: 1, #queue-req: 0, #pending-token: 0, cuda graph: False, input throughput (token/s): 2904.36
[2026-12-06 04:26:05] Decode batch, #running-req: 2, #full token: 6016, full token usage: 0.01, mamba num: 8, mamba usage: 0.50, accept len: 2.48, accept rate: 0.49, cuda graph: True, gen throughput (token/s): 2.43, #queue-req: 0
[2026-12-06 04:26:05] ReqTimeStats(rid=a169ebe8b9df422aae597de24545172d, input_len=1567, cached_input_len=0, output_len=10, attempts=0, type=unified): queue_duration=0.56ms, initial_prefill_elapsed=1633.35ms, post_prefill_elapsed=75.16ms, forward_duration=1708.51ms, entry_time=1796531163.398
[2026-12-06 04:26:05] INFO:     127.0.0.1:41262 - "POST /v1/chat/completions HTTP/1.1" 200 OK
[2026-12-06 04:26:06] Prefill batch, #new-seq: 1, #new-token: 896, #cached-token: 704, full token usage: 0.01, mamba usage: 0.50, #running-req: 1, #queue-req: 0, #pending-token: 0, cuda graph: False, input throughput (token/s): 903.99
[2026-12-06 04:26:06] ReqTimeStats(rid=12187395664b4bccba51da44a7042b86, input_len=1595, cached_input_len=704, output_len=11, attempts=0, type=unified): queue_duration=0.48ms, initial_prefill_elapsed=584.68ms, post_prefill_elapsed=55.50ms, forward_duration=640.17ms, entry_time=1796531165.438
[2026-12-06 04:26:06] INFO:     127.0.0.1:34954 - "POST /v1/chat/completions HTTP/1.1" 200 OK
[2026-12-06 04:26:06] Decode batch, #running-req: 1, #full token: 4480, full token usage: 0.00, mamba num: 4, mamba usage: 0.25, accept len: 1.91, accept rate: 0.30, cuda graph: True, gen throughput (token/s): 72.98, #queue-req: 0
[2026-12-06 04:26:06] Prefill batch, #new-seq: 1, #new-token: 960, #cached-token: 704, full token usage: 0.01, mamba usage: 0.50, #running-req: 1, #queue-req: 0, #pending-token: 0, cuda graph: False, input throughput (token/s): 1566.89
[2026-12-06 04:26:06] ReqTimeStats(rid=1384bcac777d46bb8f61330a96663c93, input_len=1624, cached_input_len=704, output_len=11, attempts=0, type=unified): queue_duration=0.60ms, initial_prefill_elapsed=160.98ms, post_prefill_elapsed=110.63ms, forward_duration=271.61ms, entry_time=1796531166.474
[2026-12-06 04:26:06] INFO:     127.0.0.1:34970 - "POST /v1/chat/completions HTTP/1.1" 200 OK
[2026-12-06 04:26:07] Prefill batch, #new-seq: 1, #new-token: 960, #cached-token: 704, full token usage: 0.01, mamba usage: 0.50, #running-req: 1, #queue-req: 0, #pending-token: 0, cuda graph: False, input throughput (token/s): 1684.31
[2026-12-06 04:26:07] ReqTimeStats(rid=57f70b8516ed4d02bce27ae2e4a34090, input_len=1654, cached_input_len=704, output_len=11, attempts=0, type=unified): queue_duration=0.44ms, initial_prefill_elapsed=160.58ms, post_prefill_elapsed=74.57ms, forward_duration=235.15ms, entry_time=1796531167.045
[2026-12-06 04:26:07] Decode batch, #running-req: 2, #full token: 4544, full token usage: 0.00, mamba num: 4, mamba usage: 0.25, accept len: 2.00, accept rate: 0.33, cuda graph: True, gen throughput (token/s): 104.34, #queue-req: 0
[2026-12-06 04:26:07] INFO:     127.0.0.1:34974 - "POST /v1/chat/completions HTTP/1.1" 200 OK
[2026-12-06 04:26:07] Prefill batch, #new-seq: 1, #new-token: 960, #cached-token: 704, full token usage: 0.01, mamba usage: 0.50, #running-req: 1, #queue-req: 0, #pending-token: 0, cuda graph: False, input throughput (token/s): 1583.48
[2026-12-06 04:26:07] ReqTimeStats(rid=2a91ee166a0b4fb3b98acace47e4854f, input_len=1656, cached_input_len=704, output_len=11, attempts=0, type=unified): queue_duration=0.45ms, initial_prefill_elapsed=162.59ms, post_prefill_elapsed=93.02ms, forward_duration=255.62ms, entry_time=1796531167.649
[2026-12-06 04:26:07] INFO:     127.0.0.1:34978 - "POST /v1/chat/completions HTTP/1.1" 200 OK
[2026-12-06 04:26:08] Decode batch, #running-req: 1, #full token: 4608, full token usage: 0.00, mamba num: 4, mamba usage: 0.25, accept len: 1.77, accept rate: 0.26, cuda graph: True, gen throughput (token/s): 101.57, #queue-req: 0
[2026-12-06 04:26:08] Prefill batch, #new-seq: 1, #new-token: 960, #cached-token: 704, full token usage: 0.01, mamba usage: 0.50, #running-req: 1, #queue-req: 0, #pending-token: 0, cuda graph: False, input throughput (token/s): 1588.21
[2026-12-06 04:26:08] ReqTimeStats(rid=e404ae37489440c9a1af4a66dc8d2158, input_len=1658, cached_input_len=704, output_len=11, attempts=0, type=unified): queue_duration=0.42ms, initial_prefill_elapsed=161.67ms, post_prefill_elapsed=93.52ms, forward_duration=255.19ms, entry_time=1796531168.254
[2026-12-06 04:26:08] INFO:     127.0.0.1:34984 - "POST /v1/chat/completions HTTP/1.1" 200 OK
[2026-12-06 04:26:09] Prefill batch, #new-seq: 1, #new-token: 960, #cached-token: 704, full token usage: 0.01, mamba usage: 0.50, #running-req: 1, #queue-req: 0, #pending-token: 0, cuda graph: False, input throughput (token/s): 1589.18
[2026-12-06 04:26:09] Decode batch, #running-req: 2, #full token: 6400, full token usage: 0.01, mamba num: 8, mamba usage: 0.50, accept len: 1.69, accept rate: 0.23, cuda graph: True, gen throughput (token/s): 84.82, #queue-req: 0
[2026-12-06 04:26:09] ReqTimeStats(rid=10892c0ecaa54d8cb58607690ff65c8b, input_len=1659, cached_input_len=704, output_len=11, attempts=0, type=unified): queue_duration=0.41ms, initial_prefill_elapsed=161.72ms, post_prefill_elapsed=129.93ms, forward_duration=291.64ms, entry_time=1796531168.858
[2026-12-06 04:26:09] INFO:     127.0.0.1:34988 - "POST /v1/chat/completions HTTP/1.1" 200 OK
[2026-12-06 04:26:09] Prefill batch, #new-seq: 1, #new-token: 960, #cached-token: 704, full token usage: 0.01, mamba usage: 0.50, #running-req: 1, #queue-req: 0, #pending-token: 0, cuda graph: False, input throughput (token/s): 1625.31
[2026-12-06 04:26:09] ReqTimeStats(rid=60bd6596958f4bee905c370a57df9ea1, input_len=1660, cached_input_len=704, output_len=11, attempts=0, type=unified): queue_duration=0.45ms, initial_prefill_elapsed=161.85ms, post_prefill_elapsed=56.13ms, forward_duration=217.98ms, entry_time=1796531169.449
[2026-12-06 04:26:09] INFO:     127.0.0.1:34994 - "POST /v1/chat/completions HTTP/1.1" 200 OK
[2026-12-06 04:26:10] Prefill batch, #new-seq: 1, #new-token: 960, #cached-token: 704, full token usage: 0.01, mamba usage: 0.50, #running-req: 1, #queue-req: 0, #pending-token: 0, cuda graph: False, input throughput (token/s): 2365.56
[2026-12-06 04:26:10] Decode batch, #running-req: 2, #full token: 6464, full token usage: 0.01, mamba num: 8, mamba usage: 0.50, accept len: 1.96, accept rate: 0.32, cuda graph: True, gen throughput (token/s): 102.23, #queue-req: 0
[2026-12-06 04:26:10] ReqTimeStats(rid=03d5302083ba4370b2495722ddd85155, input_len=1660, cached_input_len=704, output_len=11, attempts=0, type=unified): queue_duration=0.41ms, initial_prefill_elapsed=161.53ms, post_prefill_elapsed=75.46ms, forward_duration=236.99ms, entry_time=1796531169.855
[2026-12-06 04:26:10] INFO:     127.0.0.1:35010 - "POST /v1/chat/completions HTTP/1.1" 200 OK
[2026-12-06 04:26:10] Prefill batch, #new-seq: 1, #new-token: 960, #cached-token: 704, full token usage: 0.01, mamba usage: 0.50, #running-req: 1, #queue-req: 0, #pending-token: 0, cuda graph: False, input throughput (token/s): 1353.41
[2026-12-06 04:26:10] ReqTimeStats(rid=491dd8da0f6249eb868541257ae83f7c, input_len=1660, cached_input_len=704, output_len=21, attempts=0, type=unified): queue_duration=0.43ms, initial_prefill_elapsed=161.11ms, post_prefill_elapsed=110.75ms, forward_duration=271.86ms, entry_time=1796531170.565
[2026-12-06 04:26:10] INFO:     127.0.0.1:40724 - "POST /v1/chat/completions HTTP/1.1" 200 OK
[2026-12-06 04:26:10] Decode batch, #running-req: 1, #full token: 4800, full token usage: 0.00, mamba num: 4, mamba usage: 0.25, accept len: 1.86, accept rate: 0.29, cuda graph: True, gen throughput (token/s): 114.13, #queue-req: 0
[2026-12-06 04:26:11] Prefill batch, #new-seq: 1, #new-token: 1024, #cached-token: 704, full token usage: 0.01, mamba usage: 0.50, #running-req: 1, #queue-req: 0, #pending-token: 0, cuda graph: False, input throughput (token/s): 2018.57
[2026-12-06 04:26:11] ReqTimeStats(rid=f43cff68f17c4814b723fecb8dc9c590, input_len=1670, cached_input_len=704, output_len=11, attempts=0, type=unified): queue_duration=0.41ms, initial_prefill_elapsed=161.82ms, post_prefill_elapsed=109.94ms, forward_duration=271.75ms, entry_time=1796531171.071
[2026-12-06 04:26:11] INFO:     127.0.0.1:40740 - "POST /v1/chat/completions HTTP/1.1" 200 OK
[2026-12-06 04:26:11] Decode batch, #running-req: 1, #full token: 6592, full token usage: 0.01, mamba num: 8, mamba usage: 0.50, accept len: 1.98, accept rate: 0.33, cuda graph: True, gen throughput (token/s): 97.89, #queue-req: 0
[2026-12-06 04:26:11] Prefill batch, #new-seq: 1, #new-token: 1024, #cached-token: 704, full token usage: 0.01, mamba usage: 0.50, #running-req: 1, #queue-req: 0, #pending-token: 0, cuda graph: False, input throughput (token/s): 1693.09
[2026-12-06 04:26:11] ReqTimeStats(rid=74b65f4d6f1c433db8d5d9b7f90d32d0, input_len=1670, cached_input_len=704, output_len=21, attempts=0, type=unified): queue_duration=0.39ms, initial_prefill_elapsed=160.54ms, post_prefill_elapsed=129.78ms, forward_duration=290.33ms, entry_time=1796531171.677
[2026-12-06 04:26:11] INFO:     127.0.0.1:40752 - "POST /v1/chat/completions HTTP/1.1" 200 OK
[2026-12-06 04:26:12] Prefill batch, #new-seq: 1, #new-token: 1024, #cached-token: 704, full token usage: 0.01, mamba usage: 0.50, #running-req: 1, #queue-req: 0, #pending-token: 0, cuda graph: False, input throughput (token/s): 1739.09
[2026-12-06 04:26:12] ReqTimeStats(rid=1c887a10282c46dfafa64493fb1c3cd4, input_len=1680, cached_input_len=704, output_len=21, attempts=0, type=unified): queue_duration=0.42ms, initial_prefill_elapsed=162.40ms, post_prefill_elapsed=129.66ms, forward_duration=292.07ms, entry_time=1796531172.264
[2026-12-06 04:26:12] INFO:     127.0.0.1:40762 - "POST /v1/chat/completions HTTP/1.1" 200 OK
[2026-12-06 04:26:12] Decode batch, #running-req: 1, #full token: 4992, full token usage: 0.00, mamba num: 4, mamba usage: 0.25, accept len: 2.23, accept rate: 0.41, cuda graph: True, gen throughput (token/s): 147.30, #queue-req: 0
[2026-12-06 04:26:13] Prefill batch, #new-seq: 1, #new-token: 1024, #cached-token: 704, full token usage: 0.01, mamba usage: 0.50, #running-req: 1, #queue-req: 0, #pending-token: 0, cuda graph: False, input throughput (token/s): 1688.96
[2026-12-06 04:26:13] ReqTimeStats(rid=8a6123ca1ded4783be7ef2c1157f840b, input_len=1690, cached_input_len=704, output_len=21, attempts=0, type=unified): queue_duration=0.41ms, initial_prefill_elapsed=162.51ms, post_prefill_elapsed=129.42ms, forward_duration=291.94ms, entry_time=1796531172.870
[2026-12-06 04:26:13] INFO:     127.0.0.1:40776 - "POST /v1/chat/completions HTTP/1.1" 200 OK
[2026-12-06 04:26:13] Decode batch, #running-req: 1, #full token: 6784, full token usage: 0.01, mamba num: 8, mamba usage: 0.50, accept len: 2.00, accept rate: 0.33, cuda graph: True, gen throughput (token/s): 100.86, #queue-req: 0
[2026-12-06 04:26:13] Prefill batch, #new-seq: 1, #new-token: 1024, #cached-token: 704, full token usage: 0.01, mamba usage: 0.50, #running-req: 1, #queue-req: 0, #pending-token: 0, cuda graph: False, input throughput (token/s): 1691.29
[2026-12-06 04:26:13] ReqTimeStats(rid=ef26cf65b94344c1b7e197212904a191, input_len=1690, cached_input_len=704, output_len=21, attempts=0, type=unified): queue_duration=0.39ms, initial_prefill_elapsed=162.61ms, post_prefill_elapsed=129.48ms, forward_duration=292.09ms, entry_time=1796531173.476
[2026-12-06 04:26:13] INFO:     127.0.0.1:40784 - "POST /v1/chat/completions HTTP/1.1" 200 OK
[2026-12-06 04:26:14] Prefill batch, #new-seq: 1, #new-token: 1024, #cached-token: 704, full token usage: 0.01, mamba usage: 0.50, #running-req: 1, #queue-req: 0, #pending-token: 0, cuda graph: False, input throughput (token/s): 1726.98
[2026-12-06 04:26:14] ReqTimeStats(rid=ad77e3ca99eb4c5bbb8bfa31b760d6f0, input_len=1700, cached_input_len=704, output_len=21, attempts=0, type=unified): queue_duration=0.45ms, initial_prefill_elapsed=163.24ms, post_prefill_elapsed=125.91ms, forward_duration=289.14ms, entry_time=1796531174.068
[2026-12-06 04:26:14] INFO:     127.0.0.1:40794 - "POST /v1/chat/completions HTTP/1.1" 200 OK
[2026-12-06 04:26:14] Decode batch, #running-req: 1, #full token: 5120, full token usage: 0.00, mamba num: 4, mamba usage: 0.25, accept len: 2.34, accept rate: 0.45, cuda graph: True, gen throughput (token/s): 154.33, #queue-req: 0
[2026-12-06 04:26:14] Prefill batch, #new-seq: 1, #new-token: 1024, #cached-token: 704, full token usage: 0.01, mamba usage: 0.50, #running-req: 1, #queue-req: 0, #pending-token: 0, cuda graph: False, input throughput (token/s): 1702.43
[2026-12-06 04:26:14] ReqTimeStats(rid=917b8299980d4f5a8a35c9b49f12b161, input_len=1700, cached_input_len=704, output_len=21, attempts=0, type=unified): queue_duration=0.39ms, initial_prefill_elapsed=162.42ms, post_prefill_elapsed=111.23ms, forward_duration=273.66ms, entry_time=1796531174.670
[2026-12-06 04:26:14] INFO:     127.0.0.1:40806 - "POST /v1/chat/completions HTTP/1.1" 200 OK
[2026-12-06 04:26:15] Decode batch, #running-req: 1, #full token: 6912, full token usage: 0.01, mamba num: 8, mamba usage: 0.50, accept len: 2.38, accept rate: 0.46, cuda graph: True, gen throughput (token/s): 117.63, #queue-req: 0
[2026-12-06 04:26:15] Prefill batch, #new-seq: 1, #new-token: 1024, #cached-token: 704, full token usage: 0.01, mamba usage: 0.50, #running-req: 1, #queue-req: 0, #pending-token: 0, cuda graph: False, input throughput (token/s): 1688.44
[2026-12-06 04:26:15] ReqTimeStats(rid=009a04022c524fa68b236d1a532cbb02, input_len=1700, cached_input_len=704, output_len=21, attempts=0, type=unified): queue_duration=0.41ms, initial_prefill_elapsed=164.42ms, post_prefill_elapsed=112.31ms, forward_duration=276.73ms, entry_time=1796531175.275
[2026-12-06 04:26:15] INFO:     127.0.0.1:40814 - "POST /v1/chat/completions HTTP/1.1" 200 OK
[2026-12-06 04:26:16] Prefill batch, #new-seq: 1, #new-token: 1024, #cached-token: 704, full token usage: 0.01, mamba usage: 0.50, #running-req: 1, #queue-req: 0, #pending-token: 0, cuda graph: False, input throughput (token/s): 1730.86
[2026-12-06 04:26:16] ReqTimeStats(rid=6014ab947bc641a4ac8fd8e5535c923a, input_len=1700, cached_input_len=704, output_len=21, attempts=0, type=unified): queue_duration=0.47ms, initial_prefill_elapsed=162.81ms, post_prefill_elapsed=129.86ms, forward_duration=292.67ms, entry_time=1796531175.868
[2026-12-06 04:26:16] INFO:     127.0.0.1:40824 - "POST /v1/chat/completions HTTP/1.1" 200 OK
[2026-12-06 04:26:16] Decode batch, #running-req: 1, #full token: 5312, full token usage: 0.01, mamba num: 4, mamba usage: 0.25, accept len: 2.24, accept rate: 0.41, cuda graph: True, gen throughput (token/s): 144.20, #queue-req: 0
[2026-12-06 04:26:16] Prefill batch, #new-seq: 1, #new-token: 1024, #cached-token: 704, full token usage: 0.01, mamba usage: 0.50, #running-req: 1, #queue-req: 0, #pending-token: 0, cuda graph: False, input throughput (token/s): 1718.37
[2026-12-06 04:26:16] ReqTimeStats(rid=bdfad012c7644a729d70ce37fa022e88, input_len=1700, cached_input_len=704, output_len=21, attempts=0, type=unified): queue_duration=0.42ms, initial_prefill_elapsed=164.62ms, post_prefill_elapsed=106.69ms, forward_duration=271.31ms, entry_time=1796531176.462
[2026-12-06 04:26:16] INFO:     127.0.0.1:40828 - "POST /v1/chat/completions HTTP/1.1" 200 OK
[2026-12-06 04:26:17] Prefill batch, #new-seq: 1, #new-token: 1024, #cached-token: 704, full token usage: 0.01, mamba usage: 0.50, #running-req: 1, #queue-req: 0, #pending-token: 0, cuda graph: False, input throughput (token/s): 1704.10
[2026-12-06 04:26:17] Decode batch, #running-req: 2, #full token: 7104, full token usage: 0.01, mamba num: 8, mamba usage: 0.50, accept len: 2.46, accept rate: 0.49, cuda graph: True, gen throughput (token/s): 121.19, #queue-req: 0
[2026-12-06 04:26:17] ReqTimeStats(rid=187a74ef7a2b40b496462aad6c391210, input_len=1700, cached_input_len=704, output_len=11, attempts=0, type=unified): queue_duration=0.46ms, initial_prefill_elapsed=162.97ms, post_prefill_elapsed=93.31ms, forward_duration=256.28ms, entry_time=1796531177.065
[2026-12-06 04:26:17] INFO:     127.0.0.1:40838 - "POST /v1/chat/completions HTTP/1.1" 200 OK
[2026-12-06 04:26:17] Prefill batch, #new-seq: 1, #new-token: 1024, #cached-token: 704, full token usage: 0.01, mamba usage: 0.50, #running-req: 1, #queue-req: 0, #pending-token: 0, cuda graph: False, input throughput (token/s): 1697.64
[2026-12-06 04:26:17] ReqTimeStats(rid=88be4c86e37f4421b0e8a02b5577f72d, input_len=1690, cached_input_len=704, output_len=21, attempts=0, type=unified): queue_duration=0.40ms, initial_prefill_elapsed=161.26ms, post_prefill_elapsed=108.79ms, forward_duration=270.05ms, entry_time=1796531177.670
[2026-12-06 04:26:17] INFO:     127.0.0.1:40850 - "POST /v1/chat/completions HTTP/1.1" 200 OK
[2026-12-06 04:26:18] Decode batch, #running-req: 1, #full token: 5504, full token usage: 0.01, mamba num: 4, mamba usage: 0.25, accept len: 2.37, accept rate: 0.46, cuda graph: True, gen throughput (token/s): 149.86, #queue-req: 0
[2026-12-06 04:26:18] Prefill batch, #new-seq: 1, #new-token: 1024, #cached-token: 704, full token usage: 0.01, mamba usage: 0.50, #running-req: 1, #queue-req: 0, #pending-token: 0, cuda graph: False, input throughput (token/s): 1708.79
[2026-12-06 04:26:18] ReqTimeStats(rid=b1299262e82744d192ea72aab61cd0e4, input_len=1690, cached_input_len=704, output_len=21, attempts=0, type=unified): queue_duration=0.40ms, initial_prefill_elapsed=160.98ms, post_prefill_elapsed=146.01ms, forward_duration=306.99ms, entry_time=1796531178.269
[2026-12-06 04:26:18] INFO:     127.0.0.1:40860 - "POST /v1/chat/completions HTTP/1.1" 200 OK
[2026-12-06 04:26:19] Prefill batch, #new-seq: 1, #new-token: 1024, #cached-token: 704, full token usage: 0.01, mamba usage: 0.50, #running-req: 1, #queue-req: 0, #pending-token: 0, cuda graph: False, input throughput (token/s): 1738.11
[2026-12-06 04:26:19] Decode batch, #running-req: 2, #full token: 7296, full token usage: 0.01, mamba num: 8, mamba usage: 0.50, accept len: 2.16, accept rate: 0.39, cuda graph: True, gen throughput (token/s): 111.32, #queue-req: 0
[2026-12-06 04:26:19] ReqTimeStats(rid=3d97c36c0801464ebe288476653ce6ac, input_len=1690, cached_input_len=704, output_len=21, attempts=0, type=unified): queue_duration=0.42ms, initial_prefill_elapsed=161.10ms, post_prefill_elapsed=108.84ms, forward_duration=269.93ms, entry_time=1796531178.858
[2026-12-06 04:26:19] INFO:     127.0.0.1:40870 - "POST /v1/chat/completions HTTP/1.1" 200 OK
[2026-12-06 04:26:19] Prefill batch, #new-seq: 1, #new-token: 1024, #cached-token: 704, full token usage: 0.01, mamba usage: 0.50, #running-req: 1, #queue-req: 0, #pending-token: 0, cuda graph: False, input throughput (token/s): 1666.00
[2026-12-06 04:26:19] ReqTimeStats(rid=5b8b97739f98458899ac89392c99837d, input_len=1690, cached_input_len=704, output_len=21, attempts=0, type=unified): queue_duration=0.40ms, initial_prefill_elapsed=161.42ms, post_prefill_elapsed=126.21ms, forward_duration=287.63ms, entry_time=1796531179.473
[2026-12-06 04:26:19] INFO:     127.0.0.1:40874 - "POST /v1/chat/completions HTTP/1.1" 200 OK
[2026-12-06 04:26:19] Decode batch, #running-req: 1, #full token: 5632, full token usage: 0.01, mamba num: 4, mamba usage: 0.25, accept len: 2.31, accept rate: 0.44, cuda graph: True, gen throughput (token/s): 152.97, #queue-req: 0
[2026-12-06 04:26:20] Prefill batch, #new-seq: 1, #new-token: 1024, #cached-token: 704, full token usage: 0.01, mamba usage: 0.50, #running-req: 1, #queue-req: 0, #pending-token: 0, cuda graph: False, input throughput (token/s): 1745.44
[2026-12-06 04:26:20] ReqTimeStats(rid=e3c7b99bceca405e969e32bb0728dce9, input_len=1700, cached_input_len=704, output_len=21, attempts=0, type=unified): queue_duration=0.42ms, initial_prefill_elapsed=161.84ms, post_prefill_elapsed=110.12ms, forward_duration=271.95ms, entry_time=1796531180.059
[2026-12-06 04:26:20] INFO:     127.0.0.1:40882 - "POST /v1/chat/completions HTTP/1.1" 200 OK
[2026-12-06 04:26:20] Decode batch, #running-req: 1, #full token: 7424, full token usage: 0.01, mamba num: 8, mamba usage: 0.50, accept len: 2.21, accept rate: 0.40, cuda graph: True, gen throughput (token/s): 109.53, #queue-req: 0
[2026-12-06 04:26:20] Prefill batch, #new-seq: 1, #new-token: 1024, #cached-token: 704, full token usage: 0.01, mamba usage: 0.50, #running-req: 1, #queue-req: 0, #pending-token: 0, cuda graph: False, input throughput (token/s): 1698.29
[2026-12-06 04:26:20] ReqTimeStats(rid=658a92b5070a401eab8db7588fef5776, input_len=1700, cached_input_len=704, output_len=21, attempts=0, type=unified): queue_duration=0.42ms, initial_prefill_elapsed=162.24ms, post_prefill_elapsed=128.09ms, forward_duration=290.33ms, entry_time=1796531180.661
[2026-12-06 04:26:20] INFO:     127.0.0.1:45260 - "POST /v1/chat/completions HTTP/1.1" 200 OK
[2026-12-06 04:26:21] Prefill batch, #new-seq: 1, #new-token: 1152, #cached-token: 704, full token usage: 0.01, mamba usage: 0.50, #running-req: 1, #queue-req: 0, #pending-token: 0, cuda graph: False, input throughput (token/s): 1824.52
[2026-12-06 04:26:21] ReqTimeStats(rid=0ac2a839a5e14ab096d7ed6180ca52a0, input_len=1849, cached_input_len=704, output_len=21, attempts=0, type=unified): queue_duration=0.38ms, initial_prefill_elapsed=175.31ms, post_prefill_elapsed=109.59ms, forward_duration=284.90ms, entry_time=1796531181.280
[2026-12-06 04:26:21] INFO:     127.0.0.1:45266 - "POST /v1/chat/completions HTTP/1.1" 200 OK
[2026-12-06 04:26:21] Decode batch, #running-req: 1, #full token: 5824, full token usage: 0.01, mamba num: 4, mamba usage: 0.25, accept len: 2.29, accept rate: 0.43, cuda graph: True, gen throughput (token/s): 147.30, #queue-req: 0
[2026-12-06 04:26:22] Prefill batch, #new-seq: 1, #new-token: 1024, #cached-token: 704, full token usage: 0.01, mamba usage: 0.50, #running-req: 1, #queue-req: 0, #pending-token: 0, cuda graph: False, input throughput (token/s): 1803.64
[2026-12-06 04:26:22] ReqTimeStats(rid=95b4ebd601da45218df06f3b14a45b2c, input_len=1700, cached_input_len=704, output_len=21, attempts=0, type=unified): queue_duration=0.42ms, initial_prefill_elapsed=162.72ms, post_prefill_elapsed=128.01ms, forward_duration=290.73ms, entry_time=1796531181.860
[2026-12-06 04:26:22] INFO:     127.0.0.1:45268 - "POST /v1/chat/completions HTTP/1.1" 200 OK
[2026-12-06 04:26:22] Decode batch, #running-req: 1, #full token: 7616, full token usage: 0.01, mamba num: 8, mamba usage: 0.50, accept len: 2.46, accept rate: 0.49, cuda graph: True, gen throughput (token/s): 124.95, #queue-req: 0
[2026-12-06 04:26:22] Prefill batch, #new-seq: 1, #new-token: 1024, #cached-token: 704, full token usage: 0.01, mamba usage: 0.50, #running-req: 1, #queue-req: 0, #pending-token: 0, cuda graph: False, input throughput (token/s): 1705.91
[2026-12-06 04:26:22] ReqTimeStats(rid=994b9b4fe7e0436caf56ce9bae84c887, input_len=1700, cached_input_len=704, output_len=21, attempts=0, type=unified): queue_duration=0.40ms, initial_prefill_elapsed=162.62ms, post_prefill_elapsed=109.44ms, forward_duration=272.06ms, entry_time=1796531182.460
[2026-12-06 04:26:22] INFO:     127.0.0.1:45284 - "POST /v1/chat/completions HTTP/1.1" 200 OK
[2026-12-06 04:26:23] Prefill batch, #new-seq: 1, #new-token: 1024, #cached-token: 704, full token usage: 0.01, mamba usage: 0.50, #running-req: 1, #queue-req: 0, #pending-token: 0, cuda graph: False, input throughput (token/s): 1701.64
[2026-12-06 04:26:23] ReqTimeStats(rid=491ad6f2c4704e798343d791a720f950, input_len=1700, cached_input_len=704, output_len=21, attempts=0, type=unified): queue_duration=0.50ms, initial_prefill_elapsed=162.51ms, post_prefill_elapsed=107.29ms, forward_duration=269.80ms, entry_time=1796531183.062
[2026-12-06 04:26:23] INFO:     127.0.0.1:45290 - "POST /v1/chat/completions HTTP/1.1" 200 OK
[2026-12-06 04:26:23] Decode batch, #running-req: 1, #full token: 6016, full token usage: 0.01, mamba num: 4, mamba usage: 0.25, accept len: 3.04, accept rate: 0.68, cuda graph: True, gen throughput (token/s): 196.06, #queue-req: 0
[2026-12-06 04:26:23] Prefill batch, #new-seq: 1, #new-token: 1024, #cached-token: 704, full token usage: 0.01, mamba usage: 0.50, #running-req: 1, #queue-req: 0, #pending-token: 0, cuda graph: False, input throughput (token/s): 1723.33
[2026-12-06 04:26:23] ReqTimeStats(rid=996674e678bc49b2b13d547ca3ef332c, input_len=1700, cached_input_len=704, output_len=21, attempts=0, type=unified): queue_duration=0.43ms, initial_prefill_elapsed=162.06ms, post_prefill_elapsed=125.71ms, forward_duration=287.77ms, entry_time=1796531183.657
[2026-12-06 04:26:23] INFO:     127.0.0.1:45306 - "POST /v1/chat/completions HTTP/1.1" 200 OK
[2026-12-06 04:26:24] Decode batch, #running-req: 1, #full token: 6144, full token usage: 0.01, mamba num: 4, mamba usage: 0.25, accept len: 2.77, accept rate: 0.59, cuda graph: True, gen throughput (token/s): 165.57, #queue-req: 0
[2026-12-06 04:26:24] Prefill batch, #new-seq: 1, #new-token: 1024, #cached-token: 704, full token usage: 0.01, mamba usage: 0.50, #running-req: 1, #queue-req: 0, #pending-token: 0, cuda graph: False, input throughput (token/s): 1709.47
[2026-12-06 04:26:24] ReqTimeStats(rid=d25528535b7f41c1972cfe80c7dcb556, input_len=1700, cached_input_len=704, output_len=21, attempts=0, type=unified): queue_duration=0.40ms, initial_prefill_elapsed=161.44ms, post_prefill_elapsed=107.67ms, forward_duration=269.11ms, entry_time=1796531184.257
[2026-12-06 04:26:24] INFO:     127.0.0.1:45318 - "POST /v1/chat/completions HTTP/1.1" 200 OK
[2026-12-06 04:26:25] Prefill batch, #new-seq: 1, #new-token: 1024, #cached-token: 704, full token usage: 0.01, mamba usage: 0.50, #running-req: 1, #queue-req: 0, #pending-token: 0, cuda graph: False, input throughput (token/s): 1702.22
[2026-12-06 04:26:25] ReqTimeStats(rid=157319ad80464bc49374bba8d55ec99c, input_len=1700, cached_input_len=704, output_len=21, attempts=0, type=unified): queue_duration=0.42ms, initial_prefill_elapsed=162.70ms, post_prefill_elapsed=126.89ms, forward_duration=289.59ms, entry_time=1796531184.857
[2026-12-06 04:26:25] INFO:     127.0.0.1:45332 - "POST /v1/chat/completions HTTP/1.1" 200 OK
[2026-12-06 04:26:25] Decode batch, #running-req: 1, #full token: 6208, full token usage: 0.01, mamba num: 4, mamba usage: 0.25, accept len: 2.69, accept rate: 0.56, cuda graph: True, gen throughput (token/s): 150.66, #queue-req: 0
[2026-12-06 04:26:25] Prefill batch, #new-seq: 1, #new-token: 1024, #cached-token: 704, full token usage: 0.01, mamba usage: 0.50, #running-req: 1, #queue-req: 0, #pending-token: 0, cuda graph: False, input throughput (token/s): 1704.43
[2026-12-06 04:26:25] ReqTimeStats(rid=9b8e0dd554624898830d7c7166235e19, input_len=1700, cached_input_len=704, output_len=21, attempts=0, type=unified): queue_duration=0.42ms, initial_prefill_elapsed=162.12ms, post_prefill_elapsed=126.21ms, forward_duration=288.33ms, entry_time=1796531185.458
[2026-12-06 04:26:25] INFO:     127.0.0.1:45346 - "POST /v1/chat/completions HTTP/1.1" 200 OK
[2026-12-06 04:26:26] Decode batch, #running-req: 1, #full token: 6272, full token usage: 0.01, mamba num: 4, mamba usage: 0.25, accept len: 1.90, accept rate: 0.30, cuda graph: True, gen throughput (token/s): 113.33, #queue-req: 0
[2026-12-06 04:26:26] Prefill batch, #new-seq: 1, #new-token: 1024, #cached-token: 704, full token usage: 0.01, mamba usage: 0.50, #running-req: 1, #queue-req: 0, #pending-token: 0, cuda graph: False, input throughput (token/s): 1706.48
[2026-12-06 04:26:26] ReqTimeStats(rid=a27423007b644fa58bd44ff657947a15, input_len=1700, cached_input_len=704, output_len=21, attempts=0, type=unified): queue_duration=0.47ms, initial_prefill_elapsed=162.44ms, post_prefill_elapsed=128.25ms, forward_duration=290.69ms, entry_time=1796531186.058
[2026-12-06 04:26:26] INFO:     127.0.0.1:45348 - "POST /v1/chat/completions HTTP/1.1" 200 OK
[2026-12-06 04:26:26] Prefill batch, #new-seq: 1, #new-token: 1024, #cached-token: 704, full token usage: 0.01, mamba usage: 0.50, #running-req: 1, #queue-req: 0, #pending-token: 0, cuda graph: False, input throughput (token/s): 1705.54
[2026-12-06 04:26:26] ReqTimeStats(rid=f2a28a2b8db8446191f3a601dbe6fcc3, input_len=1700, cached_input_len=704, output_len=11, attempts=0, type=unified): queue_duration=0.41ms, initial_prefill_elapsed=162.27ms, post_prefill_elapsed=73.35ms, forward_duration=235.62ms, entry_time=1796531186.659
[2026-12-06 04:26:26] INFO:     127.0.0.1:45350 - "POST /v1/chat/completions HTTP/1.1" 200 OK
[2026-12-06 04:26:27] Decode batch, #running-req: 1, #full token: 6400, full token usage: 0.01, mamba num: 4, mamba usage: 0.25, accept len: 2.40, accept rate: 0.47, cuda graph: True, gen throughput (token/s): 130.15, #queue-req: 0
[2026-12-06 04:26:27] Prefill batch, #new-seq: 1, #new-token: 1024, #cached-token: 704, full token usage: 0.01, mamba usage: 0.50, #running-req: 1, #queue-req: 0, #pending-token: 0, cuda graph: False, input throughput (token/s): 1718.81
[2026-12-06 04:26:27] ReqTimeStats(rid=0d21f3d9261447efadb8e9954049c058, input_len=1690, cached_input_len=704, output_len=21, attempts=0, type=unified): queue_duration=0.43ms, initial_prefill_elapsed=162.46ms, post_prefill_elapsed=110.45ms, forward_duration=272.91ms, entry_time=1796531187.254
[2026-12-06 04:26:27] INFO:     127.0.0.1:45360 - "POST /v1/chat/completions HTTP/1.1" 200 OK
[2026-12-06 04:26:27] Decode batch, #running-req: 1, #full token: 6464, full token usage: 0.01, mamba num: 4, mamba usage: 0.25, accept len: 2.38, accept rate: 0.46, cuda graph: True, gen throughput (token/s): 139.10, #queue-req: 0
[2026-12-06 04:26:28] Prefill batch, #new-seq: 1, #new-token: 1024, #cached-token: 704, full token usage: 0.01, mamba usage: 0.50, #running-req: 1, #queue-req: 0, #pending-token: 0, cuda graph: False, input throughput (token/s): 1704.49
[2026-12-06 04:26:28] ReqTimeStats(rid=b1b26667e18e460aa7adb605f6482c78, input_len=1690, cached_input_len=704, output_len=21, attempts=0, type=unified): queue_duration=0.41ms, initial_prefill_elapsed=162.95ms, post_prefill_elapsed=128.64ms, forward_duration=291.60ms, entry_time=1796531187.854
[2026-12-06 04:26:28] INFO:     127.0.0.1:45362 - "POST /v1/chat/completions HTTP/1.1" 200 OK
[2026-12-06 04:26:28] Prefill batch, #new-seq: 1, #new-token: 1024, #cached-token: 704, full token usage: 0.01, mamba usage: 0.50, #running-req: 1, #queue-req: 0, #pending-token: 0, cuda graph: False, input throughput (token/s): 1667.72
[2026-12-06 04:26:28] ReqTimeStats(rid=3917eaa29066425c90b81eb711d9fb83, input_len=1690, cached_input_len=704, output_len=21, attempts=0, type=unified): queue_duration=0.46ms, initial_prefill_elapsed=163.95ms, post_prefill_elapsed=111.34ms, forward_duration=275.29ms, entry_time=1796531188.467
[2026-12-06 04:26:28] INFO:     127.0.0.1:45370 - "POST /v1/chat/completions HTTP/1.1" 200 OK
[2026-12-06 04:26:28] Decode batch, #running-req: 1, #full token: 6592, full token usage: 0.01, mamba num: 4, mamba usage: 0.25, accept len: 2.29, accept rate: 0.43, cuda graph: True, gen throughput (token/s): 126.42, #queue-req: 0
[2026-12-06 04:26:29] Prefill batch, #new-seq: 1, #new-token: 1024, #cached-token: 704, full token usage: 0.01, mamba usage: 0.50, #running-req: 1, #queue-req: 0, #pending-token: 0, cuda graph: False, input throughput (token/s): 1731.86
[2026-12-06 04:26:29] ReqTimeStats(rid=154e124649084a43987a2a9b9d8a87c7, input_len=1690, cached_input_len=704, output_len=21, attempts=0, type=unified): queue_duration=0.43ms, initial_prefill_elapsed=162.83ms, post_prefill_elapsed=109.66ms, forward_duration=272.49ms, entry_time=1796531189.060
[2026-12-06 04:26:29] INFO:     127.0.0.1:45384 - "POST /v1/chat/completions HTTP/1.1" 200 OK
[2026-12-06 04:26:29] Decode batch, #running-req: 1, #full token: 6656, full token usage: 0.01, mamba num: 4, mamba usage: 0.25, accept len: 2.47, accept rate: 0.49, cuda graph: True, gen throughput (token/s): 143.20, #queue-req: 0
[2026-12-06 04:26:29] Prefill batch, #new-seq: 1, #new-token: 1024, #cached-token: 704, full token usage: 0.01, mamba usage: 0.50, #running-req: 1, #queue-req: 0, #pending-token: 0, cuda graph: False, input throughput (token/s): 1701.81
[2026-12-06 04:26:29] ReqTimeStats(rid=0c68e5c814aa4d2aa67194eb2cd08511, input_len=1700, cached_input_len=704, output_len=21, attempts=0, type=unified): queue_duration=0.45ms, initial_prefill_elapsed=163.05ms, post_prefill_elapsed=110.80ms, forward_duration=273.85ms, entry_time=1796531189.661
[2026-12-06 04:26:29] INFO:     127.0.0.1:45394 - "POST /v1/chat/completions HTTP/1.1" 200 OK
[2026-12-06 04:26:30] Prefill batch, #new-seq: 1, #new-token: 1024, #cached-token: 704, full token usage: 0.01, mamba usage: 0.50, #running-req: 1, #queue-req: 0, #pending-token: 0, cuda graph: False, input throughput (token/s): 1729.51
[2026-12-06 04:26:30] ReqTimeStats(rid=a00fff0933c2444bb99b81816c94f653, input_len=1700, cached_input_len=704, output_len=21, attempts=0, type=unified): queue_duration=0.46ms, initial_prefill_elapsed=163.64ms, post_prefill_elapsed=111.02ms, forward_duration=274.66ms, entry_time=1796531190.253
[2026-12-06 04:26:30] INFO:     127.0.0.1:45404 - "POST /v1/chat/completions HTTP/1.1" 200 OK
[2026-12-06 04:26:30] Decode batch, #running-req: 1, #full token: 6720, full token usage: 0.01, mamba num: 4, mamba usage: 0.25, accept len: 2.37, accept rate: 0.46, cuda graph: True, gen throughput (token/s): 129.45, #queue-req: 0
[2026-12-06 04:26:31] Prefill batch, #new-seq: 1, #new-token: 1024, #cached-token: 704, full token usage: 0.01, mamba usage: 0.50, #running-req: 1, #queue-req: 0, #pending-token: 0, cuda graph: False, input throughput (token/s): 1682.75
[2026-12-06 04:26:31] ReqTimeStats(rid=6176326db7dd4c838481640887a1b67a, input_len=1700, cached_input_len=704, output_len=21, attempts=0, type=unified): queue_duration=0.46ms, initial_prefill_elapsed=163.32ms, post_prefill_elapsed=112.27ms, forward_duration=275.59ms, entry_time=1796531190.862
[2026-12-06 04:26:31] INFO:     127.0.0.1:56972 - "POST /v1/chat/completions HTTP/1.1" 200 OK
[2026-12-06 04:26:31] Decode batch, #running-req: 1, #full token: 6784, full token usage: 0.01, mamba num: 4, mamba usage: 0.25, accept len: 2.04, accept rate: 0.35, cuda graph: True, gen throughput (token/s): 116.66, #queue-req: 0
[2026-12-06 04:26:31] Prefill batch, #new-seq: 1, #new-token: 1024, #cached-token: 704, full token usage: 0.01, mamba usage: 0.50, #running-req: 1, #queue-req: 0, #pending-token: 0, cuda graph: False, input throughput (token/s): 1718.67
[2026-12-06 04:26:31] ReqTimeStats(rid=93195397e4c64d0eb3ccebe822f02e40, input_len=1700, cached_input_len=704, output_len=21, attempts=0, type=unified): queue_duration=0.50ms, initial_prefill_elapsed=162.79ms, post_prefill_elapsed=111.13ms, forward_duration=273.91ms, entry_time=1796531191.458
[2026-12-06 04:26:31] INFO:     127.0.0.1:56980 - "POST /v1/chat/completions HTTP/1.1" 200 OK
[2026-12-06 04:26:32] Prefill batch, #new-seq: 1, #new-token: 1024, #cached-token: 704, full token usage: 0.01, mamba usage: 0.50, #running-req: 1, #queue-req: 0, #pending-token: 0, cuda graph: False, input throughput (token/s): 1694.55
[2026-12-06 04:26:32] ReqTimeStats(rid=1f2f2f6794d94827bf76464be13f960d, input_len=1700, cached_input_len=704, output_len=21, attempts=0, type=unified): queue_duration=0.46ms, initial_prefill_elapsed=162.12ms, post_prefill_elapsed=126.80ms, forward_duration=288.92ms, entry_time=1796531192.063
[2026-12-06 04:26:32] INFO:     127.0.0.1:56992 - "POST /v1/chat/completions HTTP/1.1" 200 OK
[2026-12-06 04:26:32] Decode batch, #running-req: 1, #full token: 6912, full token usage: 0.01, mamba num: 4, mamba usage: 0.25, accept len: 2.45, accept rate: 0.48, cuda graph: True, gen throughput (token/s): 136.91, #queue-req: 0
[2026-12-06 04:26:32] Prefill batch, #new-seq: 1, #new-token: 1024, #cached-token: 704, full token usage: 0.01, mamba usage: 0.50, #running-req: 1, #queue-req: 0, #pending-token: 0, cuda graph: False, input throughput (token/s): 1698.61
[2026-12-06 04:26:32] ReqTimeStats(rid=b59d9e169c2c4d74a6217f4e5e7e08e8, input_len=1700, cached_input_len=704, output_len=21, attempts=0, type=unified): queue_duration=0.42ms, initial_prefill_elapsed=161.25ms, post_prefill_elapsed=110.87ms, forward_duration=272.12ms, entry_time=1796531192.667
[2026-12-06 04:26:32] INFO:     127.0.0.1:56998 - "POST /v1/chat/completions HTTP/1.1" 200 OK
[2026-12-06 04:26:33] Decode batch, #running-req: 1, #full token: 6976, full token usage: 0.01, mamba num: 4, mamba usage: 0.25, accept len: 2.47, accept rate: 0.49, cuda graph: True, gen throughput (token/s): 143.34, #queue-req: 0
[2026-12-06 04:26:33] Prefill batch, #new-seq: 1, #new-token: 1024, #cached-token: 704, full token usage: 0.01, mamba usage: 0.50, #running-req: 1, #queue-req: 0, #pending-token: 0, cuda graph: False, input throughput (token/s): 1703.06
[2026-12-06 04:26:33] ReqTimeStats(rid=b46d84a6d44c4ba3a72f27a7d5279a6e, input_len=1700, cached_input_len=704, output_len=21, attempts=0, type=unified): queue_duration=0.42ms, initial_prefill_elapsed=161.50ms, post_prefill_elapsed=129.50ms, forward_duration=291.00ms, entry_time=1796531193.268
[2026-12-06 04:26:33] INFO:     127.0.0.1:57000 - "POST /v1/chat/completions HTTP/1.1" 200 OK
[2026-12-06 04:26:34] Prefill batch, #new-seq: 1, #new-token: 1024, #cached-token: 704, full token usage: 0.01, mamba usage: 0.50, #running-req: 1, #queue-req: 0, #pending-token: 0, cuda graph: False, input throughput (token/s): 1724.58
[2026-12-06 04:26:34] ReqTimeStats(rid=99ece7ce18d545a7aa7b81d978ba97c2, input_len=1700, cached_input_len=704, output_len=21, attempts=0, type=unified): queue_duration=0.44ms, initial_prefill_elapsed=163.46ms, post_prefill_elapsed=110.37ms, forward_duration=273.83ms, entry_time=1796531193.860
[2026-12-06 04:26:34] INFO:     127.0.0.1:57010 - "POST /v1/chat/completions HTTP/1.1" 200 OK
[2026-12-06 04:26:34] Decode batch, #running-req: 1, #full token: 7040, full token usage: 0.01, mamba num: 4, mamba usage: 0.25, accept len: 2.11, accept rate: 0.37, cuda graph: True, gen throughput (token/s): 117.34, #queue-req: 0
[2026-12-06 04:26:34] Prefill batch, #new-seq: 1, #new-token: 1024, #cached-token: 704, full token usage: 0.01, mamba usage: 0.50, #running-req: 1, #queue-req: 0, #pending-token: 0, cuda graph: False, input throughput (token/s): 1698.95
[2026-12-06 04:26:34] ReqTimeStats(rid=b91471d3b78a45b29af075d073897bf8, input_len=1700, cached_input_len=704, output_len=21, attempts=0, type=unified): queue_duration=0.46ms, initial_prefill_elapsed=162.65ms, post_prefill_elapsed=127.80ms, forward_duration=290.45ms, entry_time=1796531194.463
[2026-12-06 04:26:34] INFO:     127.0.0.1:57014 - "POST /v1/chat/completions HTTP/1.1" 200 OK
[2026-12-06 04:26:35] Decode batch, #running-req: 1, #full token: 7168, full token usage: 0.01, mamba num: 4, mamba usage: 0.25, accept len: 2.00, accept rate: 0.33, cuda graph: True, gen throughput (token/s): 117.80, #queue-req: 0
[2026-12-06 04:26:35] Prefill batch, #new-seq: 1, #new-token: 1024, #cached-token: 704, full token usage: 0.01, mamba usage: 0.50, #running-req: 1, #queue-req: 0, #pending-token: 0, cuda graph: False, input throughput (token/s): 1725.63
[2026-12-06 04:26:35] ReqTimeStats(rid=6f477095323e4371a125fc22be613bea, input_len=1700, cached_input_len=704, output_len=21, attempts=0, type=unified): queue_duration=0.45ms, initial_prefill_elapsed=162.32ms, post_prefill_elapsed=126.70ms, forward_duration=289.02ms, entry_time=1796531195.057
[2026-12-06 04:26:35] INFO:     127.0.0.1:57024 - "POST /v1/chat/completions HTTP/1.1" 200 OK
[2026-12-06 04:26:35] Prefill batch, #new-seq: 1, #new-token: 1024, #cached-token: 704, full token usage: 0.01, mamba usage: 0.50, #running-req: 1, #queue-req: 0, #pending-token: 0, cuda graph: False, input throughput (token/s): 1707.39
[2026-12-06 04:26:35] ReqTimeStats(rid=87637e60be114e898a702f95ebb48b23, input_len=1700, cached_input_len=704, output_len=21, attempts=0, type=unified): queue_duration=0.46ms, initial_prefill_elapsed=161.81ms, post_prefill_elapsed=91.71ms, forward_duration=253.51ms, entry_time=1796531195.657
[2026-12-06 04:26:35] INFO:     127.0.0.1:57034 - "POST /v1/chat/completions HTTP/1.1" 200 OK
[2026-12-06 04:26:36] Decode batch, #running-req: 1, #full token: 7232, full token usage: 0.01, mamba num: 4, mamba usage: 0.25, accept len: 2.87, accept rate: 0.62, cuda graph: True, gen throughput (token/s): 158.59, #queue-req: 0
[2026-12-06 04:26:36] Prefill batch, #new-seq: 1, #new-token: 1024, #cached-token: 704, full token usage: 0.01, mamba usage: 0.50, #running-req: 1, #queue-req: 0, #pending-token: 0, cuda graph: False, input throughput (token/s): 1701.59
[2026-12-06 04:26:36] ReqTimeStats(rid=cdc10e666d634c578dff89d85f5aceb7, input_len=1700, cached_input_len=704, output_len=21, attempts=0, type=unified): queue_duration=0.45ms, initial_prefill_elapsed=163.86ms, post_prefill_elapsed=110.94ms, forward_duration=274.80ms, entry_time=1796531196.257
[2026-12-06 04:26:36] INFO:     127.0.0.1:57036 - "POST /v1/chat/completions HTTP/1.1" 200 OK
[2026-12-06 04:26:36] Decode batch, #running-req: 1, #full token: 7360, full token usage: 0.01, mamba num: 4, mamba usage: 0.25, accept len: 2.26, accept rate: 0.42, cuda graph: True, gen throughput (token/s): 130.37, #queue-req: 0
[2026-12-06 04:26:37] Prefill batch, #new-seq: 1, #new-token: 1024, #cached-token: 704, full token usage: 0.01, mamba usage: 0.50, #running-req: 1, #queue-req: 0, #pending-token: 0, cuda graph: False, input throughput (token/s): 1697.58
[2026-12-06 04:26:37] ReqTimeStats(rid=ee71ad4e34374f499d7947c54b461a9c, input_len=1700, cached_input_len=704, output_len=21, attempts=0, type=unified): queue_duration=0.44ms, initial_prefill_elapsed=161.44ms, post_prefill_elapsed=92.53ms, forward_duration=253.97ms, entry_time=1796531196.862
[2026-12-06 04:26:37] INFO:     127.0.0.1:57042 - "POST /v1/chat/completions HTTP/1.1" 200 OK
[2026-12-06 04:26:37] ReqTimeStats(rid=9a078e53782e4275b5b354be80d3398b, input_len=4345, cached_input_len=0, output_len=3000, attempts=0, type=unified): queue_duration=0.56ms, initial_prefill_elapsed=5907.38ms, post_prefill_elapsed=33484.04ms, forward_duration=39391.41ms, entry_time=1796531158.074
[2026-12-06 04:26:37] INFO:     127.0.0.1:41256 - "POST /v1/chat/completions HTTP/1.1" 200 OK
[2026-12-06 04:26:37] Prefill batch, #new-seq: 1, #new-token: 1152, #cached-token: 704, full token usage: 0.00, mamba usage: 0.25, #running-req: 1, #queue-req: 1, #pending-token: 0, cuda graph: False, input throughput (token/s): 1799.97
[2026-12-06 04:26:38] Prefill batch, #new-seq: 1, #new-token: 5120, #cached-token: 0, full token usage: 0.01, mamba usage: 0.50, #running-req: 1, #queue-req: 0, #pending-token: 0, cuda graph: False, input throughput (token/s): 11318.85
[2026-12-06 04:26:38] ReqTimeStats(rid=21330d61a3de449faa1f1c98e31485c2, input_len=1849, cached_input_len=704, output_len=21, attempts=0, type=unified): queue_duration=0.40ms, initial_prefill_elapsed=184.38ms, post_prefill_elapsed=526.42ms, forward_duration=710.80ms, entry_time=1796531197.479
[2026-12-06 04:26:38] INFO:     127.0.0.1:57046 - "POST /v1/chat/completions HTTP/1.1" 200 OK
[2026-12-06 04:26:38] Decode batch, #running-req: 1, #full token: 5184, full token usage: 0.00, mamba num: 4, mamba usage: 0.25, accept len: 2.31, accept rate: 0.44, cuda graph: True, gen throughput (token/s): 82.17, #queue-req: 0
[2026-12-06 04:26:38] Prefill batch, #new-seq: 1, #new-token: 1024, #cached-token: 704, full token usage: 0.01, mamba usage: 0.50, #running-req: 1, #queue-req: 0, #pending-token: 0, cuda graph: False, input throughput (token/s): 1977.88
[2026-12-06 04:26:38] ReqTimeStats(rid=1e1b8d48cb2a452eabed470458439995, input_len=1719, cached_input_len=704, output_len=21, attempts=0, type=unified): queue_duration=0.40ms, initial_prefill_elapsed=163.42ms, post_prefill_elapsed=109.29ms, forward_duration=272.70ms, entry_time=1796531198.471
[2026-12-06 04:26:38] INFO:     127.0.0.1:57056 - "POST /v1/chat/completions HTTP/1.1" 200 OK
[2026-12-06 04:26:39] Decode batch, #running-req: 1, #full token: 5248, full token usage: 0.00, mamba num: 4, mamba usage: 0.25, accept len: 2.51, accept rate: 0.50, cuda graph: True, gen throughput (token/s): 147.04, #queue-req: 0
[2026-12-06 04:26:39] Prefill batch, #new-seq: 1, #new-token: 1024, #cached-token: 704, full token usage: 0.01, mamba usage: 0.50, #running-req: 1, #queue-req: 0, #pending-token: 0, cuda graph: False, input throughput (token/s): 1712.26
[2026-12-06 04:26:39] ReqTimeStats(rid=94bfeb9d6eda4fdbbd05a4ff23e853a1, input_len=1719, cached_input_len=704, output_len=21, attempts=0, type=unified): queue_duration=0.39ms, initial_prefill_elapsed=163.30ms, post_prefill_elapsed=126.58ms, forward_duration=289.88ms, entry_time=1796531199.069
[2026-12-06 04:26:39] INFO:     127.0.0.1:57072 - "POST /v1/chat/completions HTTP/1.1" 200 OK
[2026-12-06 04:26:39] Prefill batch, #new-seq: 1, #new-token: 1024, #cached-token: 704, full token usage: 0.01, mamba usage: 0.50, #running-req: 1, #queue-req: 0, #pending-token: 0, cuda graph: False, input throughput (token/s): 1710.95
[2026-12-06 04:26:39] ReqTimeStats(rid=62ccea8958c543b592fa20b50e630240, input_len=1700, cached_input_len=704, output_len=21, attempts=0, type=unified): queue_duration=0.42ms, initial_prefill_elapsed=163.54ms, post_prefill_elapsed=110.77ms, forward_duration=274.31ms, entry_time=1796531199.667
[2026-12-06 04:26:39] INFO:     127.0.0.1:57082 - "POST /v1/chat/completions HTTP/1.1" 200 OK
[2026-12-06 04:26:40] Decode batch, #running-req: 1, #full token: 5376, full token usage: 0.01, mamba num: 4, mamba usage: 0.25, accept len: 3.38, accept rate: 0.79, cuda graph: True, gen throughput (token/s): 189.63, #queue-req: 0
[2026-12-06 04:26:40] Prefill batch, #new-seq: 1, #new-token: 1024, #cached-token: 704, full token usage: 0.01, mamba usage: 0.50, #running-req: 1, #queue-req: 0, #pending-token: 0, cuda graph: False, input throughput (token/s): 1694.30
[2026-12-06 04:26:40] ReqTimeStats(rid=90db35eefdf044709c1d44a540f2cd8d, input_len=1700, cached_input_len=704, output_len=21, attempts=0, type=unified): queue_duration=0.39ms, initial_prefill_elapsed=162.19ms, post_prefill_elapsed=108.24ms, forward_duration=270.43ms, entry_time=1796531200.273
[2026-12-06 04:26:40] INFO:     127.0.0.1:57084 - "POST /v1/chat/completions HTTP/1.1" 200 OK
[2026-12-06 04:26:40] Decode batch, #running-req: 1, #full token: 5504, full token usage: 0.01, mamba num: 4, mamba usage: 0.25, accept len: 3.38, accept rate: 0.79, cuda graph: True, gen throughput (token/s): 198.25, #queue-req: 0
[2026-12-06 04:26:41] Prefill batch, #new-seq: 1, #new-token: 1024, #cached-token: 704, full token usage: 0.01, mamba usage: 0.50, #running-req: 1, #queue-req: 0, #pending-token: 0, cuda graph: False, input throughput (token/s): 1719.32
[2026-12-06 04:26:41] ReqTimeStats(rid=520363b8397d4a3bbd420dd1abde32f2, input_len=1700, cached_input_len=704, output_len=21, attempts=0, type=unified): queue_duration=0.42ms, initial_prefill_elapsed=162.73ms, post_prefill_elapsed=109.39ms, forward_duration=272.12ms, entry_time=1796531200.868
[2026-12-06 04:26:41] INFO:     127.0.0.1:34100 - "POST /v1/chat/completions HTTP/1.1" 200 OK
[2026-12-06 04:26:41] Prefill batch, #new-seq: 1, #new-token: 1024, #cached-token: 704, full token usage: 0.01, mamba usage: 0.50, #running-req: 1, #queue-req: 0, #pending-token: 0, cuda graph: False, input throughput (token/s): 1709.97
[2026-12-06 04:26:41] ReqTimeStats(rid=c520e9c12f6e401cb92da9f9bd4f20f6, input_len=1700, cached_input_len=704, output_len=21, attempts=0, type=unified): queue_duration=0.44ms, initial_prefill_elapsed=163.25ms, post_prefill_elapsed=109.16ms, forward_duration=272.41ms, entry_time=1796531201.466
[2026-12-06 04:26:41] INFO:     127.0.0.1:34114 - "POST /v1/chat/completions HTTP/1.1" 200 OK
[2026-12-06 04:26:41] Decode batch, #running-req: 1, #full token: 5696, full token usage: 0.01, mamba num: 4, mamba usage: 0.25, accept len: 3.50, accept rate: 0.83, cuda graph: True, gen throughput (token/s): 193.16, #queue-req: 0
[2026-12-06 04:26:41] ReqTimeStats(rid=c032aea999614264a54667525b990042, input_len=5101, cached_input_len=0, output_len=566, attempts=0, type=unified): queue_duration=17.98ms, initial_prefill_elapsed=450.84ms, post_prefill_elapsed=3828.43ms, forward_duration=4279.27ms, entry_time=1796531197.648
[2026-12-06 04:26:41] INFO:     127.0.0.1:57054 - "POST /v1/chat/completions HTTP/1.1" 200 OK
[2026-12-06 04:26:43] Prefill batch, #new-seq: 1, #new-token: 8192, #cached-token: 0, full token usage: 0.01, mamba usage: 0.19, #running-req: 0, #queue-req: 0, #pending-token: 3605, cuda graph: False, input throughput (token/s): 5006.77
[2026-12-06 04:26:43] Prefill batch, #new-seq: 1, #new-token: 3648, #cached-token: 0, full token usage: 0.01, mamba usage: 0.25, #running-req: 0, #queue-req: 0, #pending-token: 0, cuda graph: False, input throughput (token/s): 180982.45
[2026-12-06 04:26:43] Decode batch, #running-req: 1, #full token: 11904, full token usage: 0.01, mamba num: 4, mamba usage: 0.25, accept len: 2.40, accept rate: 0.47, cuda graph: True, gen throughput (token/s): 49.01, #queue-req: 0
[2026-12-06 04:26:44] Decode batch, #running-req: 1, #full token: 11968, full token usage: 0.01, mamba num: 4, mamba usage: 0.25, accept len: 1.82, accept rate: 0.28, cuda graph: True, gen throughput (token/s): 115.96, #queue-req: 0
[2026-12-06 04:26:45] Decode batch, #running-req: 1, #full token: 12096, full token usage: 0.01, mamba num: 4, mamba usage: 0.25, accept len: 2.33, accept rate: 0.44, cuda graph: True, gen throughput (token/s): 148.07, #queue-req: 0
[2026-12-06 04:26:45] Decode batch, #running-req: 1, #full token: 12160, full token usage: 0.01, mamba num: 4, mamba usage: 0.25, accept len: 2.25, accept rate: 0.42, cuda graph: True, gen throughput (token/s): 143.52, #queue-req: 0
[2026-12-06 04:26:46] Decode batch, #running-req: 1, #full token: 12224, full token usage: 0.01, mamba num: 4, mamba usage: 0.25, accept len: 2.10, accept rate: 0.37, cuda graph: True, gen throughput (token/s): 133.19, #queue-req: 0
[2026-12-06 04:26:46] Decode batch, #running-req: 1, #full token: 12352, full token usage: 0.01, mamba num: 4, mamba usage: 0.25, accept len: 2.33, accept rate: 0.44, cuda graph: True, gen throughput (token/s): 147.01, #queue-req: 0
[2026-12-06 04:26:47] Decode batch, #running-req: 1, #full token: 12416, full token usage: 0.01, mamba num: 4, mamba usage: 0.25, accept len: 2.40, accept rate: 0.47, cuda graph: True, gen throughput (token/s): 151.74, #queue-req: 0
[2026-12-06 04:26:48] Decode batch, #running-req: 1, #full token: 12544, full token usage: 0.01, mamba num: 4, mamba usage: 0.25, accept len: 2.40, accept rate: 0.47, cuda graph: True, gen throughput (token/s): 152.35, #queue-req: 0
[2026-12-06 04:26:48] Decode batch, #running-req: 1, #full token: 12608, full token usage: 0.01, mamba num: 4, mamba usage: 0.25, accept len: 2.15, accept rate: 0.38, cuda graph: True, gen throughput (token/s): 136.18, #queue-req: 0
[2026-12-06 04:26:49] Decode batch, #running-req: 1, #full token: 12736, full token usage: 0.01, mamba num: 4, mamba usage: 0.25, accept len: 2.48, accept rate: 0.49, cuda graph: True, gen throughput (token/s): 157.31, #queue-req: 0
[2026-12-06 04:26:50] Decode batch, #running-req: 1, #full token: 12800, full token usage: 0.01, mamba num: 4, mamba usage: 0.25, accept len: 2.48, accept rate: 0.49, cuda graph: True, gen throughput (token/s): 157.17, #queue-req: 0
[2026-12-06 04:26:50] Decode batch, #running-req: 1, #full token: 12928, full token usage: 0.01, mamba num: 4, mamba usage: 0.25, accept len: 2.20, accept rate: 0.40, cuda graph: True, gen throughput (token/s): 139.45, #queue-req: 0
[2026-12-06 04:26:51] Decode batch, #running-req: 1, #full token: 12992, full token usage: 0.01, mamba num: 4, mamba usage: 0.25, accept len: 1.70, accept rate: 0.23, cuda graph: True, gen throughput (token/s): 107.58, #queue-req: 0
[2026-12-06 04:26:51] Decode batch, #running-req: 1, #full token: 13056, full token usage: 0.01, mamba num: 4, mamba usage: 0.25, accept len: 2.25, accept rate: 0.42, cuda graph: True, gen throughput (token/s): 142.13, #queue-req: 0
[2026-12-06 04:26:52] Decode batch, #running-req: 1, #full token: 13120, full token usage: 0.01, mamba num: 4, mamba usage: 0.25, accept len: 2.23, accept rate: 0.41, cuda graph: True, gen throughput (token/s): 140.71, #queue-req: 0
[2026-12-06 04:26:53] Decode batch, #running-req: 1, #full token: 13248, full token usage: 0.01, mamba num: 4, mamba usage: 0.25, accept len: 1.90, accept rate: 0.30, cuda graph: True, gen throughput (token/s): 119.95, #queue-req: 0
[2026-12-06 04:26:53] Decode batch, #running-req: 1, #full token: 13312, full token usage: 0.01, mamba num: 4, mamba usage: 0.25, accept len: 1.75, accept rate: 0.25, cuda graph: True, gen throughput (token/s): 111.28, #queue-req: 0
[2026-12-06 04:26:54] Decode batch, #running-req: 1, #full token: 13376, full token usage: 0.01, mamba num: 4, mamba usage: 0.25, accept len: 2.00, accept rate: 0.33, cuda graph: True, gen throughput (token/s): 127.12, #queue-req: 0
[2026-12-06 04:26:55] Decode batch, #running-req: 1, #full token: 13440, full token usage: 0.01, mamba num: 4, mamba usage: 0.25, accept len: 1.80, accept rate: 0.27, cuda graph: True, gen throughput (token/s): 113.76, #queue-req: 0
[2026-12-06 04:26:55] Decode batch, #running-req: 1, #full token: 13504, full token usage: 0.01, mamba num: 4, mamba usage: 0.25, accept len: 2.27, accept rate: 0.42, cuda graph: True, gen throughput (token/s): 144.29, #queue-req: 0
[2026-12-06 04:26:56] Decode batch, #running-req: 1, #full token: 13632, full token usage: 0.01, mamba num: 4, mamba usage: 0.25, accept len: 1.88, accept rate: 0.29, cuda graph: True, gen throughput (token/s): 117.83, #queue-req: 0
[2026-12-06 04:26:57] Decode batch, #running-req: 1, #full token: 13696, full token usage: 0.01, mamba num: 4, mamba usage: 0.25, accept len: 2.23, accept rate: 0.41, cuda graph: True, gen throughput (token/s): 140.13, #queue-req: 0
[2026-12-06 04:26:57] Decode batch, #running-req: 1, #full token: 13760, full token usage: 0.01, mamba num: 4, mamba usage: 0.25, accept len: 1.82, accept rate: 0.28, cuda graph: True, gen throughput (token/s): 114.86, #queue-req: 0
[2026-12-06 04:26:58] Decode batch, #running-req: 1, #full token: 13824, full token usage: 0.01, mamba num: 4, mamba usage: 0.25, accept len: 2.15, accept rate: 0.38, cuda graph: True, gen throughput (token/s): 135.50, #queue-req: 0
[2026-12-06 04:26:58] Decode batch, #running-req: 1, #full token: 13952, full token usage: 0.01, mamba num: 4, mamba usage: 0.25, accept len: 3.05, accept rate: 0.68, cuda graph: True, gen throughput (token/s): 193.36, #queue-req: 0
[2026-12-06 04:26:59] Decode batch, #running-req: 1, #full token: 14080, full token usage: 0.01, mamba num: 4, mamba usage: 0.25, accept len: 2.83, accept rate: 0.61, cuda graph: True, gen throughput (token/s): 177.65, #queue-req: 0
[2026-12-06 04:26:59] ReqTimeStats(rid=10fb4ebd39b348a383dcf9bb93c03c96, input_len=11797, cached_input_len=0, output_len=2301, attempts=0, type=unified): queue_duration=0.57ms, initial_prefill_elapsed=990.68ms, post_prefill_elapsed=16558.66ms, forward_duration=17549.34ms, entry_time=1796531202.295
[2026-12-06 04:26:59] INFO:     127.0.0.1:34122 - "POST /v1/chat/completions HTTP/1.1" 200 OK
[2026-12-06 04:27:01] Prefill batch, #new-seq: 1, #new-token: 4288, #cached-token: 0, full token usage: 0.01, mamba usage: 0.25, #running-req: 0, #queue-req: 0, #pending-token: 8296, cuda graph: False, input throughput (token/s): 241.78
[2026-12-06 04:27:01] Prefill batch, #new-seq: 1, #new-token: 8192, #cached-token: 0, full token usage: 0.01, mamba usage: 0.25, #running-req: 0, #queue-req: 0, #pending-token: 104, cuda graph: False, input throughput (token/s): 14145.94
[2026-12-06 04:27:01] Prefill batch, #new-seq: 1, #new-token: 128, #cached-token: 0, full token usage: 0.01, mamba usage: 0.25, #running-req: 0, #queue-req: 0, #pending-token: 0, cuda graph: False, input throughput (token/s): 7701.04
[2026-12-06 04:27:01] Decode batch, #running-req: 1, #full token: 12672, full token usage: 0.01, mamba num: 4, mamba usage: 0.25, accept len: 2.42, accept rate: 0.47, cuda graph: True, gen throughput (token/s): 40.69, #queue-req: 0
[2026-12-06 04:27:02] Decode batch, #running-req: 1, #full token: 12736, full token usage: 0.01, mamba num: 4, mamba usage: 0.25, accept len: 2.40, accept rate: 0.47, cuda graph: True, gen throughput (token/s): 154.38, #queue-req: 0
[2026-12-06 04:27:03] Decode batch, #running-req: 1, #full token: 12928, full token usage: 0.01, mamba num: 4, mamba usage: 0.25, accept len: 3.60, accept rate: 0.87, cuda graph: True, gen throughput (token/s): 231.65, #queue-req: 0
[2026-12-06 04:27:03] Decode batch, #running-req: 1, #full token: 13056, full token usage: 0.01, mamba num: 4, mamba usage: 0.25, accept len: 3.33, accept rate: 0.78, cuda graph: True, gen throughput (token/s): 215.10, #queue-req: 0
[2026-12-06 04:27:04] ReqTimeStats(rid=5f974606fc494bcf98fd7620081a2b49, input_len=12584, cached_input_len=0, output_len=550, attempts=0, type=unified): queue_duration=0.73ms, initial_prefill_elapsed=1538.87ms, post_prefill_elapsed=2759.41ms, forward_duration=4298.28ms, entry_time=1796531220.077
[2026-12-06 04:27:04] INFO:     127.0.0.1:36958 - "POST /v1/chat/completions HTTP/1.1" 200 OK
[2026-12-06 04:27:04] parallel_prompt_encode: tokenizers encode_batch runs serially in this process (TOKENIZERS_PARALLELISM off or process forked after tokenizers used its pool); using the original encode.
[2026-12-06 04:27:05] Prefill batch, #new-seq: 1, #new-token: 4928, #cached-token: 14080, full token usage: 0.02, mamba usage: 0.25, #running-req: 0, #queue-req: 0, #pending-token: 0, cuda graph: False, input throughput (token/s): 1251.73
[2026-12-06 04:27:05] Decode batch, #running-req: 1, #full token: 19008, full token usage: 0.02, mamba num: 4, mamba usage: 0.25, accept len: 3.50, accept rate: 0.83, cuda graph: True, gen throughput (token/s): 78.46, #queue-req: 0
[2026-12-06 04:27:06] Decode batch, #running-req: 1, #full token: 19136, full token usage: 0.02, mamba num: 4, mamba usage: 0.25, accept len: 2.17, accept rate: 0.39, cuda graph: True, gen throughput (token/s): 137.38, #queue-req: 0
[2026-12-06 04:27:06] Decode batch, #running-req: 1, #full token: 19200, full token usage: 0.02, mamba num: 4, mamba usage: 0.25, accept len: 2.35, accept rate: 0.45, cuda graph: True, gen throughput (token/s): 148.83, #queue-req: 0
[2026-12-06 04:27:07] Decode batch, #running-req: 1, #full token: 19264, full token usage: 0.02, mamba num: 4, mamba usage: 0.25, accept len: 1.75, accept rate: 0.25, cuda graph: True, gen throughput (token/s): 109.88, #queue-req: 0
[2026-12-06 04:27:08] Decode batch, #running-req: 1, #full token: 19392, full token usage: 0.02, mamba num: 4, mamba usage: 0.25, accept len: 2.02, accept rate: 0.34, cuda graph: True, gen throughput (token/s): 128.23, #queue-req: 0
[2026-12-06 04:27:08] Decode batch, #running-req: 1, #full token: 19456, full token usage: 0.02, mamba num: 4, mamba usage: 0.25, accept len: 2.08, accept rate: 0.36, cuda graph: True, gen throughput (token/s): 131.42, #queue-req: 0
[2026-12-06 04:27:09] Decode batch, #running-req: 1, #full token: 19584, full token usage: 0.02, mamba num: 4, mamba usage: 0.25, accept len: 2.62, accept rate: 0.54, cuda graph: True, gen throughput (token/s): 165.51, #queue-req: 0
[2026-12-06 04:27:10] Decode batch, #running-req: 1, #full token: 19648, full token usage: 0.02, mamba num: 4, mamba usage: 0.25, accept len: 2.12, accept rate: 0.38, cuda graph: True, gen throughput (token/s): 134.99, #queue-req: 0
[2026-12-06 04:27:10] Decode batch, #running-req: 1, #full token: 19712, full token usage: 0.02, mamba num: 4, mamba usage: 0.25, accept len: 2.15, accept rate: 0.38, cuda graph: True, gen throughput (token/s): 137.95, #queue-req: 0
[2026-12-06 04:27:11] Decode batch, #running-req: 1, #full token: 19840, full token usage: 0.02, mamba num: 4, mamba usage: 0.25, accept len: 2.20, accept rate: 0.40, cuda graph: True, gen throughput (token/s): 139.94, #queue-req: 0
[2026-12-06 04:27:11] Decode batch, #running-req: 1, #full token: 19904, full token usage: 0.02, mamba num: 4, mamba usage: 0.25, accept len: 2.35, accept rate: 0.45, cuda graph: True, gen throughput (token/s): 149.92, #queue-req: 0
[2026-12-06 04:27:12] Decode batch, #running-req: 1, #full token: 19968, full token usage: 0.02, mamba num: 4, mamba usage: 0.25, accept len: 1.80, accept rate: 0.27, cuda graph: True, gen throughput (token/s): 115.22, #queue-req: 0
[2026-12-06 04:27:13] Decode batch, #running-req: 1, #full token: 20096, full token usage: 0.02, mamba num: 4, mamba usage: 0.25, accept len: 2.90, accept rate: 0.63, cuda graph: True, gen throughput (token/s): 184.98, #queue-req: 0
[2026-12-06 04:27:13] Decode batch, #running-req: 1, #full token: 20224, full token usage: 0.02, mamba num: 4, mamba usage: 0.25, accept len: 3.35, accept rate: 0.78, cuda graph: True, gen throughput (token/s): 215.55, #queue-req: 0
[2026-12-06 04:27:14] Decode batch, #running-req: 1, #full token: 20352, full token usage: 0.02, mamba num: 4, mamba usage: 0.25, accept len: 3.70, accept rate: 0.90, cuda graph: True, gen throughput (token/s): 235.36, #queue-req: 0
[2026-12-06 04:27:15] Decode batch, #running-req: 1, #full token: 20480, full token usage: 0.02, mamba num: 4, mamba usage: 0.25, accept len: 2.58, accept rate: 0.53, cuda graph: True, gen throughput (token/s): 164.59, #queue-req: 0
[2026-12-06 04:27:15] Decode batch, #running-req: 1, #full token: 20608, full token usage: 0.02, mamba num: 4, mamba usage: 0.25, accept len: 2.38, accept rate: 0.46, cuda graph: True, gen throughput (token/s): 153.52, #queue-req: 0
[2026-12-06 04:27:16] Decode batch, #running-req: 1, #full token: 20672, full token usage: 0.02, mamba num: 4, mamba usage: 0.25, accept len: 2.00, accept rate: 0.33, cuda graph: True, gen throughput (token/s): 128.17, #queue-req: 0
[2026-12-06 04:27:16] Decode batch, #running-req: 1, #full token: 20736, full token usage: 0.02, mamba num: 4, mamba usage: 0.25, accept len: 2.25, accept rate: 0.42, cuda graph: True, gen throughput (token/s): 144.13, #queue-req: 0
[2026-12-06 04:27:17] Decode batch, #running-req: 1, #full token: 20800, full token usage: 0.02, mamba num: 4, mamba usage: 0.25, accept len: 1.80, accept rate: 0.27, cuda graph: True, gen throughput (token/s): 115.77, #queue-req: 0
[2026-12-06 04:27:18] Decode batch, #running-req: 1, #full token: 20928, full token usage: 0.02, mamba num: 4, mamba usage: 0.25, accept len: 2.10, accept rate: 0.37, cuda graph: True, gen throughput (token/s): 134.34, #queue-req: 0
[2026-12-06 04:27:18] Decode batch, #running-req: 1, #full token: 20992, full token usage: 0.02, mamba num: 4, mamba usage: 0.25, accept len: 2.45, accept rate: 0.48, cuda graph: True, gen throughput (token/s): 156.50, #queue-req: 0
[2026-12-06 04:27:19] Decode batch, #running-req: 1, #full token: 21120, full token usage: 0.02, mamba num: 4, mamba usage: 0.25, accept len: 2.38, accept rate: 0.46, cuda graph: True, gen throughput (token/s): 151.21, #queue-req: 0
[2026-12-06 04:27:20] Decode batch, #running-req: 1, #full token: 21184, full token usage: 0.02, mamba num: 4, mamba usage: 0.25, accept len: 2.17, accept rate: 0.39, cuda graph: True, gen throughput (token/s): 139.46, #queue-req: 0
[2026-12-06 04:27:20] ReqTimeStats(rid=ff832daa51f147a3985db9bf6020b108, input_len=18990, cached_input_len=14080, output_len=2244, attempts=0, type=unified): queue_duration=0.65ms, initial_prefill_elapsed=499.51ms, post_prefill_elapsed=15011.11ms, forward_duration=15510.62ms, entry_time=1796531225.053
[2026-12-06 04:27:20] INFO:     127.0.0.1:47794 - "POST /v1/chat/completions HTTP/1.1" 200 OK

```


## [Output] submission.parquet  (853 bytes)

_(binary or large file, not inlined)_


## [Output] __pycache__/agent.cpython-313.pyc  (162 bytes)

```
�

    ��k   �                   �   � S SK Jr  g)�    )�AgentN)�__main__r   � �    �/kaggle/working/agent.py�<module>r      s   �� r   
```


## [Output] o1/o1_actions.py  (15307 bytes)

```
"""The generic action library for the two-tier agent, and the input state that plays it.

Nothing here knows a game. An option is one line of a small fixed grammar:

    wait                       let go of every key and button
    hold K | hold K1+K2        keep these keys down (the mouse stays as it is)
    tap K                      press K once (keys already held stay held)
    aim T                      move the pointer to T, no button (the keys stay as they are)
    fire T                     pointer at T with the left button held (the keys stay as they are)
    click T                    one left click at T
    toward C | away C          move toward / away from the nearest thing of colour C, with the direction
                               keys the controls name (code finds the colour and the player in the frame)

    T is a region (top-left, top, top-right, left, center, right, bottom-left, bottom, bottom-right),
    a position "X%,Y%" (across, down), or a salient target found in the frame by code:
    salient-near (the rare-colour blob nearest the screen centre) or salient-big (the largest one).
    C is a colour name from o1_perception.COLOURS.

Keys and mouse are two channels: a key option does not release the mouse and a mouse option does
not release the keys. That lets a picker that returns one option per step fly and fire at once.
The 255 options of the host's Drex Max starter are also built here, with the starter's own
labels and the starter's own actions, for the full-action-set arms.
"""
import re
from dataclasses import dataclass, field

from gga.protocol import Action, normalize_key, valid_key
from o1_perception import COLOURS, PLAYER_HOLE, direction_keys

MAX_OPTIONS = 16
REGIONS = {
    "top-left": (1 / 6, 1 / 6), "top": (1 / 2, 1 / 6), "top-right": (5 / 6, 1 / 6),
    "left": (1 / 6, 1 / 2), "center": (1 / 2, 1 / 2), "right": (5 / 6, 1 / 2),
    "bottom-left": (1 / 6, 5 / 6), "bottom": (1 / 2, 5 / 6), "bottom-right": (5 / 6, 5 / 6),
}
SALIENT = ("salient-near", "salient-big")
MOUSE_KINDS = ("aim", "fire", "click")

@dataclass(frozen=True)
class Option:
    label: str                 # the grammar line; this is what a picker sees
    kind: str                  # wait | hold | tap | aim | fire | click | toward | away | starter_hold | starter_click
    keys: tuple = ()
    target: object = None      # (x_frac, y_frac), a SALIENT name, or a colour name for toward / away
    note: str = ""             # the orchestrator's few words on what the option is for


@dataclass
class Plan:
    goal: str
    options: list
    source: str                       # which orchestrator wrote it, or "default" / "fixed"
    latency_s: float = 0.0
    raw: str = ""
    rejected: list = field(default_factory=list)   # reply lines that are not in the library
    screen: str = ""                  # the text the orchestrator read on the screen
    phase: str = ""                   # menu | playing | gameover | "" (not said)
    player: str = ""                  # the player's colour, "" when unknown
    targets: dict = field(default_factory=dict)    # colour -> follow | take | avoid


def parse_option(line):
    """One grammar line -> Option, or None when the line is not in the library."""
    text = line.strip().strip("-*•`'\" \t")
    text = re.sub(r"^\d+[.)]\s*", "", text)
    note = ""
    if "|" in text:
        text, note = (part.strip() for part in text.split("|", 1))
    words = text.split(None, 1)
    if not words:
        return None
    kind = words[0].lower().rstrip(":")
    kind = {"press": "tap", "move": "toward", "avoid": "away", "shoot": "fire"}.get(kind, kind)
    rest = words[1].strip() if len(words) > 1 else ""
    if kind == "wait" and not rest:
        return Option("wait", "wait", note=note[:80])
    if kind in ("hold", "tap"):
        keys = [normalize_key(k) for k in re.split(r"\s*\+\s*|\s+and\s+|\s*,\s*", rest) if k.strip()]
        if not keys or len(keys) > (1 if kind == "tap" else 3) or not all(valid_key(k) for k in keys):
            return None
        if len(set(keys)) != len(keys):
            return None
        return Option(f"{kind} {'+'.join(keys)}", kind, keys=tuple(keys), note=note[:80])
    if kind in ("toward", "away"):
        colour = rest.lower().replace("the ", "").strip()
        colour = {"gray": "white", "grey": "white", "violet": "purple", "magenta": "pink"}.get(colour, colour)
        return Option(f"{kind} {colour}", kind, target=colour, note=note[:80]) if colour in COLOURS else None
    if kind in MOUSE_KINDS:
        target = rest.lower().replace(" ", "")
        if target in ("centre", "middle"):
            target = "center"
        if target in REGIONS or target in SALIENT:
            return Option(f"{kind} {target}", kind, target=REGIONS.get(target, target), note=note[:80])
        match = re.fullmatch(r"(\d{1,3})%?,(\d{1,3})%?", target)
        if match:
            x, y = (min(max(int(v), 2), 98) for v in match.groups())
            return Option(f"{kind} {x}%,{y}%", kind, target=(x / 100, y / 100), note=note[:80])
    return None


def parse_options(lines):
    """Grammar lines -> at most MAX_OPTIONS distinct options, in the order given."""
    seen, out = set(), []
    for line in lines:
        option = parse_option(line)
        if option and option.label not in seen:
            seen.add(option.label)
            out.append(option)
        if len(out) == MAX_OPTIONS:
            break
    return out


# ---- the first list, before the orchestrator has answered: read from the controls text ----

_KEY_WORDS = {
    "space": ["Space"], "spacebar": ["Space"], "enter": ["Enter"], "return": ["Enter"],
    "shift": ["Shift"], "escape": ["Escape"], "tab": ["Tab"], "ctrl": ["Control"], "control": ["Control"],
}
_DIRECTION_SETS = {"arrow": ["ArrowLeft", "ArrowRight", "ArrowUp", "ArrowDown"], "wasd": ["a", "d", "w", "s"]}


def default_options(controls):
    """The fallback option list, from the controls text alone (no model, no screenshot)."""
    text = controls or ""
    low = text.lower()
    start, moves, mouse = [], [], []
    for word, keys in _KEY_WORDS.items():
        if re.search(rf"\b{word}\b", low):
            start += [f"tap {k}" for k in keys]
    if "any key" in low and "tap Space" not in start:
        start.append("tap Space")
    # single keys named in capitals: "press R", "Q, W, E or R"
    for letter in re.findall(r"(?<![A-Za-z'])([A-Z])(?![A-Za-z'])", text):
        if letter not in "AI" or re.search(rf"\b(press|key)\s+{letter}\b", text):
            start.append(f"tap {letter.lower()}")
    direction_sets = [keys for word, keys in _DIRECTION_SETS.items() if word in low]
    if "arrow" in low and "wasd" in low:
        direction_sets = direction_sets[:1]              # the brief offers either set: one is enough
    for keys in direction_sets:
        moves += [f"hold {k}" for k in keys]
    has_mouse = bool(re.search(r"\b(click|mouse|pointer|hover|drag|cursor)", low))
    if has_mouse:
        mouse += ["click salient-big", "click center"]
        if re.search(r"\b(aim|fire|shoot|hold the left)", low):
            mouse += ["fire salient-near", "fire left", "fire right", "fire top", "fire bottom"]
        else:
            mouse += ["click salient-near", "click left", "click right", "click top", "click bottom"]
    lines = start[:4] + moves + mouse + start[4:] + ["wait"]
    if len(parse_options(lines)) < 3:                    # a brief that names nothing we recognise
        lines = ["tap Space", "tap Enter", "click center", "hold ArrowLeft", "hold ArrowRight",
                 "hold ArrowUp", "hold ArrowDown", "wait"]
    options = parse_options(lines)
    if options[-1].kind != "wait":                       # the cap must not cut the release option
        options[-1] = Option("wait", "wait")
    return options


def movement_keys(controls):
    """(left, right, up, down) as the controls name them: WASD only when arrow keys are not offered."""
    low = (controls or "").lower()
    if "wasd" in low and "arrow" not in low:
        return ("a", "d", "w", "s")
    return ("ArrowLeft", "ArrowRight", "ArrowUp", "ArrowDown")


# Where a start button usually is: the centre column, swept from the top down, then the columns beside it.
# Top down, because a menu lists its main button first. Measured on the cavebots title (PLAY, SETTINGS,
# CREDITS): a click at the largest salient blob opened CREDITS; a sweep from the top reaches PLAY first.
START_CLICK_GRID = [(x, y) for x in (50, 30, 70) for y in range(20, 93, 6)]


def start_candidates(controls):
    """Inputs that may start or restart a game, from the controls text alone, most likely first.

    Keys the text ties to starting come first. Clicks follow when the text says to click: a sweep
    down the middle of the screen, from the top (a start button's place is not in the text; the
    orchestrator's reading of the screen replaces this guess when it arrives).
    """
    text = controls or ""
    lines = []
    for sentence in re.split(r"(?<=[.;])\s+", text):
        low = sentence.lower()
        if not re.search(r"\b(start|begin|play|restart|again|continue)", low):
            continue
        for word, keys in _KEY_WORDS.items():
            if re.search(rf"\b{word}\b", low):
                lines += [f"tap {k}" for k in keys]
        if "any key" in low:
            lines.append("tap Space")
        for letter in re.findall(r"(?<![A-Za-z'])([A-Z])(?![A-Za-z'])", sentence):
            lines.append(f"tap {letter.lower()}")
        if "click" in low:
            lines += [f"click {x}%,{y}%" for x, y in START_CLICK_GRID]
    if not lines:
        lines = ["tap Space", "tap Enter"] + [f"click {x}%,{y}%" for x, y in START_CLICK_GRID[:13]]
    seen, out = set(), []
    for line in lines:
        option = parse_option(line)
        if option and option.label not in seen:
            seen.add(option.label)
            out.append(option)
    return out


# ---- the host starter's 255 options, with its labels and its actions ----

STARTER_KEYS = [['Space'], ['Enter'], ['ArrowLeft'], ['ArrowRight'], ['ArrowUp'], ['ArrowDown'], ['w'], ['a'], ['s'],
                ['d'], ['Shift'], ['Control'], ['Escape'], ['Tab'], ['Backspace'],
                *[[k] for k in 'bcefghijklmnopqrtuvxyz0123456789'],
                *[[v, h] for v in ['ArrowUp', 'ArrowDown'] for h in ['ArrowLeft', 'ArrowRight']],
                *[[v, h] for v in 'ws' for h in 'ad'], *[[k, 'Space'] for k in ['ArrowLeft', 'ArrowRight', 'a', 'd']]]
STARTER_GRID = 15, 13


def starter_options():
    cells = [((c + 0.5) / STARTER_GRID[0], (r + 0.5) / STARTER_GRID[1])
             for r in range(STARTER_GRID[1]) for c in range(STARTER_GRID[0])]
    options = [Option("wait", "wait")]
    options += [Option("hold " + " and ".join(keys), "starter_hold", keys=tuple(keys)) for keys in STARTER_KEYS]
    options += [Option(f"click {x:.0%} {y:.0%}", "starter_click", target=(x, y)) for x, y in cells]
    assert len(options) == 255
    return options


# ---- playing an option ----

class InputState:
    """What the agent holds: keys, mouse buttons and the pointer. One option changes one channel."""

    def __init__(self):
        self.keys, self.buttons, self.pointer = [], [], None

    def _step(self, width, height, duration_ms, keys=None, buttons=None):
        step = {"keys": list(self.keys if keys is None else keys),
                "buttons": list(self.buttons if buttons is None else buttons), "duration_ms": duration_ms}
        if self.pointer is not None:
            step["x"] = round(self.pointer[0] * (width - 1))
            step["y"] = round(self.pointer[1] * (height - 1))
        return step

    def play(self, option, width, height, scene, world):
        """The harness Action for this option.

        scene is the current frame's o1_perception.Scene. world is what the agent knows of the game:
        {"keys4": (left, right, up, down), "player": colour or None, "player_at": (x, y) or None}.
        """
        kind = option.kind
        if kind == "wait":
            self.keys, self.buttons = [], []
            return Action("wait", {"duration_ms": 1, "release_inputs": True})
        if kind == "starter_hold":      # the starter: let go of everything for a frame, then hold these
            self.keys, self.buttons = list(option.keys), []
            return Action("sequence", {"steps": [{"keys": [], "duration_ms": 50},
                                                 {"keys": list(option.keys), "duration_ms": 0}]})
        if kind == "starter_click":
            x, y = option.target
            return Action("click", {"x": round(x * (width - 1)), "y": round(y * (height - 1))})
        if kind == "hold":
            self.keys = list(option.keys)
            return Action("sequence", {"steps": [self._step(width, height, 0)]})
        if kind in ("toward", "away"):  # the colour is found now, in this frame; not on screen: keep the keys
            found = scene.nearest(option.target, world["player_at"] or (0.5, 0.5),
                                  PLAYER_HOLE if option.target == world["player"] else 0.0)
            if found is not None:
                sign = 1 if kind == "toward" else -1
                dx, dy = sign * found[1] * width, sign * found[2] * height      # in pixels: cells are not square
                scale = max(width, height)
                if kind == "away":      # always move: the distance does not matter, only the direction
                    scale = ((dx * dx + dy * dy) ** 0.5) or 1.0
                    dx = dx or (scale if dy == 0 else 0.0)
                self.keys = direction_keys(dx / scale, dy / scale, world["keys4"])
            return Action("sequence", {"steps": [self._step(width, height, 0)]})
        if kind == "tap":
            key = option.keys[0]
            others = [k for k in self.keys if k != key]
            steps = [self._step(width, height, 100, keys=others + [key])]
            if key in self.keys:        # already down: let go first, so the game sees a new press
                steps.insert(0, self._step(width, height, 50, keys=others))
            self.keys = others
            return Action("sequence", {"steps": steps + [self._step(width, height, 0)]})
        # the mouse channel
        target = option.target
        if isinstance(target, str):
            target = scene.salient().get(target)
        if target is not None:
            self.pointer = (min(max(target[0], 0.0), 1.0), min(max(target[1], 0.0), 1.0))
        elif self.pointer is None:      # a salient option with nothing salient and no pointer yet
            self.pointer = (0.5, 0.5)
        if kind == "aim":
            self.buttons = []
            return Action("sequence", {"steps": [self._step(width, height, 0)]})
        if kind == "fire":
            self.buttons = ["left"]
            return Action("sequence", {"steps": [self._step(width, height, 0)]})
        if kind == "click":
            self.buttons = []
            return Action("sequence", {"steps": [self._step(width, height, 50),
                                                 self._step(width, height, 100, buttons=["left"]),
                                                 self._step(width, height, 0)]})
        raise ValueError(f"unknown option kind {kind!r}")

```


## [Output] o1/o1_agent.py  (15061 bytes)

```
"""The two-tier agent (O1): a slow orchestrator reads the screen and writes the option list, a fast
picker picks every step, and a start step in code gets the game off its menu.

    TwoTierAgent(orchestrator, picker)                      the orchestrator's list, refreshed in a background thread
    TwoTierAgent(None, picker, options=default_options)     a fixed list built from the controls text, no orchestrator
    TwoTierAgent(None, picker, options=starter_options(), start=False)
                                                            the host starter's 255 options, nothing else

step() never waits for the orchestrator. Until its first answer the list is default_options(controls);
when it fails or is slow, the last list stays. There is no sleep: a reply goes out as soon as it is ready.

The start step. The first frame of a game is taken as its opening screen (title, rules, PLAY). While the
current frame still shows that screen's layout (Scene.ink_match), the agent plays start candidates, one
every START_EVERY steps: the input that left this screen last time, the orchestrator's first option for a
menu or game-over screen, then start_candidates(controls). The picker takes over on the first frame that
no longer matches. A game that dies back to the same screen is caught on the first frame, with no model call.
A screen the orchestrator labels menu or gameover is remembered as a menu screen too, on trial: if the
start candidates do not get the game off it within START_PATIENCE_S, it was not a menu (or not one we
can leave) and it is forgotten. The opening screen is never forgotten.
"""
import json
import os
import sys
import time
import traceback
from concurrent.futures import ThreadPoolExecutor

from gga.protocol import Action
from o1_actions import (MAX_OPTIONS, InputState, Plan, default_options, movement_keys, parse_option,
                        start_candidates)
from o1_perception import MIN_INK, Scene

# Tuning numbers, in one block.
REFRESH_S = 25.0               # game seconds between orchestrator requests when the screen is steady
MIN_GAP_S = 4.0                # never ask more often than this, whatever the screen does
CHANGE_DISTANCE = 0.30         # colour-signature distance from the planned-on frame that counts as a new screen
STATIC_DISTANCE = 0.004        # below this between two steps, the screen "did not change"
STALL_STEPS = 15               # 3 s without a screen change: ask the orchestrator to look again
MENU_MATCH = 0.6               # share of a menu screen's layout still showing that counts as "on that menu"
OPENING_WINDOW_S = 3.0         # the opening screen is the first frame with a layout inside this time
START_EVERY = 2                # steps between start candidates (400 ms: time for the game to react)
START_PATIENCE_S = 10.0        # after this long on a menu, the picker plays too and candidates come every 5th step
MENU_STATIC_STEPS = 3          # a screen the orchestrator calls a menu is kept only if it stood still this long
MAX_LEARNED_MENUS = 2          # menu screens taken from the orchestrator per game, beside the opening screen
NOTES_CHARS = 600              # screen text kept for the prompts


class TwoTierAgent:
    def __init__(self, orchestrator, picker, options=None, start=True):
        self.orchestrator, self.picker, self.start = orchestrator, picker, start
        self.fixed_options = options                # a list, a callable(controls) -> list, or None
        self.pool = ThreadPoolExecutor(1, thread_name_prefix="orchestrator") if orchestrator else None
        self.trace_path = os.environ.get("O1_TRACE")
        self.last_elapsed = float("inf")
        self.step_s = 0.0                           # how long the last step() took
        self.game = 0
        self._new_game(None)

    # ---- per-game state ----
    def _new_game(self, info):
        self.game += 1
        self.inputs = InputState()
        self.previous = "none"
        self.steps = 0
        self.static_steps = 0
        self.last_scene = None
        self.pending = None                         # (future, game, asked_at_elapsed_s, scene, screen stood still)
        self.asked_at = None
        self.retry = False                          # the last request failed: ask again after MIN_GAP_S
        self.asked_on_menu = None
        self.plan_scene = None
        self.plan = None
        self.menus = []                             # Scenes known to be menu screens; the opening screen first
        self.learned = 0                            # how many of them came from the orchestrator, ever
        self.menu_now = None                        # the menu Scene the current frame matches
        self.opening = None                         # the opening screen's Scene
        self.on_menu = False
        self.menu_since = 0.0
        self.start_index = 0
        self.start_option = None                    # the orchestrator's input for a menu or game-over screen
        self.worked = None                          # the start candidate played last before a menu went away
        self.last_candidate = None
        self.notes = ""
        self.targets = {}
        self.world = {"keys4": movement_keys(info["controls"] if info else ""), "player": None, "player_at": None}
        self.candidates = start_candidates(info["controls"]) if info else []
        if info is not None:
            if callable(self.fixed_options):
                options = self.fixed_options(info["controls"])
            else:
                options = self.fixed_options or default_options(info["controls"])
            self.plan = Plan(None, options, "fixed" if self.fixed_options else "default")
            self._trace({"event": "plan", "t": 0.0, "source": self.plan.source,
                         "options": [o.label for o in options]})
        self.picker.new_game()

    def _trace(self, record):
        if self.trace_path:
            with open(self.trace_path, "a") as file:
                file.write(json.dumps({"game": self.game, **record}) + "\n")

    # ---- the slow tier ----
    def _take(self, plan, asked_scene, asked_static, t, asked_at):
        """A new plan: the list, the goal, and what the orchestrator read off the screen."""
        if plan.screen and plan.screen not in self.notes:
            self.notes = (self.notes + " / " + plan.screen).strip(" /")[:NOTES_CHARS]
        if plan.player:
            self.world["player"] = plan.player
        self.targets.update(plan.targets)
        if plan.phase in ("menu", "gameover"):
            self.start_option = plan.options[0]
            known = any(asked_scene.ink_match(menu) >= MENU_MATCH for menu in self.menus)
            # a new menu screen is remembered only if the screen stood still when it was read: a wrong
            # "menu" on a moving gameplay frame must not make the start step fire during play
            if not known and asked_static and self.learned < MAX_LEARNED_MENUS \
                    and len(asked_scene.ink()) >= MIN_INK * len(asked_scene.buckets):
                self.menus.append(asked_scene)
                self.learned += 1
                self._trace({"event": "menu_learned", "t": t})
        labels = {option.label for option in plan.options}
        extra = []                                  # the colour targets as options, right after the first option
        for colour, role in self.targets.items():
            option = parse_option(f"{'away' if role == 'avoid' else 'toward'} {colour} | {role}")
            if option.label not in labels:
                extra.append(option)
        plan.options = (plan.options[:1] + extra + plan.options[1:])[:MAX_OPTIONS]
        self.plan, self.plan_scene = plan, asked_scene
        self._trace({"event": "plan", "t": t, "asked_t": round(asked_at, 2), "source": plan.source,
                     "latency_s": round(plan.latency_s, 2), "phase": plan.phase, "goal": plan.goal,
                     "screen": plan.screen, "player": plan.player, "targets": plan.targets,
                     "options": [o.label for o in plan.options], "rejected": plan.rejected})

    def _orchestrate(self, obs, scene):
        t = round(obs.elapsed_s, 2)
        if self.pending is not None:
            future, game, asked_at, asked_scene, asked_static = self.pending
            if not future.done():
                return
            self.pending = None
            if game == self.game:                   # an answer for a game that is over is dropped
                try:
                    self._take(future.result(), asked_scene, asked_static, t, asked_at)
                except Exception as exc:            # the last list stays; ask again MIN_GAP_S from now
                    self.plan_scene = asked_scene
                    self.asked_at, self.retry = obs.elapsed_s, True
                    self._trace({"event": "plan_failed", "t": t, "asked_t": round(asked_at, 2),
                                 "error": f"{type(exc).__name__}: {exc}"[:400]})
        since = float("inf") if self.asked_at is None else obs.elapsed_s - self.asked_at
        why = None
        if since >= REFRESH_S:
            why = "timer"
        elif since >= MIN_GAP_S:
            if self.retry:
                why = "retry after a failure"
            elif self.asked_on_menu is not None and self.on_menu != self.asked_on_menu:
                why = "menu appeared" if self.on_menu else "menu left"
            elif self.plan_scene is not None and scene.distance(self.plan_scene) > CHANGE_DISTANCE:
                why = "screen changed"
            elif self.static_steps >= STALL_STEPS:
                why = "screen stalled"
        if why:
            self.retry = False
            self.asked_at, self.asked_on_menu = obs.elapsed_s, self.on_menu
            future = self.pool.submit(self.orchestrator.propose, obs.info["description"], obs.info["controls"],
                                      obs.image, self.plan.goal, self.notes)
            self.pending = (future, self.game, obs.elapsed_s, scene, self.static_steps >= MENU_STATIC_STEPS)
            self._trace({"event": "ask", "t": t, "why": why})

    # ---- the start step ----
    def _menu_state(self, obs, scene):
        fast_start = getattr(self, '_fast_start', True)
        need_static = 2 if fast_start else 0
        win = 2.5 if fast_start else OPENING_WINDOW_S
        if (not self.menus and obs.elapsed_s <= win and self.static_steps >= need_static
                and len(scene.ink()) >= MIN_INK * len(scene.buckets)):
            self.menus.append(scene)
            self.opening = scene
        self.menu_now = next((menu for menu in self.menus if scene.ink_match(menu) >= MENU_MATCH), None)
        if self.menu_now is not None and self.menu_now is not self.opening and self.on_menu \
                and obs.elapsed_s - self.menu_since >= START_PATIENCE_S:
            self.menus.remove(self.menu_now)        # a learned "menu" the start step could not leave: forget it
            self.menu_now = None
            self._trace({"event": "menu_forgotten", "t": round(obs.elapsed_s, 2)})
        on_menu = self.menu_now is not None
        if on_menu and not self.on_menu:
            self.menu_since, self.start_index = obs.elapsed_s, 0
            self._trace({"event": "menu", "t": round(obs.elapsed_s, 2)})
        if self.on_menu and not on_menu:
            self.worked = self.last_candidate
            self._trace({"event": "menu_left", "t": round(obs.elapsed_s, 2), "after_s": round(
                obs.elapsed_s - self.menu_since, 2), "last_candidate": self.worked.label if self.worked else None})
        self.on_menu = on_menu

    def _start_candidate(self, obs):
        """The start candidate due at this step, or None when it is not a candidate's turn."""
        waited = obs.elapsed_s - self.menu_since
        if self.steps % (START_EVERY if waited < START_PATIENCE_S else 5):
            return None
        seen, ordered = set(), []
        for option in [self.worked, self.start_option, *self.candidates]:
            if option is not None and option.label not in seen:
                seen.add(option.label)
                ordered.append(option)
        option = ordered[self.start_index % len(ordered)]
        self.start_index += 1
        self.last_candidate = option
        return option

    # ---- one decision ----
    def step(self, obs, tools):
        began = time.time()
        if obs.elapsed_s < self.last_elapsed:       # the clock started again: a new game
            self._new_game(obs.info)
        self.last_elapsed = obs.elapsed_s
        self.steps += 1
        scene = Scene(obs.image)
        if self.last_scene is not None and scene.distance(self.last_scene) < STATIC_DISTANCE:
            self.static_steps += 1
        else:
            self.static_steps = 0
        self.last_scene = scene
        self._menu_state(obs, scene)
        if self.orchestrator is not None:
            self._orchestrate(obs, scene)
        if self.world["player"]:
            self.world["player_at"] = scene.player(self.world["player"], self.world["player_at"])
        options = self.plan.options
        mode, option = "pick", None
        if self.start and self.on_menu:
            option = self._start_candidate(obs)
            mode = "start" if option else "pick"
            if option is None and obs.elapsed_s - self.menu_since < START_PATIENCE_S:
                mode = "hold"                       # between two candidates: let the last one take effect
        if mode == "pick":
            try:
                index = self.picker.pick(options, {
                    "jpeg": obs.image, "scene": scene, "description": obs.info["description"],
                    "controls": obs.info["controls"], "goal": self.plan.goal, "notes": self.notes,
                    "previous": self.previous, "static_steps": self.static_steps, "targets": self.targets,
                    "player": self.world["player"], "player_at": self.world["player_at"]})
            except Exception:                       # a picker failure must not cost the step: play the first option
                print(traceback.format_exc(), file=sys.stderr, flush=True)
                self._trace({"event": "pick_failed", "t": round(obs.elapsed_s, 2),
                             "error": traceback.format_exc()[-400:]})
                index = 0
            option = options[index]
        if option is None:
            action, label = Action("skip"), "skip"
        else:
            action = self.inputs.play(option, obs.info["width"], obs.info["height"], scene, self.world)
            label = self.previous = option.label
        last = obs.last_action or {}
        self._trace({"event": "step", "t": round(obs.elapsed_s, 2), "mode": mode, "pick": label, "n": len(options),
                     "menu": self.on_menu, "ms": round(1000 * (time.time() - began), 1), "last_ok": last.get("ok"),
                     "last_error": last.get("error"), "lat": last.get("wall_latency_s")})
        self.step_s = time.time() - began
        return action

```


## [Output] o1/o1_perception.py  (8105 bytes)

```
"""Generic perception from pixels, with no model: one Scene per frame.

A Scene is the frame reduced to GRID cells. From it, code answers four questions:
  - did the screen change (colour_signature / signature_distance: scrolling keeps it, a new screen changes it);
  - is this a known menu screen (ink_match: do the menu's non-background cells still show);
  - where are the things that stand out (salient: rare-colour blobs);
  - where is a named colour, and which way is it from the player (colour cells, direction_keys).
It knows no game and no object, only colours and positions.
"""
import colorsys
import io
from collections import Counter

from PIL import Image

# Tuning numbers, in one block.
GRID = (96, 60)                # the frame is reduced to this many cells
RARE_SHARE = 0.04              # a colour bucket covering less of the frame than this is "rare" (salient)
CENTRE_HOLE = 0.06             # salient-near ignores blobs closer to the centre than this (the player itself)
INK_SHARE = 0.10               # a colour bucket covering less of the frame than this is layout ("ink")
MIN_INK = 0.01                 # a frame with less non-background than this has no layout to match
PLAYER_HOLE = 0.06             # cells this close to the player are the player, when it shares the colour
TOUCH = 0.025                  # closer than this to a colour counts as on it: no key is pressed
AXIS_SHARE = 0.4               # an axis gets a key when its part of the direction is at least this share

COLOURS = ("red", "orange", "yellow", "green", "cyan", "blue", "purple", "pink", "white", "black")
# hue limits as shares of the colour circle: orange from 15 degrees, yellow from 45, green from 68, cyan from 165 ...
_HUES = ((0.042, "red"), (0.125, "orange"), (0.19, "yellow"), (0.46, "green"), (0.53, "cyan"), (0.70, "blue"),
         (0.80, "purple"), (0.93, "pink"), (1.01, "red"))


def colour_name(r, g, b):
    h, s, v = colorsys.rgb_to_hsv(r / 255, g / 255, b / 255)
    if v < 0.16:
        return "black"
    if s < 0.18:
        return "white" if v > 0.85 else None
    if s < 0.35 or v < 0.3:
        return None
    return next(name for limit, name in _HUES if h < limit)


class Scene:
    def __init__(self, jpeg):
        image = Image.open(io.BytesIO(jpeg))
        image.draft("RGB", (GRID[0] * 4, GRID[1] * 4))      # the JPEG decoder does most of the shrinking
        # NEAREST keeps a thin line's own colour; averaging would blend it into the background
        self.pixels = list(image.convert("RGB").resize(GRID, Image.NEAREST).getdata())
        self.buckets = [(r >> 5, g >> 5, b >> 5) for r, g, b in self.pixels]
        self._counts = Counter(self.buckets)
        self.background = self._counts.most_common(1)[0][0]
        self._signature = self._salient = self._colours = self._ink = None

    # ---- did the screen change ----
    def signature(self):
        if self._signature is None:
            counts = Counter((r >> 1, g >> 1, b >> 1) for r, g, b in self.buckets)    # 64 buckets
            self._signature = {k: n / len(self.buckets) for k, n in counts.items()}
        return self._signature

    def distance(self, other):
        a, b = self.signature(), other.signature()
        return sum(abs(a.get(k, 0) - b.get(k, 0)) for k in set(a) | set(b)) / 2

    # ---- is this a known menu screen ----
    def ink(self):
        """The cells that make up the screen's layout: text, buttons, small objects. Large even areas
        (the background, a page margin around the canvas) are left out: they stay when the menu goes."""
        if self._ink is None:
            limit = INK_SHARE * len(self.buckets)
            self._ink = [i for i, bucket in enumerate(self.buckets) if self._counts[bucket] < limit]
        return self._ink

    def ink_match(self, menu):
        """Share of `menu`'s non-background cells that this frame still shows; 0 when the menu has no layout."""
        ink = menu.ink()
        if len(ink) < MIN_INK * len(menu.buckets):
            return 0.0
        return sum(self.buckets[i] == menu.buckets[i] for i in ink) / len(ink)

    # ---- what stands out ----
    def _blobs(self, wanted):
        cols, rows = GRID
        blobs, seen = [], set()
        for start in range(len(wanted)):
            if not wanted[start] or start in seen:
                continue
            stack, cells = [start], []
            seen.add(start)
            while stack:
                cell = stack.pop()
                cells.append(cell)
                x, y = cell % cols, cell // cols
                for nx, ny in ((x + 1, y), (x - 1, y), (x, y + 1), (x, y - 1)):
                    neighbour = ny * cols + nx
                    if 0 <= nx < cols and 0 <= ny < rows and wanted[neighbour] and neighbour not in seen:
                        seen.add(neighbour)
                        stack.append(neighbour)
            blobs.append((len(cells), sum(c % cols + 0.5 for c in cells) / len(cells) / cols,
                          sum(c // cols + 0.5 for c in cells) / len(cells) / rows))
        return blobs

    def salient(self):
        """{'salient-near': (x, y), 'salient-big': (x, y)} as frame fractions; {} when nothing stands out."""
        if self._salient is None:
            limit = RARE_SHARE * len(self.buckets)
            blobs = self._blobs([self._counts[b] < limit for b in self.buckets])
            out = {}
            if blobs:
                out["salient-big"] = max(blobs)[1:]
                away = [(((x - 0.5) ** 2 + (y - 0.5) ** 2) ** 0.5, x, y) for _, x, y in blobs]
                away = [blob for blob in away if blob[0] >= CENTRE_HOLE]
                if away:
                    out["salient-near"] = min(away)[1:]
            self._salient = out
        return self._salient

    # ---- named colours ----
    def colours(self):
        """{colour name: [(x, y), ...]} cell centres as frame fractions; the background colour is left out."""
        if self._colours is None:
            cols, rows = GRID
            out = {}
            for i, (pixel, bucket) in enumerate(zip(self.pixels, self.buckets)):
                if bucket == self.background:
                    continue
                name = colour_name(*pixel)
                if name:
                    out.setdefault(name, []).append(((i % cols + 0.5) / cols, (i // cols + 0.5) / rows))
            self._colours = out
        return self._colours

    def player(self, colour, previous):
        """The player's position: the cell of `colour` nearest where it was (the centre at first)."""
        anchor = previous or (0.5, 0.5)
        cells = self.colours().get(colour) if colour else None
        if not cells:
            return anchor
        near = min(cells, key=lambda c: (c[0] - anchor[0]) ** 2 + (c[1] - anchor[1]) ** 2)
        group = [c for c in cells if abs(c[0] - near[0]) < 0.04 and abs(c[1] - near[1]) < 0.06]
        return (sum(c[0] for c in group) / len(group), sum(c[1] for c in group) / len(group))

    def nearest(self, colour, origin, hole=0.0):
        """(distance, dx, dy) from `origin` to the nearest cell of `colour`, or None when it is not on screen.
        Cells closer than `hole` are left out: the player's own cells, when it has that colour."""
        cells = self.colours().get(colour)
        if cells and hole:
            cells = [c for c in cells if (c[0] - origin[0]) ** 2 + (c[1] - origin[1]) ** 2 >= hole * hole]
        if not cells:
            return None
        x, y = min(cells, key=lambda c: (c[0] - origin[0]) ** 2 + (c[1] - origin[1]) ** 2)
        dx, dy = x - origin[0], y - origin[1]
        return ((dx * dx + dy * dy) ** 0.5, dx, dy)


def direction_keys(dx, dy, keys4):
    """The direction keys for a move along (dx, dy); keys4 is (left, right, up, down)."""
    length = (dx * dx + dy * dy) ** 0.5
    if length < TOUCH:
        return []
    left, right, up, down = keys4
    out = []
    if abs(dx) >= AXIS_SHARE * length:
        out.append(right if dx > 0 else left)
    if abs(dy) >= AXIS_SHARE * length:
        out.append(down if dy > 0 else up)
    return out

```


## [Output] o1/o1_pickers.py  (7231 bytes)

```
"""Pickers: the fast tier. pick(options, context) returns the index of one option, every step.

context is a dict: jpeg (the current frame), scene (its o1_perception.Scene), description, controls,
goal (None when no orchestrator runs), notes (text the orchestrator read on the screens), previous (the
label played last step), static_steps (steps in a row the screen did not change), targets (colour ->
follow | take | avoid, from the orchestrator), player (its colour or None), player_at ((x, y) or None).

    RandomPicker   uniform over the list
    RulePicker     a code rule: play the orchestrator's first option, move down the list when the screen stalls
    ColourRulePicker  a code rule on the orchestrator's colour targets and the blob positions: no model per step
    DrexPicker     Drex Max: one forward pass gives every option a probability
"""
import io
import random
import time

from PIL import Image

from o1_perception import PLAYER_HOLE

# Tuning numbers, in one block.
DREX_IMAGE_SIDE = 448          # for the short list. Measured on the RTX Pro 6000 (kernel gga-drex-latency v2, bf16,
                               # median of 20): 16 options 263 ms at 768 px, 199 ms at 448, 195 ms at 256;
                               # 255 options 1,009 / 946 / 917 ms. The option count sets the latency.
STARTER_IMAGE_SIDE = 768       # the host starter's frame size, for the 255-option arm
RULE_STALL_STEPS = 10          # 2 s without a screen change: the rule moves to the next option
RULE_HOLD_STEPS = 5            # the rule stays on an option at least this many steps
AVOID_RADIUS = 0.12            # an "avoid" colour closer than this share of the frame: move away from it
TAKE_RADIUS = 0.15             # a "take" colour closer than this: go and take it before following

STARTER_INSTRUCTIONS = (
    'You are playing the video game in the image. Choose the input that best makes progress in the game. '
    'hold X holds key X until your next choice, and choosing it again presses it again. '
    'click X% Y% clicks X% across and Y% down the screen. wait lets go of every key and button.')
LIST_INSTRUCTIONS = (
    'You are playing the video game in the image. Choose the input that best makes progress toward the goal '
    'right now. hold keeps keys down until another key option is chosen. tap presses a key once. '
    'aim moves the mouse pointer, fire holds the left mouse button with the pointer there, click clicks once. '
    'toward and away move with the direction keys relative to the nearest thing of that colour. '
    'A key option leaves the mouse as it is and a mouse option leaves the keys as they are. '
    'wait lets go of every key and button.')


class RandomPicker:
    def __init__(self, seed=0):
        self.seed = seed
        self.rng = random.Random(seed)

    def new_game(self):
        self.rng = random.Random(self.seed)       # the same sequence in every game, as baselines/random_agent.py

    def pick(self, options, context):
        return self.rng.randrange(len(options))


class RulePicker:
    """No model. The orchestrator orders its list (start or restart input first), so the first
    option is its best guess; when the screen has not changed for RULE_STALL_STEPS the rule tries the next."""

    def __init__(self):
        self.new_game()

    def new_game(self):
        self.index, self.held, self.labels = 0, 0, None

    def pick(self, options, context):
        labels = [option.label for option in options]
        if labels != self.labels:                 # a new list: start again from its first option
            self.labels, self.index, self.held = labels, 0, 0
        self.held += 1
        if context["static_steps"] >= RULE_STALL_STEPS and self.held >= RULE_HOLD_STEPS:
            self.index, self.held = (self.index + 1) % len(options), 0
        return self.index


class ColourRulePicker:
    """The orchestrator reads what each colour means once; this rule turns that into a move every step.

    Order: move away from an "avoid" colour that is close; else go to a "take" colour that is close;
    else move toward the "follow" colour; else toward any "take" colour on screen. With no colour
    target known or on screen it falls back to RulePicker.
    """

    def __init__(self):
        self.fallback = RulePicker()

    def new_game(self):
        self.fallback.new_game()

    def pick(self, options, context):
        index = {option.label: i for i, option in enumerate(options)}
        scene, origin = context["scene"], context["player_at"] or (0.5, 0.5)
        found = {}
        for colour, role in context["targets"].items():
            label = f"{'away' if role == 'avoid' else 'toward'} {colour}"
            near = scene.nearest(colour, origin, PLAYER_HOLE if colour == context["player"] else 0.0)
            if near is not None and label in index:
                found.setdefault(role, []).append((near[0], index[label]))
        close_avoid = [hit for hit in found.get("avoid", []) if hit[0] < AVOID_RADIUS]
        if close_avoid:
            return min(close_avoid)[1]
        close_take = [hit for hit in found.get("take", []) if hit[0] < TAKE_RADIUS]
        if close_take:
            return min(close_take)[1]
        if found.get("follow"):
            return min(found["follow"])[1]
        if found.get("take"):
            return min(found["take"])[1]
        return self.fallback.pick(options, context)


class DrexPicker:
    """`model` is a drex_max.model.DecisionModel, or anything with its predict(rows) method.

    With goal None, STARTER_INSTRUCTIONS and STARTER_IMAGE_SIDE the request is the host starter's request,
    word for word. Every token costs time (about 3 ms per option), so the request carries the option
    labels only: no per-option notes and no screen text beyond the one-line goal.
    """

    def __init__(self, model, instructions=LIST_INSTRUCTIONS, image_side=DREX_IMAGE_SIDE):
        self.model, self.instructions, self.image_side = model, instructions, image_side
        self.probability, self.thought_s = 0.0, 0.0

    def new_game(self):
        pass

    def pick(self, options, context):
        start = time.time()
        frame = Image.open(io.BytesIO(context["jpeg"])).convert("RGB")
        frame.thumbnail((self.image_side, self.image_side))
        state = f"Brief: {context['description']}\nControls: {context['controls']}\n"
        if context["goal"]:                       # the goal already carries what the orchestrator read on the screen
            state += f"Goal now: {context['goal']}\n"
        state += f"Previous action: {context['previous']}"
        question = {"type": "choice", "instructions": self.instructions,
                    "criteria": {option.label: None for option in options}}      # labels only: text costs time
        probabilities = self.model.predict([{"state": state, "question": question, "images": [frame]}])[0]
        if len(probabilities) != len(options):
            raise ValueError(f"{len(probabilities)} probabilities for {len(options)} options")
        best = max(range(len(options)), key=probabilities.__getitem__)
        self.probability, self.thought_s = probabilities[best], time.time() - start
        return best

```


## [Output] o1/__pycache__/o1_actions.cpython-313.pyc  (19776 bytes)

```
�

    4�k�;  �                   �  � S r SSKrSSKJrJr  SSKJrJrJr  SSK	J
r
JrJr  Sr
SSS	S
SSS
SSS.	rSrSr\" SS9 " S S5      5       r\ " S S5      5       rS rS rS/S/S/S/S/S/S/S /S /S!.	r/ S"Q/ S#QS$.rS% rS& rS' V Vs/ s H  n \" S(S)S*5        H  oU4PM     M     snn rS+ rS/S/S,/S-/S./S//S0/S1/S2/S3/S/S /S/S/S4//S5 Vs/ s H  o"/PM     snQS6 VVs/ s H  nS7  H  oCU/PM     M     snnQS8 VVs/ s H  nS9  H  oCU/PM     M     snnQS: Vs/ s H  o"S/PM     snQrS;rS< r " S= S>5      rgs  snn f s  snf s  snnf s  snnf s  snf )?a�  The generic action library for the two-tier agent, and the input state that plays it.

Nothing here knows a game. An option is one line of a small fixed grammar:

    wait                       let go of every key and button
    hold K | hold K1+K2        keep these keys down (the mouse stays as it is)
    tap K                      press K once (keys already held stay held)
    aim T                      move the pointer to T, no button (the keys stay as they are)
    fire T                     pointer at T with the left button held (the keys stay as they are)
    click T                    one left click at T
    toward C | away C          move toward / away from the nearest thing of colour C, with the direction
                               keys the controls name (code finds the colour and the player in the frame)

    T is a region (top-left, top, top-right, left, center, right, bottom-left, bottom, bottom-right),
    a position "X%,Y%" (across, down), or a salient target found in the frame by code:
    salient-near (the rare-colour blob nearest the screen centre) or salient-big (the largest one).
    C is a colour name from o1_perception.COLOURS.

Keys and mouse are two channels: a key option does not release the mouse and a mouse option does
not release the keys. That lets a picker that returns one option per step fly and fire at once.
The 255 options of the host's Drex Max starter are also built here, with the starter's own
labels and the starter's own actions, for the full-action-set arms.
�    N)�	dataclass�field)�Action�
normalize_key�	valid_key)�COLOURS�PLAYER_HOLE�direction_keys�   )�UUUUUU�?r   )�      �?r   )竪�����?r   )r   r
   �r
   r
   )r   r
   )r   r   )r
   r   )r   r   )	ztop-left�topz	top-right�left�center�rightzbottom-left�bottomzbottom-right)zsalient-nearzsalient-big)�aim�fire�clickT)�frozenc                   �T   � \ rS rSr% \\S'   \\S'   Sr\\S'   Sr\	\S'   Sr
\\S	'   Srg)
�Option�'   �label�kind� �keysN�target� �note)�__name__�
__module__�__qualname__�__firstlineno__�str�__annotations__r   �tupler    �objectr"   �__static_attributes__r   �    � /kaggle/working/o1/o1_actions.pyr   r   '   s)   � ��J�

�I��D�%���F�F���D�#�Nr,   r   c                   �   � \ rS rSr% \\S'   \\S'   \\S'   Sr\\S'   Sr	\\S'   \
" \S	9r\\S
'   Sr\\S'   Sr
\\S'   Sr\\S
'   \
" \S	9r\\S'   Srg)�Plan�0   �goal�options�source�        �	latency_sr!   �raw)�default_factory�rejected�screen�phase�player�targetsr   N)r#   r$   r%   r&   r'   r(   �listr5   �floatr6   r   r8   r9   r:   r;   �dictr<   r+   r   r,   r-   r/   r/   0   s_   � �

�I�
�M��K��I�u���C��M��4�0�H�d�0��F�C���E�3�O��F�C���$�/�G�T�/r,   r/   c                 ��  � U R                  5       R                  S5      n[        R                  " SSU5      nSnSU;   a  S UR                  SS5       5       u  pUR                  SS5      nU(       d  gUS   R	                  5       R                  S	5      nS
SSS
S.R
                  XD5      n[        U5      S:�  a  US   R                  5       OSnUS:X  a  U(       d  [        SSUSS S9$ US;   a�  [        R                  " SU5       Vs/ s H$  ofR                  5       (       d  M  [        U5      PM&     nnU(       a.  [        U5      US
:X  a  SOS:�  d  [        S U 5       5      (       d  g[        [        U5      5      [        U5      :w  a  g[        U SSR                  U5       3U[        U5      USS S9$ US;   ac  UR	                  5       R                  SS5      R                  5       nSSSSS.R
                  X�5      nU[        ;   a  [        U SU 3XHUSS S9$ S$ U[         ;   a�  UR	                  5       R                  SS5      n	U	S ;   a  S!n	U	["        ;   d
  U	[$        ;   a'  [        U SU	 3U["        R
                  X�5      USS S9$ [        R&                  " S"U	5      n
U
(       a8  S# U
R)                  5        5       u  p�[        U SU S$U S%3XKS&-  US&-  4USS S9$ gs  snf )'zHOne grammar line -> Option, or None when the line is not in the library.u
   -*•`'" 	z^\d+[.)]\s*r!   �|c              3   �@   #   � U  H  oR                  5       v �  M     g 7f�N)�strip)�.0�parts     r-   �	<genexpr>�parse_option.<locals>.<genexpr>D   s   � � �B�/A�t�j�j�l�l�/A�s   ��   Nr   �:�tap�toward�awayr   )�press�move�avoid�shoot�wait�P   )r"   )�holdrK   z\s*\+\s*|\s+and\s+|\s*,\s*�   c              3   �8   #   � U  H  n[        U5      v �  M     g 7frC   )r   )rE   �ks     r-   rG   rH   O   s   � � �Ie�`d�[\�)�TU�,�,�`d�s   �� �+)r   r"   �rL   rM   zthe �white�purple�pink)�gray�grey�violet�magenta)r    r"   )�centre�middler   z(\d{1,3})%?,(\d{1,3})%?c              3   �`   #   � U  H$  n[        [        [        U5      S 5      S5      v �  M&     g7f)�   �b   N)�min�max�int)rE   �vs     r-   rG   rH   `   s$   � � �D�^��C��C��F�A���+�+�^�s   �,.�%,�%�d   )rD   �re�sub�split�lower�rstrip�get�lenr   r   �all�set�joinr)   �replacer   �MOUSE_KINDS�REGIONS�SALIENT�	fullmatch�groups)
�line�textr"   �wordsr   �restrW   r   �colourr    �match�x�ys
                r-   �parse_optionr�   >   s�  � ��:�:�<���n�-�D�
�6�6�.�"�d�+�D�
�D�
�d�{�B�t�z�z�#�q�/A�B�
���J�J�t�Q��E�����8�>�>��"�"�3�'�D��H�v��O�S�S�TX�_�D�"�5�z�A�~�5��8�>�>��2�D��v�~�d��f�f�4���9�5�5����*,�(�(�3P�RV�*W�e�*W�Q�[b�[b�[d� �
�a� �*W��e��s�4�y����A�A�>�c�Ie�`d�Ie�Fe�Fe���s�4�y�>�S��Y�&�����a������/�0�$�U�4�[�t�TW�UW�y�Y�Y��!�!�����%�%�f�b�1�7�7�9��!�7�h�SY�Z�^�^�_e�n��RX�\c�Rc�v���a��x�(�$�D��"�I�N�m�im�m��{������%�%�c�2�.���)�)��F��W���'� 1��T�F�!�F�8�,�d�7�;�;�v�;V�]a�be�ce�]f�g�g����7��@���D�U�\�\�^�D�D�A��T�F�!�A�3�b���1�-�t��W�a�#�g�<N�UY�Z]�[]�U^�_�_���) fs   �K)�'K)c                 ��   � [        5       / p!U  Hg  n[        U5      nU(       a<  UR                  U;  a,  UR                  UR                  5        UR	                  U5        [        U5      [        :X  d  Mf    U$    U$ )zJGrammar lines -> at most MAX_OPTIONS distinct options, in the order given.)rv   r�   r   �add�appendrt   �MAX_OPTIONS)�lines�seen�outr~   �options        r-   �
parse_optionsr�   e   sd   � ���r�#����d�#���f�l�l�$�.��H�H�V�\�\�"��J�J�v���s�8�{�"���J� � �Jr,   �Space�Enter�Shift�Escape�Tab�Control)	�space�spacebar�enter�return�shift�escape�tab�ctrl�control��	ArrowLeft�
ArrowRight�ArrowUp�	ArrowDown��a�d�w�s)�arrow�wasdc                 �N  � U =(       d    SnUR                  5       n/ / / pTn[        R                  5        H?  u  pg[        R                  " SU S3U5      (       d  M'  X7 Vs/ s H  nSU 3PM
     sn-
  nMA     SU;   a  SU;  a  UR                  S5        [        R                  " SU5       HM  n	U	S;  d"  [        R                  " SU	 S3U5      (       d  M+  UR                  SU	R                  5        35        MO     [        R                  5        VVs/ s H  u  pgXb;   d  M  UPM     n
nnS	U;   a  S
U;   a  U
SS n
U
 H  nXG Vs/ s H  nS
U 3PM
     sn-
  nM     [        [        R                  " SU5      5      nU(       a2  USS/-
  n[        R                  " SU5      (       a  U/ SQ-
  nOU/ SQ-
  nUSS U-   U-   USS -   S/-   n[        [        U5      5      S:  a  / SQn[        U5      n
U
S   R                  S:w  a  [        SS5      U
S'   U
$ s  snf s  snnf s  snf )zQThe fallback option list, from the controls text alone (no model, no screenshot).r!   �\b�tap �any key�	tap Space�"(?<![A-Za-z'])([A-Z])(?![A-Za-z'])�AIz\b(press|key)\s+r�   r�   NrI   �hold z)\b(click|mouse|pointer|hover|drag|cursor)zclick salient-big�click centerz \b(aim|fire|shoot|hold the left))zfire salient-nearz	fire leftz
fire rightzfire topzfire bottom)zclick salient-nearz
click leftzclick rightz	click topzclick bottom�   rR   rU   )r�   �	tap Enterr�   zhold ArrowLeftzhold ArrowRightzhold ArrowUpzhold ArrowDownrR   �����)
rq   �
_KEY_WORDS�itemsrn   �searchr�   �findall�_DIRECTION_SETS�boolrt   r�   r   r   )�controlsr   �low�start�moves�mouse�wordr   rW   �letter�direction_sets�	has_mouser�   r2   s                 r-   �default_optionsr�   {   s  � ��>�r�D�
�*�*�,�C��b�"�%�E� �&�&�(�
��
�9�9��4�&��^�S�)�)��$�/�$�Q��Q�C�j�$�/�/�E� )� �C��K�u�4�
���[�!��*�*�B�D�I��������.>�v�h�b�+I�4�!P�!P��L�L�4�����/�0�1� J� .=�-B�-B�-D�T�-D�z�t���d�-D�N�T��#�~�&�C�-�'���+����
�t�,�t�!�E�!��+�t�,�,�� ��R�Y�Y�K�S�Q�R�I��
�%�~�6�6��
�9�9�8�#�>�>��`�`�E��e�e�E��"�1�I����%��a�b�	�1�V�H�<�E�
�=��� �1�$�;���E�"�G��r�{���6�!��V�V�,�����N��5 0�� U�� -s   � H�H�#H�H"c                 �P   � U =(       d    SR                  5       nSU;   a  SU;  a  gg)z](left, right, up, down) as the controls name them: WASD only when arrow keys are not offered.r!   r�   r�   r�   r�   )rq   )r�   r�   s     r-   �
movement_keysr�   �   s(   � ��>�r�
 �
 �
"�C�
��}���+�#�>r,   )�2   �   �F   �   �]   �   c                 ��  � U =(       d    Sn/ n[         R                  " SU5       GH
  nUR                  5       n[         R                  " SU5      (       d  M2  [        R                  5        H?  u  pV[         R                  " SU S3U5      (       d  M'  X& Vs/ s H  nSU 3PM
     sn-
  nMA     SU;   a  UR
                  S5        [         R                  " SU5       H%  nUR
                  SUR                  5        35        M'     S	U;   d  M�  U[         V	V
s/ s H  u  p�S
U	 SU
 S3PM     sn
n	-
  nGM     U(       d*  SS
/[        SS  V	V
s/ s H  u  p�S
U	 SU
 S3PM     sn
n	-   n[        5       / p�U HU  n
[        U
5      nU(       d  M  UR                  U;  d  M)  UR                  UR                  5        UR
                  U5        MW     U$ s  snf s  sn
n	f s  sn
n	f )a`  Inputs that may start or restart a game, from the controls text alone, most likely first.

Keys the text ties to starting come first. Clicks follow when the text says to click: a sweep
down the middle of the screen, from the top (a start button's place is not in the text; the
orchestrator's reading of the screen replaces this guess when it arrives).
r!   z(?<=[.;])\s+z+\b(start|begin|play|restart|again|continue)r�   r�   r�   r�   r�   r   �click rk   rl   r�   N�
   )
rn   rp   rq   r�   r�   r�   r�   r�   �START_CLICK_GRIDrv   r�   r   r�   )r�   r   r�   �sentencer�   r�   r   rW   r�   r�   r�   r�   r�   r~   r�   s                  r-   �start_candidatesr�   �   s�  � � �>�r�D��E��H�H�_�d�3���n�n����y�y�G��M�M��$�*�*�,�J�D��y�y�B�t�f�B���-�-��d�3�d��D���*�d�3�3�� -� ����L�L��%��j�j�!F��Q�F��L�L�4�����/�0�1� R��c�>��5E�F�5E�T�Q��q�c��A�3�a�(�5E�F�F�E� 4� ��k�*�M]�^a�_a�Mb�-c�Mb�T�Q��q�c��A�3�a�.@�Mb�-c�c����r�#����d�#���6�f�l�l�$�.��H�H�V�\�\�"��J�J�v��	 �
 �J�� 4�� G��-cs   �G
�G
�
Gr�   r�   r�   r�   r�   r�   r�   r�   �	Backspace� bcefghijklmnopqrtuvxyz0123456789)r�   r�   )r�   r�   �ws�ad)r�   r�   r�   r�   )�   r�   c                  ��  � [        [        S   5       V Vs/ s H;  n [        [        S   5        H!  nUS-   [        S   -  U S-   [        S   -  4PM#     M=     nn n[        SS5      /nU[         Vs/ s H)  n[        SSR	                  U5      -   S[        U5      S9PM+     sn-
  nX2 VVs/ s H  u  pV[        S	US
 SUS
 3SXV4S
9PM     snn-
  n[
        U5      S:X  d   eU$ s  snn f s  snf s  snnf )NrI   r   r
   rR   r�   z and �starter_hold�r   r�   z.0%rX   �
starter_click)r    ��   )�range�STARTER_GRIDr   �STARTER_KEYSrw   r)   rt   )�r�c�cellsr2   r   r�   r�   s          r-   �starter_optionsr�   �   s  � ��L��O�,�
N�,��e�L��O�6L�� �3�w�,�q�/�)�A��G�|�A��+F�
G�6L� H�,� 
� 
N��f�f�%�&�G��co�p�co�[_��w����d�!3�3�^�%�PT�+�V�co�p�p�G��]b�c�]b�UY�UV����#�w�a��#�w�/��!��P�]b�c�c�G��w�<�3�����N��

N�� q��cs   �AC$�10C*�+ C/c                   �.   � \ rS rSrSrS rSS jrS rSrg)	�
InputState��   zZWhat the agent holds: keys, mouse buttons and the pointer. One option changes one channel.c                 �0   � / / S sU l         U l        U l        g rC   )r   �buttons�pointer)�selfs    r-   �__init__�InputState.__init__�   s   � �02�B��-��	�4�<��r,   Nc                 �  � [        Uc  U R                  OU5      [        Uc  U R                  OU5      US.nU R                  bB  [	        U R                  S   US-
  -  5      US'   [	        U R                  S   US-
  -  5      US'   U$ )N)r   r�   �duration_msr   rI   r�   r�   )r=   r   r�   r�   �round)r�   �width�heightr�   r   r�   �steps          r-   �_step�InputState._step�   s~   � ��$�,�T�Y�Y�D�A�������W�M�^i�k���<�<�#��d�l�l�1�o����;�<�D��I��d�l�l�1�o��!��<�=�D��I��r,   c                 �  � UR                   nUS:X  a  / / sU l        U l        [        SSSS.5      $ US:X  aK  [	        UR                  5      / sU l        U l        [        SS/ SS	.[	        UR                  5      S
S	./05      $ US:X  a9  UR
                  u  px[        S[
        XrS-
  -  5      [
        X�S-
  -  5      S
.5      $ US:X  a9  [	        UR                  5      U l        [        SSU R                  X#S
5      /05      $ US;   a�  UR                  UR
                  US   =(       d    SUR
                  US   :X  a  [        OS5      n	U	bo  US:X  a  SOSn
X�S   -  U-  X�S   -  U-  p�[        X#5      n
US:X  a(  X�-  X�-  -   S-  =(       d    Sn
U=(       d
    US
:X  a  U
OSn[        X�-  X�-  US   5      U l        [        SSU R                  X#S
5      /05      $ US:X  a�  UR                  S
   nU R                   Vs/ s H  o�U:w  d  M
  UPM     nnU R                  X#SUU/-   S9/nX�R                  ;   a!  UR                  S
U R                  X#SUS95        UU l        [        SSUU R                  X#S
5      /-   05      $ UR
                  n[        U[        5      (       a  UR                  5       R!                  U5      nUb8  [#        [        US
   S5      S5      [#        [        US   S5      S5      4U l        OU R$                  c  SU l        US:X  a&  / U l        [        SSU R                  X#S
5      /05      $ US:X  a'  S /U l        [        SSU R                  X#S
5      /05      $ US:X  aH  / U l        [        SSU R                  X#S5      U R                  X#SS /S!9U R                  X#S
5      /05      $ ['        S"U< 35      es  snf )#z�The harness Action for this option.

scene is the current frame's o1_perception.Scene. world is what the agent knows of the game:
{"keys4": (left, right, up, down), "player": colour or None, "player_at": (x, y) or None}.
rR   rI   T)r�   �release_inputsr�   �sequence�stepsr�   )r   r�   r   r�   r   )r�   r�   rT   rZ   �	player_atr   r;   r4   rL   r�   re   rM   r
   g      �?�keys4rK   rm   r�   r   r   r   )r�   zunknown option kind )r   r   r�   r   r=   r    r�   r�   �nearestr	   rh   r
   �insert�
isinstancer'   �salientrs   rg   r�   �
ValueError)r�   r�   r�   r�   �scene�worldr   r�   r�   �found�sign�dx�dy�scale�keyrW   �othersr�   r    s                      r-   �play�InputState.play�   s�  � � �{�{���6�>�&(�"�#�D�I�t�|��&�!�t�"L�M�M��>�!�&*�6�;�;�&7��#�D�I�t�|��*�w�"�R�1P�:>�v�{�{�:K�\]�1^�1`� 'a� b� 
b��?�"��=�=�D�A��'��q�A�I��)?�e�A�Z[�Q[�L\�F]�#^�_�_��6�>��V�[�[�)�D�I��*�w����E�1�1M�0N�&O�P�P��%�%��M�M�&�-�-��{�1C�1Q�z�17���%��/�1Q�+�WZ�\�E�� � �H�,�q�"���a���5�0�$�q��/�F�2J�B��E�*���6�>� �g���/�C�7�?�C�E��:��q���c�B�*�2�:�r�z�5��>�R��	��*�w����E�1�1M�0N�&O�P�P��5�=��+�+�a�.�C�!%���7��A�3�h�a��F�7��Z�Z��s��3�%��Z�H�I�E��i�i�����Q��
�
�5�"�6�
� J�K��D�I��*�w�����E�ST�9U�8V�0V�&W�X�X������f�c�"�"��]�]�_�(�(��0�F�����F�1�I�s� 3�S�9�3�s�6�!�9�c�?R�TW�;X�Y�D�L�
�\�\�
!�%�D�L��5�=��D�L��*�w����E�1�1M�0N�&O�P�P��6�>�"�8�D�L��*�w����E�1�1M�0N�&O�P�P��7�?��D�L��*�w����E�2�1N�15���E�3�Y_�X`��1a�15���E�1�1M�1O� 'P� Q� 
Q� �/��x�8�9�9��3 8s   �<	O�	O)r�   r   r�   )NN)	r#   r$   r%   r&   �__doc__r�   r�   r  r+   r   r,   r-   r�   r�   �   s   � �d�=��;:r,   r�   ) r
  rn   �dataclassesr   r   �gga.protocolr   r   r   �
o1_perceptionr   r	   r
   r�   rz   r{   ry   r   r/   r�   r�   r�   r�   r�   r�   r�   r�   r�   r�   r�   r�   r�   )r�   r�   rW   rj   �hs   00000r-   �<module>r     s  ���. 
� (� 9� 9� >� >����~�N��n�~�!�^�^���
 *��&��
�$��� � �� �
0� 
0� �
0�$�N
�  �Y�W�I��	�g�Y��Y�8�*�e�W�y�k�_h�^i��
� P�Ym�n��!�H?� %1�K�L�q�%��B��:J�Q��F�:J�F�L�K� ��F �	�G�9�{�m�l�^�i�[�S^�R_�be�af�il�hm�ps�ot����y�9�+��z�E�7�[�M�w�A�B�A�!�#�A�B�w� #;�`�":�Q�D_�q�a�&�D_�&�":�`�w� #'�5�$�Q��1�a�&��&�$�5�	w� Pu�8u�Ot�!�W��Ot�8u�	w��
 ���I:� I:��u L��P C��`��5��8us   �E�E	�#E�E�"
E
```


## [Output] o1/__pycache__/o1_agent.cpython-313.pyc  (18861 bytes)

```
�

    4�k�:  �                   ��   � S r SSKrSSKrSSKrSSKrSSKrSSKJr  SSKJ	r	  SSK
JrJrJ
r
JrJrJrJr  SSKJrJr  SrSrS	rS
rSrSrS
rSrSrSrSrSr  " S S5      r!g)aG  The two-tier agent (O1): a slow orchestrator reads the screen and writes the option list, a fast
picker picks every step, and a start step in code gets the game off its menu.

    TwoTierAgent(orchestrator, picker)                      the orchestrator's list, refreshed in a background thread
    TwoTierAgent(None, picker, options=default_options)     a fixed list built from the controls text, no orchestrator
    TwoTierAgent(None, picker, options=starter_options(), start=False)
                                                            the host starter's 255 options, nothing else

step() never waits for the orchestrator. Until its first answer the list is default_options(controls);
when it fails or is slow, the last list stays. There is no sleep: a reply goes out as soon as it is ready.

The start step. The first frame of a game is taken as its opening screen (title, rules, PLAY). While the
current frame still shows that screen's layout (Scene.ink_match), the agent plays start candidates, one
every START_EVERY steps: the input that left this screen last time, the orchestrator's first option for a
menu or game-over screen, then start_candidates(controls). The picker takes over on the first frame that
no longer matches. A game that dies back to the same screen is caught on the first frame, with no model call.
A screen the orchestrator labels menu or gameover is remembered as a menu screen too, on trial: if the
start candidates do not get the game off it within START_PATIENCE_S, it was not a menu (or not one we
can leave) and it is forgotten. The opening screen is never forgotten.
�    N)�ThreadPoolExecutor)�Action)�MAX_OPTIONS�
InputState�Plan�default_options�
movement_keys�parse_option�start_candidates)�MIN_INK�Sceneg      9@g      @g333333�?g����Mbp?�   g333333�?g      @�   g      $@�   iX  c                   �H   � \ rS rSrSS jrS rS rS rS rS r	S	 r
S
 rSrg)
�TwoTierAgent�0   Nc                 �  � XUsU l         U l        U l        X0l        U(       a
  [	        SSS9OS U l        [        R                  R                  S5      U l	        [        S5      U l        SU l        SU l
        U R                  S 5        g )N�   �orchestrator)�thread_name_prefix�O1_TRACE�inf�        r   )r   �picker�start�
fixed_optionsr   �pool�os�environ�get�
trace_path�float�last_elapsed�step_s�game�	_new_game)�selfr   r   �optionsr   s        �/kaggle/working/o1/o1_agent.py�__init__�TwoTierAgent.__init__1   sk   � �5A�5�2���4�;��
�$��P\�&�q�^�L�bf��	��*�*�.�.��4���!�%�L��������	����t��    c           	      �  � U =R                   S-
  sl         [        5       U l        SU l        SU l        SU l        S U l        S U l        S U l        SU l	        S U l
        S U l        S U l        / U l
        SU l        S U l        S U l        SU l        SU l        SU l        S U l        S U l        S U l        SU l        0 U l        [3        U(       a  US   OS5      S S S.U l        U(       a  [7        US   5      O/ U l        Ub�  [;        U R<                  5      (       a  U R=                  US   5      nO!U R<                  =(       d    [?        US   5      n[A        S X R<                  (       a  S	OS
5      U l        U RC                  SSU R                  RD                  U Vs/ s H  o3RF                  PM     snS.5        U RH                  RK                  5         g s  snf )
Nr   �noner   Fr   � �controls)�keys4�player�	player_at�fixed�default�plan)�event�t�sourcer)   )&r&   r   �inputs�previous�steps�static_steps�
last_scene�pending�asked_at�retry�
asked_on_menu�
plan_scener7   �menus�learned�menu_now�opening�on_menu�
menu_since�start_index�start_option�worked�last_candidate�notes�targetsr	   �worldr   �
candidates�callabler   r   r   �_tracer:   �labelr   �new_game)r(   �infor)   �os       r*   r'   �TwoTierAgent._new_game<   s�  � ��	�	�Q��	� �l�����
���
������������
���
�!��������	���
������
������������� ������"�����
����,��T�*�-=�2�N�Z^�mq�r��
�@D�*�4�
�+;�<�"�������*�*�+�+��,�,�T�*�-=�>���,�,�Q���Z�@P�0Q���T�7�7I�7I�G�y�Y�D�I��K�K�&�s�d�i�i�>N�>N�6=�$>�g��W�W�g�$>�@� 
A�������� %?s   �Gc                 ��   � U R                   (       aV  [        U R                   S5       nUR                  [        R                  " SU R
                  0UE5      S-   5        S S S 5        g g ! , (       d  f       g = f)N�ar&   �
)r"   �open�write�json�dumpsr&   )r(   �record�files      r*   rT   �TwoTierAgent._tracea   sU   � ��?�?��d�o�o�s�+�t��
�
�4�:�:�v�t�y�y�&C�F�&C�D�t�K�L� ,�+� �+�+�s   �7A)�)
A7c                 �  ^� UR                   (       aQ  UR                   U R                  ;  a7  U R                  S-   UR                   -   R                  S5      S[         U l        UR                  (       a  UR                  U R
                  S'   U R                  R                  UR                  5        UR                  S;   a�  UR                  S   U l
        [        U4S jU R                   5       5      nU(       d�  U(       a�  U R                  [        :  a{  [        TR!                  5       5      ["        [        TR$                  5      -  :�  aD  U R                  R'                  T5        U =R                  S-
  sl
        U R)                  S	US
.5        UR                   Vs1 s H  owR*                  iM     nn/ n	U R                  R-                  5        HC  u  p�[/        US:X  a  SOS
 SU
 SU 35      nUR*                  U;  d  M2  U	R'                  U5        ME     UR                  SS U	-   UR                  SS -   S[0         Ul	        UTsU l        U l        U R)                  SU[7        US5      UR8                  [7        UR:                  S5      UR                  UR<                  UR                   UR                  UR                  UR                   Vs/ s H  o�R*                  PM     snUR>                  S.5        gs  snf s  snf )zNA new plan: the list, the goal, and what the orchestrator read off the screen.z / z /Nr3   )�menu�gameoverr   c              3   �T   >#   � U  H  nTR                  U5      [        :�  v �  M     g 7f�N��	ink_match�
MENU_MATCH)�.0re   �asked_scenes     �r*   �	<genexpr>�%TwoTierAgent._take.<locals>.<genexpr>p   s!   �� � �Y�j�d��-�-�d�3�z�A�j�s   �%(r   �menu_learned�r8   r9   �avoid�away�toward� z | r7   r   )r8   r9   �asked_tr:   �	latency_s�phase�goal�screenr3   rP   r)   �rejected) rz   rO   �strip�NOTES_CHARSr3   rQ   rP   �updaterx   r)   rL   �anyrE   rF   �MAX_LEARNED_MENUS�len�inkr   �buckets�appendrT   rU   �itemsr
   r   r7   rD   �roundr:   rw   ry   r{   )
r(   r7   rm   �asked_staticr9   rA   �known�option�labels�extra�colour�rolerX   s
     `          r*   �_take�TwoTierAgent._takeg   sE  �� ��;�;�4�;�;�d�j�j�8��*�*�u�,�t�{�{�:�A�A�$�G���U�D�J��;�;�#'�;�;�D�J�J�x� ������D�L�L�)��:�:�-�-� $���Q��D���Y�d�j�j�Y�Y�E� �\�d�l�l�=N�.N��K�O�O�-�.�'�C��@S�@S�<T�2T�T��
�
�!�!�+�.�����!�����n�1�=�>�-1�\�\�:�\�6�,�,�\��:��� �L�L�.�.�0�L�F�!�t�w��V�H�$M�Q�v�h�VY�Z^�Y_�"`�a�F��|�|�6�)����V�$� 1� ���R�a�(�5�0�4�<�<���3C�C�\�k�R���%)�;�"��	�4�?����f�1��x��9K�W[�Wb�Wb�"'�����":�T�Z�Z�Y]�Yb�Yb�#�{�{�d�k�k�d�l�l�26�,�,� ?�,�Q���,� ?�T�]�]�\� 	]�� ;�� !@s   �!K?�Lc           	      �  � [        UR                  S5      nU R                  b^  U R                  u  pEpgnUR                  5       (       d  g S U l        XPR                  :X  a"   U R                  UR
                  5       XxX65        U R                  c  [        S5      OUR                  U R                  -
  n
S nU
[        :�  a  SnO�U
[         :�  a�  U R                  (       a  S	nO�U R"                  b0  U R$                  U R"                  :w  a  U R$                  (       a  S
OSnOIU R                  b&  UR'                  U R                  5      [(        :�  a  SnOU R*                  [,        :�  a  S
nU(       a�  SU l
        UR                  U R$                  sU l	        U l        U R.                  R1                  U R2                  R4                  UR6                  S   UR6                  S   UR8                  U R:                  R<                  U R>                  5      nX@R                  UR                  X R*                  [@        :�  4U l        U R                  SX;S.5        g g ! [         ae  n	Xpl        UR                  SsU l	        U l
        U R                  SU[        US5      [        U	5      R                   SU	 3S S S.5         S n	A	GN:S n	A	ff = f)Nr   T�plan_failedz: i�  )r8   r9   rv   �errorr   �timerzretry after a failurez
menu appearedz	menu leftzscreen changedzscreen stalledF�descriptionr1   �ask)r8   r9   �why)!r�   �	elapsed_sr@   �doner&   r�   �result�	ExceptionrD   rA   rB   rT   �type�__name__r#   �	REFRESH_S�	MIN_GAP_SrC   rI   �distance�CHANGE_DISTANCEr>   �STALL_STEPSr   �submitr   �proposerW   �imager7   ry   rO   �MENU_STATIC_STEPS)r(   �obs�scener9   �futurer&   rA   rm   r�   �exc�sincer�   s               r*   �_orchestrate�TwoTierAgent._orchestrate�   s5  � ��#�-�-��#���<�<�#�@D���=�F�(���;�;�=�=���D�L��y�y� �Q��J�J�v�}�}���1�W� !%�
�
� 5��e��3�=�=�4�=�=�;X�����I���C�
�i�
��z�z�-���#�#�/�D�L�L�D�DV�DV�4V�)-���o�;�����,�������1P�Sb�1b�&���"�"�k�1�&����D�J�03�
�
�t�|�|�-�D�M�4�-��Y�Y�%�%�d�&7�&7�&?�&?����-�AX�Z]�Zb�Zb�cm�Zn�&)�i�i���������M�F�"�I�I�s�}�}�e�EV�EV�Zk�Ek�l�D�L��K�K�%�a�<�=�
 ��% !� Q�&1�O�03�
�
�t�-�D�M�4�:��K�K�-�a�E�RZ�\]�L^�-1�#�Y�-?�-?�,@��3�%�*H��#�*N�!P� Q� Q��Q�s   �!!I �
K�AJ<�<Kc                 �  ^� [        U SS5      nU(       a  SOSnU(       a  SO[        nU R                  (       dy  UR                  U::  ai  U R                  U:�  aY  [        TR
                  5       5      [        [        TR                  5      -  :�  a"  U R                  R                  T5        TU l
        [        U4S jU R                   5       S 5      U l        U R                  b�  U R                  U R                  La�  U R                  (       au  UR                  U R                  -
  [        :�  aT  U R                  R!                  U R                  5        S U l        U R#                  S[%        UR                  S5      S.5        U R                  S LnU(       aR  U R                  (       dA  UR                  SsU l        U l        U R#                  S	[%        UR                  S5      S.5        U R                  (       a�  U(       d�  U R(                  U l        U R#                  S
[%        UR                  S5      [%        UR                  U R                  -
  S5      U R*                  (       a  U R*                  R,                  OS S.5        X`l
        g )N�_fast_startTr   r   g      @c              3   �^   >#   � U  H"  nTR                  U5      [        :�  d  M  Uv �  M$     g 7frh   ri   )rl   re   r�   s     �r*   rn   �+TwoTierAgent._menu_state.<locals>.<genexpr>�   s$   �� � �a�z�t�U�_�_�T�=R�V`�=`�d�d�z�s   �-�	-�menu_forgottenrq   re   �	menu_left)r8   r9   �after_srN   )�getattr�OPENING_WINDOW_SrE   r�   r>   r�   r�   r   r�   r�   rH   �nextrG   rI   rJ   �START_PATIENCE_S�removerT   r�   rK   rN   rM   rU   )r(   r�   r�   �
fast_start�need_static�winrI   s     `    r*   �_menu_state�TwoTierAgent._menu_state�   s�  �� ��T�=�$�7�
�%�a�1���c�%5���
�
�s�}�}��3��8I�8I�[�8X���	�	��$��#�e�m�m�2D�(D�D��J�J���e�$� �D�L��a�t�z�z�a�cg�h��
��=�=�$����d�l�l�)J�t�|�|��M�M�D�O�O�3�7G�G��J�J���d�m�m�,� �D�M��K�K�"2��s�}�}�a�9P�Q�R��-�-�t�+���4�<�<�03�
�
�q�-�D�O�T�-��K�K�&�u�S�]�]�A�/F�G�H��<�<���-�-�D�K��K�K�+�E�#�-�-��4K�X]��
�
����/��Y4�\`�\g�\g�t�{�{�GX�GX�mq�s� 
t��r-   c                 ��  � UR                   U R                  -
  nU R                  U[        :  a  [        OS-  (       a  g[        5       / pCU R                  U R                  /U R                  Q HF  nUc  M  UR                  U;  d  M  UR                  UR                  5        UR                  U5        MH     X@R                  [        U5      -     nU =R                  S-
  sl        XPl        U$ )zPThe start candidate due at this step, or None when it is not a candidate's turn.�   Nr   )r�   rJ   r=   r�   �START_EVERY�setrM   rL   rR   rU   �addr�   rK   r�   rN   )r(   r�   �waited�seen�orderedr�   s         r*   �_start_candidate�TwoTierAgent._start_candidate�   s�   � �������0���:�:��1A�(A��q�I����r�g��{�{�D�$5�$5�H����H�F��!�f�l�l�$�&>�������&����v�&� I� �)�)�C��L�8�9�����A���$���
r-   c                 �L  � [         R                   " 5       nUR                  U R                  :  a  U R                  UR                  5        UR                  U l        U =R
                  S-
  sl        [
        UR                  5      nU R                  b9  UR                  U R                  5      [        :  a  U =R                  S-
  sl        OSU l        X@l        U R                  X5        U R                  b  U R                  X5        U R                  S   (       a9  UR!                  U R                  S   U R                  S   5      U R                  S'   U R"                  R$                  nSu  pgU R&                  (       aS  U R(                  (       aB  U R+                  U5      nU(       a  SOSnUc#  UR                  U R,                  -
  [.        :  a  SnUS:X  a�   U R0                  R3                  UUR                  XAR                  S	   UR                  S
   U R"                  R4                  U R6                  U R8                  U R                  U R:                  U R                  S   U R                  S   S.5      nXX   nUc
  [M        S5      Sp�OSU RN                  RQ                  XqR                  S   UR                  S   X@R                  5      n	URR                  =o�l        URT                  =(       d    0 nU RI                  S[K        UR                  S5      Xj[W        U5      U R(                  [K        S[         R                   " 5       U-
  -  S5      URY                  S5      URY                  S5      URY                  S5      S.
5        [         R                   " 5       U-
  U l-        U	$ ! [<         aq    [?        [@        RB                  " 5       [D        RF                  SS
9  U RI                  S[K        UR                  S5      [@        RB                  " 5       SS  S.5        Sn GN�f = f)Nr   r   r3   r4   )�pickNr   r�   �holdr�   r1   )�jpegr�   r�   r1   ry   rO   r<   r>   rP   r3   r4   T)rb   �flush�pick_failedr   ip���)r8   r9   r�   �skip�width�height�stepi�  �okr�   �wall_latency_s)
r8   r9   �moder�   �nre   �ms�last_ok�
last_error�lat).�timer�   r$   r'   rW   r=   r
   r�   r?   r�   �STATIC_DISTANCEr>   r�   r   r�   rQ   r3   r7   r)   r   rI   r�   rJ   r�   r   r�   ry   rO   r<   rP   r�   �print�	traceback�
format_exc�sys�stderrrT   r�   r   r;   �playrU   �last_actionr�   r!   r%   )r(   r�   �tools�beganr�   r)   r�   r�   �index�actionrU   �lasts               r*   r�   �TwoTierAgent.step�   s.  � ��	�	����=�=�4�,�,�,��N�N�3�8�8�$��M�M����
�
�a��
��c�i�i� ���?�?�&�5�>�>�$�/�/�+J�_�+\�����"�� !�D��������$����(����c�)��:�:�h��&+�l�l�4�:�:�h�3G����T_�I`�&a�D�J�J�{�#��)�)�#�#��#����:�:�$�,�,��*�*�3�/�F�$�7�&�D��~�#�-�-�$�/�/�"A�DT�"T����6�>�

����(�(���I�I��h�h�}�F]� #���� 4�d�i�i�n�n�W[�Wa�Wa� $�
�
�t�?P�?P�]a�]i�]i�"�j�j��2����K�AX�	3Z� [�� �^�F��>�"�6�N�F�E��[�[�%�%�f�h�h�w�.?����(�AS�UZ�\f�\f�g�F�$*�L�L�0�E�M����$�"�����f�5�����+B�D�fi�jq�fr�!�\�\��t�t�y�y�{�U�?R�7S�UV�1W�dh�dl�dl�mq�dr�#'�8�8�G�#4�T�X�X�FV�=W�Y� 	Z� �i�i�k�E�)����
��! � 
��i�*�*�,�3�:�:�T�J����m�%��
�
�q�:Q�&/�&:�&:�&<�T�U�&C�E� F���	
�s   �B!N( �(A7P#�"P#)"rA   rC   rR   r   r&   r;   rN   r$   r?   rF   rG   rJ   rE   rO   rI   rH   r   r@   r   r7   rD   r   r<   rB   r   rK   rL   r>   r%   r=   rP   r"   rM   rQ   )NT)
r�   �
__module__�__qualname__�__firstlineno__r+   r'   rT   r�   r�   r�   r�   r�   �__static_attributes__� r-   r*   r   r   0   s.   � ��#�JM�]�<">�J�0
� /r-   r   )"�__doc__r_   r   r�   r�   r�   �concurrent.futuresr   �gga.protocolr   �
o1_actionsr   r   r   r   r	   r
   r   �
o1_perceptionr   r
   r�   r�   r�   r�   r�   rk   r�   r�   r�   r�   r�   r}   r   r�   r-   r*   �<module>r�      s�   ���( � 	� 
� � � 1� �*� *� *� (� 
�	��	�������
�
�� ���� �� �� ���Q� Qr-   
```


## [Output] o1/__pycache__/o1_perception.cpython-313.pyc  (13330 bytes)

```
�

    4�k�  �                   �x   � S r SSKrSSKrSSKJr  SSKJr  SrSrSr	Sr
S	rSrS
r
SrSrS
rS r " S S5      rS rg)aF  Generic perception from pixels, with no model: one Scene per frame.

A Scene is the frame reduced to GRID cells. From it, code answers four questions:
  - did the screen change (colour_signature / signature_distance: scrolling keeps it, a new screen changes it);
  - is this a known menu screen (ink_match: do the menu's non-background cells still show);
  - where are the things that stand out (salient: rare-colour blobs);
  - where is a named colour, and which way is it from the player (colour cells, direction_keys).
It knows no game and no object, only colours and positions.
�    N)�Counter)�Image)�`   �<   �{�G�z�?���Q��?g�������?g{�G�z�?g�������?g�������?)
�red�orange�yellow�green�cyan�blue�purple�pink�white�black)	)g/�$��?r	   )g      �?r
   )gR���Q�?r   )gq=
ףp�?r   )g�(\����?r
   )gffffff�?r   )g�������?r   )g��(\���?r   )g)\���(�?r	   c                 ��   ^� [         R                  " U S-  US-  US-  5      u  mp4US:  a  gUS:  a
  US:�  a  S$ S $ US:  d  US:  a  g [        U4S	 j[         5       5      $ )
N��   g{�G�z�?r   g
ףp=
�?g333333�?r   gffffff�?g333333�?c              3   �<   >#   � U  H  u  pTU:  d  M
  Uv �  M     g 7f�N� )�.0�limit�name�hs      ��#/kaggle/working/o1/o1_perception.py�	<genexpr>�colour_name.<locals>.<genexpr>(   s   �� � �;�����U�����s   ��	)�colorsys�
rgb_to_hsv�next�_HUES)�r�g�b�s�vr   s        @r   �colour_namer(       sj   �� ��!�!�!�c�'�1�s�7�A��G�<�G�A�q��4�x���4�x��d�(�w�,��,��4�x�1�s�7���;��;�;�;�    c                   �T   � \ rS rSrS rS rS rS rS rS r	S r
S	 rS
 rSS jr
Srg
)�Scene�+   c           	      �t  � [         R                  " [        R                  " U5      5      nUR	                  S[
        S   S-  [
        S   S-  45        [
        UR                  S5      R                  [
        [         R                  5      R                  5       5      U l        U R                   VVVs/ s H  u  p4oSS-	  US-	  US-	  4PM     snnnU l        [        U R                  5      U l        U R                  R                  S5      S   S   U l        S =U l        =U l        =U l        U l        g s  snnnf )N�RGBr   �   �   �   )r   �open�io�BytesIO�draft�GRID�list�convert�resize�NEAREST�getdata�pixels�bucketsr   �_counts�most_common�
background�
_signature�_salient�_colours�_ink)�self�jpeg�imager#   r$   r%   s         r   �__init__�Scene.__init__,   s�   � ��
�
�2�:�:�d�+�,��
���E�D��G�a�K��a��1��5�6��5�=�=��/�6�6�t�U�]�]�K�S�S�U�V���@D���L��W�Q�1�a���a���a��0��L����t�|�|�,����,�,�2�2�1�5�a�8��;���FJ�J���J�$�-�J�$�-�$�)�� Ms   �2D3c           	      ��   � U R                   c\  [        S U R                   5       5      nUR                  5        VVs0 s H  u  p#X#[	        U R                  5      -  _M     snnU l         U R                   $ s  snnf )Nc              3   �B   #   � U  H  u  po1S -	  US -	  US -	  4v �  M     g7f�r0   Nr   )r   r#   r$   r%   s       r   r   �"Scene.signature.<locals>.<genexpr>9   s%   � � �R�\�'�!��1�f�a�1�f�a�1�f�5�\�s   �)rA   r   r=   �items�len)rE   �counts�k�ns       r   �	signature�Scene.signature7   s_   � ��?�?�"��R�T�\�\�R�R�F�DJ�L�L�N�S�N�D�A�q�c�$�,�,�&7�"7�7�N�S�D�O������ Ts   �$A6c                 �   ^^� U R                  5       UR                  5       smm[        UU4S j[        T5      [        T5      -   5       5      S-  $ )Nc              3   �   >#   � U  H3  n[        TR                  US 5      TR                  US 5      -
  5      v �  M5     g7f�r   N)�abs�get)r   rQ   �ar%   s     ��r   r   �!Scene.distance.<locals>.<genexpr>?   s2   �� � �K�?�a�3�q�u�u�Q��{�Q�U�U�1�a�[�0�1�1�?�s   �;>�   )rS   �sum�set)rE   �otherrZ   r%   s     @@r   �distance�Scene.distance=   s>   �� ��~�~�����!2���1��K�3�q�6�C��F�?�K�K�a�O�Or)   c                 �   � U R                   c`  [        [        U R                  5      -  n[	        U R                  5       VVs/ s H  u  p#U R
                  U   U:  d  M  UPM     snnU l         U R                   $ s  snnf )z�The cells that make up the screen's layout: text, buttons, small objects. Large even areas
(the background, a page margin around the canvas) are left out: they stay when the menu goes.)rD   �	INK_SHARErO   r=   �	enumerater>   )rE   r   �i�buckets       r   �ink�	Scene.inkB   sf   � � �9�9����D�L�L� 1�1�E�,5�d�l�l�,C�d�,C�y�q�t�|�|�TZ�G[�^c�Gc��,C�d�D�I��y�y��� es   �A:�A:c                 �   ^ ^� TR                  5       n[        U5      [        [        TR                  5      -  :  a  g[	        UU 4S jU 5       5      [        U5      -  $ )zbShare of `menu`'s non-background cells that this frame still shows; 0 when the menu has no layout.�        c              3   �b   >#   � U  H$  nTR                   U   TR                   U   :H  v �  M&     g 7fr   )r=   )r   re   �menurE   s     ��r   r   �"Scene.ink_match.<locals>.<genexpr>O   s&   �� � �C�s�!�4�<�<��?�d�l�l�1�o�5�s�s   �,/)rg   rO   �MIN_INKr=   r]   )rE   rl   rg   s   `` r   �	ink_match�Scene.ink_matchJ   sE   �� ��h�h�j���s�8�g��D�L�L� 1�1�1���C�s�C�C�c�#�h�N�Nr)   c           	      ��  ^� [         u  mn/ [        5       pC[        [        U5      5       GHG  nX   (       a  XT;   a  M  U// pvUR	                  U5        U(       a�  UR                  5       nUR
                  U5        UT-  UT-  p�U	S-   U
4U	S-
  U
4X�S-   4X�S-
  44 Hg  u  p�UT-  U-   n
SUs=::  a  T:  d  M  O  M   SUs=::  a  U:  d  M/  O  M3  X   (       d  M>  X�;  d  ME  UR	                  U
5        UR
                  U
5        Mi     U(       a  M�  UR
                  [        U5      [        U4S jU 5       5      [        U5      -  T-  [        U4S jU 5       5      [        U5      -  U-  45        GMJ     U$ )Nr0   r   c              3   �2   >#   � U  H  oT-  S -   v �  M     g7f��      �?Nr   �r   �c�colss     �r   r   �Scene._blobs.<locals>.<genexpr>c   s   �� � �)H�%�Q�d�(�S�.�%��   �c              3   �2   >#   � U  H  oT-  S -   v �  M     g7frs   r   ru   s     �r   r   rx   d   s   �� � �=�u�!�4�i�#�o�u�ry   )r6   r^   �rangerO   �add�pop�appendr]   )rE   �wanted�rows�blobs�seen�start�stack�cells�cell�x�y�nx�ny�	neighbourrw   s                 @r   �_blobs�Scene._blobsR   sP  �� ��
��d��#�%�t��3�v�;�'�E��=�E�M��!�7�B�5��H�H�U�O���y�y�{�����T�"��d�{�D�D�L�1� !�A��q�z�A��E�1�:��q�5�z�A�1�u�:�N�F�B� "�T�	�B��I��B�~��~�~�!�r�.�D�.�.�V�=N�=N�S\�Sh�����+����Y�/�	 O�	 �%� 
�L�L�#�e�*�c�)H�%�)H�&H�3�u�:�&U�X\�&\��=�u�=�=��E�
�J�T�Q�S� 
T� (�  �r)   c                 �  � U R                   c�  [        [        U R                  5      -  nU R	                  U R                   Vs/ s H  o R
                  U   U:  PM     sn5      n0 nU(       au  [
        U5      SS US'   U VVVs/ s H  u  pVovS-
  S-  US-
  S-  -   S-  Xg4PM     nnnnU V	s/ s H  o�S   [        :�  d  M  U	PM     nn	U(       a  [        U5      SS US'   X@l         U R                   $ s  snf s  snnnf s  sn	f )z_{'salient-near': (x, y), 'salient-big': (x, y)} as frame fractions; {} when nothing stands out.Nr0   zsalient-bigrt   r\   r   zsalient-near)	rB   �
RARE_SHARErO   r=   r�   r>   �max�CENTRE_HOLE�min)
rE   r   r%   r�   �out�_r�   r�   �away�blobs
             r   �salient�
Scene.salientg   s�   � ��=�=� ���T�\�\�!2�2�E��K�K�$�,�,� O�,�Q���a��5�!8�,� O�P�E��C��%(��Z���^��M�"�X]�^�X]�W�Q�ST�s�7�q�.�A��G��>�9�c�A�1�H�X]��^�)-�H���a��K�1G����H��*-�d�)�A�B�-�C��'��M��}�}��� !P�� _��Hs   �C5�"C:�/D�Dc                 �h  � U R                   c�  [        u  p0 n[        [        U R                  U R
                  5      5       H]  u  nu  pVX`R                  :X  a  M  [        U6 nU(       d  M*  UR                  U/ 5      R                  XA-  S-   U-  XA-  S-   U-  45        M_     X0l         U R                   $ )z`{colour name: [(x, y), ...]} cell centres as frame fractions; the background colour is left out.rt   )
rC   r6   rd   �zipr<   r=   r@   r(   �
setdefaultr~   )rE   rw   r�   r�   re   �pixelrf   r   s           r   �colours�
Scene.coloursw   s�   � ��=�=� ��J�D��C�&/��D�K�K����0N�&O�"��?�E��_�_�,��"�E�*���4��N�N�4��,�3�3�a�h��n��5L�q�y�[^��bf�Nf�4g�h� 'P�  �M��}�}�r)   c                 �  ^� U=(       d    SmU(       a  U R                  5       R                  U5      OSnU(       d  T$ [        UU4S jS9nU Vs/ s H9  n[        US   US   -
  5      S:  d  M  [        US   US   -
  5      S:  d  M7  UPM;     nn[	        S	 U 5       5      [        U5      -  [	        S
 U 5       5      [        U5      -  4$ s  snf )zWThe player's position: the cell of `colour` nearest where it was (the centre at first).)rt   rt   Nc                 �>   >� U S   TS   -
  S-  U S   TS   -
  S-  -   $ �Nr   r\   r0   r   )rv   �anchors    �r   �<lambda>�Scene.player.<locals>.<lambda>�   �0   �� ��1���q�	�)9�a�(?�1�Q�4�&�QR�)�CS�XY�BY�(Yr)   ��keyr   r   r0   r   c              3   �*   #   � U  H	  oS    v �  M     g7frW   r   �r   rv   s     r   r   �Scene.player.<locals>.<genexpr>�   s   � � �(�%�Q�a�D�%��   �c              3   �*   #   � U  H	  oS    v �  M     g7frL   r   r�   s     r   r   r�   �   s   � � �:O��A�Q�4��r�   )r�   rY   r�   rX   r]   rO   )rE   �colour�previousr�   �nearrv   �groupr�   s          @r   �player�Scene.player�   s�   �� ��'�Z��.4�����"�"�6�*�$����M��5�Y�Z��!�_�E�q�S��1���Q���%8�4�%?��C��!��t�TU�w��DW�Z^�D^��E��_��(�%�(�(�3�u�:�5�s�:O��:O�7O�RU�V[�R\�7\�]�]�� `s   �C�0C�
Cc                 �>  ^� U R                  5       R                  U5      nU(       a=  U(       a6  U Vs/ s H)  oUS   TS   -
  S-  US   TS   -
  S-  -   X3-  :�  d  M'  UPM+     nnU(       d  g[        UU4S jS9u  pgUTS   -
  UTS   -
  p�X�-  X�-  -   S-  X�4$ s  snf )z�(distance, dx, dy) from `origin` to the nearest cell of `colour`, or None when it is not on screen.
Cells closer than `hole` are left out: the player's own cells, when it has that colour.r   r\   r0   Nc                 �>   >� U S   TS   -
  S-  U S   TS   -
  S-  -   $ r�   r   )rv   �origins    �r   r�   �Scene.nearest.<locals>.<lambda>�   r�   r)   r�   rt   )r�   rY   r�   )
rE   r�   r�   �holer�   rv   r�   r�   �dx�dys
     `       r   �nearest�
Scene.nearest�   s�   �� � ����"�"�6�*���T� %�j��1�A�$����*:�q�)@�A�a�D�6�RS�9�DT�YZ�CZ�)Z�^b�^i�)i�Q��E�j����5�Y�Z����V�A�Y���F�1�I�
�B���2�7�"�s�*�B�3�3�� ks   �&B�B)rC   r>   rD   rB   rA   r@   r=   r<   N)rj   )�__name__�
__module__�__qualname__�__firstlineno__rH   rS   r`   rg   ro   r�   r�   r�   r�   r�   �__static_attributes__r   r)   r   r+   r+   +   s8   � �K��P�
�O��*
� �^�
4r)   r+   c                 �   � X -  X-  -   S-  nU[         :  a  / $ Uu  pEpg/ n[        U 5      [        U-  :�  a  UR                  U S:�  a  UOU5        [        U5      [        U-  :�  a  UR                  US:�  a  UOU5        U$ )zOThe direction keys for a move along (dx, dy); keys4 is (left, right, up, down).rt   r   )�TOUCHrX   �
AXIS_SHAREr~   )	r�   r�   �keys4�length�left�right�up�downr�   s	            r   �direction_keysr�   �   s   � ��g����C�
'�F�
��~��	�!��D��
�C�
�2�w�*�v�%�%��
�
�B��F�5��-�
�2�w�*�v�%�%��
�
�2��6�4�r�*��Jr)   )�__doc__r   r3   �collectionsr   �PILr   r6   r�   r�   rc   rn   �PLAYER_HOLEr�   r�   �COLOURSr"   r(   r+   r�   r   r)   r   �<module>r�      se   ��� � 	� � � ��
�
����	�
����
��
�
�
b��	:��<�n4� n4�br)   
```


## [Output] solvers/__init__.py  (84 bytes)

```
"""Scripted solvers for the GGA sample games, and the dispatcher that picks one."""

```


## [Output] solvers/asteroid_capitalist.py  (18091 bytes)

```
"""Asteroid Capitalist: hold fire, aim at the nearest enemy with lead, steer by a short-horizon threat model.

Screen = game / 1.2 (the 1920x1080 game is drawn into the top 1600x900 of the viewport).
Red ships are enemies, blue lasers are enemy bullets, the large green blob below the HUD is us.
"""
from __future__ import annotations

import io
import math
import os

import numpy as np
from PIL import Image

from gga.protocol import Action

SCALE = 1 / 1.2                 # game px -> screen px
W, H = 1600, 900                # playfield on screen
LO, HI_X, HI_Y = 50 * SCALE, W - 50 * SCALE, H - 50 * SCALE   # the game clamps the ship 50 game px from edges
ACC, VMAX, DRAG = 1.5, 7.5, 0.005    # per 60 Hz game frame, game px
BULLET_V = 15 * 60 * SCALE      # our laser, screen px/s
ENEMY_V = -3 * 60 * SCALE       # enemies drift left
R_SHIP, R_ENEMY, R_BULLET, R_BOSS = 35 * SCALE, 35 * SCALE, 5 * SCALE, 100 * SCALE
PLAY = (800, 625)
RESPAWN = (100 * SCALE, 300 * SCALE)
HOME_X = 190
# the boss: one red sprite part far wider than any ship (its wing is ~168 px, a ship ~50, two
# touching ships ~104), seen on BOSS_SEEN turns in a row; then tracked by position
BOSS_W, BOSS_CELLS, BOSS_SEEN, BOSS_R = 140, 60, 3, 170
POWERUP_TURNS = 5               # a yellow pickup sits still; explosions flash and fade
STANDOFF = float(os.environ.get("AC_STANDOFF", 0.05))
STANDOFF_PX = float(os.environ.get("AC_STANDOFF_PX", 200))
HOME_W = float(os.environ.get("AC_HOME_W", 0.001))
BOSS_GAP = 650                  # how far left of the boss to sit while fighting it
DT = 1 / 60
TURN = 0.2
DEBUG = os.environ.get("AC_DEBUG")    # a directory: dump frames and a trace
CELL = 4                        # cells of 4x4 half-res px = 8 screen px

DIRS = {(0, 0): [], (0, -1): ["w"], (0, 1): ["s"], (-1, 0): ["a"], (1, 0): ["d"],
        (-1, -1): ["w", "a"], (1, -1): ["w", "d"], (-1, 1): ["s", "a"], (1, 1): ["s", "d"]}


def _decode(jpeg):
    img = Image.open(io.BytesIO(jpeg))
    img.draft("RGB", (800, 500))                  # DCT-scaled decode at half size
    a = np.asarray(img.convert("RGB"), dtype=np.int16)
    if a.shape[1] != 800:
        a = np.asarray(img.convert("RGB").resize((800, 500)), dtype=np.int16)
    return a[:450]                                 # the playfield


def _components(mask, min_cells=1, merge=1):
    """Connected blobs on a CELL grid: list of (x, y, cells, w, h) in screen px."""
    h, w = mask.shape
    g = mask[: h - h % CELL, : w - w % CELL].reshape(h // CELL, CELL, w // CELL, CELL).sum((1, 3)) >= 2
    ys, xs = np.nonzero(g)
    occupied = set(zip(ys.tolist(), xs.tolist()))
    blobs = []
    while occupied:
        start = occupied.pop()
        stack, cells = [start], [start]
        while stack:
            cy, cx = stack.pop()
            for dy in range(-merge, merge + 1):
                for dx in range(-merge, merge + 1):
                    n = (cy + dy, cx + dx)
                    if n in occupied:
                        occupied.remove(n)
                        stack.append(n)
                        cells.append(n)
        if len(cells) >= min_cells:
            cy = np.array([c[0] for c in cells])
            cx = np.array([c[1] for c in cells])
            k = 2 * CELL                             # cell -> screen px
            blobs.append(((cx.mean() + 0.5) * k, (cy.mean() + 0.5) * k, len(cells),
                          (cx.max() - cx.min() + 1) * k, (cy.max() - cy.min() + 1) * k))
    return blobs


def _merge(blobs, within):
    """Join blobs closer than `within` (a ship's red wings come out as two blobs)."""
    blobs = [list(b) for b in blobs]
    merged = True
    while merged:
        merged = False
        for i in range(len(blobs)):
            for j in range(i + 1, len(blobs)):
                a, b = blobs[i], blobs[j]
                if math.hypot(a[0] - b[0], a[1] - b[1]) < within:
                    n = a[2] + b[2]
                    x0 = min(a[0] - a[3] / 2, b[0] - b[3] / 2)
                    x1 = max(a[0] + a[3] / 2, b[0] + b[3] / 2)
                    y0 = min(a[1] - a[4] / 2, b[1] - b[4] / 2)
                    y1 = max(a[1] + a[4] / 2, b[1] + b[4] / 2)
                    blobs[i] = [(a[0] * a[2] + b[0] * b[2]) / n, (a[1] * a[2] + b[1] * b[2]) / n, n,
                                x1 - x0, y1 - y0]
                    del blobs[j]
                    merged = True
                    break
            if merged:
                break
    return [tuple(b) for b in blobs]


def _masks(a):
    R, G, B = a[..., 0], a[..., 1], a[..., 2]
    red = (R > 150) & (G < 100) & (B < 100) & (R - G > 100)
    blue = (B > 200) & (G > 140) & (R < 120)
    green = (G > 160) & (R < 150) & (B < 110) & (G - R > 50)
    return red, blue, green


def _boss_and_powerups(a, red):
    R, G, B = a[..., 0], a[..., 1], a[..., 2]
    dark = (R > 70) & (R < 160) & (G < 50) & (B < 55) & (R - G > 45)   # red ships tinted while hit
    reds = [b for b in _components(dark | red, 1, merge=1) if b[2] >= 3]
    yellow = (R > 220) & (G > 170) & (B < 70)
    return reds, [b for b in _components(yellow, 1, merge=1) if b[2] >= 5]


def _perceive(jpeg):
    a = _decode(jpeg)
    red, blue, green = _masks(a)
    life = bool(green[5:20, 3:23].sum() > 10)         # first life icon at (25, 25)
    green[:23, :280] = False                           # life icons
    enemies = _merge(_components(red, 2), 45)
    bullets = _components(blue, 1, merge=1)
    greens = _components(green, 1, merge=2)
    ships = [b for b in greens if b[2] >= 6]
    reds, powerups = _boss_and_powerups(a, red)
    return enemies, bullets, ships, life, reds, powerups


def _match(now, before, dt, lo, hi, default):
    """Velocity per blob in `now` from its nearest neighbour in `before`."""
    out = []
    for x, y, n, w, h in now:
        best, v = None, default
        for px, py, *_ in before:
            d = math.hypot(x - px, y - py)
            if lo <= d <= hi and (best is None or d < best):
                best, v = d, ((x - px) / dt, (y - py) / dt)
        out.append((x, y, v[0] if v else None, v[1] if v else None, max(w, h)))
    return out


def _sim(pos, vel, plan):
    """Ship positions every 1/60 s under `plan` [(direction, seconds), ...]; game physics in screen px."""
    x, y = pos[0] / SCALE, pos[1] / SCALE
    vx, vy = vel[0] / SCALE / 60, vel[1] / SCALE / 60
    out = []
    for (dx, dy), secs in plan:
        for _ in range(int(round(secs * 60))):
            ax, ay = ACC * dx, ACC * dy
            sp = math.hypot(vx, vy)
            if sp > 0:
                ax -= DRAG * sp * vx
                ay -= DRAG * sp * vy
            vx, vy = vx + ax, vy + ay
            sp = math.hypot(vx, vy)
            if sp > VMAX:
                vx, vy = vx * VMAX / sp, vy * VMAX / sp
            if vx * vx + vy * vy < 0.5:
                vx = vy = 0.0
            x = min(max(x + vx, 50), 1920 - 50)
            y = min(max(y + vy, 50), 1080 - 50)
            out.append((x * SCALE, y * SCALE, vx * SCALE * 60, vy * SCALE * 60))
    return out


class Solver:
    def __init__(self):
        self.pos = (W / 2, H / 2)
        self.vel = (0.0, 0.0)
        self.cmd = (0, 0)
        self.no_life = 0
        self.turn = 0
        self.lost = 0
        self.home_x, self.powerups = HOME_X, []
        self.boss_hist = []
        self.boss_seen = 0                  # consecutive turns showing the boss's wide sprite
        self.boss_last = None               # where the boss was last seen, once confirmed
        self.boss_missing = 0
        self.yellow_hist = []               # yellow blobs of recent turns

    def step(self, obs, tools):
        self.turn += 1
        enemies, bullets, ships, life, reds, powerups = _perceive(obs.image)
        self.now = obs.elapsed_s
        if not life:
            self.no_life += 1
            if self.no_life >= 2 and self.turn % 3 == 0:       # the menu: Play again
                self.pos, self.vel, self.cmd = (W / 2, H / 2), (0.0, 0.0), (0, 0)
                self.boss_seen, self.boss_last, self.boss_hist = 0, None, []
                return Action("click", {"x": PLAY[0], "y": PLAY[1]})
            return Action("skip", {})
        self.no_life = 0

        # where the ship is now: the model's prediction, corrected by what we see
        near = [b for b in ships if math.hypot(b[0] - self.pos[0], b[1] - self.pos[1]) < 120]
        if self.lost <= 6 and near:                            # the biggest green blob near where we should be
            ship = max(near, key=lambda b: b[2])
        else:
            ship = max((b for b in ships if b[2] >= 12), key=lambda b: b[2], default=None)
        if ship is not None:
            sx, sy = ship[0], ship[1]
            px, py = self.pos
            if math.hypot(sx - px, sy - py) > 150:              # respawned or lost track
                self.vel = (0.0, 0.0)
            self.pos = (sx, sy)
            self.lost = 0
        else:
            self.lost += 1
            if self.lost > 6:                                   # dead for a while: assume the respawn point
                self.pos, self.vel = RESPAWN, (0.0, 0.0)

        # threat velocities from earlier frames of this turn
        frames = obs.frames or []
        if len(frames) >= 2:
            a = _decode(frames[-2][1])
            red_b, blue_b, _ = _masks(a)
            bullets_v = _match(bullets, _components(blue_b, 1, merge=1), 0.05, 10, 70, None)
        else:
            bullets_v = [(x, y, None, None, max(w, h)) for x, y, n, w, h in bullets]
        bullets_v = [b if b[2] is not None else self._aimed(b) for b in bullets_v]
        if len(frames) >= 4:
            a = _decode(frames[0][1])
            red_b, _, _ = _masks(a)
            enemies_v = _match(enemies, _merge(_components(red_b, 2), 45), 0.15, 3, 60, (ENEMY_V, 0.0))
        else:
            enemies_v = [(x, y, ENEMY_V, 0.0, max(w, h)) for x, y, n, w, h in enemies]

        boss = self._find_boss(reds)
        if boss is not None:
            enemies_v = [e for e in enemies_v if math.hypot(e[0] - boss[0], e[1] - boss[1]) > BOSS_R]
            self.boss_hist = [h for h in self.boss_hist if obs.elapsed_s - h[0] < 12] + [(obs.elapsed_s, boss[0], boss[1])]
            bx, by, bvx, bvy = self._boss_predict(obs.elapsed_s)
            enemies_v.append((bx, by, bvx, bvy, 200))
        elif self.boss_last is None:
            self.boss_hist = []
        self.home_x = HOME_X if boss is None else min(max(HOME_X, boss[0] - BOSS_GAP), W / 2)
        self.powerups = self._still(powerups)
        cmd = self._choose(enemies_v, bullets_v)
        # the committed command plays for the coming turn; advance the model by it
        traj = _sim(self.pos, self.vel, [(self.cmd, TURN)])
        self.cmd = cmd
        self.pos, self.vel = (traj[-1][0], traj[-1][1]), (traj[-1][2], traj[-1][3])

        aim = self._aim(enemies_v, (traj[-1][0], traj[-1][1]))
        keys = DIRS[cmd]
        if DEBUG:
            if self.turn % (1 if os.environ.get("AC_DEBUG_ALL") else 5) == 0:
                open(f"{DEBUG}/{self.turn:05d}.jpg", "wb").write(obs.image)
            print(f"t={obs.elapsed_s:.1f} ship={ship and (int(ship[0]), int(ship[1]))} e={len(enemies)} "
                  f"b={len(bullets)} cmd={cmd} aim={int(aim[0]), int(aim[1])}", flush=True)
        return Action("sequence", {"steps": [{"keys": keys, "buttons": ["left"],
                                              "x": int(aim[0]), "y": int(aim[1]), "duration_ms": 0}]})

    def _find_boss(self, reds):
        """The boss's centre, from its look: a red part wider than any ship, on BOSS_SEEN turns
        running; once confirmed, all red near where it was (its two wings, or one tinted body)."""
        wide = [b for b in reds if b[3] >= BOSS_W and b[2] >= BOSS_CELLS]
        self.boss_seen = self.boss_seen + 1 if wide else 0
        if self.boss_last is None:
            if self.boss_seen < BOSS_SEEN:
                return None
            self.boss_last = max(wide, key=lambda b: b[2])[:2]
        near = [b for b in reds if math.hypot(b[0] - self.boss_last[0], b[1] - self.boss_last[1]) < BOSS_R]
        if not near:
            self.boss_missing += 1
            if self.boss_missing > 10:                       # destroyed (or gone): stop tracking
                self.boss_last, self.boss_hist = None, []
            return None
        self.boss_missing = 0
        n = sum(b[2] for b in near)
        boss = (sum(b[0] * b[2] for b in near) / n, sum(b[1] * b[2] for b in near) / n, n, 200, 200)
        self.boss_last = boss[:2]
        return boss

    def _still(self, yellows):
        """Yellow blobs that have sat in the same place for POWERUP_TURNS turns: pickups."""
        self.yellow_hist = (self.yellow_hist + [yellows])[-POWERUP_TURNS:]
        if len(self.yellow_hist) < POWERUP_TURNS:
            return []
        return [p for p in yellows
                if all(any(math.hypot(p[0] - q[0], p[1] - q[1]) < 12 for q in past) for past in self.yellow_hist)]

    def _boss_predict(self, now):
        """Boss position and velocity now: x drifts as measured, y bobs on c + a sin(wt) + b cos(wt)."""
        hist = self.boss_hist
        x = hist[-1][1]
        recent = [h for h in hist if now - h[0] < 1.5]
        vx = 0.0
        if len(recent) >= 4 and recent[-1][0] > recent[0][0]:
            vx = (recent[-1][1] - recent[0][1]) / (recent[-1][0] - recent[0][0])
            vx = min(max(vx, 2 * ENEMY_V), 0.0) if abs(vx) > 30 else 0.0
        if len(hist) < 8:
            return x, hist[-1][2], vx, 0.0
        t = np.array([h[0] for h in hist])
        y = np.array([h[2] for h in hist])
        best = None
        for w in (0.54, 0.57, 0.6, 0.63, 0.66):
            A = np.stack([np.ones_like(t), np.sin(w * t), np.cos(w * t)], 1)
            coef, *_ = np.linalg.lstsq(A, y, rcond=None)
            res = float(((A @ coef - y) ** 2).sum())
            if best is None or res < best[0]:
                best = (res, w, coef)
        _, w, (c, a, b) = best
        py = c + a * math.sin(w * now) + b * math.cos(w * now)
        vy = w * (a * math.cos(w * now) - b * math.sin(w * now))
        return x, py, vx, vy

    def _aimed(self, b):
        """An unmatched enemy laser: assume it was fired at where we are."""
        x, y, _, _, size = b
        dx, dy = self.pos[0] - x, self.pos[1] - y
        n = math.hypot(dx, dy) or 1.0
        return (x, y, dx / n * BULLET_V, dy / n * BULLET_V, size)

    def _aim(self, enemies, me):
        best, target = None, None
        for x, y, vx, vy, size in enemies:
            # where it will be when our reply lands
            x, y = x + vx * TURN, y + vy * TURN
            if x < me[0] - 40 or x > W + 20:
                continue
            d = math.hypot(x - me[0], y - me[1])
            if best is None or d < best:
                best, target = d, (x, y, vx, vy)
        if target is None:
            return (min(me[0] + 600, W - 50), me[1])
        x, y, vx, vy = target
        t = 0.0
        if self.boss_hist and len(self.boss_hist) >= 8 and best > 300 and abs(x - self.boss_hist[-1][1]) < 120:
            for _ in range(4):                               # the boss: follow its fitted bobbing
                tx, ty, _, _ = self._boss_predict(self.now + TURN + t)
                t = math.hypot(tx - me[0], ty - me[1]) / BULLET_V
            tx, ty, _, _ = self._boss_predict(self.now + TURN + t)
        else:
            for _ in range(3):                               # intercept by fixed-point iteration
                t = math.hypot(x + vx * t - me[0], y + vy * t - me[1]) / BULLET_V
            tx, ty = x + vx * t, y + vy * t
        # the crosshair is clamped 50 game px from the edges; aim along the same ray
        dx, dy = tx - me[0], ty - me[1]
        n = math.hypot(dx, dy) or 1.0
        for r in (n, 300, 200, 120):
            ax, ay = me[0] + dx / n * r, me[1] + dy / n * r
            if LO <= ax <= HI_X and LO <= ay <= HI_Y:
                return (ax, ay)
        return (min(max(tx, LO), HI_X), min(max(ty, LO), HI_Y))

    def _choose(self, enemies, bullets):
        threats = []
        for x, y, vx, vy, size in bullets:
            threats.append((x, y, vx, vy, R_BULLET + R_SHIP, 6.0, 25.0, 0.0))
        for x, y, vx, vy, size in enemies:
            r = R_BOSS if size > 120 else R_ENEMY
            threats.append((x, y, vx, vy, r + R_SHIP, 10.0, 60.0, 0.0 if size > 120 else 1.0))
        best, choice = None, self.cmd
        for d in DIRS:
            costs = []
            for tail in ((d, 0.6), ((0, 0), 0.6)):
                traj = _sim(self.pos, self.vel, [(self.cmd, TURN), (d, TURN), tail])
                costs.append(self._cost(traj, threats))
            cost = min(costs)
            x, y = traj[11][0], traj[11][1]
            if self.powerups:
                px, py = min(self.powerups, key=lambda p: math.hypot(p[0] - x, p[1] - y))[:2]
                cost += 0.002 * math.hypot(px - x, py - y)
            else:
                cost += HOME_W * (abs(x - self.home_x) + 0.25 * abs(y - H / 2))
            if d != self.cmd:
                cost += 0.01
            if best is None or cost < best:
                best, choice = cost, d
        return choice

    @staticmethod
    def _cost(traj, threats):
        cost = 0.0
        for i in range(2, len(traj), 3):
            t = (i + 1) * DT
            x, y = traj[i][0], traj[i][1]
            w = 1.0 / (1.0 + 2.0 * t)
            edge = min(x - LO, HI_X - x, y - LO, HI_Y - y)
            if edge < 80:
                cost += 0.02 * w * (80 - edge) / 80
            far = i % 12 == 11                       # every 0.2 s: keep shooters at a distance
            for tx, ty, vx, vy, r, m0, mt, ship in threats:
                d = math.hypot(tx + vx * t - x, ty + vy * t - y) - r
                if far and ship:
                    cost += STANDOFF * w * math.exp(-max(d, 0.0) / STANDOFF_PX)
                d -= m0 + mt * t
                if d < 40:
                    cost += w * math.exp(-max(d, 0.0) / 12.0) * (3.0 if d < 0 else 1.0)
        return cost

```


## [Output] solvers/blarglike.py  (16036 bytes)

```
"""Blarglike: parse the 30x20 grid from pixels, plan a battery-aware tour of flowers and
batteries, then take the exit.

The game canvas (1024x704, 32 px tiles, map offset 32,32) is scaled to fit the
viewport height and centred. A move animates in 2 frames and presses every 2
frames all register, so each decision sends up to MAX_MOVES moves as one timed
program and skips until it has played out; the frame after it shows the settled
grid. Every move (a wall bump too) costs 1 battery, so battery, not time, limits
the run. Flowers ("enemies" in the code) step randomly after every player move;
walking into one collects it. The battery is read from the HUD; at 0, R restarts.
"""
from __future__ import annotations

import io
from collections import deque

import numpy as np
from PIL import Image

from gga.protocol import Action

COLS, ROWS = 30, 20
MAX_MOVES = 8
BATTERY_MAX = 50
BATTERY_GAIN = 5            # recharge per battery (a flower gives twice that)
FLOWER_GAIN = 10
RESERVE = 20                # battery to carry into the next floor
CHASE = 2                   # extra moves to expect when catching a wandering flower
PURSUIT = 6                 # from this distance on, chase a flower move by move (expectimax)
GLYPHS = {      # the HUD font at the 1600x1000 viewport: 10x16 cells, 1 bit per pixel, packed
    " ": "0000000000000000000000000000000000000000",
    "/": "0000000000000040300806010040200804010080",
    "0": "0000000000000001c0c823084210842108c32070",
    "1": "0000000000000001c0f00c0300c0300c0300c0fc",
    "2": "0000000000000001c0880300c020180c060301fc",
    "3": "0000000000000001e088030080c01803004430f0",
    "4": "0000000000000000603816058260987f0180603c",
    "5": "0000000000000003e080200803e08c01004031f0",
    "6": "0000000000000000f060300803e0cc2108433078",
    "7": "0000000000000003f00402008060100403008020",
    "8": "0000000000000001e08c2108c1c08c2108423078",
    "9": "0000000000000001c0882308c2307403008060e0",
    "|": "0000000000080200802008020080200802008020",
}
TEMPLATES = {ch: np.unpackbits(np.frombuffer(bytes.fromhex(h), np.uint8))[:160].reshape(16, 10).astype(bool)
             for ch, h in GLYPHS.items()}
KEYS = {(0, -1): "ArrowUp", (0, 1): "ArrowDown", (-1, 0): "ArrowLeft", (1, 0): "ArrowRight"}


class Grid:
    """Per-tile sample indices for the map rectangle found on screen."""

    def __init__(self, left, top, tile_w, tile_h, width, height):
        self.box = (left, top, tile_w, tile_h)
        k = np.linspace(0.12, 0.88, 12)
        xs = np.array([[left + (c + f) * tile_w for f in k] for c in range(COLS)])
        ys = np.array([[top + (r + f) * tile_h for f in k] for r in range(ROWS)])
        self.xi = np.clip(xs.round().astype(int), 0, width - 1)      # (COLS, 12)
        self.yi = np.clip(ys.round().astype(int), 0, height - 1)     # (ROWS, 12)

    @classmethod
    def find(cls, rgb):
        """The map's 30x20 tiles from the frame: the rectangle of navy/blue pixels (map
        floors and walls; the canvas around it is black, the HUD text white), or None."""
        h, w, _ = rgb.shape
        r, b = rgb[..., 0].astype(np.int16), rgb[..., 2].astype(np.int16)
        mask = (b > 40) & (r < 160)
        cols = np.nonzero(mask.mean(0) > 0.5)[0]
        rows = np.nonzero(mask.mean(1) > 0.5)[0]
        if len(cols) < COLS * 4 or len(rows) < ROWS * 4:
            return None
        x0, x1, y0, y1 = cols[0], cols[-1] + 1, rows[0], rows[-1] + 1
        tw, th = (x1 - x0) / COLS, (y1 - y0) / ROWS
        if not 0.85 < tw / th < 1.15:
            return None
        return cls(x0, y0, tw, th, w, h)

    def parse(self, rgb):
        t = rgb[self.yi[:, None, :, None], self.xi[None, :, None, :]]    # (ROWS, COLS, 12, 12, 3)
        t = t.reshape(ROWS, COLS, -1, 3).astype(np.int16)
        r, g, b = t[..., 0], t[..., 1], t[..., 2]
        n = t.shape[2]
        yel = ((r > 200) & (g > 180) & (b < 140)).sum(-1) / n
        red = (r > 180) & (g > 80) & (g < 170)
        nred = red.sum(-1) / n
        redb = np.where(red, b, 0).sum(-1) / np.maximum(red.sum(-1), 1)
        lite = ((b > 200) & (r > 130)).sum(-1) / n
        blue = (b > 130).sum(-1) / n
        grid = np.full((ROWS, COLS), ".")
        grid[blue > 0.3] = "#"
        grid[lite > 0.25] = "X"
        grid[(nred > 0.03) & (redb <= 100)] = "A"
        grid[(nred > 0.03) & (redb > 100)] = "E"
        player = None
        if yel.max() > 0.04:
            player = tuple(int(v) for v in np.unravel_index(yel.argmax(), yel.shape)[::-1])  # (x, y)
            grid[player[1], player[0]] = "@"
        return grid, player


def read_hud(gray, box):
    """The HUD's "Battery: 40 / 50" as (40, 50), or None when it cannot be read.

    The text is drawn at canvas (10, 10) in 7 px cells, one map tile left of and above the
    map (the map sits at canvas (32, 32)); the glyph templates fit the 1600x1000 viewport's
    scale only, so other scales read nothing (the solver then estimates its battery)."""
    left, top, tw, th = box
    s = tw / 32
    if abs(s - 1000 / 704) > 0.02:
        return None
    cx, cy = left - 32 * s, top - 32 * s          # the canvas origin, give or take a pixel
    best = None
    for dy in (-1, 0, 1):
        for dx in (-2, -1, 0, 1, 2):
            y0 = int(round(cy + 10 * s)) - 8 + dy
            text, total = "", 0
            for i in range(9, 17):
                x0 = int(round(cx + (10 + 7 * i) * s)) - 3 + dx
                cell = gray[max(y0, 0):y0 + 16, max(x0, 0):x0 + 10] > 110
                if cell.shape != (16, 10):
                    return None
                ch, err = min(((c, int((t != cell).sum())) for c, t in TEMPLATES.items()), key=lambda e: e[1])
                text, total = text + ch, total + err
            if best is None or total < best[0]:
                best = (total, text)
    total, text = best
    if total > 8 * 10:
        return None
    parts = text.split("/")
    if len(parts) < 2 or not parts[0].strip().isdigit():
        return None
    top_part = parts[1].strip().split(" ")[0]
    return int(parts[0].strip()), (int(top_part) if top_part.isdigit() and len(top_part) >= 2 else None)


def bfs(grid, start):
    """Distances and parents over non-wall tiles; the exit is a goal, never passed through."""
    dist = {start: 0}
    parent = {}
    q = deque([start])
    while q:
        x, y = q.popleft()
        if grid[y, x] == "X" and (x, y) != start:
            continue
        for dx, dy in KEYS:
            nx, ny = x + dx, y + dy
            if 0 <= nx < COLS and 0 <= ny < ROWS and grid[ny, nx] != "#" and (nx, ny) not in dist:
                dist[(nx, ny)] = dist[(x, y)] + 1
                parent[(nx, ny)] = (x, y)
                q.append((nx, ny))
    return dist, parent


def path_to(parent, start, goal):
    path = [goal]
    while path[-1] != start:
        path.append(parent[path[-1]])
    return path[::-1][1:]


def chase(grid, me, fl, depth=3):
    """The move that catches a wandering flower soonest in expectation.

    Expectimax over my move and the flower's reply: after each player move (a wall bump
    leaves the player in place) the flower steps uniformly to a free neighbouring floor
    tile, if it has one; moving into it catches it. Leaves are scored by the distance
    left, plus one when it is even (an even distance cannot close without a bump)."""
    dists = {}

    def d(a, b):
        if b not in dists:
            dists[b] = bfs(grid, b)[0]
        return dists[b].get(a, 99)

    def free(p, me):
        x, y = p
        return 0 <= x < COLS and 0 <= y < ROWS and grid[y, x] in ".@" and p != me

    def value(me, fl, depth):
        if depth == 0:
            h = d(me, fl)
            return h + (h % 2 == 0)
        best = None
        for dx, dy in KEYS:
            nxt = (me[0] + dx, me[1] + dy)
            if nxt == fl:
                return 1
            if not (0 <= nxt[0] < COLS and 0 <= nxt[1] < ROWS) or grid[nxt[1], nxt[0]] == "#":
                nxt = me
            elif grid[nxt[1], nxt[0]] == "X":
                continue
            moves = [(fl[0] + ex, fl[1] + ey) for ex, ey in KEYS if free((fl[0] + ex, fl[1] + ey), nxt)]
            v = 1 + sum(value(nxt, f, depth - 1) for f in moves or [fl]) / max(len(moves), 1)
            best = v if best is None else min(best, v)
        return best if best is not None else 99

    def score(k):
        dx, dy = k
        nxt = (me[0] + dx, me[1] + dy)
        if nxt == fl:
            return -1
        if not (0 <= nxt[0] < COLS and 0 <= nxt[1] < ROWS) or grid[nxt[1], nxt[0]] == "#":
            nxt = me
        elif grid[nxt[1], nxt[0]] == "X":
            return 999
        moves = [(fl[0] + ex, fl[1] + ey) for ex, ey in KEYS if free((fl[0] + ex, fl[1] + ey), nxt)]
        return sum(value(nxt, f, depth - 1) for f in moves or [fl]) / max(len(moves), 1)

    return min(KEYS, key=score)


class Solver:
    def __init__(self):
        self.grid = None
        self.candidate = None       # a map rectangle seen once, adopted when seen again
        self.turn = 0
        self.idle = 0               # consecutive settled observations without a move to make
        self.battery = None         # read from the HUD, else estimated from the moves made
        self.bmax = BATTERY_MAX
        self.gap = 1                # frames between key presses; widened if presses get dropped
        self.sent = None            # (start, expected end, whether the moves change position)
        self.stalls = 0

    def step(self, obs, tools):
        self.turn += 1
        if self.turn == 1:
            return Action("press_key", {"key": "Space"})
        if obs.program_left_s > 0.05:
            return Action("skip", {})
        img = Image.open(io.BytesIO(obs.image))
        rgb = np.asarray(img.convert("RGB"))
        if self.grid is None:
            found = Grid.find(rgb)
            if found and self.candidate and all(abs(a - b) <= 1 for a, b in zip(found.box, self.candidate.box)):
                self.grid = found
            self.candidate = found
            if self.grid is None:
                return self._idle(None)
        hud = read_hud(np.asarray(img.convert("L")), self.grid.box)
        if hud:
            self.battery = hud[0]
            self.bmax = hud[1] or self.bmax
        grid, player = self.grid.parse(rgb)
        self._check(player)
        if player is None or self.battery == 0 or (hud is None and self.stalls >= 3):
            return self._idle(hud)
        b = self.battery if self.battery is not None else self.bmax
        moves = self._plan(grid, player, b)
        if not moves:
            return self._idle(hud)
        self.idle = 0
        end, moved = player, False
        for dx, dy in moves:
            nxt = (end[0] + dx, end[1] + dy)
            if not (0 <= nxt[0] < COLS and 0 <= nxt[1] < ROWS) or grid[nxt[1], nxt[0]] in "#E":
                break               # a bump, or a flower: catching one leaves the player in place
            end, moved = nxt, True
        self.sent = (player, end, moved)
        if hud is None and self.battery is not None:
            self.battery = max(self.battery - len(moves), 0)
        steps = []
        for dx, dy in moves:
            steps.append({"keys": [KEYS[(dx, dy)]], "duration_frames": 1})
            steps.append({"keys": [], "duration_frames": self.gap})
        steps.append({"keys": [], "duration_frames": 0})
        return Action("sequence", {"steps": steps}, {"battery": b, "player": list(player), "gap": self.gap})

    def _check(self, player):
        """Compare where the last program should have left the player with where it is: still
        at the start means its presses were dropped (press slower) or the run is over."""
        if self.sent is None:
            return
        start, end, moved = self.sent
        self.sent = None
        if player == start and moved:
            self.stalls += 1
            if self.stalls >= 2:
                self.gap = min(self.gap + 1, 4)
        elif player is not None:
            self.stalls = 0

    def _idle(self, hud):
        """The title screen ("any key"), a finished run (R restarts it) or a transition."""
        self.idle += 1
        if self.idle % 5 == 1 and self.turn > 2:
            over = self.battery == 0 or self.stalls >= 3
            if over and self.idle > 1:
                self.stalls = 0
                self.battery = None
            return Action("press_key", {"key": "r" if over else "Space"})
        return Action("skip", {})

    def _plan(self, grid, player, b):
        dist, parent = bfs(grid, player)
        exits = [p for p in dist if grid[p[1], p[0]] == "X"]
        items = [p for p in dist if grid[p[1], p[0]] in "EA"]
        if not exits and not items:
            return []
        goal = self._tour(grid, player, b, dist, items, min(exits, key=dist.get) if exits else None)
        flower = grid[goal[1], goal[0]] == "E"
        if flower and dist[goal] <= PURSUIT:
            return [chase(grid, player, goal)]
        path = path_to(parent, player, goal)
        n = max(1, dist[goal] - 3) if flower else MAX_MOVES   # it wanders: close in, then step by step
        moves = []
        prev = player
        for p in path[:n]:
            moves.append((p[0] - prev[0], p[1] - prev[1]))
            prev = p
        return moves

    @staticmethod
    def _walls_near(grid, x, y):
        return sum(not (0 <= x + dx < COLS and 0 <= y + dy < ROWS) or grid[y + dy, x + dx] == "#"
                   for dx, dy in KEYS)

    def _tour(self, grid, player, b, dist, items, ex):
        """The first item of the best order to visit a subset of items and then the exit.

        Plans are ranked by (battery left at the exit capped at RESERVE, flowers taken, battery
        left): keep enough charge for the next floor, then take every flower that fits."""
        n = len(items)
        flower = [grid[p[1], p[0]] == "E" for p in items]
        # a flower at an even distance needs a wall bump first; a wandering one costs a few extra moves
        extra = [(1 + CHASE) if flower[i] and dist[p] % 2 == 0 else (CHASE if flower[i] else 0)
                 for i, p in enumerate(items)]
        from_item = [bfs(grid, p)[0] for p in items]
        big = 10 ** 6

        def d(a, j):                       # a: -1 for the player, else an item index
            src = dist if a < 0 else from_item[a]
            return src.get(items[j], big) + extra[j]

        def collect(h, k, j):              # battery after walking k moves into item j
            h -= k - 1
            if h <= 0:
                return None
            g = FLOWER_GAIN if flower[j] else BATTERY_GAIN
            return (self.bmax if h + g >= self.bmax else h + g + 1) - 1

        best = {}                          # (mask, last) -> battery
        frontier = {(0, -1): b}
        first = {(0, -1): None}
        plans = []
        while frontier:
            nxt = {}
            for (mask, last), h in frontier.items():
                end = (dist if last < 0 else from_item[last]).get(ex, big) if ex else big
                nf = sum(flower[i] for i in range(n) if mask >> i & 1)
                left = h - end
                if left >= 1:
                    plans.append(((min(left, RESERVE), nf, left), first[(mask, last)]))
                else:
                    plans.append(((left - big, nf, 0), first[(mask, last)]))
                for j in range(n):
                    if mask >> j & 1:
                        continue
                    h2 = collect(h, d(last, j), j)
                    if h2 is None:
                        continue
                    key = (mask | 1 << j, j)
                    if h2 > nxt.get(key, -1) and h2 > best.get(key, -1):
                        nxt[key] = best[key] = h2
                        first[key] = first[(mask, last)] if last >= 0 else j
            frontier = nxt
        _, j = max(plans, key=lambda e: e[0])
        if j is None:
            return ex if ex else min(items, key=dist.get)
        return items[j]

```


## [Output] solvers/cavebots.py  (19285 bytes)

```
"""Cavebots: seal the Core into a dug pocket behind a barricade so mutants can never reach it.

The game (quasilyte/cavebots-game, Ebitengine) scores how long the Core survives. Mutants path with
A* over the 32 px cave grid; buildings block their cell. So the Core digs a short pocket off a flat
("hard") cell next to the starting tunnel, walks to its far end, and a barricade built on the flat
cell cuts the pocket off. Attackers then stop at the reachable cell closest to the Core, which the
pocket keeps two cells away with rock in between (no melee reach, no line of fire).

Screen geometry (1600x900 viewport, 960x540 world camera, so 5/3 px per world px): the camera
centres on the spawn cell, so world x 768 is screen x 0 and the tunnel row is found from pixels.
The 4 iron that pays for the barricade lies next to the Core; the harvester bot that carries it is
always the first cell the game revealed below the tunnel, found by replaying the reveal order.
"""
from __future__ import annotations

import io
import os

import numpy as np
from PIL import Image

from gga.protocol import Action

SCALE = 5 / 3
CELL = 32 * SCALE                  # 53.33 screen px per cell
CAM_X = 768                        # world x at screen x 0 (spawn x 1248 - 480)
NEUTRAL = (1200, 150)              # a grass point: no tooltip, far from the edge-pan border
TUNNEL = list(range(39, 31, -1))   # the initial tunnel's cells, in the game's order

# mean cell colours (RGB) of each terrain kind as rendered
KINDS = {
    "hidden": (47, 52, 74), "base": (96, 104, 149), "weak": (83, 89, 123),
    "iron": (151, 146, 167), "unit": (87, 126, 94), "flat": (67, 55, 122),
    "rocky": (120, 83, 90), "mud": (40, 40, 71), "hard": (63, 57, 98), "hard": (63, 57, 98), "outer": (130, 125, 119), "grass": (2, 80, 2),
}
MOUNTAIN = {"hidden", "base", "weak", "iron", "unit", "flat", "rocky"}
SAFE_UNTIL = 48.0                  # battle seconds the Core may leave R: the first attack is ordered at 50 s or later,
                                   # and one sent while the Core is in the branch lodges mutants in the tunnel by the plug
LOG = os.environ.get("CAVEBOTS_LOG")
DUMP = os.environ.get("CAVEBOTS_DUMP")
DUMP = os.environ.get("CAVEBOTS_DUMP")


def cell_xy(cx, cy, ytop, r):
    """Screen centre of grid cell (cx, cy) given the tunnel row r's top screen y."""
    return int((cx * 32 + 16 - CAM_X) * SCALE), int(ytop + (cy - r + 0.5) * CELL)


class Solver:
    def __init__(self):
        self.t0 = None
        self.battle_since = None
        self.plan = None
        self.step_i = 0
        self.wait_until = 0.0
        self.last_try = -99.0
        self.seal_cell = None
        self.last_seal = -99.0
        self.confirm = 0
        self.stood = False
        self.presses = 0
        self.branch, self.dug_branch, self.burst_since, self.down, self.fled = None, 0, None, 0, False
        self.battles = 0
        self.scene = None

    # ---------- perception ----------
    def log(self, t, msg):
        if LOG:
            with open(LOG, "a") as f:
                f.write(f"{t:7.2f} {msg}\n")

    @staticmethod
    def detect_scene(im):
        grass = im[60:780:60, 1000:1580:60].reshape(-1, 3)
        if (np.mean((grass[:, 1] > 60) & (grass[:, 0] < 40)) > 0.5):
            return "battle"
        def cyan(y0, y1):
            band = im[y0:y1, 600:1000].reshape(-1, 3)
            return np.mean((band[:, 2] > 150) & (band[:, 0] < 150))
        if cyan(250, 300) > 0.01:
            return "results"
        if cyan(110, 170) > 0.01:
            return "menu"
        if cyan(70, 125) > 0.01:
            return "settings"
        return "other"

    def cell_mean(self, im, cx, cy):
        x, y = cell_xy(cx, cy, self.ytop, self.r)
        return im[y - 15:y + 15, x - 15:x + 15].reshape(-1, 3).mean(0)

    def classify(self, im, cx, cy):
        c = self.cell_mean(im, cx, cy)
        return min(KINDS, key=lambda k: float(np.sum((c - np.array(KINDS[k])) ** 2)))

    def find_tunnel(self, im):
        """Top screen y of the tunnel row: the gap in the beige outer column (cell x 39)."""
        x = int((39 * 32 + 16 - CAM_X) * SCALE)
        col = im[:800, x - 10:x + 10].mean(1)
        beige = (np.abs(col - np.array(KINDS["outer"])).sum(1) < 60)
        gap = np.where(~beige)[0]
        if len(gap) < 30:
            return None
        # the gap is one cell tall; its centre is the row centre
        runs = np.split(gap, np.where(np.diff(gap) > 1)[0] + 1)
        run = max(runs, key=len)
        centre = (run[0] + run[-1]) / 2
        return centre - CELL / 2

    # ---------- planning ----------
    def infer_harvester(self, kinds, r):
        """Replay the game's reveal order (randIterate over the tunnel) to find the seq-0 cell.
        Fixed loot: seq 0 harvester, 3 flat, 6 iron, 8 patrol, 11 generator bot."""
        need = {0: "unit", 3: "flat", 6: "iron", 8: "unit", 11: "unit"}
        found = set()
        for start in range(8):
            for inc in (True, False):
                seen, order, i = set(), [], start
                for _ in range(8):
                    x = TUNNEL[i]
                    for c in ((x + 1, r), (x, r + 1), (x - 1, r), (x, r - 1)):
                        if c in kinds and c not in seen:
                            seen.add(c)
                            order.append(c)
                    i = (i + 1) % 8 if inc else (i - 1) % 8
                if all(s < len(order) and kinds[order[s]] == k for s, k in need.items()):
                    found.add((order[0], order[6]))
        return found

    def make_plan(self, im):
        r = self.r
        kinds = {}
        for x in range(32, 39):
            for dy in (-1, 1):
                kinds[(x, r + dy)] = self.classify(im, x, r + dy)
        kinds[(31, r)] = self.classify(im, 31, r)
        found = self.infer_harvester(kinds, r)
        if len(found) == 1:
            (h, _), = found
            harv = {h}
            options = [{h}, set()]
        else:
            harv = {c for c, k in kinds.items() if k == "unit" and c[1] != r}
            options = [harv, set()]
        flats = [c for c, k in kinds.items() if k == "flat"]
        best = None
        # the harvester carries the barricade's iron; a plan without it only if none fits with it
        for hs in options:
            for f in flats:
                plan = self.plan_pocket(f, hs, kinds)
                if plan and (best is None or plan[0] < best[0]):
                    best = plan
            if best:
                break
        self.log(0, f"r={r} kinds={kinds} harv={harv} flats={flats} best={best}")
        if best is None:
            return None
        cost, steps, f = best
        return steps

    def plan_pocket(self, f, harv, kinds):
        """BFS a pocket from flat cell f through rock to a resting cell P for the Core.

        Attack orders aim at the Core's position, 40% of the time offset by up to 64 px (2 cells).
        The A* then stops at the reachable cell nearest that target, so for every target within
        2 cells of P the nearest reachable cells must sit 2+ cells from both P and the plug f."""
        r = self.r
        if any(max(abs(h[0] - f[0]), abs(h[1] - f[1])) <= 1 for h in harv):
            return None
        open_ = {(x, r) for x in range(32, 40)} | set(harv)

        def reachable(c):
            return c in open_ or c[0] >= 40

        def ok_cell(c):
            x, y = c
            if not (1 <= x <= 38 and r - 8 <= y <= r + 8) or c == f or reachable(c):
                return False
            return not any(reachable((x + dx, y + dy)) for dx, dy in ((1, 0), (-1, 0), (0, 1), (0, -1)))

        def cheb(a, b):
            return max(abs(a[0] - b[0]), abs(a[1] - b[1]))

        cands = [(x, y) for x in range(28, 44) for y in range(r - 11, r + 12) if reachable((x, y))]

        def nearest(p):
            d = min(abs(x - p[0]) + abs(y - p[1]) for x, y in cands)
            return [c for c in cands if abs(c[0] - p[0]) + abs(c[1] - p[1]) == d]

        # cells mutants reach from the forest without passing next to the plug
        clear = {c for c in cands if c[0] >= 40}
        todo = list(clear)
        while todo:
            x, y = todo.pop()
            for n in ((x + 1, y), (x - 1, y), (x, y + 1), (x, y - 1)):
                if n in open_ and n not in clear and cheb(n, f) >= 2:
                    clear.add(n)
                    todo.append(n)

        def safe(p):
            if any(cheb(n, p) < 2 for n in nearest(p)):
                return False
            for dx in range(-2, 3):
                for dy in range(-2, 3):
                    if any(n not in clear for n in nearest((p[0] + dx, p[1] + dy))):
                        return False
            return True

        start = [c for c in ((f[0] + 1, f[1]), (f[0] - 1, f[1]), (f[0], f[1] + 1), (f[0], f[1] - 1))
                 if ok_cell(c)]
        prev = {c: None for c in start}
        frontier = list(start)
        best = None
        while frontier and best is None:
            nxt = []
            for c in frontier:
                if safe(c):
                    path = []
                    p = c
                    while p is not None:
                        path.append(p)
                        p = prev[p]
                    path.reverse()
                    if len(path) >= 2 and (best is None or len(path) < len(best)):
                        best = path
                for dx, dy in ((1, 0), (-1, 0), (0, 1), (0, -1)):
                    n = (c[0] + dx, c[1] + dy)
                    if n not in prev and ok_cell(n):
                        prev[n] = c
                        nxt.append(n)
            frontier = nxt
        if best is None:
            return None
        path = best
        steps = [("dig", h) for h in sorted(harv, key=lambda h: (kinds.get(h) != "unit", abs(h[0] - 36)))]
        steps += [("dig", f), ("dig", path[0]), ("dig", path[1]), ("seal", f)]
        steps += [("dig", c) for c in path[2:]] + [("move", path[-1])]
        return len(harv) + 1 + len(path), steps, f

    # ---------- acting ----------
    def click(self, x, y, button="left"):
        nx, ny = NEUTRAL
        return Action("sequence", {"steps": [
            {"x": x, "y": y, "duration_frames": 1},
            {"x": x, "y": y, "buttons": [button], "duration_frames": 2},
            {"x": x, "y": y, "duration_frames": 1},
            {"x": nx, "y": ny, "duration_frames": 0},
        ]})

    def press_at(self, x, y, key):
        nx, ny = NEUTRAL
        return Action("sequence", {"steps": [
            {"x": x, "y": y, "duration_frames": 2},
            {"x": x, "y": y, "keys": [key], "duration_frames": 2},
            {"x": x, "y": y, "duration_frames": 1},
            {"x": nx, "y": ny, "duration_frames": 0},
        ]})

    def walled(self, im, c):
        """A barricade's bright outline covers ~40% of its cell; a bare flat cell has none."""
        x, y = cell_xy(c[0], c[1], self.ytop, self.r)
        a = im[y - 18:y + 18, x - 18:x + 18].reshape(-1, 3).astype(int)
        return float(np.mean(a.sum(1) > 350)) > 0.25

    def branch_cells(self):
        """A 1-wide serpentine off the Core's resting cell R = (38, row): along R's row, then rows 2 and
        4 cells toward the tunnel, between columns 26 and 36, cut at the first cell that would touch
        open ground other than its predecessor or come within 2 cells of anything mutants reach."""
        kind, rest = self.plan[-1]
        if kind != "move" or rest[0] != 38:
            return []
        r, y0 = self.r, rest[1]
        s = 1 if y0 > r else -1                 # the pocket's side of the tunnel
        rows = [y0, y0 - 2 * s, y0 - 4 * s]
        cells = [(37, y0)]
        for i, y in enumerate(rows):
            xs = range(36, 25, -1) if i % 2 == 0 else range(26, 37)
            cells += [(x, y) for x in xs]
            if i + 1 < len(rows):
                cells.append((cells[-1][0], y - s))
        digs = {c for k, c in self.plan if k == "dig"}
        open_ = {(x, r) for x in range(32, 40)} | digs
        reach = {(x, r) for x in range(32, 40)} | {c for c in digs if abs(c[1] - r) <= 1 and c != self.seal_cell}
        out, prev = [], rest
        for c in cells:
            nbrs = [(c[0] + dx, c[1] + dy) for dx, dy in ((1, 0), (-1, 0), (0, 1), (0, -1))]
            x, y = cell_xy(c[0], c[1], self.ytop, r)
            if (c in open_ or not (40 <= y <= 770 and x >= 40)
                    or any(n in open_ and n != prev for n in nbrs)
                    or min(max(abs(c[0] - q[0]), abs(c[1] - q[1])) for q in reach) < 2
                    or max(abs(c[0] - self.seal_cell[0]), abs(c[1] - self.seal_cell[1])) < 2):
                break
            out.append(c)
            open_.add(c)
            prev = c
        return out

    def extend(self, im, t):
        """After sealing, until SAFE_UNTIL: dig a retreat branch while energy lasts, then return to R
        (attacks aim where the Core is, and R's nearest reachable cell is the grass). When the plug
        falls, run to the branch's far end: mutants must then walk the whole branch."""
        if self.branch is None:
            self.branch = self.branch_cells()
            self.dug_branch = 0
            self.log(t, f"branch {len(self.branch)} cells: {self.branch[:3]}...")
        if not self.branch:
            return Action("skip", {})
        rest = self.plan[-1][1]
        walled = self.walled(im, self.seal_cell)
        self.down = 0 if walled else self.down + 1
        if self.stood and self.down >= 10 and self.dug_branch and not self.fled:
            self.fled = True
            end = self.branch[self.dug_branch - 1]
            self.log(t, f"plug down: fleeing to {end}")
            self.burst_since, self.last_try, self.confirm = t, t, 0
            x, y = cell_xy(end[0], end[1], self.ytop, self.r)
            return self.click(x, y, "right")
        # after fleeing, keep digging the branch ahead of the mutants with the energy saved all game
        early = t - self.battle_since < SAFE_UNTIL or self.fled
        if self.burst_since is None:
            if early and self.dug_branch < len(self.branch):
                self.burst_since, self.last_try, self.confirm = t, -99.0, 0
            return Action("skip", {})
        if self.dug_branch >= len(self.branch):
            return Action("skip", {})
        c = self.branch[self.dug_branch]
        k = self.classify(im, *c)
        self.confirm = self.confirm + 1 if k not in MOUNTAIN and t - self.last_seal > 2.0 else 0
        if self.confirm >= 3:
            self.confirm = 0
            self.dug_branch += 1
            self.log(t, f"branch dug {c} -> {k} ({self.dug_branch}/{len(self.branch)})")
            self.last_try = -99.0
            if self.dug_branch < len(self.branch):
                return Action("skip", {})
        elif early and (self.last_try < 0 or t - self.last_try < 4.0 or self.fled):
            if self.last_try < 0 or (self.fled and t - self.last_try > 3.0):
                self.last_try = t
                x, y = cell_xy(c[0], c[1], self.ytop, self.r)
                return self.click(x, y)
            return Action("skip", {})
        if self.fled:
            return Action("skip", {})
        # out of energy (no dig within 4 s) or branch done: back to R
        self.burst_since = None
        x, y = cell_xy(rest[0], rest[1], self.ytop, self.r)
        return self.click(x, y, "right")

    def step(self, obs, tools):
        t = obs.elapsed_s
        im = np.asarray(Image.open(io.BytesIO(obs.image)).convert("RGB"))
        scene = self.detect_scene(im)
        if DUMP and int(t * 5) % 10 == 0:
            Image.fromarray(im).save(f"{DUMP}/t{t:06.1f}.jpg")
        if scene != self.scene:
            self.log(t, f"scene {scene}")
            self.scene = scene
        if scene != "battle":
            self.battle_since = None
            if t < self.wait_until:
                return Action("skip", {})
            self.wait_until = t + 1.0
            if scene == "results":
                return self.click(800, 595)
            if scene == "menu":
                return self.click(800, 335)
            if scene == "settings":
                return self.click(800, 770)
            return Action("skip", {})

        if self.battle_since is None:
            self.battle_since = t
            self.plan, self.step_i, self.seal_cell, self.last_seal = None, 0, None, -99.0
            self.stood, self.presses = False, 0
            self.branch, self.dug_branch, self.burst_since, self.down, self.fled = None, 0, None, 0, False
            self.battles += 1
            self.log(t, f"battle {self.battles} starts")
        if t - self.battle_since < 0.6:
            return Action("skip", {})
        if self.plan is None:
            ytop = self.find_tunnel(im)
            if ytop is None:
                return Action("skip", {})
            self.ytop = ytop
            self.r = 0
            self.plan = self.make_plan(im) or []
            self.log(t, f"plan {self.plan}")
        # once sealing starts, keep pressing W on the plug: refused without iron, a no-op once
        # built, a rebuild if mutants break it
        if self.seal_cell and self.walled(im, self.seal_cell):
            self.stood = True
        elif self.seal_cell and t - self.last_seal > 2.5 and not self.fled:
            self.last_seal = t
            sx, sy = cell_xy(self.seal_cell[0], self.seal_cell[1], self.ytop, self.r)
            # once the barricade (W: 3 iron) has stood and fallen, iron is short: alternate with a
            # generator (Q: 1 iron + 6 stone), a weaker plug but one the leftover iron still buys
            self.presses += 1
            key = "q" if self.stood and self.presses % 2 == 0 else "w"
            return self.press_at(sx, sy, key)
        if self.step_i >= len(self.plan):
            return self.extend(im, t)

        kind, c = self.plan[self.step_i]
        if kind == "seal":
            self.seal_cell = c
            self.log(t, f"sealing {c}")
            self.step_i += 1
            return self.step(obs, tools)
        x, y = cell_xy(c[0], c[1], self.ytop, self.r)
        if kind == "dig":
            k = self.classify(im, *c)
            # the "not enough iron" text that a refused build floats over the pocket can pass
            # for an open cell: trust only 3 frames in a row, clear of recent build presses
            self.confirm = self.confirm + 1 if k not in MOUNTAIN and t - self.last_seal > 2.0 else 0
            if self.confirm >= 3:
                self.confirm = 0
                self.log(t, f"dug {c} -> {k}")
                self.step_i += 1
                self.last_try = -99
                return self.step(obs, tools) if self.step_i < len(self.plan) else Action("skip", {})
            if t - self.last_try > 2.0:
                self.last_try = t
                return self.click(x, y)
            return Action("skip", {})
        if kind == "move":
            if self.last_try < 0:
                self.last_try = t
                return self.click(x, y, "right")
            if t - self.last_try > 2.0:
                self.step_i += 1
                self.last_try = -99
            return Action("skip", {})
        return Action("skip", {})

```


## [Output] solvers/dispatch.py  (2630 bytes)

```
"""Plays the sample games with their scripted solvers and every other game with `fallback`."""
from __future__ import annotations

import importlib

from gga.protocol import Action, Observation, ToolSpec

SOLVERS = {
    "asteroid_capitalist": "solvers.asteroid_capitalist",
    "blarglike": "solvers.blarglike",
    "cavebots": "solvers.cavebots",
    "off_line": "solvers.off_line",
}
# The sample games' briefs (games.json description), in case an observation lacks game_id
BRIEFS = {
    "asteroid_capitalist": "Fly home through a lawless solar system",
    "blarglike": "Traverse a turn-based dungeon, gathering nutrients",
    "cavebots": "Dig out from your Core's tunnel",
    "off_line": "Stay on the green line to preserve health",
}
RESTARTS = ("reload", "relaunch")


def game_of(obs: Observation) -> str | None:
    """The sample game this observation is from, or None for any other game."""
    game_id = obs.info.get("game_id")
    if game_id in SOLVERS:
        return game_id
    description = obs.info.get("description") or ""
    return next((g for g, brief in BRIEFS.items() if description.startswith(brief)), None)


class Agent:
    def __init__(self, fallback=None) -> None:
        # fallback: an agent with step(obs, tools) for unknown games (one instance plays all of
        # them); None plays solvers.generic
        self.fallback = fallback
        self.last_elapsed = float("inf")
        self.solver = None

    def _new_solver(self, obs: Observation):
        name = SOLVERS.get(game_of(obs))
        if name is None:
            return self.fallback or importlib.import_module("solvers.generic").Solver()
        try:
            return importlib.import_module(name).Solver()
        except Exception as e:  # a broken solver must not cost the game
            print(f"solver {name} failed to load: {e!r}", flush=True)
            return self.fallback or importlib.import_module("solvers.generic").Solver()

    def step(self, obs: Observation, tools: list[ToolSpec]) -> Action:
        restarted = any(d.get("code") in RESTARTS for d in (obs.last_action or {}).get("dropped", []))
        new_game = (self.solver is None or obs.elapsed_s < self.last_elapsed
                    or (obs.elapsed_s == self.last_elapsed and not obs.last_action))
        if new_game or (restarted and self.solver is not self.fallback):
            self.solver = self._new_solver(obs)
        self.last_elapsed = obs.elapsed_s
        try:
            return self.solver.step(obs, tools)
        except Exception as e:
            print(f"solver step failed: {e!r}", flush=True)
            return Action("skip", {})

```


## [Output] solvers/generic.py  (633 bytes)

```
"""Fallback for unseen games: the starter template's opener, then hold right."""
from gga.protocol import Action

OPENING = ("Space", "Enter", "click")


class Solver:
    def __init__(self):
        self.turn = 0

    def step(self, obs, tools):
        self.turn += 1
        if self.turn <= len(OPENING):
            opener = OPENING[self.turn - 1]
            if opener == "click":
                return Action("click", {"x": obs.info["width"] // 2, "y": obs.info["height"] // 2})
            return Action("press_key", {"key": opener})
        return Action("sequence", {"steps": [{"keys": ["ArrowRight"], "duration_ms": 0}]})

```


## [Output] solvers/off_line.py  (18312 bytes)

```
"""Off Line: stay on the line, dodge orange squares, collect blue ones.

Rules from the game's source: a 512x512 canvas, a 32 px player moving 4 px a
game tick per held arrow, a 5 px line, squares falling speed px a tick
(truncated to whole px) with speed = 4 * 1.0001**ticks since the attempt
began. When and where is perceived, not assumed: the canvas and the line from
the pixels, the attempt's start from where the Space press landed
(last_action), game ticks per frame from the player's measured step, and the
delay until a reply lands from last_action. The speed rule predicts the
squares' fall and is checked every turn against their fall measured between
obs.frames: after consistent disagreement it is re-anchored (its tick count
inverted from the measured speed), or replaced by the measurement if nothing
fits. Each decision detects the squares and the player, then plans the next
frames by dynamic programming over a lattice of player positions one step
apart, scoring health lost (squares: 1 a tick, off the line: 0.2 a tick),
score lost off the line and health gained from blue squares.
"""
from __future__ import annotations

import io
from collections import deque

import numpy as np
from PIL import Image

from gga.protocol import Action

W = 512                   # canvas px
PLAYER = 32
PLAYER_TICK = 4           # player px per tick per held arrow
LINE_HW = 2.5             # the line's half-width
SPEED0, GROWTH = 4.0, 1.0001   # squares' speed at an attempt's start and its growth a tick
MISMATCHES = 3            # consecutive disagreements before the speed rule is re-anchored
NAVAJO = (255, 222, 173)  # the canvas background
HORIZON = 24              # planned frames after that
REACH = 16                # lattice half-width in steps
# the controller keeps one axis: the last arrow pressed zeroes the other, so no diagonals
ACTIONS = [(0, 0), (-1, 0), (1, 0), (0, -1), (0, 1)]
KEYS = {(-1, 0): ["ArrowLeft"], (1, 0): ["ArrowRight"], (0, -1): ["ArrowUp"], (0, 1): ["ArrowDown"], (0, 0): []}


def components(mask: np.ndarray) -> list[tuple[int, int, int, int]]:
    """Bounding boxes (x0, y0, x1, y1), exclusive ends, of 4-connected blobs."""
    h, w = mask.shape
    seen = np.zeros_like(mask, dtype=bool)
    boxes = []
    for y, x in zip(*np.nonzero(mask)):
        if seen[y, x]:
            continue
        seen[y, x] = True
        q = deque([(y, x)])
        x0 = x1 = x
        y0 = y1 = y
        while q:
            cy, cx = q.popleft()
            x0, x1, y0, y1 = min(x0, cx), max(x1, cx), min(y0, cy), max(y1, cy)
            for ny, nx in ((cy + 1, cx), (cy - 1, cx), (cy, cx + 1), (cy, cx - 1)):
                if 0 <= ny < h and 0 <= nx < w and mask[ny, nx] and not seen[ny, nx]:
                    seen[ny, nx] = True
                    q.append((ny, nx))
        boxes.append((x0, y0, x1 + 1, y1 + 1))
    return boxes


def decode(jpeg: bytes) -> np.ndarray:
    return np.asarray(Image.open(io.BytesIO(jpeg)).convert("RGB"), dtype=np.int16)


def orange_boxes(c: np.ndarray) -> list[tuple[int, int, int, int]]:
    """Orange squares in a W x W canvas crop, canvas px."""
    s = c[::2, ::2]
    r2, g2, b2 = s[..., 0], s[..., 1], s[..., 2]
    orange = (r2 > 200) & (g2 > 125) & (g2 < 205) & (b2 < 100)
    return [(2 * x0, 2 * y0, 2 * x1, 2 * y1) for x0, y0, x1, y1 in components(orange)
            if (x1 - x0) >= 6]                    # particles are at most 8 px


class Solver:
    def __init__(self):
        self.start_frame = None      # episode frame the current attempt began
        self.space_frame = -999      # when Space was last sent
        self.plan = {}               # episode frame -> (dx, dy) the running program holds
        self.player = None           # last seen (x, y), canvas coords
        self.ticks = 3.0             # game ticks per frame; measured from the player's step
        self.steps_seen = []         # measured player px per frame per held arrow
        self.gap = 4                 # frames until a reply lands; measured from last_action
        self.sent_frame = None       # observation frame of the last sequence sent
        self.prev = None             # (frame, x, y) of the player at the last observation
        self.space_land = None       # frame the last Space press landed
        self.tick0 = 0.0             # the speed rule's ticks at start_frame (re-anchoring moves it)
        self.mismatch = 0            # consecutive turns the rule disagreed with the measurement
        self.anchors = 0             # re-anchorings this attempt
        self.measured = None         # the squares' measured fall per frame, smoothed
        self.rule_ok = True          # False: the rule does not fit this build; use the measurement
        self.canvas = None           # (x0, y0, size) of the canvas in the image
        self.line_cx = 256.0

    @property
    def step_px(self):
        return PLAYER_TICK * self.ticks

    def find_canvas(self, img):
        nav = ((np.abs(img[..., 0] - NAVAJO[0]) < 14) & (np.abs(img[..., 1] - NAVAJO[1]) < 14)
               & (np.abs(img[..., 2] - NAVAJO[2]) < 18))
        cols, rows = np.nonzero(nav.any(axis=0))[0], np.nonzero(nav.any(axis=1))[0]
        if len(cols) < 64 or len(rows) < 64:
            return self.canvas
        return int(cols[0]), int(rows[0]), int(max(cols[-1] + 1 - cols[0], rows[-1] + 1 - rows[0]))

    def crop(self, img):
        """The canvas, resampled to W x W canvas px (nearest pixel) if it is drawn scaled."""
        x0, y0, size = self.canvas
        c = img[y0:y0 + W, x0:x0 + W]
        if abs(size - W) <= 2 and c.shape[:2] == (W, W):
            return c
        idx = (np.arange(W) * size / W).astype(int)
        return img[np.clip(y0 + idx, 0, img.shape[0] - 1)][:, np.clip(x0 + idx, 0, img.shape[1] - 1)]

    # -- perception ---------------------------------------------------------------
    def perceive(self, img):
        c = self.crop(img)
        green = (c[..., 1] > 170) & (c[..., 0] > 110) & (c[..., 0] < 200) & (c[..., 2] < 110)
        slate = (c[..., 2] > 170) & (c[..., 0] < 140) & (c[..., 1] < 120)
        line_cols = (green | slate).mean(axis=0)     # the line runs the canvas's full height
        hits = np.nonzero(line_cols > 0.5)[0]
        playing = len(hits) > 0
        if playing:
            self.line_cx = float(hits.mean() + 0.5)
        s = c[::2, ::2]
        r2, g2, b2 = s[..., 0], s[..., 1], s[..., 2]
        blue = (b2 > 190) & (r2 < 110) & (g2 > 100) & (g2 < 190)
        slatep = (b2 > 170) & (r2 > 70) & (r2 < 140) & (g2 > 60) & (g2 < 120)
        black = (r2 < 70) & (g2 < 70) & (b2 < 70)
        obstacles = orange_boxes(c)
        body = blue | slatep | black
        lc = int(self.line_cx) // 2
        body[:, lc - 2:lc + 2] = False                   # the line, which can be slateblue
        body[:32, :100] = False                          # the score text
        boxes = components(body)
        player = None
        big = [bx for bx in boxes if (bx[3] - bx[1]) >= 11]
        # merge the player's halves split by the line columns
        if big:
            merged = []
            for bx in sorted(big):
                if merged and bx[0] - merged[-1][2] <= 6 and bx[1] < merged[-1][3] and bx[3] > merged[-1][1]:
                    m = merged[-1]
                    merged[-1] = (min(m[0], bx[0]), min(m[1], bx[1]), max(m[2], bx[2]), max(m[3], bx[3]))
                else:
                    merged.append(bx)
            cands = [m for m in merged if 12 <= m[2] - m[0] <= 22 and 12 <= m[3] - m[1] <= 22]
            if cands:
                if self.player is not None:
                    px, py = self.player
                    m = min(cands, key=lambda m: abs(m[0] + m[2] - 16 - px) + abs(m[1] + m[3] - 16 - py))
                else:
                    m = max(cands, key=lambda m: m[3])
                cx, cy = (m[0] + m[2]), (m[1] + m[3])          # centre in canvas px (2x)
                player = (cx - 16.0, cy - 16.0)
                inner_rows = (blue | slatep)[m[1]:m[3], m[0]:m[2]].any(axis=1).sum() * 2
                self.health = float(min(32, inner_rows))
        potions = []
        for x0, y0, x1, y1 in components(blue):
            w_, h_ = x1 - x0, y1 - y0
            if 6 <= w_ <= 10 and h_ <= 10 and not (y0 < 30 and x0 < 100):
                bx = (2 * x0, 2 * y0, 2 * x1, 2 * y1)
                if player is None or not (bx[0] >= player[0] - 4 and bx[2] <= player[0] + 36
                                          and bx[1] >= player[1] - 4 and bx[3] <= player[1] + 36):
                    potions.append(bx)
        return playing, player, obstacles, potions

    # -- measuring ----------------------------------------------------------------
    def measure_fall(self, obs, obstacles):
        """The squares' fall per frame: the same squares (same columns) in the oldest of obs.frames."""
        fps = obs.info.get("fps", 20)
        if len(obs.frames) < 2 or not obstacles:
            return None
        (t0, jpeg), t1 = obs.frames[0], obs.frames[-1][0]
        dt = (t1 - t0) * fps
        if dt < 0.5:
            return None
        before = orange_boxes(self.crop(decode(jpeg)))
        shifts = []
        for a in obstacles:
            best = None
            for b in before:
                if abs(a[0] - b[0]) > 2 or abs(a[2] - b[2]) > 2:
                    continue
                if a[3] < W - 2 and b[3] < W - 2:
                    d = a[3] - b[3]                     # bottoms are whole unless leaving
                elif a[1] > 0 and b[1] > 0:
                    d = a[1] - b[1]                     # tops are whole unless entering
                else:
                    continue
                if d >= -1 and (best is None or d < best):
                    best = d
            if best is not None:
                shifts.append(best)
        if not shifts:
            return None
        return max(0.0, float(np.median(shifts))) / dt

    def learn(self, obs, f, player):
        """The landing delay of our last reply, and ticks per frame from the player's step."""
        la = obs.last_action or {}
        if self.sent_frame is not None and la.get("tool") == "sequence" and la.get("ok") and la.get("frame") is not None:
            self.gap = max(1, int(la["frame"]) - self.sent_frame)
        if player is not None and self.prev is not None:
            pf, ppx, ppy = self.prev
            held = [self.plan.get(k, (0, 0)) for k in range(pf, f)]
            nx, ny = sum(m[0] for m in held), sum(m[1] for m in held)
            hi = W - PLAYER
            # only one-way moves of at least 2 frames along one axis, away from the walls
            xs, ys = [m[0] for m in held if m[0]], [m[1] for m in held if m[1]]
            if abs(nx) >= 2 and not ys and abs(nx) == len(xs) and 2 < player[0] < hi - 2 and 2 < ppx < hi - 2:
                self.steps_seen.append((player[0] - ppx) / nx)
            if abs(ny) >= 2 and not xs and abs(ny) == len(ys) and 2 < player[1] < hi - 2 and 2 < ppy < hi - 2:
                self.steps_seen.append((player[1] - ppy) / ny)
            self.steps_seen = [s_ for s_ in self.steps_seen if 1.0 <= s_ <= 80.0][-21:]
            if len(self.steps_seen) >= 5:
                t = float(np.median(self.steps_seen)) / PLAYER_TICK
                self.ticks = float(round(t)) if abs(t - round(t)) < 0.25 and round(t) >= 1 else t
        self.prev = (f, player[0], player[1]) if player is not None else None

    def speed_at(self, frame):
        """The rule's squares' speed (px a tick, before truncation) at an episode frame."""
        return SPEED0 * GROWTH ** (self.tick0 + max(0, frame - (self.start_frame or frame)) * self.ticks)

    def check_rule(self, f, fall):
        """Compare the measured fall with the rule's truncated speed; re-anchor the rule's
        tick count after consistent disagreement, or give it up if nothing fits."""
        per_tick = fall / self.ticks
        self.mismatch = self.mismatch + 1 if abs(per_tick - int(self.speed_at(f))) > 0.5 else 0
        if self.mismatch < MISMATCHES:
            return
        self.mismatch, self.anchors = 0, self.anchors + 1
        k = round(per_tick)
        if per_tick < SPEED0 - 0.5 or self.anchors > 4:
            self.rule_ok = False
            return
        # a whole-px speed is truncated: it has just reached k; otherwise invert it as it is
        target = k if abs(per_tick - k) < 0.3 else per_tick
        ticks = np.log(max(target, SPEED0) / SPEED0) / np.log(GROWTH)
        self.tick0 = ticks - max(0, f - self.start_frame) * self.ticks

    # -- acting -------------------------------------------------------------------
    def step(self, obs, tools):
        f = obs.frame if obs.frame is not None else round(obs.elapsed_s * obs.info.get("fps", 20))
        img = decode(obs.image)
        self.canvas = self.find_canvas(img)
        if self.canvas is None:
            return Action("skip", {})
        playing, player, obstacles, potions = self.perceive(img)
        la = obs.last_action or {}
        if la.get("tool") == "press_key" and la.get("ok") and la.get("frame") is not None:
            self.space_land = int(la["frame"])
        if not playing:
            self.start_frame = None
            self.plan = {}
            self.player = self.prev = self.sent_frame = None
            if f - self.space_frame >= 2 * obs.info.get("grid_frames", 4):
                self.space_frame = f
                return Action("press_key", {"key": "Space"})
            return Action("skip", {})
        if self.start_frame is None:            # a new attempt: it began where Space landed
            known = self.space_land is not None and self.space_land <= f
            self.start_frame = self.space_land if known else f
            self.tick0, self.mismatch, self.anchors, self.rule_ok = 0.0, 0, 0, True
        self.learn(obs, f, player)
        fall = self.measure_fall(obs, obstacles)
        if fall is not None:
            self.measured = fall if self.measured is None else 0.5 * self.measured + 0.5 * fall
            self.check_rule(f, fall)
        if player is None:
            player = self.player if self.player is not None else (W / 2 - PLAYER / 2, W - 2 * PLAYER)
        # the running program moves the player until our reply lands
        hi = W - PLAYER
        px, py = player
        for k in range(f, f + self.gap):
            dx, dy = self.plan.get(k, (0, 0))
            px = min(hi, max(0.0, px + dx * self.step_px))
            py = min(hi, max(0.0, py + dy * self.step_px))
        self.player = player
        health = getattr(self, "health", 32.0)
        moves = self.solve(f + self.gap, px, py, obstacles, potions, health)
        self.plan.update({f + self.gap + i: m for i, m in enumerate(moves)})
        self.sent_frame = f
        for k in [k for k in self.plan if k < f - 64]:
            del self.plan[k]
        steps, i = [], 0
        while i < len(moves):
            j = i
            while j < len(moves) and moves[j] == moves[i]:
                j += 1
            steps.append({"keys": KEYS[moves[i]], "duration_frames": j - i})
            i = j
        steps.append({"keys": [], "duration_frames": 0})
        return Action("sequence", {"steps": steps})

    def solve(self, f0, px, py, obstacles, potions, health):
        n = 2 * REACH + 1
        STEP, TICKS, GAP, hi = self.step_px, self.ticks, self.gap, W - PLAYER
        offs = (np.arange(n) - REACH) * STEP
        X = np.clip(px + offs[None, :], 0, hi) * np.ones((n, 1))      # [iy, ix]
        Y = np.clip(py + offs[:, None], 0, hi) * np.ones((1, n))
        valid = ((px + offs[None, :] > -STEP) & (px + offs[None, :] < hi + STEP)
                 & (py + offs[:, None] > -STEP) & (py + offs[:, None] < hi + STEP))
        wh = 32.0 / max(health, 3.0)       # health matters more as it runs low
        # frames seen so far: the image is frame f0 - GAP
        costs = []
        fall = 0.0
        rate = (self.speed_at if self.rule_ok or self.measured is None
                else lambda frame: self.measured / TICKS)   # px a tick
        speed0 = rate(f0 - GAP)
        for k in range(GAP):
            fall += speed0 * TICKS
        for t in range(HORIZON):
            sp = rate(f0 + t)
            fall += sp * TICKS
            cost = np.zeros((n, n))
            pcx, pcy = X + 16, Y + 16
            off = np.abs(pcx - self.line_cx) >= PLAYER / 2 + LINE_HW
            cost += off * (0.2 * TICKS * wh + 1.0)
            for x0, y0, x1, y1 in obstacles:
                hw, hh = (x1 - x0) / 2, max(y1 - y0, 16) / 2
                ocx = (x0 + x1) / 2
                ocy = (y1 - hh) + fall                     # bottom edge is reliable when entering
                hit = (np.abs(pcx - ocx) < 16 + hw + 2) & (np.abs(pcy - ocy) < 16 + hh + 2)
                cost += hit * (1.0 * TICKS * wh * 1.5)
            for x0, y0, x1, y1 in potions:
                ocx, ocy = (x0 + x1) / 2, (y1 - 8) + fall
                got = (np.abs(pcx - ocx) < 24) & (np.abs(pcy - ocy) < 24)
                cost -= got * min(8.0, 32.0 - health) * wh * 0.5 / 3   # spread over ~3 frames of contact
            cost += np.maximum(0, hi * 0.75 - Y) * 0.01              # stay low: see what comes
            cost[~valid] = 1e6
            costs.append(cost)
        # backward DP over the lattice; a move shifts the lattice index by (dy, dx)
        V = np.zeros((n, n))
        best = []
        for t in range(HORIZON - 1, -1, -1):
            cands = []
            for dx, dy in ACTIONS:
                sh = np.full((n, n), 1e7)
                ys = slice(max(0, -dy), n - max(0, dy))
                yd = slice(max(0, dy), n - max(0, -dy))
                xs = slice(max(0, -dx), n - max(0, dx))
                xd = slice(max(0, dx), n - max(0, -dx))
                sh[ys, xs] = (costs[t] + V)[yd, xd]
                cands.append(sh + 0.01 * (dx != 0 or dy != 0))
            cands = np.stack(cands)
            best.append(cands.argmin(axis=0))
            V = cands.min(axis=0)
        best.reverse()
        iy = ix = REACH
        moves = []
        for t in range(HORIZON):
            a = ACTIONS[best[t][iy, ix]]
            moves.append(a)
            ix = min(n - 1, max(0, ix + a[0]))
            iy = min(n - 1, max(0, iy + a[1]))
        return moves

```


## [Output] solvers/__pycache__/__init__.cpython-313.pyc  (224 bytes)

```
�

    4�kT   �                   �   � S r g)zMScripted solvers for the GGA sample games, and the dispatcher that picks one.N)�__doc__� �    �#/kaggle/working/solvers/__init__.py�<module>r      s   �� Sr   
```


## [Output] solvers/__pycache__/dispatch.cpython-313.pyc  (4534 bytes)

```
�

    4�kF
  �                  �n   � S r SSKJr  SSKrSSKJrJrJr  SSSSS	.rS
SSS
S	.r	Sr
SS jr " S S5      rg)zXPlays the sample games with their scripted solvers and every other game with `fallback`.�    )�annotationsN)�Action�Observation�ToolSpeczsolvers.asteroid_capitalistzsolvers.blarglikezsolvers.cavebotszsolvers.off_line)�asteroid_capitalist�	blarglike�cavebots�off_linez'Fly home through a lawless solar systemz2Traverse a turn-based dungeon, gathering nutrientszDig out from your Core's tunnelz)Stay on the green line to preserve health)�reload�relaunchc                ��   ^� U R                   R                  S5      nU[        ;   a  U$ U R                   R                  S5      =(       d    Sm[        U4S j[        R                  5        5       S5      $ )zEThe sample game this observation is from, or None for any other game.�game_id�description� c              3  �\   >#   � U  H!  u  pTR                  U5      (       d  M  Uv �  M#     g 7f�N)�
startswith)�.0�g�briefr   s      ��#/kaggle/working/solvers/dispatch.py�	<genexpr>�game_of.<locals>.<genexpr>   s"   �� � �S�>�x�q�[�5K�5K�E�5R���>�s   �,�	,N)�info�get�SOLVERS�next�BRIEFS�items)�obsr   r   s     @r   �game_ofr!      sS   �� ��h�h�l�l�9�%�G��'�����(�(�,�,�}�-�3��K��S�6�<�<�>�S�UY�Z�Z�    c                  �6   � \ rS rSrSSS jjrS	S jrS
S jrSrg)�Agent�!   Nc                �>   � Xl         [        S5      U l        S U l        g )N�inf)�fallback�float�last_elapsed�solver)�selfr(   s     r   �__init__�Agent.__init__"   s   � � !�
�!�%�L�����r"   c                �  � [         R                  [        U5      5      nUc7  U R                  =(       d$    [        R
                  " S5      R
                  5       $  [        R
                  " U5      R
                  5       $ ! [         aR  n[        SU SU< 3SS9  U R                  =(       d$    [        R
                  " S5      R
                  5       s S nA$ S nAff = f)Nzsolvers.genericzsolver z failed to load: T��flush)	r   r   r!   r(   �	importlib�
import_module�Solver�	Exception�print)r,   r    �name�es       r   �_new_solver�Agent._new_solver)   s�   � ��{�{�7�3�<�(���<��=�=�W�I�$;�$;�<M�$N�$U�$U�$W�W�	X��*�*�4�0�7�7�9�9��� 	X��G�D�6�!2�1�%�8��E��=�=�W�I�$;�$;�<M�$N�$U�$U�$W�W��	X�s   �#A> �>
C�AC�C�Cc                �n  � [        S UR                  =(       d    0 R                  S/ 5       5       5      nU R                  S L =(       dQ    UR                  U R
                  :  =(       d1    UR                  U R
                  :H  =(       a    UR                  (       + nU(       d   U(       a/  U R                  U R                  La  U R                  U5      U l        UR                  U l         U R                  R                  X5      $ ! [         a$  n[        SU< 3SS9  [        S0 5      s S nA$ S nAff = f)Nc              3  �P   #   � U  H  oR                  S 5      [        ;   v �  M     g7f)�codeN)r   �RESTARTS)r   �ds     r   r   �Agent.step.<locals>.<genexpr>4   s   � � �f�;e�a���f�
��1�;e�s   �$&�droppedzsolver step failed: Tr0   �skip)�any�last_actionr   r+   �	elapsed_sr*   r(   r9   �stepr5   r6   r   )r,   r    �tools�	restarted�new_gamer8   s         r   rF   �
Agent.step3   s�   � ��f�C�O�O�<Q�r�;V�;V�W`�bd�;e�f�f�	��K�K�4�'� T�3�=�=�4�;L�;L�+L� T��
�
��):�):�:�R�3�?�?�?R� 	��	�d�k�k����&F��*�*�3�/�D�K��M�M���	&��;�;�#�#�C�/�/��� 	&��(���.�d�;��&�"�%�%��	&�s   �+D �
D4�D/�)D4�/D4)r(   r*   r+   r   )�return�None)r    r   )r    r   rG   zlist[ToolSpec]rK   r   )�__name__�
__module__�__qualname__�__firstlineno__r-   r9   rF   �__static_attributes__� r"   r   r$   r$   !   s   � ��X�&r"   r$   )r    r   rK   z
str | None)
�__doc__�
__future__r   r2   �gga.protocolr   r   r   r   r   r>   r!   r$   rR   r"   r   �<module>rV      sV   �� ^� "� � 6� 6� 9�$�"�"�	�� E�E�1�;�	
�� "��[�&� &r"   
```


## [Output] solvers/__pycache__/off_line.cpython-313.pyc  (27437 bytes)

```
�

    4�k�G  �                  ��   � S r SSKJr  SSKrSSKJr  SSKrSSKJ	r	  SSK
Jr  SrSr
S	rS
rSu  rrSrS
rSrSr/ SQrS/S/S/S// S.rSS jrSS jrSS jr " S S5      rg)aJ  Off Line: stay on the line, dodge orange squares, collect blue ones.

Rules from the game's source: a 512x512 canvas, a 32 px player moving 4 px a
game tick per held arrow, a 5 px line, squares falling speed px a tick
(truncated to whole px) with speed = 4 * 1.0001**ticks since the attempt
began. When and where is perceived, not assumed: the canvas and the line from
the pixels, the attempt's start from where the Space press landed
(last_action), game ticks per frame from the player's measured step, and the
delay until a reply lands from last_action. The speed rule predicts the
squares' fall and is checked every turn against their fall measured between
obs.frames: after consistent disagreement it is re-anchored (its tick count
inverted from the measured speed), or replaced by the measurement if nothing
fits. Each decision detects the squares and the player, then plans the next
frames by dynamic programming over a lattice of player positions one step
apart, scoring health lost (squares: 1 a tick, off the line: 0.2 a tick),
score lost off the line and health gained from blue squares.
�    )�annotationsN)�deque)�Image)�Actioni   �    �   g      @)g      @gq���h �?�   )��   ��   �   �   �   )�r   r   ������r   ��   r   �r   r   �r   r   �	ArrowLeft�
ArrowRight�ArrowUp�	ArrowDown)r   r   r   r   r   c                �  � U R                   u  p[        R                  " U [        S9n/ n[	        [        R
                  " U 5      6  GH  u  pVX5U4   (       a  M  SX5U4'   [
        XV4/5      nU=p�U=p�U(       a�  UR                  5       u  p�[        X�5      [        X�5      [        X�5      [        X�5      4u  p�p�US-   U
4US-
  U
4X�S-   4X�S-
  44 H]  u  p�SUs=::  a  U:  d  M  O  M  SUs=::  a  U:  d  M'  O  M+  XU4   (       d  M8  X>U4   (       a  ME  SX>U4'   UR                  X�45        M_     U(       a  M�  UR                  X�U	S-   US-   45        GM     U$ )zFBounding boxes (x0, y0, x1, y1), exclusive ends, of 4-connected blobs.��dtypeTr   r   )�shape�np�
zeros_like�bool�zip�nonzeror   �popleft�min�max�append)�mask�h�w�seen�boxes�y�x�q�x0�x1�y0�y1�cy�cx�ny�nxs                   �#/kaggle/working/solvers/off_line.py�
componentsr8   *   sD  � ��:�:�D�A�
�=�=��T�*�D��E��R�Z�Z��%�&����1��:�����T�
��A�6�(�O����������Y�Y�[�F�B� ��[�#�b�+�s�2�{�C��K�O�N�B�B���F�B�<�"�q�&�"����F�|�b�q�&�\�R�����;�Q�;�;�1��;�Q�;�;�4�B��<�<��QS�V���#'�D�R��L��H�H�b�X�&� S� �a� 	���b�b�1�f�b�1�f�-�.� '� �L�    c                �   � [         R                  " [        R                  " [        R
                  " U 5      5      R
                  S5      [         R                  S9$ )N�RGBr   )r   �asarrayr   �open�io�BytesIO�convert�int16)�jpegs    r7   �decoderC   A   s4   � �
�:�:�e�j�j����D�!1�2�:�:�5�A����R�Rr9   c                ��   � U SSS2SSS24   nUS   US   US   pCnUS:�  US:�  -  US:  -  US	:  -  n[        U5       VVVV	s/ s H"  u  pgp�X�-
  S
:�  d  M  SU-  SU-  SU-  SU	-  4PM$     sn	nnn$ s  sn	nnnf )z1Orange squares in a W x W canvas crop, canvas px.N�   �.r   �.r   �.rE   ��   �}   ��   �d   �   )r8   )
�c�s�r2�g2�b2�oranger/   r1   r0   r2   s
             r7   �orange_boxesrT   E   s�   � �	�#�A�#�s��s�(��A��6��A�f�I�q��y�B�B��3�h�2��8�
$��S��
1�R�#�X�
>�F�CM�f�CU� �CU������A�~� 
-�Q��V�Q��V�Q��V�Q��V�,�CU� � �� s   �A2
�A2
c                  �`   � \ rS rSrS r\S 5       rS rS rS r	S r
S rS	 rS
 r
S rS rS
rg)�Solver�N   c                ��   � S U l         SU l        0 U l        S U l        SU l        / U l        SU l        S U l        S U l        S U l	        SU l
        SU l        SU l        S U l
        SU l        S U l        SU l        g )Ni����      @r   �        r   Tg      p@)�start_frame�space_frame�plan�player�ticks�
steps_seen�gap�
sent_frame�prev�
space_land�tick0�mismatch�anchors�measured�rule_ok�canvas�line_cx��selfs    r7   �__init__�Solver.__init__O   s{   � ���������	������
������������	������
���
������
���������r9   c                �(   � [         U R                  -  $ �N)�PLAYER_TICKr_   rl   s    r7   �step_px�Solver.step_pxb   s   � ��T�Z�Z�'�'r9   c           
     �d  � [         R                  " US   [        S   -
  5      S:  [         R                  " US   [        S   -
  5      S:  -  [         R                  " US   [        S   -
  5      S:  -  n[         R                  " UR	                  SS	95      S   [         R                  " UR	                  SS	95      S   pC[        U5      S
:  d  [        U5      S
:  a  U R                  $ [        US   5      [        US   5      [        [        US   S-   US   -
  US   S-   US   -
  5      5      4$ )NrF   r   �   rG   r   rH   rE   �   ��axis�@   r   )	r   �abs�NAVAJOr"   �any�lenrj   �intr%   )rm   �img�nav�cols�rowss        r7   �find_canvas�Solver.find_canvasf   s  � ����s�6�{�V�A�Y�.�/�"�4�����F��f�UV�i�@W�9X�[]�9]�^��&�&��V��v�a�y�0�1�B�6�8���Z�Z����Q���0��3�R�Z�Z����Q���5P�QR�5S�d��t�9�r�>�S��Y��^��;�;���4��7�|�S��a��\�3�s�4��8�a�<�$�q�'�3I�4�PR�8�VW�<�Z^�_`�Za�Ka�/b�+c�c�cr9   c                ��  � U R                   u  p#nXU[        -   2X"[        -   24   n[        U[        -
  5      S::  a  UR                  SS [        [        4:X  a  U$ [        R
                  " [        5      U-  [        -  R
                  [        5      nU[        R                  " X6-   SUR                  S   S-
  5         SS2[        R                  " X&-   SUR                  S   S-
  5      4   $ )zOThe canvas, resampled to W x W canvas px (nearest pixel) if it is drawn scaled.rE   Nr   r   )	rj   �Wr{   r   r   �arange�astyper   �clip)rm   r�   r/   r1   �sizerN   �idxs          r7   �crop�Solver.cropn   s�   � ��{�{�����2��6�	�2�1�f�9�$�%���t�a�x�=�A��!�'�'�"�1�+�!�Q��"7��H��y�y��|�d�"�Q�&�.�.�s�3���2�7�7�2�8�Q��	�	�!��q�(8�9�:�1�b�g�g�b�h�PQ�SV�S\�S\�]^�S_�bc�Sc�>d�;d�e�er9   c           	     ��  ^#^$� U R                  U5      nUS   S:�  US   S:�  -  US   S:  -  US   S:  -  nUS   S:�  US   S:  -  US   S:  -  nX4-  R                  S	S
9n[        R                  " US:�  5      S	   n[	        U5      S	:�  nU(       a!  [        UR                  5       S-   5      U l        US S S2S S S24   nUS   US   US   p�n	US
:�  U	S:  -  U
S:�  -  U
S
:  -  nUS:�  U	S:�  -  U	S:  -  U
S:�  -  U
S:  -  n
U	S:  U
S:  -  US:  -  n[        U5      nX�-  U-  n[        U R                  5      S-  nSUS S 2US-
  US-   24'   SUS S2S S24'   [        U5      nS nU Vs/ s H  nUS   US   -
  S:�  d  M  UPM     nnU(       Ga�  / n[        U5       H�  nU(       a�  US	   US   S   -
  S::  an  US   US   S   :  a_  US   US   S   :�  aP  US   n[        US	   US	   5      [        US   US   5      [        US   US   5      [        US   US   5      4US'   M�  UR                  U5        M�     U Vs/ s H=  nSUS   US	   -
  s=::  a  S::  d  M  O  M  SUS   US   -
  s=::  a  S::  d  M7  O  M;  UPM?     nnU(       a�  U R                  b  U R                  u  m#m$[        UU#U$4S jS9nO[        US S9nUS	   US   -   US   US   -   nnUS-
  US-
  4nX�-  US   US   2US	   US   24   R                  SS
9R!                  5       S-  n[        [        SU5      5      U l        / n[        U5       H�  u  nnnn UU-
  U U-
  n"n!SU!s=::  a  S::  d  M!  O  M%  U"S::  d  M-  US:  a  US:  a  M;  SU-  SU-  SU-  SU -  4nUb>  US	   US	   S -
  :�  a/  US   US	   S!-   ::  a   US   US   S -
  :�  a  US   US   S!-   ::  a  M�  UR                  U5        M�     UUUU4$ s  snf s  snf )"NrG   �   rF   �n   rI   rH   �   �x   r   rx   �      �?rE   �   rL   �F   �<   Fr   r	   r   �   r   rM   �   �   c                �n   >� [        U S   U S   -   S-
  T-
  5      [        U S   U S   -   S-
  T-
  5      -   $ )Nr   rE   r   r   r	   )r{   )�m�px�pys    ��r7   �<lambda>�!Solver.perceive.<locals>.<lambda>�   sI   �� ��Q�q�T�A�a�D�[�2�5E��5J�1K�c�RS�TU�RV�YZ�[\�Y]�R]�`b�Rb�eg�Rg�Nh�1hr9   )�keyc                �   � U S   $ )Nr	   � )r�   s    r7   r�   r�   �   s   � ��1�r9   g      0@�
   �   r   �$   )r�   �meanr   r"   r~   �floatrk   rT   r   r8   �sortedr$   r%   r&   r^   r}   �sum�health)%rm   r�   rN   �green�slate�	line_cols�hits�playingrO   rP   rQ   rR   �blue�slatep�black�	obstacles�body�lcr+   r^   �bx�big�mergedr�   �candsr4   r3   �
inner_rows�potionsr/   r1   r0   r2   �w_�h_r�   r�   s%                                      @@r7   �perceive�Solver.perceivex   s�  �� ��I�I�c�N���6��S��Q�v�Y��_�5��6��S��I�Q�v�Y�Y\�_�]���6��S��Q�v�Y��_�5��6��S��I���]�(�(�a�(�0�	��z�z�)�c�/�*�1�-���d�)�a�-��� �����s�!2�3�D�L�
�c��c�3�Q�3�h�K���v�Y��&�	�1�V�9����S��R�#�X�&�"�s�(�3�r�C�x�@���s�(�r�B�w�'�2��8�4��R��@�B��H�M���b��R�"�W�%��b��1�� ��O�	��}�u�$��
����
�!�
#��!&��Q��Q��r�A�v�
�
����S�b�S�$�3�$�Y���4� ����!�;�E�b�b��e�b��e�m��%:�r�E��;���F��S�k���b��e�f�R�j��m�3�q�8�R��U�V�B�Z�PQ�]�=R�WY�Z[�W\�_e�fh�_i�jk�_l�Wl��r�
�A�"%�a��d�B�q�E�"2�C��!��b��e�4D�c�!�A�$�PR�ST�PU�FV�X[�\]�^_�\`�bd�ef�bg�Xh�!i�F�2�J��M�M�"�%� "� !'�^��1�"��!��q��t��*A�r�*A�Q�*A�Q�b�A�a�D�ST�UV�SW�K�F]�[]�F]�Q�F]�Q��E�^���;�;�*�!�[�[�F�B���E�'h�i�A��E�~�6�A��A�$��1��+��1���!���B���t�)�R�$�Y�/��"�m�Q�q�T�!�A�$�Y��!��Q�q�T�	�-A�B�F�F�A�F�N�R�R�T�WX�X�
�#�C��J�$7�8�����(��.�N�B��B���"�W�b�2�g��B��B�}�"�}�}��r��2��7�r�C�x��"�f�a�"�f�a�"�f�a�"�f�5���>�"�Q�%�6�!�9�q�=�*@�R��U�f�UV�i�Z\�n�E\�.0��e�v�a�y�1�}�.D��A��RX�YZ�R[�^`�R`�I`��N�N�2�&�
 /� ��	�7�2�2��; <�� _s*   �+O-�O-�O2� O2�$O2�<O2� O2c                �
  � UR                   R                  SS5      n[        UR                  5      S:  d  U(       d  gUR                  S   UR                  S   S   su  pEnXd-
  U-  nUS:  a  g[	        U R                  [
        U5      5      5      n/ n	U H�  n
SnU H�  n[        U
S   US   -
  5      S:�  d  [        U
S   US   -
  5      S:�  a  M5  U
S   [        S-
  :  a  US   [        S-
  :  a  U
S   US   -
  n
O U
S	   S:�  a  US	   S:�  a  U
S	   US	   -
  n
OM�  U
S:�  d  M�  Ub  X�:  d  M�  U
nM�     Uc  M�  U	R                  U5        M�     U	(       d  g[        S
[        [        R                  " U	5      5      5      U-  $ )zYThe squares' fall per frame: the same squares (same columns) in the oldest of obs.frames.�fps�   rE   Nr   r   r�   r	   r   rZ   )�info�getr~   �framesrT   r�   rC   r{   r�   r&   r%   r�   r   �median)rm   �obsr�   r�   �t0rB   �t1�dt�before�shifts�a�best�b�ds                 r7   �measure_fall�Solver.measure_fall�   sr  � ��h�h�l�l�5�"�%���s�z�z�?�Q��i�����A���
�
�2��q�(9��
��B��g��_��
��8���d�i�i��t��5�6�����A��D����q��t�a��d�{�#�a�'�3�q��t�a��d�{�+;�a�+?���Q�4�!�a�%�<�A�a�D�1�q�5�L��!��q��t��A��q�T�A�X�!�A�$��(��!��q��t��A����7������D� � ���
�
�d�#� � ���3��b�i�i��/�0�1�B�6�6r9   c                �v  � UR                   =(       d    0 nU R                  bg  UR                  S5      S:X  aR  UR                  S5      (       a<  UR                  S5      b*  [        S[	        US   5      U R                  -
  5      U l        UGb~  U R                  Gbp  U R                  u  pVn[        XR5       Vs/ s H  o�R                  R                  US5      PM      n	n[        S U	 5       5      [        S	 U	 5       5      p�[        [        -
  nU	 V
s/ s H  o�S
   (       d  M  U
S
   PM     sn
U	 V
s/ s H  o�S   (       d  M  U
S   PM     nn
n[        U
5      S:�  al  U(       de  [        U
5      [        U5      :X  aM  SUS
   s=:  a	  US-
  :  a:  O  O7SUs=:  a	  US-
  :  a'  O  O$U R                  R                  US
   U-
  U
-  5        [        U5      S:�  al  U(       de  [        U5      [        U5      :X  aM  SUS   s=:  a	  US-
  :  a:  O  O7SUs=:  a	  US-
  :  a'  O  O$U R                  R                  US   U-
  U-  5        U R                   Vs/ s H  nSUs=::  a  S
::  d  M  O  M  UPM     snSS U l        [        U R                  5      S:�  au  [!        ["        R$                  " U R                  5      5      [&        -  n[        U[)        U5      -
  5      S:  a#  [)        U5      S:�  a  [!        [)        U5      5      OUU l        Ub  X#S
   US   4U l        gSU l        gs  snf s  sn
f s  sn
f s  snf )zPThe landing delay of our last reply, and ticks per frame from the player's step.N�tool�sequence�ok�framer   r   c              3  �*   #   � U  H	  oS    v �  M     g7f)r   Nr�   ��.0r�   s     r7   �	<genexpr>�Solver.learn.<locals>.<genexpr>�   s   � � �,�t�!�1��t��   �c              3  �*   #   � U  H	  oS    v �  M     g7f)r   Nr�   r�   s     r7   r�   r�   �   s   � � �1E��1�A�$��r�   r   rE   �      �?g      T@i�����   g      �?)�last_actionrb   r�   r%   r   ra   rc   �ranger]   r�   r�   �PLAYERr{   r~   r`   r&   r�   r   r�   rr   �roundr_   )rm   r�   �fr^   �la�pf�ppx�ppy�k�heldr6   r5   �hir�   �xs�ys�s_�ts                     r7   �learn�Solver.learn�   s�  � �
�_�_�
"����?�?�&�2�6�6�&�>�Z�+G�B�F�F�SW�L�L�]_�]c�]c�dk�]l�]x��1�c�"�W�+�.����@�A�D�H���$�)�)�"7��9�9�L�B�S�6;�B�l�C�l��I�I�M�M�!�V�,�l�D�C��,�t�,�,�c�1E��1E�.E���V��B�$(�1�D�q�a�D�d�a��d�D�1�$�3O�$�Q�A�$�D�A�a�D�$��3O�B��2�w�!�|�B�3�r�7�c�"�g�+=�!�f�Q�i�BX�RT�WX�RX�BX�]^�ad�]m�gi�lm�gm�]m����&�&��q�	�C��2�'=�>��2�w�!�|�B�3�r�7�c�"�g�+=�!�f�Q�i�BX�RT�WX�RX�BX�]^�ad�]m�gi�lm�gm�]m����&�&��q�	�C��2�'=�>�,0�O�O�Q�O�b�s�b�?P�D�?P�r�?P�r�O�Q�RU�RV�W�D�O��4�?�?�#�q�(��"�)�)�D�O�O�4�5��C��03�A��a��L�0A�D�0H�U�ST�X�YZ�]�U�5��8�_�`a��
�17�1C�Q�q�	�6�!�9�-��	���	�� D�� 2��3O��
 Rs0   �8%L'�
L,�$	L,�3
L1�	L1�L6�)L6�-L6c           	     �   � [         [        U R                  [        SXR                  =(       d    U-
  5      U R
                  -  -   -  -  $ )zMThe rule's squares' speed (px a tick, before truncation) at an episode frame.r   )�SPEED0�GROWTHre   r%   r[   r_   )rm   r�   s     r7   �speed_at�Solver.speed_at�   s=   � ���4�:�:��A�u�@P�@P�@Y�TY�7Z�0[�^b�^h�^h�0h�#h�i�i�ir9   c                �r  � X R                   -  n[        U[        U R                  U5      5      -
  5      S:�  a  U R                  S-   OSU l        U R                  [
        :  a  gSU R                  S-   sU l        U l        [        U5      nU[        S-
  :  d  U R                  S:�  a  SU l	        g[        X4-
  5      S:  a  UOUn[        R                  " [        U[        5      [        -  5      [        R                  " [        5      -  nU[        SXR                  -
  5      U R                   -  -
  U l        g)z�Compare the measured fall with the rule's truncated speed; re-anchor the rule's
tick count after consistent disagreement, or give it up if nothing fits.r�   r   r   Nr   Fg333333�?)r_   r{   r   r�   rf   �
MISMATCHESrg   r�   r�   ri   r   �logr%   r�   r[   re   )rm   r�   �fall�per_tickr�   �targetr_   s          r7   �
check_rule�Solver.check_rule�   s�   � � �*�*�$��-0��C��
�
�a�@P�<Q�1Q�-R�UX�-X��
�
��)�^_��
��=�=�:�%��&'�����)9�#��
�t�|��(�O���f�s�l�"�d�l�l�Q�&6� �D�L���(�,�'�#�-��8�����s�6�6�*�V�3�4�r�v�v�f�~�E���S��A�(8�(8�$8�9�D�J�J�F�F��
r9   c           
     �&	  � UR                   b  UR                   O1[        UR                  UR                  R	                  SS5      -  5      n[        UR                  5      nU R                  U5      U l        U R                  c  [        S0 5      $ U R                  U5      u  pVpxUR                  =(       d    0 n	U	R	                  S5      S:X  a;  U	R	                  S5      (       a%  U	R	                  S5      b  [        U	S   5      U l
        U(       dr  S U l        0 U l        S =U l        =U l        U l        X0R&                  -
  SUR                  R	                  S	S
5      -  :�  a  X0l        [        SSS05      $ [        S0 5      $ U R                  cY  U R                  S L=(       a    U R                  U:*  n
U
(       a  U R                  OUU l        S
u  U l        U l        U l        U l        U R1                  XU5        U R3                  X5      nUb:  U R4                  c  UOSU R4                  -  SU-  -   U l        U R7                  X;5        Uc<  U R                   b  U R                   O"[8        S-  [:        S-  -
  [8        S[:        -  -
  4n[8        [:        -
  nUu  p�[=        X3U R>                  -   5       Hn  nU R                  R	                  US5      u  nn[A        U[C        SU
UU RD                  -  -   5      5      n
[A        U[C        SUUU RD                  -  -   5      5      nMp     X`l        [G        U SS5      nU RI                  X0R>                  -   X�XxU5      nU R                  RK                  [M        U5       VVs0 s H  u  nnX0R>                  -   U-   U_M     snn5        X0l        U R                   Vs/ s H  o�US-
  :  d  M
  UPM     sn H  nU R                  U	 M     / SnnU[O        U5      :  as  UnU[O        U5      :  a.  UU   UU   :X  a"  US-
  nU[O        U5      :  a  UU   UU   :X  a  M"  URQ                  [R        UU      UU-
  S.5        UnU[O        U5      :  a  Ms  URQ                  / SS.5        [        SSU05      $ s  snnf s  snf )Nr�   r�   �skipr�   �	press_keyr�   r�   rE   �grid_framesr   r�   �Space)rZ   r   r   Tr�   r   rZ   r�   �      @@rz   r   r   )�keys�duration_framesr�   �steps)*r�   r�   �	elapsed_sr�   r�   rC   �imager�   rj   r   r�   r�   r   rd   r[   r]   r^   rc   rb   r\   re   rf   rg   ri   r�   r�   rh   r�   r�   r�   r�   ra   r$   r%   rs   �getattr�solve�update�	enumerater~   r&   �KEYS)rm   r�   �toolsr�   r�   r�   r^   r�   r�   r�   �knownr�   r�   r�   r�   r�   �dx�dyr�   �moves�ir�   r	  �js                           r7   �step�Solver.step�   s�  � ����.�C�I�I�E�#�-�-�#�(�(�,�,�W\�^`�Ja�:a�4b���S�Y�Y����&�&�s�+����;�;���&�"�%�%�.2�m�m�C�.@�+���
�_�_�
"���
�6�6�&�>�[�(�R�V�V�D�\�\�b�f�f�W�o�>Y�!�"�W�+�.�D�O��#�D���D�I�8<�<�D�K�<�$�)�d�o��#�#�#�q�3�8�8�<�<�
�q�+I�'I�I�#$� ��k�E�7�+;�<�<��&�"�%�%����#��O�O�4�/�H�D�O�O�q�4H�E�27�t���Q�D��DS�A�D�J��
�t�|�T�\��
�
�3�6�"�� � ��0����$(�M�M�$9�D�s�T�]�]�?R�UX�[_�U_�?_�D�M��O�O�A�$��>�$(�K�K�$;�T�[�[�!�a�%�&�ST�*�BT�VW�Z[�^d�Zd�Vd�Ae�F�
��Z������q�d�h�h�,�'�A��Y�Y�]�]�1�f�-�F�B���R��S�"�r�D�L�L�'8�"8�9�:�B��R��S�"�r�D�L�L�'8�"8�9�:�B� (� ����x��.���
�
�1�x�x�<���V�L���	�	���)�E�:J�K�:J�$�!�Q�!�h�h�,��*�A�-�:J�K�L���!�Y�Y�5�Y��a�"�f�*�!�Y�5�A��	�	�!�� 6��q�q���#�e�*�n��A��c�%�j�.�U�1�X��q��%9��Q��� �c�%�j�.�U�1�X��q��%9��L�L�$�u�Q�x�.�Q��U�K�L��A� �#�e�*�n� 	���b�Q�7�8��j�7�E�"2�3�3�� L��5s   �8R
�3R�Rc           
     �
  ^ ^3� S[         -  S-   nT R                  T R                  T R                  [        [
        -
  4u  nm3p�[        R                  " U5      [         -
  U-  n[        R                  " X+S S S 24   -   SU
5      [        R                  " US45      -  n[        R                  " X;S S 2S 4   -   SU
5      [        R                  " SU45      -  n
X+S S S 24   -   U* :�  X+S S S 24   -   X�-   :  -  X;S S 2S 4   -   U* :�  -  X;S S 2S 4   -   X�-   :  -  nS[        US5      -  n/ nSnT R                  (       d
  T R                  c  T R                  OU3U 4S jnU" X-
  5      n[        U	5       H  nUUT3-  -
  nM
     [        [        5       GH�  nU" UU-   5      nUUT3-  -
  n[        R                   " Xw45      nUS-   U
S-   nn[        R"                  " UT R$                  -
  5      [
        S-  [&        -   :�  nUUS	T3-  U-  S
-   -  -
  nU H�  u  nnnnUU-
  S-  [        UU-
  S5      S-  n nUU-   S-  n!UU -
  U-   n"[        R"                  " UU!-
  5      SU-   S-   :  [        R"                  " UU"-
  5      SU -   S-   :  -  n#UU#S
T3-  U-  S-  -  -
  nM�     U Ho  u  nnnnUU-   S-  US-
  U-   n"n![        R"                  " UU!-
  5      S
:  [        R"                  " UU"-
  5      S
:  -  n$UU$[)        SSU-
  5      -  U-  S-  S-  -  nMq     U[        R*                  " SU
S-  U
-
  5      S-  -
  nSUU) '   UR-                  U5        GM�     [        R                   " Xw45      n%/ n&[        [        S-
  SS5       GH9  n/ n'[.         H�  u  n(n)[        R0                  " Xw4S5      n*[3        [        SU)* 5      U[        SU)5      -
  5      n+[3        [        SU)5      U[        SU)* 5      -
  5      n,[3        [        SU(* 5      U[        SU(5      -
  5      n-[3        [        SU(5      U[        SU(* 5      -
  5      n.UU   U%-   U,U.4   U*U+U-4'   U'R-                  U*SU(S:g  =(       d    U)S:g  -  -   5        M�     [        R4                  " U'5      n'U&R-                  U'R7                  SS95        U'R)                  SS9n%GM<     U&R9                  5         [         =n/n0/ n1[        [        5       Hc  n[.        U&U   U/U04      n2U1R-                  U25        [)        US-
  [        SU0U2S   -   5      5      n0[)        US-
  [        SU/U2S   -   5      5      n/Me     U1$ )NrE   r   r   r  rY   rZ   c                �"   >� TR                   T-  $ rq   )rh   )r�   �TICKSrm   s    ��r7   r�   �Solver.solve.<locals>.<lambda>9  s   �� �4�=�=�5�#8r9   r   g�������?r�   g      �?�   r
   g       @r�   r	   g      �?g{�G�z�?g    ��.Ar   g    �cArx   )�REACHrs   r_   ra   r�   r�   r   r�   r�   �onesr%   ri   rh   r�   r�   �HORIZON�zerosr{   rk   �LINE_HWr$   �maximumr&   �ACTIONS�full�slice�stack�argmin�reverse)4rm   �f0r�   r�   r�   r�   r�   �n�STEP�GAPr�   �offs�X�Y�valid�wh�costsr�   �rate�speed0r�   r�   �sp�cost�pcx�pcy�offr/   r1   r0   r2   �hw�hh�ocx�ocy�hit�got�Vr�   r�   r  r  �shr�   �ydr�   �xd�iy�ixr  r�   r  s4   `                                                  @r7   r
  �Solver.solve,  s0  �� �
��I��M��#�|�|�T�Z�Z����1�v�:�M���e�S��	�	�!��u�$��,���G�G�B�d�A�g��&��2�.����!�Q���@���G�G�B�a��g��&��2�.����!�Q���@���D�!�G�}�$��u�,��4��7�m�1C�b�i�1O�P��a��g��&�$��.�0�35�Q��W�
�3E��	�3Q�S��
�C���$�
$������!%������1F��
�
�8� 	
��b�h����s��A��F�U�N�"�D� ��w��A��b�1�f��B��B��J��D��8�8�Q�F�#�D��2�v�q�2�v��C��&�&��t�|�|�+�,���
�W�0D�D�C��C�3��;��+�c�1�2�2�D�"+���B��B��r�'�Q���B��G�R�(8�1�(<�B���B�w�!�m���B�w�$�&���v�v�c�C�i�(�2��7�Q�;�6�2�6�6�#��)�;L�r�TV�w�YZ�{�;Z�[����s�U�{�R�/�#�5�6�6�� #,� #*���B��B���G�q�=�2��6�T�/�S���v�v�c�C�i�(�2�-�"�&�&��s��2C�b�2H�I����c�#�t�f�}�5�5��:�S�@�1�D�D�� #*� 
�B�J�J�q�"�t�)�a�-�0�4�7�7�D��D�%��L��L�L���'  �* 
�H�H�a�V������w��{�B��+�A��E�!���B��W�W�a�V�S�)���3�q�2�#�;��C��2�J��7���3�q�"�:�q�3�q�2�#�;��7���3�q�2�#�;��C��2�J��7���3�q�"�:�q�3�q�2�#�;��7��#�A�h��l�B��F�3��2�r�6�
����R�$�"��'�*<�R�1�W�"=�=�>� "� �H�H�U�O�E��K�K����!��,�-��	�	�q�	�!�A� ,� 	
�������R����w��A���Q���B���(�A��L�L��O��Q��U�C��2��!��9�-�.�B��Q��U�C��2��!��9�-�.�B�	  �
 �r9   )rg   rj   ra   r�   rk   rh   rf   r]   r^   rc   ri   rb   r\   rd   r[   r`   re   r_   N)�__name__�
__module__�__qualname__�__firstlineno__rn   �propertyrs   r�   r�   r�   r�   r�   r�   r�   r  r
  �__static_attributes__r�   r9   r7   rV   rV   N   sO   � ��& �(� �(�d�f�23�j7�<N�,j�G�$34�j=r9   rV   )r'   �
np.ndarray�return�list[tuple[int, int, int, int]])rB   �bytesrP  rO  )rN   rO  rP  rQ  )�__doc__�
__future__r   r>   �collectionsr   �numpyr   �PILr   �gga.protocolr   r�   r�   rr   r#  r�   r�   r�   r|   r!  r  r%  r  r8   rC   rT   rV   r�   r9   r7   �<module>rY     s�   ���" #� 	� � � � ���	����

������
�
�	��
��
��
4������)��Wb�Vc�mo�p���.S��[� [r9   
```


## [Meta] kernel_metadata.json  (347 bytes)

```
{
  "rank": 4,
  "ref": "dosjannazirbayev/notebook47bfca4f36",
  "owner": "dosjannazirbayev",
  "slug": "notebook47bfca4f36",
  "title": "notebook47bfca4f36",
  "author": "dosjan nazirbayev",
  "votes": 28,
  "title_score": null,
  "last_run": "2026-12-06T04:13:46.76Z",
  "url": "https://www.kaggle.com/code/dosjannazirbayev/notebook47bfca4f36"
}
```
