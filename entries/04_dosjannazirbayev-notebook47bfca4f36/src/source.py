
#### [0] markdown ####
# GGA v34 (PRIVATE): Verified Multi-Genre Upgrade on v32 (0.401) Backbone

Built from 11-genre A/B trace analysis of v32 vs v33:
- **Coach Thinking (`V34_ADAPTIVE_THINK`, `V34_COACH_CACHE_FB`)**: Keeps `COACH_THINK=2000` / `PLAN_MAX_TOKENS=1000` (eliminating 32s blowups), uses `COACH_THINK_FAST=1300` on ALL `MODE: turns` moves after turn 1 (even before first score) and healthy controller checks, plus fast structured fallback.
- **Controller v2 + Phase 2 Skills (`V34_CTL_V2`)**: Bulletproof `def control(s):` extraction even when `CODE:` prefix is omitted; fast `ctl_motion_mask`; moving-color palette; 3-frame pre-flight `trial()` with safe rollback; `s.color`, `s.vel`, `s.lead`, `s.box`, `s.row_x`, `s.grid`, `s.bfs`, **`s.dodge`**, **`s.steer`**, **`s.rot_steer`**; no-stutter continuous-hold rule.
- **Turn Mode v3 (`V34_TURNS_V3`)**: Fast settle (`0.6s`/`2.5s`, 2 still ticks), half-token `NOW+CHANGES` images, safe keyboard turns (guarding 2048 live), animation-safe 210ms tap spacing for turn-mode multi-taps, 1-shot rule for physics/golf/card turns, and hard live bailout.
- **Native Drag Fix (`V34_DRAG_FIX`)**: Fixes GGA `drag(x, y, x2, y2)` contract + commit window + `scroll(dy=0)` guard.
- **Menu Hijack Fix (`V34_FAST_START`) + `on_reload` Fix**: Hard cap on `StartStepAgent` (never hijacks live gameplay after 10s when not a menu; max 2 repeat tries on `self.worked`; max 5 initial tries; static opening check).
- **Strict Score Parser & Cycle Detector (`V34_SCORE_STAGNATION`, `V34_CYCLE_LOOP`)**: Ignores `Hole 1 of 10` / `P6/6` / `Floor: 300`, prioritizes real score keywords, disables false stagnation in active turns mode, and detects period-2/3 screen+command cycles.


#### [1] markdown ####
> **v10 Update (0.360 Stack + Fast SM120 Cache):** Incorporates the verified **0.360** v2 stack ([kozykappa/lb-0-327-generalist-gaming-agent](https://www.kaggle.com/code/kozykappa/lb-0-327-generalist-gaming-agent): game-area crop, 1.5s program commit window, off-by-one input attribution fix, `ACT_SECONDS=0.25`) combined with our public prebuilt SGLang + SM120 cache (`ozertuu/gga-sglang-cache-builder`) for ~6.5 min startup.

# GGA: Qwen3.8-Flash-Next stack, v2 (game-area crop, program commit, correct input feedback)

Built on the 0.339 public notebook (credits below); the sample-game solvers, the start step, the model server and
the background coach are unchanged. The sample games already score near the cap, so every change targets the
hidden games, which are also the whole private leaderboard.

| Change | Why |
|---|---|
| **Input feedback credited to the right command** | A reply takes effect at the next observation's grid point, so the screen change seen there was caused by the *previous* program. The old agent credited it to the command it had just sent: the "screen change" log, the "these inputs did nothing" warnings and the loop detector were all one reply off. |
| **Programs finish their timed part** (up to 1.5 s) | Replies come every ~0.4 s and each one replaced the running program, so anything the model planned after ~0.4 s ("move, then jump", "click, then buy") never ran. Now the agent replies `skip` while the timed part runs and asks the model again just before it ends; an open-ended final hold still gets replaced at once. A big screen change (game over, new level) cuts the wait. |
| **Game-area crop** | Many jam games draw a fixed-size canvas in the middle of a flat-coloured page (3 of the 4 sample games do). The model now sees just the game area, at native size or enlarged (up to 3x), instead of a shrunken copy inside the page, with fewer image tokens. Its 0-999 coordinates are mapped back onto that area. Off when the page around the game is not one flat colour. |
| **Prompt facts** | Programs run to their end; in grid / turn-based games one tap is one move (a held key moves once). |
| Actor slot 0.45 → 0.25 s, failed/empty reply repeats the last program that moved the screen, actor timeout 15 s, coach every 15 s | from the previous version (0.327) |

Inputs: competition data, `dfranzen/pennyroyal-v253`, `dfranzen/intel-qwen3.8-flash-next-w4a16-autoround`, `dfranzen/albucino-qwen3-8-flash-next-drafter`. RTX Pro 6000, internet off. No Gemma.

---

# GGA 0.326: a start step, Qwen3.8-Flash-Next with a background coach, sample-game solvers, and what we measured

This version scored **0.326** on the public board (our submission 58885568, 2026-11-25).
Earlier versions of this notebook: 0.138 and 0.142 (Gemma 4 31B + our start step), 0.317 (the same + the sample-game solvers).

Each game goes to exactly one agent:
- the four sample games: **Tong Hui Kang's scripted pixel solvers** ([GGA Public Solver](https://www.kaggle.com/code/huikang/gga-public-solver), copied unchanged), picked by `obs.info["game_id"]` or the brief;
- every other game: **our start step** (pixel perception + the inputs the brief names, until the game leaves its opening screen) in front of the **QwenFN agent** by parthenos ([GGA: QwenFN agent](https://www.kaggle.com/code/nihilisticneuralnet/gga-qwenfn-agent)), with **lightningv08's background coach** ([0.294 | Qwen3.8-Flash-Next 125B + Background Coach](https://www.kaggle.com/code/lightningv08/0-294-qwen3-8-flash-next-125b-background-coach)): the planner runs on a background thread, one request at a time, and replies older than 12 s of game time are dropped.
The model slot is one line (`MODEL_AGENT = QwenAgent`): any class with `step(obs, tools)`, `last_action` and `thought_s` fits.

**Read this before copying it:** the public board's 16 games include the 4 sample games; the private board (the final rank) has none of them.
The solvers lift only the public board and are worth nothing on the final rank.
Board reads of the same code differ by about 0.01 (0.314-0.325 for one stack, 0.138-0.145 for another), so 0.326 vs 0.318 (the same stack without the coach) is not yet a measured gain.

## Measured (2026-11-25)

| Change | Result |
|---|---|
| Gemma 4 31B + start step, rerun | board 0.138, 0.142 |
| + Tong Hui Kang's sample-game solvers | board 0.317 |
| Start step + QwenFN + solvers | board 0.318 (huikang's QwenFN + solvers without the start step: 0.314-0.325) |
| + lightningv08's background coach (this version) | board **0.326** |
| Start step on vs off, small Gemma (e4b) locally, 11 jam games, 2 min, 2 repeats | +0.18 capped mean (0.604 / 0.610 vs 0.365 / 0.496): the start step does work on games other than the sample games |
| RULES examples with X, Y instead of 500, 500 | board 0.097: null (a local small-Gemma test had said +0.14) |
| A perfect scripted off_line player with every action delayed after its frame | local 0.825 at 0 s, 0.259 at 0.4 s, 0.118 at 1.25 s: on real-time games reply latency costs most of the score |
| A smaller model for speed (Gemma 4 26B-A4B, 0.46 s vs 0.87 s per reply) | board 0.036 vs 0.091 for the 31B: faster is not better |
| Reading the score from a crop the model points at | local 54% exact vs 62% on the full frame: null |
| A restart handler that learns game-over screens and replays the start input | local 0.547 vs 0.547 (6 seeds, 7 games): null |
| A "think mode" when the game waits for input | detector fails: 37% of real-time games classed as waiting |
| A learned "game not running" classifier from cheap frame features (52 games, leave-one-game-out) | 0.785 accuracy vs 0.739 for "always playing": fails the 90% bar |
| Re-aiming the model's click target on the newest frame (1.25 s reply delay) | local 0.156 vs 0.177 without it: null |

It is a complete agent: save a version, then submit it.


#### [2] markdown ####
# GGA: start step + any model agent + scripted sample-game solvers

Each game goes to exactly one agent.
The four sample games go to Tong Hui Kang's scripted pixel solvers ([GGA Public Solver](https://www.kaggle.com/code/huikang/gga-public-solver)).
Every other game goes to our start step (it clicks through title screens in code), then to the model agent in `MODEL_AGENT`.
The model agent here is nihilisticneuralnet's QwenFN planner/actor ([GGA: QwenFN agent](https://www.kaggle.com/code/nihilisticneuralnet/gga-qwenfn-agent)) on dfranzen's Qwen3.8-Flash-Next serving stack, unchanged.


#### [3] markdown ####
## Credit: the general agent

The general agent for the hidden games, and the cells that set it up, serve it, play a sample game and submit, are
from **[GGA: QwenFN agent](https://www.kaggle.com/code/nihilisticneuralnet/gga-qwenfn-agent?scriptVersionId=373376666)** by **nihilisticneuralnet** (Version 4), used unchanged apart from a source
comment at the top of each cell and the play cell driving the base agent directly. That notebook in turn reuses
dfranzen's Qwen3.8-Flash-Next serving stack from the ARC-AGI-3 milestone-2 solution (built on Tufa Labs' Duck
harness). The scripted solvers for the four sample games and the routing agent are this notebook's own.

#### [4] markdown ####
# GGA: Qwen3.8-Flash-Next planner/actor agent

Planner/actor agent served by **Qwen3.8-Flash-Next** (125B MoE, 6B active) through the Pennyroyal SGLang fork
(v2.5.3) with the albucino MTP drafter. This is the stack from dfranzen's ARC-AGI-3 milestone-2 solution (built
on Tufa Labs' Duck harness); its install and launch code is reused unchanged except for sizing and the interpreter.

**Startup:** the server installs and loads in the background while Chromium installs. The serve cell waits for it
until 12.5 min after notebook start, then serves regardless (limit: 15 min); until the model answers, the agent
plays cheap scripted probes. If the server dies mid-run it is relaunched (up to twice). Log: `/kaggle/working/serve.log`.


#### [5] markdown ####
## 1. Config and common setup

#### [6] code ####
# From GGA: QwenFN agent by nihilisticneuralnet (Version 4): https://www.kaggle.com/code/nihilisticneuralnet/gga-qwenfn-agent?scriptVersionId=373376666
# 1. Config + common setup (GGA kit, Chromium, Xvfb). Nothing here touches the GPU.
import os, sys, time
NOTEBOOK_START_TIME = time.time()
os.environ.setdefault('PYTHONHASHSEED', '0')
os.environ.setdefault('TOKENIZERS_PARALLELISM', 'false')

import contextlib, io, json, random, subprocess, threading, warnings
from pathlib import Path

RERUN = os.getenv('KAGGLE_IS_COMPETITION_RERUN', '').strip().lower() in {'1', 'true'}
FULL_COMMIT = True    # True: start the model server in the commit run too (full GPU smoke test; set False to save GPU quota)
WORKING_DIR = Path('/kaggle/working')
WORKING_DIR.mkdir(parents=True, exist_ok=True)

# ---- startup budget (seconds from notebook start) -------------------------------------------------------
SERVE_AT_S = 13.0 * 60              # start the GGA server by then, ready or not (hard limit is 15 min)

# ---- inputs: the ARC-AGI-3 milestone-2 notebook's paths first, then a search by name --------------------
root = Path('/kaggle/input')


def _find_dir(preferred, *patterns):
    if preferred and Path(preferred).is_dir():
        return Path(preferred)
    for pat in patterns:
        hits = sorted({p.parent for p in root.rglob(pat)})
        if hits:
            return hits[0]
    return None


WHEELHOUSE_DIR = _find_dir('/kaggle/input/datasets/dfranzen/pennyroyal-v253')
if WHEELHOUSE_DIR is None:   # any attached dataset whose path mentions pennyroyal and that holds a requirements.lock
    WHEELHOUSE_DIR = next((p for p in sorted(root.glob('**/*pennyroyal*'))
                           if p.is_dir() and any(p.rglob('requirements.lock'))), None)
FLASH_MODEL_DIR = _find_dir('/kaggle/input/models/dfranzen/intel-qwen3.8-flash-next-w4a16-autoround/transformers/default/1',
                            '*flash-next-w4a16*/**/model.safetensors.index.json')
FLASH_DRAFT_DIR = _find_dir('/kaggle/input/models/dfranzen/albucino-qwen3-8-flash-next-drafter/transformers/default/1',
                            '*flash-next-drafter*/**/model.safetensors.index.json')
SERVED_MODEL_NAME = 'flashnext'
SERVED_MODEL_PORT = 8001
FLASH_URL = f'http://127.0.0.1:{SERVED_MODEL_PORT}'

harness = next(root.rglob('gga/protocol.py')).parents[1]
kit = next(root.rglob('kit/wheels')).parent
print(f'rerun={RERUN}\nwheelhouse={WHEELHOUSE_DIR}\nflash={FLASH_MODEL_DIR}\ndraft={FLASH_DRAFT_DIR}')
if not (WHEELHOUSE_DIR and FLASH_MODEL_DIR):
    raise RuntimeError('Attach dfranzen/pennyroyal-v253 and dfranzen/intel-qwen3.8-flash-next-w4a16-autoround')
if FLASH_DRAFT_DIR is None:
    print('warning: MTP drafter not attached -> no speculative decoding (slower replies)')

# ---- GGA kit: Chromium (background), Playwright, virtual display ----------------------------------------
chromium = subprocess.Popen(f'cp -r {kit}/browsers /tmp && chmod -R +x /tmp/browsers'
                            f' && dpkg -i {kit}/debs/*.deb > /dev/null 2>&1', shell=True)
subprocess.run(f'pip install -q --no-index --find-links {kit}/wheels playwright',
               shell=True, check=True)
subprocess.Popen(['Xvfb', ':99', '-screen', '0', '1920x1080x24'], stdout=subprocess.DEVNULL, stderr=subprocess.DEVNULL)
sys.path.insert(0, str(harness))
os.environ.update(GGA_ROOT=str(harness), GGA_SEED='0', DISPLAY=':99', PLAYWRIGHT_BROWSERS_PATH='/tmp/browsers')

import numpy as np
random.seed(0)
np.random.seed(0)
warnings.filterwarnings('ignore')
print(f'common setup done at {time.time() - NOTEBOOK_START_TIME:.0f}s')


#### [7] markdown ####
## 2. Launch Qwen3.8-Flash-Next (SGLang, background)

#### [8] code ####
# From GGA: QwenFN agent by nihilisticneuralnet (Version 4): https://www.kaggle.com/code/nihilisticneuralnet/gga-qwenfn-agent?scriptVersionId=373376666
# 2. Launch Qwen3.8-Flash-Next on SGLang (Pennyroyal v2.5.3 fork) in the background.
# The Pennyroyal wheelhouse is built for CPython 3.12 (cp312) only, while the current Kaggle image runs 3.13, so the
# server gets its own Python 3.12 (see find_python312); the notebook itself stays on 3.13 and only talks HTTP.
# Install / CUDA / draft-view / argument code is taken verbatim from the ARC-AGI-3 milestone-2 solution
# (dfranzen, built on Tufa Labs' Duck harness); only the sizing changed: this agent sends ONE request at a time
# with a ~3k-token prompt, so a small context and batch free memory and shorten CUDA-graph capture.
import os, sys, glob, time, shutil, subprocess, urllib.request, urllib.error, threading, signal
import contextlib, copy, hashlib, json, re, shlex, socket, zipfile
from pathlib import Path
from concurrent.futures import ThreadPoolExecutor

PREFIX = "/tmp/sgl-intel"
LOG = str(Path(WORKING_DIR) / "serve.log")
CFG = dict(
    CTX=64 * 1024,           # the stateful coach's conversation runs to ~45k tokens (CONVO_BIG)
    MEMFRAC=0.94,
    MAXREQ=2,
    CUDAGRAPH_MAXBS=2,
    MAMBA_CACHE=16,          # 8 slots per request (the ARC config used 6: 60 for 10)
    CHUNK=8192,
    MAX_PREFILL=16384,
    SPEC=FLASH_DRAFT_DIR is not None,   # MTP drafter: ~2-3x decode speed with greedy decoding
    FRSPEC=True,
    AUTOTUNE=True,
    PREFETCH_CHECKPOINTS=True,
    DROP_CACHE_AFTER_LOAD=True,
    LINEAR_BACKEND="flashinfer",
    KVDTYPE="fp8_e4m3",
    SSM_DTYPE="bfloat16",
    MAMBA_RADIX="extra_buffer",
    GDN_MTP_CACHE_MODE="none",
    SERVED_NAME=SERVED_MODEL_NAME,
    SPEC_ACCEPT_SINGLE=1.0,
    SPEC_ACCEPT_ACC=1.0,
    SPEC_STEPS=3,
)
VENV = f"{PREFIX}/venv"
PYTHON = f"{VENV}/bin/python"
SGLANG = f"{VENV}/bin/sglang"
TOKEN_MAP_SHA = "becfa41d394b86c26c632bea8f3c6ea64bbb76d7b238d8673c06afae21269f25"
TOKENIZER_SHA = "06b9509352d2af50381ab2247e083b80d32d5c0aba91c272ca9ff729b6a0e523"
EXPERT_TARGET = r"re:^mtp\.layers\.0\.mlp\.experts\.[0-9]+\.(gate_proj|up_proj|down_proj)$"
DENSE_IGNORE = r"re:^(?!mtp\.layers\.0\.mlp\.experts(?:\.|$)).*"


def run(cmd, *, check=True, env=None):
    cmd = list(map(str, cmd))
    print("$", shlex.join(cmd))
    result = subprocess.run(cmd, text=True, capture_output=True, env=env)
    if result.stdout.strip(): print(result.stdout.strip()[-6000:])
    if result.stderr.strip() and result.returncode: print(result.stderr.strip()[-6000:])
    if check and result.returncode:
        raise RuntimeError(f"Command failed ({result.returncode}): {shlex.join(cmd)}")
    return result


def find_unique(root, name, *, directory=False, required=True):
    root = Path(root)
    direct = root if root.name == name else root / name
    valid = lambda p: p.is_dir() if directory else p.is_file()
    if valid(direct): return direct
    hits = sorted(p for p in root.rglob(name) if valid(p))
    if len(hits) > 1:
        raise RuntimeError(f"Multiple {name} matches under {root}; use a more specific directory: {hits}")
    if hits: return hits[0]
    if required: raise FileNotFoundError(f"{name} not found under {root}")
    return None


def sha256(path):
    h = hashlib.sha256()
    with Path(path).open("rb") as f:
        for block in iter(lambda: f.read(8*1024*1024), b""): h.update(block)
    return h.hexdigest()


def indexed_shards(root):
    root = Path(root)
    index = json.loads((root / "model.safetensors.index.json").read_text())
    names = sorted(set(index["weight_map"].values()))
    if not names: raise RuntimeError(f"Empty weight index: {root}")
    for name in names:
        rel = Path(name)
        if rel.is_absolute() or ".." in rel.parts:
            raise RuntimeError(f"Invalid shard path: {name}")
        p = root / rel
        if not p.is_file() or p.stat().st_size < 8:
            raise RuntimeError(f"Missing/empty shard: {p}")
    return index, names


def prepare_draft_view(target, source_root, work_root):
    """Adapt metadata only; link original dataset weights without copying them."""
    target, source_root, work_root = map(Path, (target, source_root, work_root))
    configs = [source_root / "config.json"] if (source_root / "config.json").is_file() else []
    configs += sorted(p for p in source_root.rglob("config.json") if p not in configs)
    candidates = []
    for path in configs:
        cfg = json.loads(path.read_text())
        q = cfg.get("quantization_config", {})
        if q.get("quant_method") == "compressed-tensors" and "mtp_routed_experts" in q.get("config_groups", {}):
            candidates.append((path.parent, cfg))
    if len(candidates) != 1:
        raise RuntimeError(f"Expected one INT4 g32 MTP checkpoint under DRAFT_MODEL_DIR={source_root}; found {len(candidates)}")
    source, cfg = candidates[0]
    index, shards = indexed_shards(source)
    if not any(k.startswith("mtp.layers.0.mlp.experts.") for k in index["weight_map"]):
        raise RuntimeError("Draft index does not contain the expected MTP experts")
    cfg = copy.deepcopy(cfg)
    q = cfg["quantization_config"]
    group = q["config_groups"]["mtp_routed_experts"]
    w = group["weights"]
    if (w["num_bits"], w["group_size"], w["symmetric"]) != (4, 32, True):
        raise RuntimeError("Expected symmetric INT4 group32 draft experts")
    if group["targets"] not in (["RoutedExperts"], [EXPERT_TARGET]):
        raise RuntimeError(f"Unexpected draft target rules: {group['targets']}")
    if q.get("ignore", []) not in ([], [DENSE_IGNORE]):
        raise RuntimeError("Unexpected draft ignore rules")
    group["targets"] = [EXPERT_TARGET]
    q["ignore"] = [DENSE_IGNORE]
    # Content/path-specific directory makes notebook reruns idempotent without
    # overwriting an unrelated view. We never modify the read-only datasets.
    identity = json.dumps({"source": str(source.resolve()), "target": str(target.resolve()), "config": cfg}, sort_keys=True)
    suffix = hashlib.sha256(identity.encode()).hexdigest()[:16]
    view = work_root / f"draft-view-{suffix}"
    view.mkdir(parents=True, exist_ok=True)
    config_path = view / "config.json"
    config_text = json.dumps(cfg, indent=2) + "\n"
    if config_path.exists() or config_path.is_symlink():
        if config_path.is_symlink() or config_path.read_text() != config_text:
            raise RuntimeError(f"Unexpected existing draft-view config: {config_path}")
    else:
        config_path.write_text(config_text)
    links = {name: source / name for name in shards}
    links["model.safetensors.index.json"] = source / "model.safetensors.index.json"
    for name in ("tokenizer.json", "tokenizer_config.json", "chat_template.jinja", "preprocessor_config.json", "generation_config.json"):
        if (target / name).is_file(): links[name] = target / name
    for name, src in links.items():
        dest = view / name
        dest.parent.mkdir(parents=True, exist_ok=True)
        if dest.exists() or dest.is_symlink():
            if not dest.is_symlink() or dest.resolve() != src.resolve():
                raise RuntimeError(f"Unexpected existing draft-view file: {dest}")
        else:
            dest.symlink_to(src.resolve())
    print(f"Draft source: {source}\nSGLang draft view: {view} ({len(shards)} linked weight shards)")
    return view




def precache(*paths, times=1, delay=0, threads=16) -> None:
    time.sleep(delay)
    print(f'Precaching: Started...')
    start_time = time.time()

    CHUNK_SIZE = 32 * 1024 * 1024  # 128 MB

    chunks = []  # list of (path, offset, length)
    total_size = 0
    file_count = 0

    def _add_file(i: int, path: str) -> None:
        nonlocal total_size, file_count
        size = os.path.getsize(path)
        total_size += size
        file_count += 1
        for offset in range(0, max(size, 1), CHUNK_SIZE):
            length = min(CHUNK_SIZE, size - offset)
            chunks.append((i, path, offset, length))

    for i, path in enumerate(paths):
        try:
            if os.path.isfile(path):
                _add_file(i, path)
                continue
            for root, _, files in os.walk(path):
                for file_name in files:
                    file_path = os.path.join(root, file_name)
                    if os.path.isfile(file_path):
                        _add_file(i, file_path)
        except: pass

    chunks.sort()

    _local = threading.local()

    def _read_chunk(chunk: tuple) -> None:
        try:
            buf = _local.buf
        except AttributeError:
            _local.buf = buf = bytearray(CHUNK_SIZE)
        i, path, offset, _ = chunk
        try:
            with open(path, 'rb') as f:
                f.seek(offset)
                remaining = CHUNK_SIZE
                for i in range(1024):
                    n = f.readinto(buf)
                    if not n:
                        break
                    remaining -= n
                    if remaining <= 0: break
        except: pass

    with ThreadPoolExecutor(max_workers=threads) as pool:
        for _ in range(times):
            list(pool.map(_read_chunk, chunks))

    elapsed = time.time() - start_time
    print(f'Precaching: loaded {file_count} files ({total_size / 1e9:.2f} GB) in {elapsed:.2f} seconds.\n')



def _py_version(exe):
    try:
        out = subprocess.run([exe, "-c", "import sys, sysconfig, os; print(sys.version_info[0], sys.version_info[1], "
                              "int(os.path.isfile(os.path.join(sysconfig.get_paths()['include'], 'Python.h'))))"],
                             text=True, capture_output=True, timeout=30).stdout.split()
        return int(out[0]), int(out[1]), bool(int(out[2]))
    except Exception:
        return None


def _usable312(exe):
    v = _py_version(exe) if exe and os.path.isfile(exe) else None
    return v is not None and v[:2] == (3, 12) and v[2]   # headers are needed for Triton / JIT kernel builds


def find_python312():
    """A CPython 3.12 with headers: on the image, or a python-build-standalone build attached as an input."""
    cands = [shutil.which("python3.12"), "/usr/bin/python3.12", "/usr/local/bin/python3.12", "/opt/conda/bin/python3.12",
             *sorted(glob.glob("/opt/conda/envs/*/bin/python3.12")),
             *sorted(glob.glob("/root/.local/share/uv/python/cpython-3.12*/bin/python3.12")),
             "/tmp/py312/python/bin/python3.12"]
    for exe in cands:
        if _usable312(exe):
            return exe
    # python-build-standalone ("cpython-3.12.*-x86_64-unknown-linux-gnu-install_only.tar.gz"), as a tarball or as the
    # folder Kaggle unpacks it into. /kaggle/input drops exec bits, so it is copied to /tmp first.
    dest = Path("/tmp/py312")
    tars = sorted(p for p in Path("/kaggle/input").rglob("cpython-3.12*x86_64*linux-gnu*.tar.gz"))
    dirs = sorted(p.parents[1] for p in Path("/kaggle/input").rglob("python3.12")
                  if p.parent.name == "bin" and (p.parents[1] / "include").is_dir())
    if tars:
        import tarfile
        shutil.rmtree(dest, ignore_errors=True)
        dest.mkdir(parents=True)
        with tarfile.open(tars[0]) as tf:
            tf.extractall(dest, filter="tar") if sys.version_info >= (3, 12) else tf.extractall(dest)
    elif dirs:
        shutil.rmtree(dest, ignore_errors=True)
        shutil.copytree(dirs[0], dest / "python", symlinks=True)
    else:
        raise RuntimeError(
            "No Python 3.12 found. The Pennyroyal wheelhouse only has cp312 wheels. Attach a dataset with "
            "python-build-standalone 'cpython-3.12.<x>+<date>-x86_64-unknown-linux-gnu-install_only.tar.gz' "
            "(github.com/astral-sh/python-build-standalone/releases), or pin the notebook to a Python 3.12 Kaggle image.")
    exe = dest / "python/bin/python3.12"
    for p in (dest / "python/bin").iterdir():
        with contextlib.suppress(Exception):
            p.chmod(0o755)
    if not _usable312(str(exe)):
        raise RuntimeError(f"Attached Python 3.12 at {exe} does not run or lacks headers")
    return str(exe)


PY312 = find_python312()
print("server interpreter:", PY312, _py_version(PY312))


def _prepare_flashnext(MODEL_DIR, DRAFT_MODEL_DIR, WHEELHOUSE_DIR):
    # ---- validate notebook inputs / identify the offline bundle ----
    MODEL_DIR = str(Path(MODEL_DIR).expanduser().resolve())
    assert Path(MODEL_DIR).is_dir(), f"model dir not found: {MODEL_DIR}"
    assert CFG["CUDAGRAPH_MAXBS"] >= CFG["MAXREQ"], "CUDAGRAPH_MAXBS must cover MAXREQ"
    assert CFG["CHUNK"] > 0 and CFG["CHUNK"] % 64 == 0
    # Refuse to start a second server on an occupied port; do not kill other jobs.
    with socket.socket() as probe:
        if probe.connect_ex(("127.0.0.1", int(SERVED_MODEL_PORT))) == 0:
            raise RuntimeError(f"Port {SERVED_MODEL_PORT} is occupied; stop the existing server before rerunning")
    Path(PREFIX).mkdir(parents=True, exist_ok=True)
    Path(LOG).parent.mkdir(parents=True, exist_ok=True)
    WHEELS = find_unique(WHEELHOUSE_DIR, "wheels", directory=True)
    LOCK = find_unique(WHEELHOUSE_DIR, "requirements.lock")
    sglang_wheels = sorted(WHEELS.glob("sglang-*.whl"))
    assert len(sglang_wheels) == 1, f"Expected one SGLang wheel, found {sglang_wheels}"
    wheel = sglang_wheels[0]
    install_marker = Path(PREFIX) / "installed-bundle.txt"

    # ---- one-time offline install, isolated from the old mratsim environment ----
    install_env = dict(os.environ, UV_OFFLINE="1", UV_PYTHON_DOWNLOADS="never", PYTHONNOUSERSITE="1")
    install_env.pop("PYTHONPATH", None)
    prebuilt = next((p for p in Path("/kaggle/input").rglob("sgl-intel-prebuilt.tar*") if p.is_file()), None)
    if prebuilt is not None and not Path(SGLANG).exists():
        t_ext = time.time()
        print(f"=== extracting prebuilt SGLang + SM120 cache from {prebuilt} ===")
        if prebuilt.name.endswith(".zst"):
            subprocess.run(f"tar -I zstd -xf {prebuilt} -C {PREFIX}", shell=True, check=True)
        else:
            subprocess.run(f"tar -xf {prebuilt} -C {PREFIX}", shell=True, check=True)
        for lc in Path(VENV).rglob("libcuda.so"):
            lc.unlink(missing_ok=True)
        install_marker.write_text("install")
        print(f"=== extracted in {time.time() - t_ext:.1f}s ===")
    if not Path(SGLANG).exists() or not install_marker.is_file() or (_py_version(PYTHON) or (0, 0))[:2] != (3, 12):
        print("=== installing Pennyroyal (offline) ===")
        # Bootstrap uv directly from its wheel; no global pip changes/ensurepip.
        uv_wheels = sorted(WHEELS.glob("uv-*.whl"))
        assert len(uv_wheels) == 1, "Expected one bundled uv wheel"
        uv_binary = Path(PREFIX) / "bin/uv"
        uv_binary.parent.mkdir(parents=True, exist_ok=True)
        with zipfile.ZipFile(uv_wheels[0]) as archive:
            members = [n for n in archive.namelist() if Path(n).name == "uv" and not n.endswith("/")]
            assert len(members) == 1, "Cannot identify the Linux uv executable in its wheel"
            binary = archive.read(members[0])
            assert binary.startswith(b"\x7fELF"), "Bundled uv executable is not a Linux ELF binary"
            uv_binary.write_bytes(binary)
        uv_binary.chmod(0o755)
        uv = [str(uv_binary)]
        if Path(PYTHON).exists() and (_py_version(PYTHON) or (0, 0))[:2] != (3, 12):
            shutil.rmtree(VENV, ignore_errors=True)   # left over from an attempt with the wrong interpreter
        if not Path(PYTHON).exists():
            run(uv + ["venv", "--python", PY312, VENV], env=install_env)
        install = uv + ["pip", "install", "--python", PYTHON, "--no-index", "--find-links", str(WHEELS)]
        run(install + ["-r", str(LOCK)], env=install_env)
        run(install + ["--reinstall", "--no-deps", str(wheel)], env=install_env)
        install_marker.write_text('install')
    else:
        print(f"Matching offline bundle already installed at {VENV}")

    # ---- bundled CUDA toolkit and linker symlinks ----
    cu13 = sorted(Path(VENV).glob("lib/python*/site-packages/nvidia/cu13"))
    if not cu13 or not (cu13[0] / "bin/nvcc").is_file():
        raise RuntimeError("Bundled CUDA 13 nvcc missing; check that the complete Pennyroyal wheelhouse was uploaded")
    CUDA_HOME = str(cu13[0])
    libdir = Path(CUDA_HOME) / "lib"
    lib64 = Path(CUDA_HOME) / "lib64"
    if not lib64.exists() and not lib64.is_symlink(): lib64.symlink_to("lib")
    for so in sorted(libdir.glob("*.so.*")):
        link = libdir / re.sub(r"\.so\..*$", ".so", so.name)
        if not link.exists() and not link.is_symlink(): link.symlink_to(so.name)
    assert (libdir / "libcudart.so").exists(), "libcudart.so missing: JIT linker cannot find CUDA runtime"
    if not (libdir / "libcuda.so").exists():
        candidates = []
        for directory in ("/usr/local/nvidia/lib64", "/usr/local/nvidia/lib", "/usr/lib/x86_64-linux-gnu", "/usr/lib64"):
            candidates += sorted(p for p in Path(directory).glob("libcuda.so*") if p.is_file())
        if not candidates:
            code = 'import torch; torch.cuda.init(); print(open("/proc/self/maps").read())'
            maps = run([PYTHON, "-c", code], env=install_env).stdout
            candidates = [Path(p) for p in re.findall(r"(/[^\s]*libcuda\.so[^\s]*)", maps)]
        if not candidates: raise RuntimeError("GPU driver libcuda.so not found")
        link = libdir / "libcuda.so"
        if link.is_symlink(): link.unlink()
        link.symlink_to(candidates[0].resolve())
    CXX = next((c for c in ("g++-15", "g++-14", "g++-13", "g++-12", "g++-11", "g++") if shutil.which(c)), None)
    assert CXX, "Host C++ compiler not found"
    CC = CXX.replace("g++", "gcc")
    assert shutil.which(CC), f"Matching C compiler missing: {CC}"

    # ---- runtime environment ----
    env = dict(os.environ)
    env.pop("PYTHONPATH", None)
    cache = f"{PREFIX}/cache"
    for name in ("huggingface", "torch", "torchinductor", "triton", "flashinfer", "cuda", "sglang/jit"):
        Path(cache, name).mkdir(parents=True, exist_ok=True)
    env.update({
        "PYTHONNOUSERSITE": "1", "HF_HUB_OFFLINE": "1", "TRANSFORMERS_OFFLINE": "1",
        "HF_DATASETS_OFFLINE": "1", "UV_OFFLINE": "1", "UV_PYTHON_DOWNLOADS": "never",
        "PYTORCH_CUDA_ALLOC_CONF": "expandable_segments:True",
        "CUDA_HOME": CUDA_HOME, "CUDACXX": f"{CUDA_HOME}/bin/nvcc",
        "PATH": f"{CUDA_HOME}/bin:{VENV}/bin:" + env.get("PATH", ""),
        "LD_LIBRARY_PATH": f"{CUDA_HOME}/lib64:{CUDA_HOME}/lib:" + env.get("LD_LIBRARY_PATH", ""),
        "CC": CC, "CXX": CXX, "CUDAHOSTCXX": CXX,
        "TORCH_CUDA_ARCH_LIST": "12.0",
        "HF_HOME": f"{cache}/huggingface", "XDG_CACHE_HOME": cache,
        "TORCH_HOME": f"{cache}/torch", "CUDA_CACHE_PATH": f"{cache}/cuda",
        "TORCHINDUCTOR_CACHE_DIR": f"{cache}/torchinductor", "TRITON_CACHE_DIR": f"{cache}/triton",
        "FLASHINFER_WORKSPACE_BASE": f"{cache}/flashinfer",
        "SGLANG_CACHE_DIR": f"{cache}/sglang", "SGLANG_JIT_CACHE_DIR": f"{cache}/sglang/jit",
        "SGLANG_ALLOW_OVERWRITE_LONGER_CONTEXT_LEN": "1",
        "OMP_NUM_THREADS": "8", "MKL_NUM_THREADS": "8", "TOKENIZERS_PARALLELISM": "false",
        "MAX_JOBS": "8", "CMAKE_BUILD_PARALLEL_LEVEL": "8",
        "FLASHINFER_NINJA_JOBS": "8", "FLASHINFER_NVCC_THREADS": "2", "TORCHINDUCTOR_COMPILE_THREADS": "8",
        "SGLANG_ENABLE_SM120_LOWM_BF16_GEMM": "1", "SGLANG_SM120_ONLINE_MXFP8": "0",
        "SGLANG_SM120_LOWM_FP8_WEIGHT": "0", "SGLANG_SM120_LM_HEAD_FP8": "0",
        "SGLANG_MAMBA_CONV_DTYPE": "bfloat16", "SGLANG_NUMA_BIND_V2": "false",
        "SGLANG_MM_PREPROCESS_DEVICE": "cpu", "NUMPY_MADVISE_HUGEPAGE": "0",
    })
    run([str(Path(CUDA_HOME) / "bin/nvcc"), "--version"], env=env)
    print("Host compiler:", CXX)
    # Report the optional later caching patch. This cell does not modify wheel code.
    run([PYTHON, "-c", "import sglang, torch; "
         "print('sglang', sglang.__version__, '| torch', torch.__version__); "
         "assert torch.cuda.is_available(), 'CUDA unavailable'; "
         "print('GPU:', torch.cuda.get_device_name(0), 'capability:', torch.cuda.get_device_capability(0))"],
        env=env)

    # ---- validate target and create the read-only draft's SGLang view ----
    target_cfg = json.loads(Path(MODEL_DIR, "config.json").read_text())
    q = target_cfg.get("quantization_config", {})
    assert q.get("quant_method") == "auto-round" and q.get("bits") == 4, "MODEL_DIR must be the Intel/albucino AutoRound INT4 checkpoint"
    _, target_shards = indexed_shards(MODEL_DIR)
    print("Target:", MODEL_DIR, "| shards:", len(target_shards), "| PLE dtype:", target_cfg.get("text_config", {}).get("ple_embedding_dtype", "checkpoint default (typically BF16)"))
    DRAFT_VIEW = None
    if CFG["SPEC"]:
        assert Path(DRAFT_MODEL_DIR).is_dir(), f"draft dir not found: {DRAFT_MODEL_DIR}"
        DRAFT_VIEW = prepare_draft_view(MODEL_DIR, DRAFT_MODEL_DIR, PREFIX)

    # ---- assemble Pennyroyal / AutoRound launch arguments ----
    graph_bs = sorted({1, 2, 4, 7, 8, 9, 10, CFG["MAXREQ"], CFG["CUDAGRAPH_MAXBS"]})
    graph_bs = [n for n in graph_bs if n <= CFG["CUDAGRAPH_MAXBS"]]
    args = [SGLANG, "serve", "--model-path", MODEL_DIR, "--load-format", "safetensors",
        "--model-loader-extra-config", '{"enable_multithread_load":false}',
        "--served-model-name", str(CFG["SERVED_NAME"]), "--host", "127.0.0.1",
        "--port", str(SERVED_MODEL_PORT), "--tensor-parallel-size", "1",
        "--dtype", "bfloat16", "--quantization", "auto-round",
        "--kv-cache-dtype", CFG["KVDTYPE"], "--mem-fraction-static", str(CFG["MEMFRAC"]),
        "--context-length", str(CFG["CTX"]), "--page-size", "64",
        "--max-running-requests", str(CFG["MAXREQ"]), "--chunked-prefill-size", str(CFG["CHUNK"]),
        "--max-prefill-tokens", str(CFG["MAX_PREFILL"]),
        "--cuda-graph-max-bs-decode", str(CFG["CUDAGRAPH_MAXBS"]),
        "--cuda-graph-bs-decode", *map(str, graph_bs),
        "--mamba-ssm-dtype", CFG["SSM_DTYPE"], "--max-mamba-cache-size", str(CFG["MAMBA_CACHE"]),
        "--mamba-radix-cache-strategy", CFG["MAMBA_RADIX"], "--mamba-track-interval", "64",
        "--mamba-backend", CFG["LINEAR_BACKEND"],
        "--linear-attn-decode-backend", CFG["LINEAR_BACKEND"],
        "--linear-attn-prefill-backend", CFG["LINEAR_BACKEND"],
        "--moe-runner-backend", "auto", "--ple-offload-embedding", "--trust-remote-code",
        "--mm-feature-transport", "cpu", "--image-processor-backend", "pil",
        "--reasoning-parser", "qwen3", "--tool-call-parser", "qwen3_coder",
        "--default-chat-template-kwargs", '{"preserve_thinking":true}',
        "--watchdog-timeout", "1800", "--schedule-policy", "lpm", "--warmups", "structured_output",
        "--enable-cache-report", "--enable-metrics", "--enable-request-time-stats-logging"]
    if CFG["PREFETCH_CHECKPOINTS"]: args += ["--weight-loader-prefetch-checkpoints"]
    if CFG["DROP_CACHE_AFTER_LOAD"]: args += ["--weight-loader-drop-cache-after-load"]
    tmpl = Path(MODEL_DIR, "chat_template.jinja")
    if tmpl.is_file(): args += ["--chat-template", str(tmpl)]
    if not CFG["AUTOTUNE"]: args += ["--disable-flashinfer-autotune"]
    if CFG["GDN_MTP_CACHE_MODE"]: args += ["--gdn-mtp-cache-mode", CFG["GDN_MTP_CACHE_MODE"]]
    if CFG["SPEC"]:
        args += ["--speculative-algorithm", "NEXTN", "--speculative-num-steps", str(CFG["SPEC_STEPS"]),
            "--speculative-eagle-topk", "1", "--speculative-num-draft-tokens", str(CFG["SPEC_STEPS"]+1),
            "--speculative-draft-model-path", str(DRAFT_VIEW),
            "--speculative-draft-model-quantization", "compressed-tensors", "--speculative-moe-runner-backend", "auto",
            "--speculative-draft-kv-cache-dtype", CFG["KVDTYPE"],
            "--speculative-accept-threshold-single", str(CFG["SPEC_ACCEPT_SINGLE"]),
            "--speculative-accept-threshold-acc", str(CFG["SPEC_ACCEPT_ACC"])]
        if CFG["FRSPEC"]:
            tok = find_unique(WHEELHOUSE_DIR, "hot_tokens_64k.pt", required=False)
            if tok is None: tok = find_unique(WHEELHOUSE_DIR, "flash-next-64k.pt")
            assert sha256(tok) == TOKEN_MAP_SHA, "Wrong FR-Spec map; use the map from the pinned Pennyroyal bundle"
            assert sha256(Path(MODEL_DIR, "tokenizer.json")) == TOKENIZER_SHA, "Tokenizer differs from the FR-Spec map; set CFG['FRSPEC']=False"
            args += ["--speculative-token-map", str(tok)]


    return args, env


def _flash_healthy(timeout=2.0):
    try:
        with urllib.request.urlopen(f"{FLASH_URL}/health", timeout=timeout) as r:
            return r.status == 200
    except Exception:
        return False


FLASH_PROC = None
FLASH_ARGS = FLASH_ENV = None


def launch_flash():
    """Start (or restart) the SGLang server process in the background; returns the Popen."""
    global FLASH_PROC
    with open(LOG, "ab", buffering=0) as logf:
        FLASH_PROC = subprocess.Popen(FLASH_ARGS, env=FLASH_ENV, stdout=logf, stderr=subprocess.STDOUT,
                                      start_new_session=True)
    print(f"SGLang pid {FLASH_PROC.pid} -> {LOG} (launched at {time.time() - NOTEBOOK_START_TIME:.0f}s)")
    return FLASH_PROC


def show_log_tail(n=6000):
    with contextlib.suppress(Exception):
        with open(LOG, "rb") as f:
            f.seek(0, 2)
            f.seek(max(0, f.tell() - n))
            print(f.read().decode(errors="replace"))


if not (RERUN or FULL_COMMIT):
    print("commit run (not a competition rerun): the model server starts only in the rerun")
elif _flash_healthy():
    print("Flash-Next server already running; reusing it")
else:
    precache(str(WHEELHOUSE_DIR))   # wheels first (the install reads them), weights stream in meanwhile
    FLASH_ARGS, FLASH_ENV = _prepare_flashnext(str(FLASH_MODEL_DIR), str(FLASH_DRAFT_DIR or ""), str(WHEELHOUSE_DIR))
    threading.Thread(target=precache, args=(str(FLASH_MODEL_DIR), str(FLASH_DRAFT_DIR or FLASH_MODEL_DIR)),
                     kwargs={"threads": 3}, daemon=True).start()
    print("\n" + shlex.join(FLASH_ARGS) + "\n")
    launch_flash()


#### [9] markdown ####
## 3. Model backends

#### [10] code ####
# From GGA: QwenFN agent by nihilisticneuralnet (Version 4): https://www.kaggle.com/code/nihilisticneuralnet/gga-qwenfn-agent?scriptVersionId=373376666
# 3. Model backend: Qwen3.8-Flash-Next over SGLang's OpenAI-compatible API, plus a manager that waits for the server
#    and relaunches it if it dies.
import base64, contextlib, io, json, os, re, signal, threading, time, urllib.request
from PIL import Image


COACH_THINK = 2000        # tokens of coach reasoning on deep calls (v32 cap: avoids 32s blowups)
COACH_THINK_FAST = 1300   # tokens of coach reasoning on routine turns & healthy controller checks
V34_COACH_CACHE_FB = True # fast structured fallback without mutating user image turn
V34_ADAPTIVE_THINK = True # use COACH_THINK_FAST on routine turns / healthy controller checks
COACH_STATS = {'calls': 0, 'fallbacks': 0, 'think_chars': 0, 'seconds': 0.0}


CONVO_TRIM_AT = 44000   # tokens (prompt + reply of the coach's last call): past this the conversation is cut
CONVO_KEEP_PAIRS = 3    # ... back to its last exchanges (older images dropped, brief + journal up front)
COACH_STATS.update(prompt_tokens=0, cached_tokens=0, trims=0, errors=0, think_in_content=0)
CONVO_THINK_IN_CONTENT = False   # set if the server refuses reasoning_content in earlier assistant turns


class CoachConvo:
    """One game's coach conversation: user turns and the coach's replies with their reasoning, appended and
    never rewritten between trims, so SGLang reuses the cached prefix."""

    def __init__(self):
        self.messages, self.turns, self.trims, self.tokens = [], 0, 0, 0

    def add(self, user, out, thought, size):
        a = {'role': 'assistant', 'content': out}
        if thought and CONVO_THINK_IN_CONTENT:
            a['content'] = '<think>\n' + thought + '\n</think>\n\n' + out
        elif thought:
            a['reasoning_content'] = thought
        self.messages += [user, a]
        self.turns += 1
        self.tokens = size


class FlashNextBackend:
    """Qwen3.8-Flash-Next (125B MoE, 6B active) behind SGLang's OpenAI-compatible API; thinking off, greedy."""
    name = 'flashnext'
    # 6B active params + MTP drafting -> far faster replies than a dense 31B: more decisions, more planning
    timing = dict(ACT_SECONDS=0.25, PLAN_SECONDS=2.5, PLAN_EVERY_S=15.0, PLAN_MIN_GAP_S=6.0,
                  ACT_MAX_TOKENS=56, PLAN_MAX_TOKENS=1000)

    def __init__(self, url, model):
        self.url, self.model = url.rstrip('/'), model

    @staticmethod
    def _data_url(im):
        buf = io.BytesIO()
        im.save(buf, format='JPEG', quality=90)
        return 'data:image/jpeg;base64,' + base64.b64encode(buf.getvalue()).decode()

    def generate(self, system, images, text, prefill, max_new, mode, budget=None, convo=None):
        if mode == 'plan' and convo is not None:
            return self._converse(convo, system, images, text, prefill, max_new, think_budget=budget)
        content = [{'type': 'image_url', 'image_url': {'url': self._data_url(im)}} for im in images]
        content.append({'type': 'text', 'text': text})
        body = {
            'model': self.model,
            'messages': [{'role': 'system', 'content': system}, {'role': 'user', 'content': content}],
            'temperature': 0.0, 'top_p': 1.0, 'top_k': 1, 'max_tokens': int(max_new),
            'chat_template_kwargs': {'enable_thinking': False},
            'skip_special_tokens': True,
        }
        if mode == 'line':
            body['stop'] = ['\n']
        if mode == 'plan' and COACH_THINK > 0:
            return self._think_plan(body, prefill, max_new)
        req = urllib.request.Request(f'{self.url}/v1/chat/completions', data=json.dumps(body).encode(),
                                     headers={'Content-Type': 'application/json'})
        with urllib.request.urlopen(req, timeout=15 if mode == 'line' else 60) as r:   # a hung actor call must not freeze a game for a minute
            msg = json.loads(r.read())['choices'][0]['message']
        out = (msg.get('content') or msg.get('reasoning_content') or '').strip()
        out = re.sub(r'(?s)<think>.*?</think>', '', out).strip()
        if prefill and not out.lstrip().upper().startswith(prefill.rstrip(':').upper()):
            out = prefill + ' ' + out
        return out

    def _post(self, body, timeout):
        req = urllib.request.Request(f'{self.url}/v1/chat/completions', data=json.dumps(body).encode(),
                                     headers={'Content-Type': 'application/json'})
        with urllib.request.urlopen(req, timeout=timeout) as r:
            return json.loads(r.read())['choices'][0]

    def _think_plan(self, body, prefill, max_new):
        t0 = time.time()
        tb = dict(body, temperature=0.6, top_p=0.95, top_k=20, max_tokens=COACH_THINK + int(max_new),
                  chat_template_kwargs={'enable_thinking': True})
        ch = self._post(tb, 150)
        msg = ch.get('message') or {}
        out = re.sub(r'(?s)<think>.*?</think>', '', (msg.get('content') or '')).strip()
        thought = (msg.get('reasoning_content') or '').strip()
        COACH_STATS['calls'] += 1
        COACH_STATS['think_chars'] += len(thought)
        if not out or ch.get('finish_reason') == 'length' or 'SCREEN' not in out.upper():
            COACH_STATS['fallbacks'] += 1
            fb = json.loads(json.dumps(body))
            last = fb['messages'][1]['content'][-1]
            last['text'] = (last['text'] + '\n\nYOUR ANALYSIS SO FAR (unfinished):\n' + thought[-3000:]
                            + '\n\nNow reply in exactly the required format.')
            out = ((self._post(fb, 60).get('message') or {}).get('content') or '').strip()
        COACH_STATS['seconds'] += time.time() - t0
        if prefill and not out.lstrip().upper().startswith(prefill.rstrip(':').upper()):
            out = prefill + ' ' + out
        return out

    def _post_full(self, body, timeout):
        req = urllib.request.Request(f'{self.url}/v1/chat/completions', data=json.dumps(body).encode(),
                                     headers={'Content-Type': 'application/json'})
        with urllib.request.urlopen(req, timeout=timeout) as r:
            d = json.loads(r.read())
        return d['choices'][0], d.get('usage') or {}

    def _converse(self, convo, system, images, text, prefill, max_new, think_budget=None):
        """A coach call inside the game's conversation (STATEFUL); the turn and reply are appended to it."""
        t0 = time.time()
        tb = int(think_budget) if (V34_ADAPTIVE_THINK and think_budget is not None) else int(COACH_THINK)
        user = {'role': 'user', 'content': [{'type': 'image_url', 'image_url': {'url': self._data_url(im)}}
                                            for im in images] + [{'type': 'text', 'text': text}]}
        body = {'model': self.model, 'messages': [{'role': 'system', 'content': system}] + convo.messages + [user],
                'temperature': 0.6, 'top_p': 0.95, 'top_k': 20, 'max_tokens': tb + int(max_new),
                'skip_special_tokens': True,
                'chat_template_kwargs': {'enable_thinking': True, 'preserve_thinking': True}}
        global CONVO_THINK_IN_CONTENT
        try:
            ch, usage = self._post_full(body, 150)
        except urllib.error.HTTPError as e:
            COACH_STATS['errors'] += 1
            if e.code in (400, 422) and not CONVO_THINK_IN_CONTENT and any('reasoning_content' in m for m in convo.messages):
                # the server refused the separate reasoning field: carry the reasoning inside the content
                CONVO_THINK_IN_CONTENT = True
                COACH_STATS['think_in_content'] = 1
                for m in convo.messages:
                    r = m.pop('reasoning_content', None)
                    if r:
                        m['content'] = '<think>\n' + r + '\n</think>\n\n' + m['content']
                body['messages'] = [{'role': 'system', 'content': system}] + convo.messages + [user]
                ch, usage = self._post_full(body, 150)
            else:
                convo.tokens = 10 ** 9  # a too-long conversation must not fail every call: trim before the next
                raise
        except Exception:
            COACH_STATS['errors'] += 1
            convo.tokens = 10 ** 9
            raise
        msg = ch.get('message') or {}
        out = re.sub(r'(?s)<think>.*?</think>', '', (msg.get('content') or '')).strip()
        thought = (msg.get('reasoning_content') or '').strip()
        COACH_STATS['calls'] += 1
        COACH_STATS['think_chars'] += len(thought)
        COACH_STATS['prompt_tokens'] += int(usage.get('prompt_tokens') or 0)
        COACH_STATS['cached_tokens'] += int((usage.get('prompt_tokens_details') or {}).get('cached_tokens') or 0)
        size = int(usage.get('prompt_tokens') or 0) + int(usage.get('completion_tokens') or 0)
        if not out or ch.get('finish_reason') == 'length' or 'SCREEN' not in out.upper():
            COACH_STATS['fallbacks'] += 1
            if V34_COACH_CACHE_FB:
                partial = {'role': 'assistant', 'content': out or '(thinking truncated)'}
                if thought:
                    if CONVO_THINK_IN_CONTENT:
                        partial['content'] = '<think>\n' + thought[-2800:] + '\n</think>\n\n' + partial['content']
                    else:
                        partial['reasoning_content'] = thought[-2800:]
                follow = {'role': 'user', 'content': 'Stop thinking and output ONLY the final formatted fields now '
                          '(SCREEN, SCORE, LEARNED, REFLECT, PLAN, MODE, ACT, CODE).'}
                fb = {'model': self.model,
                      'messages': [{'role': 'system', 'content': system}] + convo.messages + [user, partial, follow],
                      'temperature': 0.0, 'top_p': 1.0, 'top_k': 1, 'max_tokens': int(max_new),
                      'skip_special_tokens': True,
                      'chat_template_kwargs': {'enable_thinking': False, 'preserve_thinking': True}}
                try:
                    ch2, usage2 = self._post_full(fb, 60)
                except Exception:
                    fb = json.loads(json.dumps(body))
                    fb.update(temperature=0.0, top_p=1.0, top_k=1, max_tokens=int(max_new),
                              chat_template_kwargs={'enable_thinking': False, 'preserve_thinking': True})
                    last = fb['messages'][-1]['content'][-1]
                    last['text'] = (last['text'] + '\n\nYOUR ANALYSIS SO FAR (unfinished):\n' + thought[-3000:]
                                    + '\n\nNow reply in exactly the required format.')
                    ch2, usage2 = self._post_full(fb, 60)
            else:
                fb = json.loads(json.dumps(body))
                fb.update(temperature=0.0, top_p=1.0, top_k=1, max_tokens=int(max_new),
                          chat_template_kwargs={'enable_thinking': False, 'preserve_thinking': True})
                last = fb['messages'][-1]['content'][-1]
                last['text'] = (last['text'] + '\n\nYOUR ANALYSIS SO FAR (unfinished):\n' + thought[-3000:]
                                + '\n\nNow reply in exactly the required format.')
                ch2, usage2 = self._post_full(fb, 60)
            out2 = re.sub(r'(?s)<think>.*?</think>', '', ((ch2.get('message') or {}).get('content') or '')).strip()
            if out2:
                out = out2
            size = max(size, int(usage2.get('prompt_tokens') or 0) + int(usage2.get('completion_tokens') or 0))
        COACH_STATS['seconds'] += time.time() - t0
        if prefill and not out.lstrip().upper().startswith(prefill.rstrip(':').upper()):
            out = prefill + ' ' + out
        convo.add(user, out, thought, size)
        return out

    def _warmup_call(self, imgs, thinking=False):
        content = [{'type': 'image_url', 'image_url': {'url': self._data_url(im)}} for im in imgs]
        content.append({'type': 'text', 'text': 'Say ok.'})
        body = {
            'model': self.model,
            'messages': [{'role': 'system', 'content': 'Reply with one word.'}, {'role': 'user', 'content': content}],
            'temperature': 0.6 if thinking else 0.0,
            'top_p': 0.95 if thinking else 1.0,
            'top_k': 20 if thinking else 1,
            'max_tokens': 16 if thinking else 4,
            'chat_template_kwargs': {'enable_thinking': thinking, 'preserve_thinking': True} if thinking else {'enable_thinking': False},
            'skip_special_tokens': True,
        }
        if not thinking:
            body['stop'] = ['\n']
        self._post(body, 60)

    def warmup(self):
        # Pre-compile SGLang vision + prefill kernels for real Actor (16:10, 16:9) and full-res 3-image Thinking Coach
        im_16_10 = Image.new('RGB', (1024, 640), (40, 44, 52))
        im_16_9 = Image.new('RGB', (1024, 576), (36, 42, 48))
        self._warmup_call([im_16_10], thinking=False)
        self._warmup_call([im_16_9], thinking=False)
        self._warmup_call([im_16_10, im_16_10, im_16_10], thinking=True)


class BackendManager:
    """Waits for the SGLang server; relaunches it (once per crash, up to 2 times) if it dies mid-run."""

    def __init__(self):
        self.flash = FlashNextBackend(FLASH_URL, SERVED_MODEL_NAME)
        self.backend, self.state, self.errors, self.relaunches = None, 'starting', 0, 0
        self._last_poll = 0.0
        self.timing = FlashNextBackend.timing

    def _relaunch(self, why):
        print(f'SGLang problem: {why}')
        show_log_tail()
        if self.relaunches >= 2 or FLASH_ARGS is None:
            return
        self.relaunches += 1
        with contextlib.suppress(Exception):
            if FLASH_PROC is not None and FLASH_PROC.poll() is None:
                os.killpg(FLASH_PROC.pid, signal.SIGKILL)
                FLASH_PROC.wait(timeout=60)
        time.sleep(5)   # let the driver release GPU memory
        launch_flash()
        self.backend, self.state = None, 'starting'

    def ready(self):
        if self.state == 'ready':
            return True
        now = time.time()
        if now - self._last_poll < 3.0:
            return False
        self._last_poll = now
        if _flash_healthy(1.5):
            try:
                self.flash.warmup()
                self.backend, self.state, self.errors = self.flash, 'ready', 0
                print(f'Flash-Next ready at notebook {now - NOTEBOOK_START_TIME:.0f}s')
                return True
            except Exception as e:
                print('Flash-Next warm-up failed:', repr(e)[:200])
        if FLASH_PROC is not None and FLASH_PROC.poll() is not None:
            self._relaunch(f'server exited with code {FLASH_PROC.returncode}')
        return False

    def wait_until(self, deadline_s, poll=2.0):
        while time.time() - NOTEBOOK_START_TIME < deadline_s:
            if self.ready():
                return True
            if FLASH_PROC is not None and FLASH_PROC.poll() is not None and self.relaunches >= 2:
                raise RuntimeError('SGLang keeps exiting; see /kaggle/working/serve.log')
            time.sleep(poll)
        return self.ready()

    def generate(self, *args, **kwargs):
        try:
            out = self.flash.generate(*args, **kwargs)
            self.errors = 0
            return out
        except Exception:
            self.errors += 1
            if self.errors >= 3 and not _flash_healthy(2.0):
                self.state, self.backend = 'starting', None
                if FLASH_PROC is not None and FLASH_PROC.poll() is not None:
                    self._relaunch(f'server exited with code {FLASH_PROC.returncode}')
            raise


if 'MANAGER' not in globals():
    MANAGER = BackendManager()


#### [11] markdown ####
## 4. The agent

#### [12] markdown ####
## Background coach (from lightningv08)

The planner ("coach") runs in the background, as in lightningv08's notebook
[0.294 Qwen3.8-Flash-Next 125B background coach](https://www.kaggle.com/code/lightningv08/0-294-qwen3-8-flash-next-125b-background-coach).
Only one coach request is outstanding at a time; the actor keeps acting on every step while it runs.
A coach reply goes into the actor's notes; the actor still sees the current frame, so a stale menu hint meets a fresh screen.
A reply that lands more than 12 s of game time after its request started is discarded.
The coach's own ACT line is not executed.
Everything else in this notebook is gga-qwen-start unchanged.


#### [13] code ####
# From GGA: QwenFN agent by nihilisticneuralnet (Version 4): https://www.kaggle.com/code/nihilisticneuralnet/gga-qwenfn-agent?scriptVersionId=373376666
# ======================================================================================================
# Generalist Gaming Agent — planner/actor harness around Qwen3.8-Flash-Next
#
# Problem notes
#  - Metric: per game, progress mapped to [0,1] between "do nothing" (0) and a human baseline (1), capped;
#    mean over 16 hidden games decides the rank. Rewards: never idling, escaping menus/game-over fast,
#    understanding unseen rules, and sustained input. Being stuck = 0.
#  - Real-time: 20 fps, decision point every 200 ms, the game never waits. A VLM answers in ~1 s, so
#    one-key-per-reply play wastes ~80% of game time. The `sequence` tool runs a timed input program
#    while the model thinks -> every reply is a 1-2 s program.
#  - Only pixels + a brief reach the agent for 28/32 games; score is read from the screen by the model.
#
# Design (chosen over: RL/decision model — no training signal for unseen games; one big JSON call per
#   step — too many tokens/slow; free chain-of-thought each step — 5-10 s latency kills real-time play)
#  0. MODEL: Qwen3.8-Flash-Next (125B MoE, 6B active, MTP drafting) on SGLang — the same serving stack as the
#     ARC-AGI-3 milestone-2 winner — behind MANAGER (local OpenAI-compatible API, greedy, thinking off).
#  1. ACTOR (every step, ~0.3 s): screenshot + brief + planner notes + input/effect log -> ONE line of a
#     compact command language (~15-25 tokens instead of ~50 JSON tokens), compiled to a `sequence`.
#  2. PLANNER (game start, every 20 s, on stagnation or scene change, ~2 s): 3 screenshots across the
#     last ~8 s + log -> SCREEN/SCORE/LEARNED/PLAN notes (persistent world model, as in the ARC-3
#     winners' harness) + an immediate action.
#  3. GUARDS: frame-diff feedback for every input, a soft no-op memory (screen hash + input that changed
#     nothing, adapted from the ARC-3 noop_repeat_guard), loop detection, refusal tracking with a
#     fallback to single-tool actions, and a deterministic scripted "unstick" cycle for frozen screens.
#  4. PERCEPTION (from GUI-grounding work): faint 0-999 axis grid on every screenshot (axis-grid scaffold).
#  4b. REFLECTION (Gemini-Plays-Pokemon critic, GameVerse failure reflection): the planner reviews the
#     input/effect log like a replay and records causes of lost lives / stalls in LEARNED.
#  4c. SPEED: 6B-active MoE + MTP speculative decoding, newline stop for the actor, no chat history
#     (constant prompt length), server warm-up before the first game.
#  5. DETERMINISM: greedy decoding, one request at a time, replies padded to fixed wall-time slots
#     (ACT_SECONDS / PLAN_SECONDS), all triggers depend on game time and pixels only, no threads.
# ======================================================================================================
import contextlib, dataclasses, io, re, time, hashlib
from collections import deque

import numpy as np
from PIL import Image, ImageDraw, ImageFont
from gga.protocol import Action

try:
    from gga.protocol import NAMED_KEYS as _NAMED_KEYS
    NAMED_KEYS = {str(k) for k in _NAMED_KEYS}
except Exception:
    NAMED_KEYS = set()
NAMED_LOWER = {k.lower(): k for k in NAMED_KEYS}

# ---- closed-loop controllers written by the coach (after AutoPILOT, Zhao et al. 2026) -----------------
# The actor answers every ~0.5 s, far too slow for shooters, dodging, steering or paddle games. The coach may
# write a small Python function `control(s)` that runs on every observation (every 0.2 s grid point) between
# model replies and plays from the pixels: find objects by colour or motion, aim, steer, dodge. It hands back
# to the actor on a frozen screen, a scene change (menu / game over), a refused input, an error, a slow call,
# 'DONE', or when the coach has not renewed it for CTL_MAX_S.
import ast as _ast
import builtins as _builtins
import collections as _collections
import math as _math
import random as _random
import re as _re
import sys as _sys
import time as _time

import numpy as _np
from PIL import Image as _Image

CTL_SIDE = 256          # long side (px) of the controller's view of the game area; coordinates are on the 0-999 grid
CTL_CELL = 4            # blobs: pixels within one 4 px cell of each other belong to one blob
CTL_TOL = 30            # default colour tolerance (largest |difference| over R, G, B)
CTL_MAX_S = 75.0        # a controller runs at most this long (game time) without the coach renewing it
CTL_MAX_ERR = 3         # consecutive failing calls before the controller is dropped
CTL_SLOW_S = 0.12       # a call taking longer than this is a failure
CTL_MAX_LINES = 20000   # lines of controller code one call may execute
CTL_RESEND_S = 1.0      # an unchanged command is re-sent after this long (open-ended holds last 1.6 s)
CTL_SRC_MAX = 3000      # longest controller source accepted (characters, without comment lines)
CTL_STILL = 8           # calls (0.2 s each) without a changed pixel in the game area before handing back
CTL_STILL_PX = 4        # fewer changed pixels (|diff| > CTL_TOL) than this between two calls = no change
CTL_TRACE = 50          # recent calls summarised for the coach (what each query found, what was sent)
CTL_STATIC_S = 5.0      # pixels unchanged this long are static (HUD text, labels, walls): blob.static
CTL_TRACK_R = 120       # largest move (0-999 grid) of one object between two observations that is still tracked
CTL_ME_N = 10           # unambiguous observations of an object before it can be called the player
CTL_ME_EV = 3           # ... over which the movement keys changed at least this many times
CTL_ME_R = 0.75         # correlation of its motion (relative to the scene) with the movement keys
CTL_SHIFT_MIN = 0.12    # phase-correlation peak below which the scene's shift is unknown (no evidence then)

# ---- v34 feature toggles (all False = exact v32 0.401 baseline for paired A/B eval) -------------------
V34_CTL_V2 = True            # fast motion mask, moving-color palette, 3-frame trial(), CtlState skills, code-fence parse fix
V34_TURNS_V3 = True          # faster turn settle, half-token turn images, safe kb turns, anim-safe tap spacing, hard live bailout
V34_DRAG_FIX = True          # native GGA drag (x,y,x2,y2) + commit window + scroll(dy=0) guard
V34_SCORE_STAGNATION = True  # strict numeric SCORE parser, peak score memory, live-mode 45s stagnation warning
V34_CYCLE_LOOP = True        # detect period-2/3 screen and alternating-command cycles
V34_FAST_START = True        # static opening check + strict StartStep cap (never hijacks live gameplay)
SCORE_STAGNANT_S = 45.0
SCORE_STAGNANT_TURNS = 3

_SAFE_BUILTINS = {k: getattr(_builtins, k) for k in (
    'abs', 'min', 'max', 'len', 'range', 'sorted', 'enumerate', 'zip', 'int', 'float', 'round', 'sum', 'any', 'all',
    'list', 'dict', 'tuple', 'set', 'bool', 'str', 'isinstance', 'reversed', 'map', 'filter', 'divmod', 'pow',
    'hasattr', 'callable', 'next', 'iter', 'ord', 'chr', 'repr', 'format', 'frozenset', 'slice', 'hex', 'bin',
    'Exception', 'ValueError', 'IndexError', 'KeyError', 'ZeroDivisionError', 'TypeError')}
_SAFE_BUILTINS['print'] = lambda *a, **k: None
_BAD_NAMES = {'eval', 'exec', 'compile', 'open', 'input', 'globals', 'locals', 'vars', 'getattr', 'setattr',
              'delattr', 'breakpoint', 'exit', 'quit', 'help', 'memoryview', 'type', 'object', 'super', 'dir'}
_BAD_NODES = (_ast.Import, _ast.ImportFrom, _ast.While, _ast.AsyncFunctionDef, _ast.Await, _ast.Yield,
              _ast.YieldFrom, _ast.Global, _ast.Nonlocal, _ast.ClassDef, _ast.With, _ast.AsyncWith, _ast.AsyncFor)
_MATH_NAMES = {k: getattr(_math, k) for k in dir(_math) if not k.startswith('_')}
_IMPORT_OK = _re.compile(r'^\s*(import\s+(math|random)(\s+as\s+\w+)?|from\s+(math|random)\s+import\s+[\w\s,*]+)\s*$')
_FIELD = _re.compile(r'^\s*\**\s*(SCREEN|SCORE|LEARNED|REFLECT|PLAN|MODE|ACT|CODE)\s*\**\s*:', _re.I)
_CTL_FILE = '<controller>'


class Blob:
    """A connected patch of pixels; x, y = centre, w, h = size, x0..y1 = box, all on the 0-999 grid; n = pixels."""
    __slots__ = ('x', 'y', 'w', 'h', 'n', 'x0', 'y0', 'x1', 'y1', 'r', 'g', 'b', 'static')

    def __init__(self, x, y, w, h, n, x0, y0, x1, y1, r=0, g=0, b=0, static=False):
        self.x, self.y, self.w, self.h, self.n = x, y, w, h, n
        self.x0, self.y0, self.x1, self.y1 = x0, y0, x1, y1
        self.r, self.g, self.b = r, g, b                # mean colour
        self.static = static                            # unchanged for CTL_STATIC_S (HUD, text, walls)

    @property
    def rgb(self):
        return (self.r, self.g, self.b)

    def __repr__(self):
        return f'({self.x},{self.y} {self.w}x{self.h}{" static" if self.static else ""})'

    # controllers written for (x, y) tuples work too: p[0], p[1] (p[2], p[3] = w, h), x, y = p, p['x']
    def __getitem__(self, k):
        if isinstance(k, str):
            if k not in Blob.__slots__ and k != 'rgb':
                raise KeyError(k)
            return getattr(self, k)
        return (self.x, self.y, self.w, self.h)[k]

    def __iter__(self):
        return iter((self.x, self.y))


def _make_point(x, y, w=1, h=1):
    ix, iy = int(round(float(x))), int(round(float(y)))
    iw, ih = max(1, int(round(float(w)))), max(1, int(round(float(h))))
    return Blob(ix, iy, iw, ih, 1, ix, iy, ix + iw - 1, iy + ih - 1)


def ctl_view(frame, fbox=None):
    """Keep the most distinct RGB pixel per k x k block, with bounded int16 scratch arrays (2.9x faster)."""
    im = frame.crop(fbox) if fbox else frame
    pixels = _np.asarray(im.convert('RGB'))
    h, w, _ = pixels.shape
    k = max(1, min(h, w, -(-max(w, h) // CTL_SIDE)))
    if k == 1:
        return pixels.astype(_np.int16)
    H2, W2 = (h // k) * k, (w // k) * k
    pixels = pixels[:H2, :W2]
    sample = pixels[::2 * k, ::2 * k].reshape(-1, 3).astype(_np.int16)
    q = sample >> 4
    code = (q[:, 0] << 8) | (q[:, 1] << 4) | q[:, 2]
    vals, counts = _np.unique(code, return_counts=True)
    bg = sample[code == vals[counts.argmax()]].mean(0).astype(_np.int16)
    distance = _np.empty((H2, W2), dtype=_np.int16)
    scratch = _np.empty_like(distance)
    _np.subtract(pixels[..., 0], bg[0], dtype=_np.int16, out=distance)
    _np.abs(distance, out=distance)
    for channel in (1, 2):
        _np.subtract(pixels[..., channel], bg[channel], dtype=_np.int16, out=scratch)
        _np.abs(scratch, out=scratch)
        _np.maximum(distance, scratch, out=distance)
    blocks = distance.reshape(H2 // k, k, W2 // k, k).transpose(0, 2, 1, 3).reshape(H2 // k, W2 // k, k * k)
    by, bx = _np.divmod(blocks.argmax(-1), k)
    yy = _np.arange(H2 // k)[:, None] * k + by
    xx = _np.arange(W2 // k)[None, :] * k + bx
    return pixels[yy, xx].astype(_np.int16)


def ctl_blobs(mask, limit=40, min_n=1, img=None, static=None):
    """Blobs of a boolean (h, w) mask, largest first (8-connected 4 px cells, so fragments within a cell join);
    with img (h, w, 3) each blob also gets its mean colour; with static (h, w) bool, blob.static = at least 90% of
    its pixels are static."""
    h, w = mask.shape
    C = CTL_CELL
    H2, W2 = -(-h // C) * C, -(-w // C) * C
    m = _np.zeros((H2, W2), bool)
    m[:h, :w] = mask
    cm = m.reshape(H2 // C, C, W2 // C, C).any(axis=(1, 3))
    ys, xs = _np.nonzero(cm)
    if len(ys) == 0:
        return []
    on = set(zip(ys.tolist(), xs.tolist()))
    lab = _np.zeros(cm.shape, _np.int32)
    n = 0
    for cell in list(on):
        if cell not in on:
            continue
        n += 1
        on.discard(cell)
        stack = [cell]
        while stack:
            cy, cx = stack.pop()
            lab[cy, cx] = n
            for nb in ((cy - 1, cx - 1), (cy - 1, cx), (cy - 1, cx + 1), (cy, cx - 1), (cy, cx + 1),
                       (cy + 1, cx - 1), (cy + 1, cx), (cy + 1, cx + 1)):
                if nb in on:
                    on.discard(nb)
                    stack.append(nb)
    plab = _np.repeat(_np.repeat(lab, C, 0), C, 1)[:h, :w]
    plab = _np.where(mask, plab, 0).ravel()
    cnt = _np.bincount(plab, minlength=n + 1)
    order = [int(i) for i in _np.argsort(-cnt[1:], kind='stable') + 1 if cnt[i] >= min_n][:limit]
    if not order:
        return []
    X = _np.tile(_np.arange(w), h)
    Y = _np.repeat(_np.arange(h), w)
    sx = _np.bincount(plab, weights=X, minlength=n + 1)
    sy = _np.bincount(plab, weights=Y, minlength=n + 1)
    sel = plab > 0
    lb, xb, yb = plab[sel], X[sel], Y[sel]
    x0 = _np.full(n + 1, w)
    y0 = _np.full(n + 1, h)
    x1 = _np.zeros(n + 1, int)
    y1 = _np.zeros(n + 1, int)
    _np.minimum.at(x0, lb, xb)
    _np.minimum.at(y0, lb, yb)
    _np.maximum.at(x1, lb, xb)
    _np.maximum.at(y1, lb, yb)
    if img is not None and img.shape[:2] == (h, w):
        px = img.reshape(-1, 3)[sel]
        col = [_np.bincount(lb, weights=px[:, j], minlength=n + 1) for j in range(3)]
    else:
        col = None
    stc = (_np.bincount(lb, weights=static.ravel()[sel].astype(_np.float64), minlength=n + 1)
           if static is not None and static.shape == (h, w) else None)
    gx, gy = 1000.0 / w, 1000.0 / h
    out = []
    for i in order:
        c = cnt[i]
        rgb = (int(col[0][i] / c), int(col[1][i] / c), int(col[2][i] / c)) if col is not None else (0, 0, 0)
        out.append(Blob(int((sx[i] / c + 0.5) * gx), int((sy[i] / c + 0.5) * gy),
                        max(1, int((x1[i] - x0[i] + 1) * gx)), max(1, int((y1[i] - y0[i] + 1) * gy)), int(c),
                        int(x0[i] * gx), int(y0[i] * gy), int((x1[i] + 1) * gx) - 1, int((y1[i] + 1) * gy) - 1,
                        *rgb, static=bool(stc is not None and stc[i] >= 0.9 * c)))
    return out


def ctl_motion_mask(cur, prev, tol=CTL_TOL):
    """Fast channel-wise motion mask (avoids 3D abs/max allocation)."""
    m = _np.abs(cur[..., 0] - prev[..., 0]) > tol
    m |= _np.abs(cur[..., 1] - prev[..., 1]) > tol
    m |= _np.abs(cur[..., 2] - prev[..., 2]) > tol
    return m


def ctl_color_mask(img, name):
    """Vectorized hue/saturation mask for a named colour (never confuses grey with green/red/blue)."""
    nm = str(name).strip().lower()
    nm = {'grey': 'gray', 'violet': 'purple', 'magenta': 'pink', 'aqua': 'cyan', 'lime': 'green', 'dark': 'black'}.get(nm, nm)
    r = img[..., 0].astype(_np.float32)
    g = img[..., 1].astype(_np.float32)
    b = img[..., 2].astype(_np.float32)
    mx = _np.maximum(_np.maximum(r, g), b)
    mn = _np.minimum(_np.minimum(r, g), b)
    df = mx - mn
    if nm == 'black':
        return mx < 45.0
    if nm == 'white':
        return (mx > 210.0) & (df < 42.0)
    if nm == 'gray':
        return (mx >= 45.0) & (mx <= 210.0) & (df < 28.0)
    sat = df / _np.maximum(mx, 1.0)
    alive = (mx > 55.0) & (df > 26.0) & (sat > 0.25)
    h = _np.zeros_like(mx)
    nz = df > 1e-3
    m_r = nz & (mx == r)
    m_g = nz & (~m_r) & (mx == g)
    m_b = nz & (~m_r) & (~m_g)
    h[m_r] = (60.0 * ((g[m_r] - b[m_r]) / df[m_r])) % 360.0
    h[m_g] = 60.0 * ((b[m_g] - r[m_g]) / df[m_g]) + 120.0
    h[m_b] = 60.0 * ((r[m_b] - g[m_b]) / df[m_b]) + 240.0
    if nm == 'red':
        return alive & ((h < 18.0) | (h >= 340.0))
    if nm == 'orange':
        return alive & (h >= 18.0) & (h < 45.0)
    if nm == 'yellow':
        return alive & (h >= 45.0) & (h < 72.0)
    if nm == 'green':
        return alive & (h >= 72.0) & (h < 165.0)
    if nm == 'cyan':
        return alive & (h >= 165.0) & (h < 200.0)
    if nm == 'blue':
        return alive & (h >= 200.0) & (h < 260.0)
    if nm == 'purple':
        return alive & (h >= 260.0) & (h < 305.0)
    if nm == 'pink':
        return alive & (h >= 305.0) & (h < 340.0)
    return _np.zeros(img.shape[:2], dtype=bool)


def ctl_still(cur, prev):
    """True when (almost) no pixel of the game area changed between two controller views."""
    if cur is None or prev is None or cur.shape != prev.shape:
        return False
    return int(ctl_motion_mask(cur, prev, CTL_TOL).sum()) < CTL_STILL_PX


_DIRS = {'a': (-1, 0), 'arrowleft': (-1, 0), 'left': (-1, 0), 'd': (1, 0), 'arrowright': (1, 0), 'right': (1, 0),
         'w': (0, -1), 'arrowup': (0, -1), 'up': (0, -1), 's': (0, 1), 'arrowdown': (0, 1), 'down': (0, 1)}


def ctl_keys_dir(cmd):
    """Unit direction (x, y on the 0-999 grid, y down) of the movement keys in a command line, or None:
    'hold d+w+Mouse 500 500' -> (0.71, -0.71); opposite keys cancel; no movement keys -> None."""
    if not cmd:
        return None
    dirs = {_DIRS[t] for t in _re.split(r'[\s;+,]+', str(cmd).lower()) if t in _DIRS}
    ux, uy = sum(d[0] for d in dirs), sum(d[1] for d in dirs)
    if ux == 0 and uy == 0:
        return None
    m = _math.hypot(ux, uy)
    return (ux / m, uy / m)


def _near_rgb(a, b, tol=48):
    return max(abs(a[0] - b[0]), abs(a[1] - b[1]), abs(a[2] - b[2])) <= tol


def _gray(v):
    return v[..., 0] * 0.299 + v[..., 1] * 0.587 + v[..., 2] * 0.114


_WIN = {}


def ctl_scene_shift(prev, cur, static=None):
    """(dx, dy, strength): how far (px) the scene as a whole moved from prev to cur, i.e. the camera scrolling.
    Candidate shifts are the top peaks of a phase correlation (static pixels, the HUD, left out); the one kept is
    the shift that explains most of the change between the two views, and only if it explains most of it and a
    sizeable part of the view (a few sprites moving together do not make a scroll).
    (0, 0, 1.0) = the scene did not scroll; strength 0 = unknown (a flash, a fade, a new screen)."""
    if prev is None or cur is None or prev.shape != cur.shape:
        return 0, 0, 0.0
    h, w = cur.shape[:2]
    area = h * w
    live = _np.ones((h, w), bool) if static is None or static.shape != (h, w) else ~static
    c0 = int(((_np.abs(cur - prev).max(-1) > CTL_TOL) & live).sum())
    if c0 < max(20, 0.03 * area):                  # little changed: sprites moved, the scene did not scroll
        return 0, 0, 1.0
    big = 0.0 if c0 >= 0.25 * area else 1.0       # a large unexplained change = unknown
    a, b = _gray(prev).astype(_np.float32), _gray(cur).astype(_np.float32)
    if not live.all():
        a[~live] = a[live].mean()
        b[~live] = b[live].mean()
    win = _WIN.get((h, w))
    if win is None:
        win = _WIN[(h, w)] = _np.outer(_np.hanning(h), _np.hanning(w)).astype(_np.float32)
    F = _np.fft.rfft2((a - a.mean()) * win)
    G = _np.fft.rfft2((b - b.mean()) * win)
    R = G * _np.conj(F)
    R /= _np.abs(R) + 1e-9
    r = _np.fft.irfft2(R, s=(h, w))
    r[0, 0] = -1.0                                 # no shift is the default, not a candidate
    best = None
    for i in _np.argpartition(r.ravel(), -5)[-5:]:
        dy, dx = divmod(int(i), w)
        dy, dx = (dy - h if dy > h // 2 else dy), (dx - w if dx > w // 2 else dx)
        if abs(dx) >= w // 3 or abs(dy) >= h // 3:
            continue
        ys, xs = slice(max(0, dy), h + min(0, dy)), slice(max(0, dx), w + min(0, dx))
        ys0, xs0 = slice(max(0, -dy), h + min(0, -dy)), slice(max(0, -dx), w + min(0, -dx))
        c, m = cur[ys, xs], live[ys, xs]
        cg = int(((_np.abs(c - prev[ys0, xs0]).max(-1) > CTL_TOL) & m).sum())
        cz = int(((_np.abs(c - prev[ys, xs]).max(-1) > CTL_TOL) & m).sum())
        if cg <= 0.5 * cz and cz - cg >= 0.03 * area and (best is None or cz - cg > best[0]):
            best = (cz - cg, dx, dy, 1.0 - cg / max(1, cz))
    if best is None:
        return 0, 0, big
    return best[1], best[2], best[3]


def _key_events(h):
    """How many times the held keys changed over a track's history."""
    return sum(1 for p, q in zip(h, list(h)[1:]) if (p[0], p[1]) != (q[0], q[1]))


def _responses(h):
    """How many key changes the track answered by moving along the new keys (in that observation or the next):
    a correlation can rest on one lucky sample, this counts separate answers."""
    h = list(h)
    n = 0
    for i in range(1, len(h)):
        ux, uy = h[i][0], h[i][1]
        if (ux, uy) == (h[i - 1][0], h[i - 1][1]) or (ux, uy) == (0.0, 0.0):
            continue
        # a move along the new keys: at least 3 units their way, and more their way than across them (terrain
        # whose outline shifts as it scrolls in can wobble the keys' way by chance while it mostly moves across)
        if any(h[j][2] * ux + h[j][3] * uy >= max(3.0, abs(h[j][2] * uy - h[j][3] * ux))
               for j in (i, i + 1) if j < len(h) and (h[j][0], h[j][1]) == (ux, uy)):
            n += 1
    return n


def _sprite(b):
    """Shaped like a sprite: bars and lines are not, nor are chunks of ground or sky."""
    return max(b.w, b.h) <= 3.5 * min(b.w, b.h) and max(b.w, b.h) <= 180


def _worldly(h):
    """Most of a track's own moves were made by distant objects too: it is part of the world."""
    mov = [s for s in h if abs(s[2]) + abs(s[3]) >= 3]
    shr = sum(1 for s in mov if len(s) > 6 and s[6])
    return shr >= 3 and shr >= 0.4 * len(mov)


class CtlTracker:
    """Follows the objects of the game area from observation to observation (whoever plays, actor or controller)
    and finds the player: the object whose motion follows the movement keys, i.e. changes when they change (it
    stops, turns, starts with them). Motion is measured relative to the scene, whose own shift (the camera
    scrolling) is found by phase correlation, so scrolling ground does not count as moving; objects that drift, fly
    in formation or fall like rain move the same whatever the keys do and are not taken for the player. The keys
    must have changed CTL_ME_EV times while the object was followed (chance agreement over fewer changes is
    common), else me() is None. When the scene scrolls against the keys the camera follows the player, who then
    keeps its place on screen like the HUD and parallax layers do: me() is None and describe() says so.
    Pixels unchanged for CTL_STATIC_S are static (HUD text, labels, walls).
    Objects = blobs of each colour (8 levels per channel) that is neither the background nor a large area."""

    def __init__(self):
        self.prior = None                          # (rgb, pixels) of the last player, kept across scene changes
        self.reset()

    def reset(self):
        self.view = self.prev = None
        self.changed_t = None
        self.tracks = []
        self.t = 0.0
        self.moves = 0                             # observations with movement keys held since the reset
        self.u_prev = (0.0, 0.0)
        self.shift = (0.0, 0.0, 0.0)               # scene shift of the last observation (grid units) and strength
        self.ghist = _collections.deque(maxlen=40)  # (keys, -scene shift) samples: does the camera follow?
        self.follow = False
        self.follow_known = False                  # enough key changes seen to tell whether the camera follows
        self.me_ref = None                         # the player's track, kept while it lives
        self._me = (None, None)                    # (t, me_track() result) cache

    def static_mask(self):
        if self.changed_t is None:
            return None
        return (self.t - self.changed_t) >= CTL_STATIC_S

    def update(self, view, t, cmd=None, scene_change=False):
        """view: ctl_view() of this observation; cmd: the command line whose inputs were held during the interval
        that just ended (None when none or expired); scene_change: drop the tracks (the prior colour stays)."""
        if view is None:
            return
        if self.view is not None and view.shape != self.view.shape:
            self.reset()
        static = self.static_mask()
        self.prev, self.view, self.t = self.view, view, float(t)
        if self.changed_t is None:
            self.changed_t = _np.full(view.shape[:2], self.t, _np.float32)
        elif self.prev is not None:
            self.changed_t[_np.abs(view - self.prev).max(-1) > CTL_TOL] = self.t
        if scene_change:
            self.tracks = []
            self.ghist.clear()
            self.follow = self.follow_known = False
        self.last_cmd, self.last_scene = cmd, bool(scene_change)   # (for recordings)
        u = ctl_keys_dir(cmd) or (0.0, 0.0)
        self.moves += u != (0.0, 0.0)
        h, w = view.shape[:2]
        if self.prev is not None and not scene_change:
            dx, dy, pk = ctl_scene_shift(self.prev, view, static)
            self.shift = (dx * 1000.0 / w, dy * 1000.0 / h, pk)
        else:
            self.shift = (0.0, 0.0, 0.0)
        gx, gy, pk = self.shift
        if pk >= CTL_SHIFT_MIN:
            self.ghist.append((u[0], u[1], -gx, -gy, self.u_prev[0], self.u_prev[1]))
            if len(self.ghist) >= 10 and _key_events(self.ghist) >= CTL_ME_EV:
                r, gain = self._fit(self.ghist)
                # (hysteresis: once the camera is seen to follow, a few quiet observations do not undo it)
                self.follow = (r >= 0.6 and gain >= 2.0) or (self.follow and r >= 0.35)
                self.follow_known = True
        self._match(self._objects(view), u)
        self.u_prev = u

    def _objects(self, view):
        h, w, _ = view.shape
        q = (view >> 5).astype(_np.int32)
        code = (q[..., 0] << 6) | (q[..., 1] << 3) | q[..., 2]
        counts = _np.bincount(code.ravel(), minlength=512)
        total = float(h * w)
        order = _np.argsort(-counts, kind='stable')
        out, static = [], self.static_mask()
        for c in order[:24]:
            nc = counts[c]
            if nc < 3:
                break
            if nc > 0.2 * total:                   # the background, floors, sky: not one object
                continue
            out.extend(b for b in ctl_blobs(code == c, limit=12, min_n=2, img=view, static=static)
                       if b.n <= 0.04 * total and b.w <= 300 and b.h <= 300)
            if len(out) >= 80:
                break
        return out

    def _match(self, objs, u):
        t, cand = self.t, {}
        gx, gy, pk = self.shift
        known_shift = pk >= CTL_SHIFT_MIN
        for i, tr in enumerate(self.tracks):
            for j, b in enumerate(objs):
                r = b.n / max(1, tr['n'])
                if 0.5 <= r <= 2.0 and _near_rgb(b.rgb, tr['rgb']):
                    d = _math.hypot(b.x - tr['x'], b.y - tr['y'])
                    if known_shift:                # or it moved with the scene
                        d = min(d, _math.hypot(b.x - tr['x'] - gx, b.y - tr['y'] - gy))
                    if d <= CTL_TRACK_R:
                        cand.setdefault(i, []).append((d, j))
        pairs = []
        for i, lst in cand.items():
            lst.sort()
            pairs.extend((d, i, j) for d, j in lst)
        pairs.sort()
        ti, oj = set(), set()
        matched = []
        for d, i, j in pairs:
            if i in ti or j in oj:
                continue
            ti.add(i)
            oj.add(j)
            lst = cand[i]
            # a look-alike nearly as close (textures, formations): the match may be wrong, so it is no evidence
            amb = len(lst) > 1 and lst[1][0] < max(1.5 * lst[0][0], lst[0][0] + 15)
            matched.append((self.tracks[i], objs[j], amb))
        # this observation's raw moves: a move that objects far away made too is the world's (a scroll too faint
        # to measure, e.g. a dark scene, or a formation), not one object's own
        mv = [(b.x, b.y, b.x - tr['x'], b.y - tr['y'], max(b.w, b.h)) for tr, b, amb in matched if not b.static]
        mv = _np.array(mv, _np.float32).reshape(-1, 5)
        for tr, b, amb in matched:
            if not amb and known_shift:
                dx, dy = b.x - tr['x'], b.y - tr['y']
                rx, ry = dx - gx, dy - gy          # its own move, the scene's taken out
                shared = False
                m = _math.hypot(dx, dy)
                if m >= 4 and len(mv) > 2:
                    far = _np.hypot(mv[:, 0] - b.x, mv[:, 1] - b.y) > _np.maximum(120.0, 0.75 * (mv[:, 4] + max(b.w, b.h)))
                    same = _np.hypot(mv[:, 2] - dx, mv[:, 3] - dy) <= max(5.0, 0.25 * m)
                    shared = int((far & same).sum()) >= 2
                tr['hist'].append((u[0], u[1], rx, ry, self.u_prev[0], self.u_prev[1], shared))
                if u != (0.0, 0.0) and rx * u[0] + ry * u[1] >= 3:
                    tr['mt'] = t                   # last time it moved along the keys
            dt_tr = max(0.05, t - tr['seen']) if tr.get('seen') is not None else 0.2
            if dt_tr <= 0.8:
                ivx, ivy = (b.x - tr['x']) / dt_tr, (b.y - tr['y']) / dt_tr
                pvx, pvy = tr.get('vx', ivx), tr.get('vy', ivy)
                vx, vy = 0.55 * ivx + 0.45 * pvx, 0.55 * ivy + 0.45 * pvy
            else:
                vx, vy = 0.0, 0.0
            tr.update(x=b.x, y=b.y, n=b.n, rgb=b.rgb, blob=b, seen=t, vx=vx, vy=vy)
        pr = self.prior
        for j, b in enumerate(objs):
            if j in oj:
                continue
            known = pr is not None and _near_rgb(b.rgb, pr[0]) and 0.5 <= b.n / max(1, pr[1]) <= 2.0
            self.tracks.append({'x': b.x, 'y': b.y, 'n': b.n, 'rgb': b.rgb, 'blob': b, 'seen': t, 'known': known,
                                'hist': _collections.deque(maxlen=24), 'mt': -1e9, 'vx': 0.0, 'vy': 0.0})
        self.tracks = [tr for tr in self.tracks if t - tr['seen'] <= 1.0][-150:]

    @staticmethod
    def _fit(h):
        """(correlation, gain) of a track's moves with the held keys over its history, best of lag 0 and lag 1
        (the keys of this interval or of the one before); keys that never changed give (0, 0)."""
        n = len(h)
        best = (0.0, 0.0)
        for k in (0, 4):
            mux = sum(s[k] for s in h) / n
            muy = sum(s[k + 1] for s in h) / n
            mdx = sum(s[2] for s in h) / n
            mdy = sum(s[3] for s in h) / n
            cov = vu = vd = 0.0
            for s in h:
                ax, ay, bx, by = s[k] - mux, s[k + 1] - muy, s[2] - mdx, s[3] - mdy
                cov += ax * bx + ay * by
                vu += ax * ax + ay * ay
                vd += bx * bx + by * by
            if vu < 0.5 or vd < 1e-6:
                continue
            r = cov / _math.sqrt(vu * vd)
            if r > best[0]:
                best = (r, cov / vu)
        return best

    def me_track(self):
        """The player's track (its 'blob' is in this observation), or None."""
        if self._me[0] == self.t:
            return self._me[1]
        best = None
        scrolls = sum(1 for g in self.ghist if g[2] or g[3])
        if not self.follow and (self.follow_known or scrolls < 2):
            # (while the scene scrolls and it is not yet clear whether the camera follows the player, wait)
            # when the camera follows the player, everything fixed on screen (HUD, sky, parallax layers, the
            # player) moves against the scene alike, so the player cannot be told apart by its motion: None
            cands = []
            for tr in self.tracks:
                h, kn, b = tr['hist'], tr['known'], tr['blob']
                tr['r'] = 0.0
                if (tr['seen'] != self.t or b.static or len(h) < (4 if kn else CTL_ME_N)
                        or _key_events(h) < (1 if kn else CTL_ME_EV) or _responses(h) < (1 if kn else 2)
                        or not _sprite(b) or _worldly(h)):
                    continue
                r, gain = self._fit(h)
                tr['r'] = r
                if r >= (CTL_ME_R - 0.1 if kn else CTL_ME_R) and gain >= 2.0:
                    cands.append(tr)
            if cands:
                best = max(cands, key=lambda tr: tr['r'])
                # fragments of one sprite move together: the largest qualifying one close by stands for it
                near = [tr for tr in cands if _math.hypot(tr['x'] - best['x'], tr['y'] - best['y']) < 60]
                best = max(near, key=lambda tr: tr['n'])
                self.prior = (best['rgb'], best['n'])
            else:
                # the player found before keeps the role while its track lives (missed matches up to 0.6 s: a
                # sprite flickers or touches its own shots) and its moves do not go against the keys, also when
                # no movement keys are held for a while; its blob is then where it was last seen
                last = self.me_ref
                if (last is not None and self.t - last['seen'] <= 0.6 and not last['blob'].static
                        and _sprite(last['blob']) and not _worldly(last['hist'])
                        and any(tr is last for tr in self.tracks)):
                    h = last['hist']
                    if _key_events(h) < CTL_ME_EV or self._fit(h)[0] >= 0.3:
                        best = last
        self.me_ref = best
        self._me = (self.t, best)
        return best

    def me(self):
        """The player's blob in this observation, or None."""
        tr = self.me_track()
        return tr['blob'] if tr is not None else None

    def vel_of(self, x, y, rgb=None):
        best, bd = None, 55.0
        for tr in self.tracks:
            if self.t - tr['seen'] > 0.4:
                continue
            if rgb is not None and not _near_rgb(tr['rgb'], rgb, tol=70):
                continue
            d = _math.hypot(tr['x'] - x, tr['y'] - y)
            if d < bd:
                bd, best = d, tr
        return (float(best['vx']), float(best['vy'])) if best is not None else (0.0, 0.0)

    def describe(self):
        """One line for the coach about the player."""
        tr = self.me_track()
        if tr is not None:
            b = tr['blob']
            return (f'  player (its motion followed your movement keys over {len(tr["hist"])} observations): {b!r} '
                    f'rgb({b.r},{b.g},{b.b}) = s.me()')
        if self.moves < 8:
            return '  player: not identified yet (s.me() is None until movement keys have moved it)'
        if self.follow:
            return ('  player: the scene scrolls against your movement keys, so the camera follows the player, who '
                    'keeps its place on screen (usually near the middle; s.me() is None: steer by the scene)')
        return '  player: no object followed the movement keys (s.me() is None; find it by colour)'


def ctl_palette(cur, prev=None, k=9, tracker=None):
    """Text for the coach: the main colours of the game area with their largest blobs (static ones marked), what
    moved, and (with a tracker) which object is the player."""
    h, w, _ = cur.shape
    static = tracker.static_mask() if tracker is not None else None
    q = (cur >> 5).astype(_np.int32)
    code = (q[..., 0] << 6) | (q[..., 1] << 3) | q[..., 2]
    counts = _np.bincount(code.ravel(), minlength=512)
    total = float(h * w)
    lines, shown, bg = [], 0, None
    for c in _np.argsort(-counts, kind='stable'):
        nc = counts[c]
        if nc < max(4, total * 0.0002) or shown >= k:
            break
        mask = code == c
        r, g, b = (int(v) for v in cur[mask].mean(0))
        share = nc / total
        if not lines and share >= 0.25:
            lines.append(f'  background ({r},{g},{b}) {share:.0%}')
            bg = (r, g, b)
            continue
        if bg is not None and max(abs(r - bg[0]), abs(g - bg[1]), abs(b - bg[2])) < CTL_TOL:
            continue                                  # too close to the background to find by colour
        bl = ctl_blobs(mask, limit=999, min_n=2, static=static)
        if not bl:
            continue
        shown += 1
        more = f' (+{len(bl) - 6} more)' if len(bl) > 6 else ''
        lines.append(f'  ({r},{g},{b}) {100 * share:.1f}%: ' + ' '.join(map(repr, bl[:6])) + more)
    if prev is not None and prev.shape == cur.shape:
        mm = ctl_motion_mask(cur, prev, CTL_TOL)
        mv = ctl_blobs(mm, limit=6, min_n=2, img=cur)
        lines.append('  moving now: ' + (' '.join(map(repr, mv)) if mv else 'nothing'))
        if V34_CTL_V2 and int(mm.sum()) >= 4:
            mc = _np.bincount(code[mm].ravel(), minlength=512)
            m_parts = []
            for c in _np.argsort(-mc, kind='stable')[:10]:
                if mc[c] < 3 or len(m_parts) >= 5:
                    break
                mmask = mm & (code == c)
                mr, mg, mb = (int(v) for v in cur[mmask].mean(0))
                if bg is not None and max(abs(mr - bg[0]), abs(mg - bg[1]), abs(mb - bg[2])) < CTL_TOL:
                    continue
                mbl = ctl_blobs(mmask, limit=3, min_n=2, static=static)
                if mbl:
                    m_parts.append(f'({mr},{mg},{mb}): ' + ' '.join(map(repr, mbl[:2])))
            if m_parts:
                lines.append('  moving colours: ' + ' | '.join(m_parts))
    if tracker is not None:
        lines.append(tracker.describe())
    return '\n'.join(lines)


class CtlState:
    """What a controller call gets as `s`."""

    def __init__(self, cur, prev, mem, t, n, last, tracker=None):
        self._cur, self._prev, self._cache = cur, prev, {}
        self.mem, self.t, self.n, self.last = mem, t, n, last
        self.W = self.H = 1000
        self.seen = {}                                # query -> blobs it found in this call (trace)
        self._tracker = tracker if tracker is not None and tracker.view is cur else None
        self._static = self._tracker.static_mask() if self._tracker is not None else None
        sh = self._tracker.shift if self._tracker is not None else (0.0, 0.0, 0.0)
        self.shift = (int(round(sh[0])), int(round(sh[1]))) if sh[2] >= CTL_SHIFT_MIN else (0, 0)   # camera moved

    def find(self, rgb, tol=CTL_TOL, min_n=1):
        key = ('f', tuple(int(v) for v in list(rgb)[:3]), int(tol), int(min_n))
        if key not in self._cache:
            d = _np.abs(self._cur - _np.array(key[1], dtype=_np.int16)).max(-1)
            self._cache[key] = ctl_blobs(d <= tol, min_n=min_n, img=self._cur, static=self._static)
        if len(self.seen) < 12:
            self.seen[('find', key[1], key[2])] = self._cache[key]
        return list(self._cache[key])

    def moving(self, tol=CTL_TOL, min_n=1):
        key = ('m', int(tol), int(min_n))
        if key not in self._cache:
            if self._prev is None or self._prev.shape != self._cur.shape:
                self._cache[key] = []
            else:
                self._cache[key] = ctl_blobs(ctl_motion_mask(self._cur, self._prev, tol), min_n=min_n,
                                             img=self._cur, static=self._static)
        if len(self.seen) < 12:
            self.seen[('moving', key[1])] = self._cache[key]
        return list(self._cache[key])

    def color(self, name, min_n=1):
        """Hue/saturation blob finder ('red','orange','yellow','green','cyan','blue','purple','pink','white','black')."""
        nm = str(name).strip().lower()
        key = ('c', nm, int(min_n))
        if key not in self._cache:
            self._cache[key] = ctl_blobs(ctl_color_mask(self._cur, nm), min_n=min_n,
                                         img=self._cur, static=self._static)
        if len(self.seen) < 12:
            self.seen[('color', nm)] = self._cache[key]
        return list(self._cache[key])

    def me(self):
        """The player: the object that has been moving along the held movement keys, or None."""
        if 'me' not in self._cache:
            self._cache['me'] = self._tracker.me() if self._tracker is not None else None
        if len(self.seen) < 12:
            b = self._cache['me']
            self.seen[('me',)] = [b] if b is not None else []
        return self._cache['me']

    @staticmethod
    def _xy(a):
        return (a.x, a.y) if isinstance(a, Blob) else (float(a[0]), float(a[1]))

    def dist(self, a, b):
        (ax, ay), (bx, by) = self._xy(a), self._xy(b)
        return _math.hypot(ax - bx, ay - by)

    def nearest(self, blobs, x, y=None):
        p = self._xy(x) if y is None else (float(x), float(y))
        blobs = [b for b in (blobs or []) if isinstance(b, Blob)]
        return min(blobs, key=lambda b: (b.x - p[0]) ** 2 + (b.y - p[1]) ** 2) if blobs else None

    def pixel(self, x, y):
        h, w, _ = self._cur.shape
        px = int(min(w - 1, max(0, x * w / 1000.0)))
        py = int(min(h - 1, max(0, y * h / 1000.0)))
        return tuple(int(v) for v in self._cur[py, px])

    def vel(self, b):
        """Estimated (vx, vy) in 0-999 grid units/s for blob or (x, y) point."""
        if b is None or self._tracker is None:
            return (0.0, 0.0)
        x, y = self._xy(b)
        rgb = b.rgb if isinstance(b, Blob) else None
        return self._tracker.vel_of(x, y, rgb)

    def lead(self, target, shooter, speed=700.0):
        """Intercept (ix, iy) on 0-999 grid aiming at moving target from shooter at projectile speed (grid/s)."""
        tx, ty = self._xy(target)
        sx, sy = self._xy(shooter)
        vx, vy = self.vel(target)
        spd = max(50.0, float(speed))
        dt = min(0.8, _math.hypot(tx - sx, ty - sy) / spd)
        return (int(max(0, min(999, round(tx + vx * dt)))), int(max(0, min(999, round(ty + vy * dt)))))

    @staticmethod
    def _kset(keys):
        if str(keys).lower().startswith('arrow'):
            return ('ArrowLeft', 'ArrowRight', 'ArrowUp', 'ArrowDown')
        return ('a', 'd', 'w', 's')

    def steer(self, src, dst, keys='wasd', dead=25):
        """Movement keys string ('a+w', 'd', '') to move src toward dst."""
        (sx, sy), (tx, ty) = self._xy(src), self._xy(dst)
        L, R, U, D = self._kset(keys)
        ks = []
        if tx - sx < -dead: ks.append(L)
        elif tx - sx > dead: ks.append(R)
        if ty - sy < -dead: ks.append(U)
        elif ty - sy > dead: ks.append(D)
        return '+'.join(ks)

    def dodge(self, hazards, p, r=160, keys='wasd', margin=90):
        """Repulsive movement keys string away from nearby/approaching hazards and screen walls."""
        px, py = self._xy(p)
        fx = fy = 0.0
        r2 = float(r) * float(r)
        for h in (hazards or ()):
            hx, hy = self._xy(h)
            dx, dy = px - hx, py - hy
            d2 = dx * dx + dy * dy
            if d2 < 1.0 or d2 > r2:
                continue
            d = _math.sqrt(d2)
            vx, vy = self.vel(h)
            approaching = 1.6 if (vx * dx + vy * dy) > 20.0 * d else 1.0
            w = approaching / max(20.0, d2)
            fx += dx * w; fy += dy * w
        # soft wall repulsion so player never pins in corners
        if px < margin: fx += (margin - px) / (margin * margin * 1.5)
        elif px > 999 - margin: fx -= (px - (999 - margin)) / (margin * margin * 1.5)
        if py < margin: fy += (margin - py) / (margin * margin * 1.5)
        elif py > 999 - margin: fy -= (py - (999 - margin)) / (margin * margin * 1.5)
        if _math.hypot(fx, fy) < 1e-5:
            return ''
        L, R, U, D = self._kset(keys)
        mag = _math.hypot(fx, fy)
        ks = []
        if fx / mag < -0.35: ks.append(L)
        elif fx / mag > 0.35: ks.append(R)
        if fy / mag < -0.35: ks.append(U)
        elif fy / mag > 0.35: ks.append(D)
        return '+'.join(ks)

    def rot_steer(self, pos, heading_xy, target, accel='ArrowUp', rev='ArrowDown', left='ArrowLeft', right='ArrowRight'):
        """Top-down car/ship rotational steering keys ('ArrowUp+ArrowRight', etc.) toward target given heading (hx, hy)."""
        (px, py), (tx, ty) = self._xy(pos), self._xy(target)
        hx, hy = float(heading_xy[0]), float(heading_xy[1])
        hm = _math.hypot(hx, hy)
        dx, dy = tx - px, ty - py
        dm = _math.hypot(dx, dy)
        if hm < 1e-3 or dm < 10.0:
            return str(accel)
        hx /= hm; hy /= hm; dx /= dm; dy /= dm
        cross = hx * dy - hy * dx
        dot = hx * dx + hy * dy
        turn = right if cross > 0.14 else (left if cross < -0.14 else '')
        if dot < -0.5:
            return f'{rev}+{turn}' if turn else f'{rev}+{left}'
        return f'{accel}+{turn}' if turn else str(accel)

    def box(self, x0, y0, x1, y1):
        """(r, g, b, moved_frac) in 0-999 rectangle (rhythm lanes, upgrade buttons, ground-ahead, HUD)."""
        h, w, _ = self._cur.shape
        ix0 = max(0, min(w - 1, int(min(x0, x1) * w / 1000.0)))
        ix1 = max(ix0 + 1, min(w, int(max(x0, x1) * w / 1000.0) + 1))
        iy0 = max(0, min(h - 1, int(min(y0, y1) * h / 1000.0)))
        iy1 = max(iy0 + 1, min(h, int(max(y0, y1) * h / 1000.0) + 1))
        patch = self._cur[iy0:iy1, ix0:ix1]
        m = patch.mean(axis=(0, 1))
        mv = 0.0
        if self._prev is not None and self._prev.shape == self._cur.shape:
            mv = float(ctl_motion_mask(patch, self._prev[iy0:iy1, ix0:ix1], CTL_TOL).mean())
        return (int(m[0]), int(m[1]), int(m[2]), round(mv, 3))

    def row_x(self, y, target, tol=40, band=20):
        """Mean x (0-999) of pixels matching RGB tuple or colour name in y +- band, or None (racing/line)."""
        h, w, _ = self._cur.shape
        iy0 = max(0, min(h - 1, int((y - band) * h / 1000.0)))
        iy1 = max(iy0 + 1, min(h, int((y + band) * h / 1000.0) + 1))
        strip = self._cur[iy0:iy1]
        if isinstance(target, str):
            mask = ctl_color_mask(strip, target)
        else:
            rgb = _np.array([int(v) for v in list(target)[:3]], dtype=_np.int16)
            mask = _np.abs(strip - rgb).max(-1) <= int(tol)
        xs = _np.nonzero(mask)[1]
        if xs.size < 2:
            return None
        return int(round((float(xs.mean()) + 0.5) * 1000.0 / w))

    def grid(self, x0, y0, x1, y1, rows, cols):
        """Sample (rows x cols) cell centre mean RGBs inside 0-999 box (max 24x24)."""
        R, C = max(1, min(24, int(rows))), max(1, min(24, int(cols)))
        h, w, _ = self._cur.shape
        out = []
        dx, dy = (x1 - x0) / float(C), (y1 - y0) / float(R)
        for r in range(R):
            row = []
            cy = int(max(0, min(h - 1, (y0 + (r + 0.5) * dy) * h / 1000.0)))
            for c in range(C):
                cx = int(max(0, min(w - 1, (x0 + (c + 0.5) * dx) * w / 1000.0)))
                p = self._cur[max(0, cy - 1):min(h, cy + 2), max(0, cx - 1):min(w, cx + 2)].mean(axis=(0, 1))
                row.append((int(p[0]), int(p[1]), int(p[2])))
            out.append(row)
        return out

    def bfs(self, walkable, start, goal):
        """4-neighbour shortest path [(r, c), ...] from start to goal on 2D bool grid (<=64x64), or []."""
        if not walkable or not walkable[0]:
            return []
        R, C = min(64, len(walkable)), min(64, len(walkable[0]))
        sr, sc = int(start[0]), int(start[1])
        gr, gc = int(goal[0]), int(goal[1])
        if not (0 <= sr < R and 0 <= sc < C and 0 <= gr < R and 0 <= gc < C):
            return []
        if (sr, sc) == (gr, gc):
            return [(sr, sc)]
        q = _collections.deque([(sr, sc)])
        par = {(sr, sc): None}
        while q:
            r, c = q.popleft()
            for nr, nc in ((r - 1, c), (r + 1, c), (r, c - 1), (r, c + 1)):
                if 0 <= nr < R and 0 <= nc < C and (nr, nc) not in par and (walkable[nr][nc] or (nr, nc) == (gr, gc)):
                    par[(nr, nc)] = (r, c)
                    if (nr, nc) == (gr, gc):
                        path = []
                        cur = (gr, gc)
                        while cur is not None:
                            path.append(cur)
                            cur = par[cur]
                        path.reverse()
                        return path
                    q.append((nr, nc))
        return []


class _Budget(Exception):
    pass


def _limited(fn, args, max_lines=CTL_MAX_LINES):
    """Run fn(*args), counting only lines of controller code; too many raises _Budget inside it."""
    left = [max_lines]

    def tracer(frame, event, arg):
        if frame.f_code.co_filename != _CTL_FILE:
            return None                               # helpers (s.find ...) run untraced
        if event == 'line':
            left[0] -= 1
            if left[0] < 0:
                raise _Budget('too many steps (a loop that does not end?)')
        return tracer
    old = _sys.gettrace()
    _sys.settrace(tracer)
    try:
        return fn(*args)
    finally:
        _sys.settrace(old)


def ctl_source(text):
    """The controller code in a coach reply (the part after 'CODE:'), without fences or trailing prose."""
    t = text.strip()
    in_fence = '```' in t
    if in_fence:
        parts = t.split('```')
        if len(parts) >= 2:
            t = parts[1]
            if _re.match(r'^(python|py)\b', t.lstrip(), _re.I):
                t = _re.sub(r'^\s*(?:python|py)\b', '', t, count=1, flags=_re.I)
    lines = [l.rstrip() for l in t.splitlines()]
    ctrl_idx = next((i for i, l in enumerate(lines) if l.lstrip().startswith('def control')), None)
    if ctrl_idx is None:
        return ''
    if in_fence:
        start = next((i for i, l in enumerate(lines[:ctrl_idx + 1]) if l.strip()), ctrl_idx)
    else:
        start = ctrl_idx
        while start > 0 and (not lines[start - 1].strip()
                             or _re.match(r'^([A-Za-z_][A-Za-z0-9_]*\s*=|def\s+\w+|\s+|#)', lines[start - 1])):
            if not _re.match(r'^([A-Za-z_][A-Za-z0-9_]*\s*=|def\s+\w+|#)', lines[start - 1]):
                if start < 2 or not lines[start - 1].startswith((' ', '\t')):
                    break
            start -= 1
    end = next((i for i in range(ctrl_idx + 1, len(lines)) if _FIELD.match(lines[i])), len(lines))
    body = lines[start:end]
    lead = min((len(l) - len(l.lstrip()) for l in body if l.strip()), default=0)
    body = [l[lead:] for l in body]
    while body and not body[-1].strip():
        body.pop()
    for cut in range(min(12, len(body))):             # drop prose written after the code until it parses
        src = '\n'.join(body[:len(body) - cut]).rstrip()
        try:
            _ast.parse(src)
            return src
        except SyntaxError:
            continue
    return '\n'.join(body)


def ctl_compile(src):
    """(control function, '') or (None, reason). Static checks, then exec with a small set of builtins."""
    if not src or 'def control' not in src:
        return None, 'no def control(s)'
    src = '\n'.join(l for l in src.splitlines() if not _IMPORT_OK.match(l) and not l.lstrip().startswith('#'))
    if len(src) > CTL_SRC_MAX:                         # (comment lines do not count: they are dropped)
        return None, f'too long ({len(src)} characters)'
    try:
        tree = _ast.parse(src)
    except SyntaxError as e:
        return None, f'syntax error line {e.lineno}: {e.msg}'
    for node in _ast.walk(tree):
        if isinstance(node, _BAD_NODES):
            return None, f'{type(node).__name__} is not allowed'
        if isinstance(node, _ast.Attribute) and node.attr.startswith('_'):
            return None, f'attribute {node.attr} is not allowed'
        if isinstance(node, _ast.Name) and (node.id in _BAD_NAMES or node.id.startswith('__')):
            return None, f'{node.id} is not allowed'
    g = dict(_MATH_NAMES)
    g.update({'__builtins__': _SAFE_BUILTINS, 'math': _math, 'random': _random, 'Point': _make_point, 'Blob': Blob})
    try:
        _limited(exec, (compile(tree, _CTL_FILE, 'exec'), g), 5000)
    except BaseException as e:
        return None, f'{type(e).__name__}: {str(e)[:80]}'
    fn = g.get('control')
    if not callable(fn):
        return None, 'no def control(s)'
    return fn, ''


class Controller:
    """A compiled controller and its run state."""

    def __init__(self, fn, src, el):
        self.fn, self.src = fn, src
        self.t0 = self.renewed = el
        self.mem, self.n, self.errors, self.still = {}, 0, 0, 0
        self.last, self.last_t, self.err, self.on, self.stopped = '', -1e9, '', True, ''
        self.trace = _collections.deque(maxlen=CTL_TRACE)   # (command or '(error)', {query: blobs found})
        self.last_seen = {}

    def call(self, cur, prev, el, tracker=None):
        """(command line, '') or (None, failure). An empty command line means: keep the current input."""
        s = CtlState(cur, prev, self.mem, el - self.t0, self.n, self.last, tracker)
        t0 = _time.perf_counter()
        why = ''
        try:
            out = _limited(self.fn, (s,))
        except BaseException as e:
            out, why = None, f'{type(e).__name__}: {str(e)[:100]}'
        dt = _time.perf_counter() - t0
        self.n += 1
        if not why and dt > CTL_SLOW_S:
            why = f'call took {dt * 1000:.0f} ms'
        if not why and out is not None and not isinstance(out, str):
            why = f'returned {type(out).__name__}, not a command line'
        self.last_seen = s.seen
        if why:
            self.errors += 1
            self.err = why
            self.trace.append(('(error)', {q: len(b) for q, b in s.seen.items()}))
            return None, why
        out = (out or '').strip()
        line = out.splitlines()[0].strip() if out else ''
        if not line or line.upper().startswith('DONE') or parse_program(line):
            self.errors = 0
        self.trace.append((line, {q: len(b) for q, b in s.seen.items()}))
        return line, ''

    def status(self, el):
        """For the coach: running / paused, what each query found in the recent calls, what was sent."""
        if self.on:
            head = f'running for {el - self.t0:.0f} s ({self.n} calls)'
        else:
            head = f'paused ({self.stopped}) after {self.n} calls; CODE: keep resumes it'
        out = [head]
        if self.trace:
            hits, total = _collections.Counter(), _collections.Counter()
            for _, seen in self.trace:
                for q, k in seen.items():
                    total[q] += 1
                    hits[q] += k > 0
            for q in list(total)[:8]:
                name = (f's.find({q[1]}, tol={q[2]})' if q[0] == 'find' else f's.color({q[1]!r})' if q[0] == 'color'
                        else 's.me()' if q[0] == 'me' else f's.moving(tol={q[1]})')
                last = self.last_seen.get(q)
                shown = (' '.join(f'{b!r} rgb({b.r},{b.g},{b.b})' for b in last[:4]) + (f' +{len(last) - 4}' if len(last) > 4 else '')
                         if last else 'nothing')
                out.append(f'  {name}: found something in {hits[q]} of the last {total[q]} calls; last call: {shown}')
            cmds = _collections.Counter(c for c, _ in self.trace)
            out.append(f'  commands (last {len(self.trace)} calls): '
                       + ', '.join(f'{(c or "(keep)")[:60]} x{k}' for c, k in cmds.most_common(4)))
        if self.err:
            out.append(f'  last error: {self.err}')
        return '\n'.join(out)


CTL_PLAN_EVERY_S = 6.0   # coach period while a controller plays
PROBE_OPEN_S = 15.0     # start-step candidates play freely this long into a game
MENU_SCREEN_RE = re.compile(r'title|main menu|start menu|pause menu|game menu|menu screen|on the menu|'
                            r'start screen|splash|press (any key|a key|space|enter|start)|'
                            r'click (to |on )?(start|play|begin|continue)|tap to (start|play)|'
                            r'play button|start button|game ?over|you (died|lose|lost)|try again|retry|'
                            r'continue\?|paused|level (complete|cleared|select)|stage clear|victory|'
                            r'you win|dialog|pop-?up|modal|enter (your )?name|loading', re.I)


def coach_reads_menu(notes):
    """The coach's latest SCREEN line names a screen that waits for a start / continue input."""
    screen = next((l for l in (notes or '').splitlines() if l.upper().startswith('SCREEN')), '')
    return bool(MENU_SCREEN_RE.search(screen))


CTL_COACH = "\nFast real-time games (shooters, dodging, racing / steering, paddle and ball, runners, flyers): your replies come every few seconds and the player's every half second, too slow to react. There, write CODE: a Python controller that runs every 0.2 s between replies and plays from the pixels. control(s) returns one line of commands (as above, 0-999 grid), '' to keep the current input, or 'DONE' to hand back. Return the whole input state every call, keys, pointer and fire together (hold ArrowLeft+Space; hold w+Mouse 610 340; wait 100 releases everything).\n  s.me() -> the player once its motion has followed your movement keys (COLOURS says so); None while unsure (often): then find it by colour\n  s.find((r, g, b), tol=30) -> blobs of that colour, largest first; blob.x, blob.y = centre, blob.w, blob.h = size, blob.n = pixels, blob.rgb = mean colour, blob.static = unchanged for 5 s (HUD text, labels, walls)\n  s.moving() -> blobs that changed since the last call;  s.nearest(blobs, x, y) -> the closest blob or None\n  s.dist(a, b) -> distance of blobs or (x, y) points;  s.mem -> dict kept between calls;  s.t -> seconds running;  math, random\nUse s.me() when COLOURS names the player, else its colour; if you cannot find it, fire or keep still rather than hold one direction (that pins it in a corner). Skip static blobs when looking for enemies or targets. Take colours from COLOURS (approximate: tol 30-60). No imports, no while loops, no comments; keep it short. CONTROLLER shows what each s.find / s.moving found in the recent calls and the commands sent: fix a colour that finds nothing or the wrong objects. Example (aim at the nearest red enemy and fire, keep a distance):\ndef control(s):\n    p = s.me() or s.nearest(s.find((240, 240, 240)), 500, 500)\n    foes = [f for f in s.find((200, 40, 40), tol=50) if not f.static]\n    if not p or not foes:\n        return 'hold Mouse 500 500'\n    f = s.nearest(foes, p.x, p.y)\n    away = 'a' if f.x > p.x else 'd'\n    return f'hold {away}+Mouse {f.x} {f.y}'\nPaddle / catcher / steering: move toward the target's x (or the track's centre): 'hold ArrowLeft' when it is left of you, 'hold ArrowRight' when right, '' when close.\nCODE: keep keeps the running controller (and resumes it after a pause), CODE: none stops it. Menus, puzzles that need thought, idle / clicker and management games: CODE: none (2048-like merge puzzles are the exception: a controller cycling the keys plays them fast).\n"

# ---- timing / budget knobs ---------------------------------------------------------------------------
# reply timing and token limits live with the backend (MANAGER.timing)
def T(key):
    return MANAGER.timing[key]


TRAIL_HOLD_MS = 1600     # a final open-ended hold lasts this long (covers the next think time, then releases)
MAX_PROGRAM_MS = 5000
IMG_SIDE = 1024          # screenshot long side handed to the processor
FROZEN_EPS = 0.004       # mean |diff| (0..1) under which the screen counts as unchanged
BIG_CHANGE = 0.22        # scene change (level / game over / menu) -> re-plan
REFLECT_KEEP = 3         # persistent failure lessons (cause -> change) kept per game
REFLECT_MAX = 220        # max characters per failure lesson
DEATH_RE = re.compile(r'game ?over|you (died|lose|lost)|try again|retry|continue\?|restart|level failed|failed|'
                      r'lost a life|life lost|crash|dead|killed|out of (lives|time)', re.I)
UNSTICK_AFTER = 6        # frozen replies before scripted probes are interleaved
GRID_OVERLAY = True      # faint 0-999 axis grid drawn on the screenshot (axis-grid grounding scaffold)

COMMANDS = '''Commands (coordinates are on a 0-999 grid over the screenshot: x 0=left..999=right, y 0=top..999=bottom; the faint magenta lines and labels mark every 100 units; MS = milliseconds):
  click X Y               left click
  rclick X Y              right click
  clicks X Y N            N fast left clicks on one spot (N up to 40, about 16 per second)
  move X Y [MS]           move the pointer there (hover / aim), then wait MS
  drag X1 Y1 X2 Y2        press at X1 Y1, drag to X2 Y2, release
  scroll X Y DY           scroll mouse wheel at X Y (DY > 0 down, DY < 0 up, e.g. 300 or -300)
  tap KEY [N]             press KEY once (or N times)
  hold KEYS [MS]          hold keys together for MS, join keys with + (example: hold ArrowRight+Space 400)
  hold KEYS+Mouse X Y [MS]  also hold the left mouse button with the pointer at X Y (aim and fire)
  wait MS                 do nothing
  clear                   clear pre-filled text in a focused input field (use before type)
  type TEXT               type letters
Keys: single characters (w a s d r 1 2 ...) or ArrowLeft ArrowRight ArrowUp ArrowDown Space Enter Escape Shift Tab Backspace.
Chain commands with ";" to make a short program that runs in order, e.g.
  hold ArrowRight 500; hold ArrowRight+ArrowUp 300; hold ArrowRight
  clicks 480 520 15; click 850 200
  hold w+Mouse 610 340 600; hold d+Mouse 650 330
Your program runs to its end (up to 1.5 s) before you are asked again; a final hold without MS keeps going until your next reply, about half a second later. So in fast action games write short programs (0.3-0.8 s) that end with an open hold; write a whole combo (move then jump, click then buy) when you need one; never pad with long waits.
In grid, puzzle and turn-based games each tap is one move and holding a key usually moves only once: use tap KEY N there.'''

SYSTEM_ACT = f'''You are an expert video-game player controlling a real-time browser game from screenshots. The game keeps running while you think, so act decisively and keep inputs going. The score counts in-game progress (points, money, levels, distance, ...); doing nothing scores 0.

{COMMANDS}

How to play well:
- Follow the brief, the controls, LESSONS from failed tries, and the NOTES from your coach (if the screen just changed, react to what is visible now).
- If a title, menu, pause, level-complete or game-over screen shows, get back into play: click its button (Play, Start, Retry, Continue, OK, Next) or press the key it names (often Enter or Space).
- Click exactly on the centre of the buttons and targets you see.
- If recent inputs caused no visible change, do something different.
- The magenta grid lines are a coordinate aid, not part of the game.
Reply with ONE line of commands and nothing else.'''

SYSTEM_PLAN = f'''You are an expert video-game player and coach for a real-time browser game you have never seen. You get screenshots from the last seconds (oldest first, the last one is NOW), the brief, your previous notes, and a log of recent inputs with how much the screen changed after each. Work out how this game is played and how to score more, then give the next inputs. The score counts in-game progress (points, money, levels, distance, ...); doing nothing scores 0.

{COMMANDS}

Tactics by kind of game (the score is the best value reached in the 10 minutes: after a game over start again at once and try to beat it):
- Clicker / idle / incremental / tycoon / management: click the main resource button fast (clicks), buy every upgrade, producer or better job as soon as it is affordable, look through every tab and panel for new actions; never press reset, restart, new game or prestige.
- Tower defence: build towers on free tiles right beside the path (near its start and at bends), upgrade the best ones with spare money, and call the next wave early (Send Next / Next Wave / Start Wave) whenever your towers stand: the wave reached is usually the score.
- Merge / slide puzzles (2048-like): move fast with a corner strategy: alternate two directions (e.g. Down and Left), use a third when nothing moves, the fourth only when forced; a controller cycling these keys plays it well.
- Platformer / runner: move toward the goal (usually right or up), jump over gaps, hazards and enemies, collect items; in endless runners jump or duck as each obstacle comes close.
- Shooter / arena / space: keep firing at the nearest enemy, keep moving but stay away from walls and corners, dodge bullets, pick up power-ups.
- Racing / driving: hold accelerate and follow the road. In top-down racers Left/Right usually ROTATE the car instead of moving it sideways: steer by the angle between the car's heading and the road ahead; when stuck off the road, reverse briefly, then turn toward it.
- Puzzle / board / logic / grid movement: work out the rule, make deliberate moves that make progress, never repeat moves that did nothing, restart or skip a level you cannot solve; one tap = one move (tap KEY N), holding a key moves once.
- Card games (solitaire): move aces and low cards to the foundations first, uncover face-down cards, build down in alternating colours, draw from the stock when nothing else moves.
- Roguelike / adventure / exploration: explore, fight, pick up items, take exits or stairs to progress, avoid dying.
- Sports / physics / golf: aim with care and adjust direction and power from what the last shot did. Rhythm: press each lane's key as its note reaches the line.
- Tutorials and dialogs: read the text and do exactly what it says ("Press SPACE to continue", "Press W several times"); the game often waits until you do.
- Title / menu / game-over screens: click Play/Start/Retry or press the key shown (Enter, Space).

Reflect like a coach reviewing a replay: if the score stopped rising, a life was lost or the game ended, say in LEARNED what caused it and how to avoid it; keep what worked, drop what did not. Ignore the magenta grid lines, they are not part of the game.

MODE says who plays between your replies. live: the game moves on its own (action, shooters, racing, platformers, rhythm, idle and clicker games, tower defence while a wave runs), or many quick moves beat a few careful ones (2048 and other sliding-tile merge games are always live: their score grows with the number of moves): a fast player follows your PLAN several times a second until your next reply. turns: nothing on screen changes until an input is made, each move counts, and moves are made with the mouse (puzzles with few or limited moves, board and card games, turn-based strategy, golf or aiming between shots): then ONLY your ACT runs, once, exactly as written, and nothing else touches the game until your next reply, which comes as soon as the screen settles. An ACT with no click or drag always plays live. In turns mode think each move through, take positions from the NOW screenshot, chain several moves with ; only when you are sure of them, and check in LEARNED what your last ACT did. When unsure, say live.

This is one conversation for the whole game: your earlier replies and your reasoning are above, and each new message shows what happened since. Build on what you established; change it where the new screenshots contradict it.

Reply in exactly this format, one short line each:
SCREEN: what is on screen now
SCORE: the score, money or level shown, or ?
LEARNED: the rules and facts established so far in this game (carry earlier ones forward while they hold) and what your last inputs did
REFLECT: only right after a game over, lost life, reset or failed level: 'cause: <what ended the run>; change: <the one concrete change for the retry>'; otherwise none
PLAN: the best concrete tactic for the next 30 seconds (where to click, which keys, what to avoid)
MODE: live or turns
ACT: one line of commands to run now (turns: your move, played once as written)'''
SYSTEM_PLAN_V32 = (SYSTEM_PLAN.replace('\nReply in exactly this format', CTL_COACH + '\nReply in exactly this format')
                   + '\nCODE: none, keep, or a controller in a ```python block (fast real-time games only)')
CTL_COACH_V34 = (
    "\nReal-time, arcade, rhythm, racing, merge-puzzle, or clicker games: your replies come every few seconds and the actor's every ~0.3 s, too slow to react. "
    "Write CODE: a Python controller `def control(s):` that runs every 0.2 s from the pixels and returns ONE command line (0-999 grid), '' to keep the current input, or 'DONE' to hand back. "
    "Return the full input state every call. IMPORTANT: for continuous holds inside control(s), OMIT MS (e.g. 'hold a+w+Mouse 482 489', NOT '... 200') so movement/fire never stutters.\n"
    "  s.me() -> player blob once motion matched keys (COLOURS says so), else None\n"
    "  s.find((r,g,b), tol=30) -> RGB blobs largest first (x,y,w,h,n,rgb,static);  s.color(name) -> hue-safe blobs ('red','orange','yellow','green','cyan','blue','purple','pink','white','black' — never matches grey!)\n"
    "  s.moving() -> changed blobs;  s.nearest(blobs, x, y);  s.dist(a, b);  s.vel(b) -> (vx,vy) grid/s;  s.lead(target, shooter, speed=700) -> intercept (ix,iy)\n"
    "  s.dodge(hazards, p, r=160, keys='wasd') -> escape keys avoiding nearby/incoming foes & walls;  s.steer(p, dst, keys='wasd') -> move keys;  s.rot_steer(pos, (hx,hy), target) -> top-down car steering keys (e.g. 'ArrowUp+ArrowRight')\n"
    "  s.box(x0,y0,x1,y1) -> (r,g,b,moved_frac);  s.row_x(y, rgb_or_color, tol=40) -> mean x on scanline;  s.grid(x0,y0,x1,y1,rows,cols);  s.bfs(walkable, start, goal);  s.pixel(x,y);  s.mem;  s.t;  math, random\n"
    "Prefer s.me() or s.color(...) over wide-tolerance s.find(). Skip static blobs for moving targets. Take RGBs from COLOURS (especially 'moving colours'). "
    "No imports, no while loops, no comments; keep short. ALWAYS put `CODE:` right before the ```python block. New code is pre-tested on 3 recent frames before replacing a working controller.\n"
    "Patterns: Shooter/arena -> mv = s.dodge(foes, p) or s.steer(p, tgt); ix,iy = s.lead(f, p); return f'hold {mv}+Mouse {ix} {iy}' if mv else f'hold Mouse {ix} {iy}'. "
    "Top-down racer -> estimate heading from car motion/headlights and return f'hold {s.rot_steer(car, (hx,hy), road_pt)}' (or s.row_x for straight/vertical roads). "
    "Rhythm -> s.box(...) on each lane hit-line. Clicker/2048 -> fast clicks or key-cycle.\n"
    "CODE: keep keeps/resumes the running controller; CODE: none stops it (use CODE: none on menus, tutorials, card/board/golf/turn-based puzzles unless s.grid+s.bfs fits).\n"
)
_SP_V34 = SYSTEM_PLAN.replace(
    '- Tower defence: build towers on free tiles right beside the path (near its start and at bends), upgrade the best ones with spare money, and call the next wave early (Send Next / Next Wave / Start Wave) whenever your towers stand: the wave reached is usually the score.',
    '- Tower defence: build towers on free tiles right beside the path (near its start and at bends), upgrade the best ones with spare money, enable fast-forward if controls offer one, and call the next wave early (Send Next / Next Wave / Start Wave) whenever your towers stand: the wave reached is usually the score.',
).replace(
    '- Shooter / arena / space: keep firing at the nearest enemy, keep moving but stay away from walls and corners, dodge bullets, pick up power-ups.',
    '- Shooter / arena / space: keep firing at the nearest enemy (enable autofire if controls offer a toggle), keep moving away from walls and corners, dodge bullets, pick up power-ups.',
).replace(
    'MODE says who plays between your replies. live: the game moves on its own (action, shooters, racing, platformers, rhythm, idle and clicker games, tower defence while a wave runs), or many quick moves beat a few careful ones (2048 and other sliding-tile merge games are always live: their score grows with the number of moves): a fast player follows your PLAN several times a second until your next reply. turns: nothing on screen changes until an input is made, each move counts, and moves are made with the mouse (puzzles with few or limited moves, board and card games, turn-based strategy, golf or aiming between shots): then ONLY your ACT runs, once, exactly as written, and nothing else touches the game until your next reply, which comes as soon as the screen settles. An ACT with no click or drag always plays live. In turns mode think each move through, take positions from the NOW screenshot, chain several moves with ; only when you are sure of them, and check in LEARNED what your last ACT did. When unsure, say live.',
    "MODE says who plays between your replies. live: the game moves on its own (action, shooters, racing, platformers, rhythm, idle/clicker, tower defence during waves) OR many quick moves beat careful ones (2048 / sliding-tile merge games are ALWAYS live!). turns: nothing on screen changes until an input is made AND every move counts (logic/grid/word puzzles, turn-based dungeons/roguelikes with limited moves or battery, board and card games, mini-golf/aiming between shots): then ONLY your ACT runs, once, as written, and nothing else touches the game until your next reply as soon as the screen settles. In physics/aiming/golf/card turns where outcomes bounce or reveal hidden cards, play ONE move per turn; only chain multiple moves with ';' when completely deterministic (e.g. grid steps 'tap ArrowRight 3; tap ArrowDown 2' or guaranteed click chains). Check LEARNED for what your last ACT did. When unsure, say live.",
)
SYSTEM_PLAN = (_SP_V34.replace('\nReply in exactly this format', CTL_COACH_V34 + '\nReply in exactly this format')
               + '\nCODE: none, keep, or a controller in a ```python block')

# ---- key normalisation -------------------------------------------------------------------------------
_ALIAS = {
    'space': 'Space', 'spacebar': 'Space', 'enter': 'Enter', 'return': 'Enter', 'esc': 'Escape',
    'escape': 'Escape', 'tab': 'Tab', 'shift': 'Shift', 'shiftleft': 'Shift', 'lshift': 'Shift',
    'ctrl': 'Control', 'control': 'Control', 'controlleft': 'Control', 'alt': 'Alt', 'backspace': 'Backspace',
    'delete': 'Delete', 'del': 'Delete', 'up': 'ArrowUp', 'arrowup': 'ArrowUp', 'uparrow': 'ArrowUp',
    'down': 'ArrowDown', 'arrowdown': 'ArrowDown', 'downarrow': 'ArrowDown', 'left': 'ArrowLeft',
    'arrowleft': 'ArrowLeft', 'leftarrow': 'ArrowLeft', 'right': 'ArrowRight', 'arrowright': 'ArrowRight',
    'rightarrow': 'ArrowRight', 'pageup': 'PageUp', 'pagedown': 'PageDown', 'home': 'Home', 'end': 'End',
    'insert': 'Insert', '↑': 'ArrowUp', '↓': 'ArrowDown', '←': 'ArrowLeft', '→': 'ArrowRight',
}
_LMB = {'mouse', 'lmb', 'mouseleft', 'leftmouse', 'leftclick', 'mouse1', 'leftbutton', 'lclick'}
_RMB = {'rmb', 'mouseright', 'rightmouse', 'rightclick', 'mouse2', 'rightbutton'}
_NUM = re.compile(r'^-?\d+(?:\.\d+)?$')


def norm_key(tok):
    t = tok.strip().strip('"\'`.,:[]{}()')
    if not t:
        return None
    low = t.lower()
    if low in _ALIAS:
        k = _ALIAS[low]
    elif len(t) == 1:
        k = low if t.isalpha() else t
    elif low in NAMED_LOWER:
        k = NAMED_LOWER[low]
    elif re.fullmatch(r'f\d{1,2}', low):
        k = low.upper()
    elif re.fullmatch(r'key[a-z]', low):
        k = low[3]
    elif re.fullmatch(r'digit\d', low):
        k = low[5]
    else:
        return None
    if NAMED_KEYS and len(k) > 1 and k not in NAMED_KEYS:
        return NAMED_LOWER.get(k.lower())
    return k


def _clamp(v, lo, hi):
    return max(lo, min(hi, v))


# ---- command language: parse -> ops -----------------------------------------------------------------
_VERBS = {'click', 'lclick', 'rclick', 'rightclick', 'dblclick', 'doubleclick', 'clicks', 'move', 'hover', 'aim',
          'drag', 'swipe', 'scroll', 'wheel', 'tap', 'press', 'key', 'hold', 'keys', 'wait', 'sleep', 'idle',
          'clear', 'type', 'skip', 'noop'}


def _pick_line(text):
    text = text.replace('`', ' ').replace('*', ' ')
    m = re.search(r'ACT\s*:\s*([^\n]*)', text)
    if m and m.group(1).strip():
        return m.group(1)
    for line in text.splitlines():
        words = line.replace(';', ' ').split()
        if words and words[0].lower().rstrip(':') in _VERBS:
            return line
    return text.splitlines()[0] if text.strip() else ''


def parse_program(text):
    ops = []
    for part in re.split(r'[;|]', _pick_line(text)):
        toks = re.sub(r'[,()=]', ' ', part).split()
        if not toks:
            continue
        verb = toks[0].lower().rstrip(':')
        args = toks[1:]
        nums = [float(a) for a in args if _NUM.match(a)]
        words = [a for a in args if not _NUM.match(a)]
        xy = lambda i=0: (_clamp(int(nums[i]), 0, 999), _clamp(int(nums[i + 1]), 0, 999))
        try:
            if verb in ('click', 'lclick') and len(nums) >= 2:
                ops.append({'op': 'click', 'xy': xy(), 'b': 'left'})
            elif verb in ('rclick', 'rightclick') and len(nums) >= 2:
                ops.append({'op': 'click', 'xy': xy(), 'b': 'right'})
            elif verb in ('dblclick', 'doubleclick') and len(nums) >= 2:
                ops.append({'op': 'clicks', 'xy': xy(), 'n': 2})
            elif verb == 'clicks' and len(nums) >= 2:
                n = int(nums[2]) if len(nums) >= 3 else 10
                ops.append({'op': 'clicks', 'xy': xy(), 'n': _clamp(n, 1, 40)})
            elif verb in ('move', 'hover', 'aim') and len(nums) >= 2:
                ms = int(nums[2]) if len(nums) >= 3 else 0
                ops.append({'op': 'move', 'xy': xy(), 'ms': _clamp(ms, 0, 3000)})
            elif verb in ('drag', 'swipe') and len(nums) >= 4:
                ops.append({'op': 'drag', 'xy': xy(0), 'xy2': xy(2)})
            elif verb in ('scroll', 'wheel') and len(nums) >= 2:
                dy = int(_clamp(nums[2], -2000, 2000)) if len(nums) >= 3 else 300
                ops.append({'op': 'scroll', 'xy': xy(), 'dy': dy})
            elif verb in ('tap', 'press', 'key') and words:
                keys = [norm_key(k) for w in words for k in w.split('+')]
                keys = [k for k in keys if k]
                n = _clamp(int(nums[0]), 1, 20) if nums else 1
                if len(keys) == 1:
                    ops.append({'op': 'tap', 'key': keys[0], 'n': n})
                elif keys:
                    ops.append({'op': 'hold', 'keys': keys, 'buttons': [], 'xy': None, 'ms': 120})
            elif verb in ('hold', 'keys') or (verb not in _VERBS and norm_key(toks[0]) and len(toks[0]) > 1):
                if verb not in ('hold', 'keys'):
                    words = [toks[0]] + words
                keys, buttons = [], []
                for w in words:
                    for k in w.split('+'):
                        lk = k.lower().strip()
                        if lk in _LMB:
                            buttons.append('left')
                        elif lk in _RMB:
                            buttons.append('right')
                        else:
                            nk = norm_key(k)
                            if nk and nk not in keys:
                                keys.append(nk)
                pos, ms = None, None
                if len(nums) >= 3:
                    pos, ms = xy(), int(nums[2])
                elif len(nums) == 2:
                    pos = xy()
                elif len(nums) == 1:
                    ms = int(nums[0])
                if keys or buttons:
                    ops.append({'op': 'hold', 'keys': keys, 'buttons': sorted(set(buttons)), 'xy': pos,
                                'ms': None if ms is None else _clamp(ms, 0, 3000)})
            elif verb in ('wait', 'sleep', 'idle'):
                ops.append({'op': 'wait', 'ms': _clamp(int(nums[0]) if nums else 300, 0, 3000)})
            elif verb == 'clear':
                ops.append({'op': 'clear'})
            elif verb == 'type':
                txt = part.split(None, 1)[1].strip().strip('"\'') if len(part.split(None, 1)) > 1 else ''
                if txt:
                    ops.append({'op': 'type', 'text': txt[:30]})
            elif verb in ('skip', 'noop'):
                ops.append({'op': 'wait', 'ms': 300})
        except (ValueError, IndexError):
            continue
        if len(ops) >= 12:
            break
    return ops


def fmt_program(ops):
    out = []
    for o in ops:
        k = o['op']
        if k == 'click':
            out.append(f"{'click' if o['b'] == 'left' else 'rclick'} {o['xy'][0]} {o['xy'][1]}")
        elif k == 'clicks':
            out.append(f"clicks {o['xy'][0]} {o['xy'][1]} {o['n']}")
        elif k == 'move':
            out.append(f"move {o['xy'][0]} {o['xy'][1]}" + (f" {o['ms']}" if o['ms'] else ''))
        elif k == 'drag':
            out.append(f"drag {o['xy'][0]} {o['xy'][1]} {o['xy2'][0]} {o['xy2'][1]}")
        elif k == 'scroll':
            out.append(f"scroll {o['xy'][0]} {o['xy'][1]} {o['dy']}")
        elif k == 'clear':
            out.append("clear")
        elif k == 'tap':
            out.append(f"tap {o['key']}" + (f" {o['n']}" if o['n'] > 1 else ''))
        elif k == 'hold':
            ks = '+'.join(o['keys'] + (['Mouse'] if 'left' in o['buttons'] else []))
            s = f"hold {ks}"
            if o['xy']:
                s += f" {o['xy'][0]} {o['xy'][1]}"
            if o['ms'] is not None:
                s += f" {o['ms']}"
            out.append(s)
        elif k == 'wait':
            out.append(f"wait {o['ms']}")
        elif k == 'type':
            out.append(f"type {o['text']}")
    return '; '.join(out)


# ---- tool schemas (read at runtime, so compiled actions respect the harness' bounds) -----------------
def _as_dict(t):
    if isinstance(t, dict):
        return t
    if hasattr(t, 'model_dump'):
        return t.model_dump()
    if dataclasses.is_dataclass(t):
        return dataclasses.asdict(t)
    return dict(getattr(t, '__dict__', {}))


class ToolTable:
    def __init__(self, tools):
        self.schemas = {}
        for t in tools or []:
            d = _as_dict(t)
            name = d.get('name') or getattr(t, 'name', None)
            schema = d.get('parameters') or d.get('input_schema') or d.get('schema') or d.get('params') or {}
            if name:
                self.schemas[str(name)] = schema if isinstance(schema, dict) else {}
        self.has = lambda n: (not self.schemas) or n in self.schemas
        seq = self.schemas.get('sequence', {})
        steps = (seq.get('properties') or {}).get('steps') or {}
        items = steps.get('items') or {}
        self.step_fields = set((items.get('properties') or {}).keys())
        self.max_steps = int(steps.get('maxItems') or 200)
        dur = (items.get('properties') or {}).get('duration_ms') or {}
        self.max_dur = int(dur.get('maximum') or 10000)

    def props(self, name):
        return set(((self.schemas.get(name) or {}).get('properties') or {}).keys())


# ---- compile ops -> Action -----------------------------------------------------------------------------
class Compiler:
    def __init__(self, W, H, table, pointer, box=None):
        self.W, self.H, self.t = W, H, table
        self.box = box or (0, 0, W, H)      # the 0-999 grid covers this box (the game area the model sees)
        self.px, self.py = pointer if pointer else (W // 2, H // 2)
        self.committed_ms = 0               # timed part of the last compiled program (not its open-ended hold)

    def pix(self, xy):
        x0, y0, x1, y1 = self.box
        return (int(round(x0 + xy[0] * (x1 - x0 - 1) / 999)), int(round(y0 + xy[1] * (y1 - y0 - 1) / 999)))

    def single(self, o):
        """One op as a plain tool, when that is enough (fewer moving parts, never refused for length)."""
        t = self.t
        if o['op'] == 'click' and t.has('click'):
            x, y = self.pix(o['xy'])
            p = {'x': x, 'y': y}
            if o['b'] != 'left':
                if 'button' not in t.props('click'):
                    return None
                p['button'] = o['b']
            self.px, self.py = x, y
            return Action('click', p)
        if o['op'] == 'tap' and o['n'] == 1 and t.has('press_key'):
            return Action('press_key', {'key': o['key']})
        if o['op'] == 'move' and not o['ms'] and t.has('move'):
            x, y = self.pix(o['xy'])
            self.px, self.py = x, y
            return Action('move', {'x': x, 'y': y})
        if o['op'] == 'drag' and t.has('drag'):
            props = t.props('drag')
            (x1, y1), (x2, y2) = self.pix(o['xy']), self.pix(o['xy2'])
            if V34_DRAG_FIX and (not props or {'x', 'y', 'x2', 'y2'} <= props):
                self.px, self.py = x2, y2
                dist_px = _math.hypot(x2 - x1, y2 - y1)
                self.committed_ms = min(2500, int(dist_px / 20.0 * 55 + 150))
                return Action('drag', {'x': x1, 'y': y1, 'x2': x2, 'y2': y2})
            if {'x1', 'y1', 'x2', 'y2'} <= props:
                self.px, self.py = x2, y2
                return Action('drag', {'x1': x1, 'y1': y1, 'x2': x2, 'y2': y2})
        if o['op'] == 'scroll' and t.has('scroll'):
            if V34_DRAG_FIX and int(o['dy']) == 0:
                return None
            props = t.props('scroll')
            req = set((t.schemas.get('scroll') or {}).get('required') or ())
            x, y = self.pix(o['xy'])
            p = {}
            if not props or 'x' in props:
                p['x'], p['y'] = x, y
            if 'dy' in props:
                p['dy'] = int(o['dy'])
            elif not props or 'delta_y' in props:
                p['delta_y'] = int(o['dy'])
            if 'delta_x' in req:
                p['delta_x'] = 0
            elif 'dx' in req:
                p['dx'] = 0
            if p:
                self.px, self.py = x, y
                return Action('scroll', p)
        return None

    def sequence(self, ops, turn_mode=False):
        steps, total, open_ms = [], 0, 0
        cap = max(4, self.t.max_steps) - 1

        def add(keys, buttons, ms, pos=None):
            nonlocal total
            if len(steps) >= cap:
                return
            if pos is not None:
                self.px, self.py = pos
            ms = int(_clamp(ms, 0, self.t.max_dur))
            steps.append({'keys': list(keys), 'buttons': list(buttons), 'x': self.px, 'y': self.py,
                          'duration_ms': ms})
            total += ms

        for i, o in enumerate(ops):
            if total >= MAX_PROGRAM_MS or len(steps) >= cap:
                break
            last = i == len(ops) - 1
            k = o['op']
            if k == 'click':
                add([], [], 20, self.pix(o['xy'])); add([], [o['b']], 50); add([], [], 40)
            elif k == 'clicks':
                add([], [], 20, self.pix(o['xy']))
                for _ in range(o['n']):
                    add([], ['left'], 30); add([], [], 30)
            elif k == 'move':
                add([], [], max(40, o['ms']), self.pix(o['xy']))
            elif k == 'drag':
                (x1, y1), (x2, y2) = self.pix(o['xy']), self.pix(o['xy2'])
                nseg = int(_clamp(_math.hypot(x2 - x1, y2 - y1) / 35.0, 6, 16)) if V34_DRAG_FIX else 6
                add([], [], 30, (x1, y1)); add([], ['left'], 60, (x1, y1))
                for j in range(1, nseg + 1):
                    add([], ['left'], 30, (x1 + (x2 - x1) * j // nseg, y1 + (y2 - y1) * j // nseg))
                add([], ['left'], 60, (x2, y2)); add([], [], 30)
            elif k == 'tap':
                gap_ms = 140 if (V34_TURNS_V3 and turn_mode and (o['n'] > 1 or len(ops) > 1)) else 40
                for _ in range(o['n']):
                    add([o['key']], [], 70); add([], [], gap_ms)
            elif k == 'hold':
                ms = o['ms'] if o['ms'] is not None else (TRAIL_HOLD_MS if last else 300)
                if last and o['ms'] is None:
                    open_ms = ms                  # runs until the next reply: not part of the committed time
                add(o['keys'], o['buttons'], ms, self.pix(o['xy']) if o['xy'] else None)
            elif k == 'wait':
                add([], [], o['ms'])
            elif k == 'scroll':
                add([], [], 30, self.pix(o['xy']))
                skey = 'PageDown' if o['dy'] >= 0 else 'PageUp'
                if not NAMED_KEYS or skey in NAMED_KEYS:
                    add([skey], [], 60); add([], [], 30)
            elif k == 'clear':
                ctrl = 'Control' if (not NAMED_KEYS or 'Control' in NAMED_KEYS) else None
                bs = 'Backspace' if (not NAMED_KEYS or 'Backspace' in NAMED_KEYS) else None
                if ctrl and bs:
                    add([ctrl, 'a'], [], 45); add([], [], 20); add([bs], [], 45); add([], [], 20)
                if bs:
                    for _ in range(8):
                        add([bs], [], 25); add([], [], 15)
            elif k == 'type':
                for ch in o['text']:
                    key = 'Space' if ch == ' ' else (ch.lower() if ch.isalpha() else ch)
                    add([key], [], 50); add([], [], 30)
        steps.append({'keys': [], 'buttons': [], 'x': self.px, 'y': self.py, 'duration_ms': 0})  # release all
        self.committed_ms = max(0, total - open_ms)
        if self.t.step_fields:
            steps = [{k: v for k, v in s.items() if k in self.t.step_fields} for s in steps]
        return Action('sequence', {'steps': steps})

    def fallback(self, o):
        """Without `sequence`: the first op as the closest single tool."""
        a = self.single(o)
        if a is not None:
            return a
        t = self.t
        if o['op'] in ('click', 'clicks') and t.has('click'):
            x, y = self.pix(o['xy'])
            self.px, self.py = x, y
            return Action('click', {'x': x, 'y': y})
        if o['op'] == 'tap' and t.has('press_key'):
            return Action('press_key', {'key': o['key']})
        if o['op'] == 'hold' and o['keys']:
            props = t.props('hold_keys')
            if 'hold_keys' in t.schemas and 'keys' in props:
                p = {'keys': o['keys']}
                for name in ('duration_ms', 'ms', 'duration'):
                    if name in props:
                        p[name] = o['ms'] if o['ms'] is not None else TRAIL_HOLD_MS
                return Action('hold_keys', p)
            if t.has('press_key'):
                return Action('press_key', {'key': o['keys'][0]})
        if o['op'] == 'hold' and o['xy'] and t.has('click'):
            x, y = self.pix(o['xy'])
            return Action('click', {'x': x, 'y': y})
        return Action('skip')

    def compile(self, ops, use_sequence, turn_mode=False):
        if not ops:
            return Action('skip')
        if len(ops) == 1:
            a = self.single(ops[0])
            if a is not None:
                return a
        if use_sequence and self.t.has('sequence'):
            return self.sequence(ops, turn_mode=turn_mode)
        return self.fallback(ops[0])


# ---- perception scaffolds ------------------------------------------------------------------------------
def _font(size):
    try:
        return ImageFont.load_default(size=size)
    except Exception:
        return ImageFont.load_default()


_GRID_CACHE = {}


def grid_overlay(img):
    """Faint lines every 100 units of the 0-999 action grid with edge labels (cached per resolution)."""
    im = img.convert('RGBA')
    w, h = im.size
    layer = _GRID_CACHE.get((w, h))
    if layer is None:
        if len(_GRID_CACHE) >= 8:
            _GRID_CACHE.pop(next(iter(_GRID_CACHE)))
        layer = Image.new('RGBA', (w, h), (0, 0, 0, 0))
        d = ImageDraw.Draw(layer)
        fs = max(10, min(w, h) // 45)
        font = _font(fs)
        for v in range(100, 1000, 100):
            x = round(v * (w - 1) / 999)
            y = round(v * (h - 1) / 999)
            d.line([(x, 0), (x, h)], fill=(255, 0, 255, 46), width=1)
            d.line([(0, y), (w, y)], fill=(255, 0, 255, 46), width=1)
            for (tx, ty) in ((x + 2, 1), (1, y + 1)):
                d.rectangle([tx - 1, ty - 1, tx + 3 * fs * 0.62, ty + fs + 1], fill=(0, 0, 0, 120))
                d.text((tx, ty), str(v), fill=(255, 255, 255, 220), font=font)
        _GRID_CACHE[(w, h)] = layer
    return Image.alpha_composite(im, layer).convert('RGB')


# ---- pixels ------------------------------------------------------------------------------------------------
def _small(img):
    return np.asarray(img.convert('L').resize((96, 54), Image.BILINEAR), dtype=np.float32) / 255.0


def _screen_key(small):
    q = (small[::6, ::6] * 7).astype(np.uint8)   # coarse: robust to small HUD/timer changes
    return hashlib.md5(q.tobytes()).hexdigest()[:12]


def _jpeg_of(item):
    if isinstance(item, (bytes, bytearray)):
        return bytes(item)
    if isinstance(item, (tuple, list)):
        for v in item:
            if isinstance(v, (bytes, bytearray)):
                return bytes(v)
    for name in ('image', 'jpeg', 'data'):
        v = getattr(item, name, None)
        if isinstance(v, (bytes, bytearray)):
            return bytes(v)
    return None


def _refusal(last):
    """Error text if the previous reply was refused, else ''."""
    if last is None:
        return ''
    d = last if isinstance(last, dict) else _as_dict(last)
    if not d:
        s = str(last)
        return s[:160] if re.search(r'refus|invalid|error', s, re.I) else ''
    ok = d.get('ok', True)
    err = d.get('error') or d.get('reason') or ''
    if ok is False or err:
        return str(err or 'refused')[:160]
    return ''


# deterministic probes for a screen that ignores the model's inputs (menus, focus, game-over)
UNSTICK = [
    'click 500 500', 'tap Enter', 'tap Space', 'click 500 620', 'click 500 760', 'tap ArrowDown; tap Enter',
    'click 500 380', 'hold ArrowRight 600; tap ArrowUp', 'click 500 880', 'click 320 500',
]


from concurrent.futures import ThreadPoolExecutor

COACH_STALE_S = 75.0   # coach replies older than this (game time since the request started) are dropped


class BackgroundCoach:
    """One outstanding planner request across games (after lightningv08); the second server slot stays for the actor."""

    def __init__(self, client):
        self.client = client
        self.pool = ThreadPoolExecutor(max_workers=1)
        self.current = None

    def available(self):
        return self.current is None or self.current.done()

    def start(self, request):
        if callable(request):
            self.current = self.pool.submit(request)
        else:
            self.current = self.pool.submit(self.client.generate, *request)
        return self.current


BACKGROUND_COACH = BackgroundCoach(FlashNextBackend(FLASH_URL, SERVED_MODEL_NAME))


# ---- v2 additions: game-area crop, program commit window, correct effect attribution -------------------
COMMIT_MAX_S = 1.5       # the timed part of a program (taps, clicks, waits, timed holds) runs to its end, up to this
CROP = True              # send the model only the game area when the page around it is a flat colour
CROP_TOL = 20            # colour distance (max over RGB, 0-255) still counted as the page colour
CROP_MIN_CUT = 0.15      # crop only when that removes at least this share of the frame
CROP_MIN_SIDE = 0.2      # ... and the game area is at least this share of each frame side
CROP_MARGIN = 0.03       # margin kept around the game area, share of each frame side
UPSCALE_TO = 448         # a game area smaller than this (long side) is enlarged by an integer factor (<= 3)


def content_box(frame):
    """Bounding box (frame px) of everything that differs from a flat page colour around the frame, or None
    when the frame's border is not one flat colour (the game reaches the edge of the page)."""
    fw, fh = frame.size
    k = 4 if min(fw, fh) >= 400 else 1
    a = np.asarray(frame.reduce(k) if k > 1 else frame, dtype=np.int16)
    h, w, _ = a.shape
    ring = np.concatenate([a[:2].reshape(-1, 3), a[-2:].reshape(-1, 3),
                           a[:, :2].reshape(-1, 3), a[:, -2:].reshape(-1, 3)])
    bg = np.median(ring, axis=0)
    if (np.abs(ring - bg).max(1) > CROP_TOL).mean() > 0.03:
        return None
    mask = np.abs(a - bg).max(2) > CROP_TOL
    rows = np.flatnonzero(mask.sum(1) >= 2)
    cols = np.flatnonzero(mask.sum(0) >= 2)
    if rows.size == 0 or cols.size == 0:
        return (fw * 0.5, fh * 0.5, fw * 0.5, fh * 0.5)     # blank screen: an empty box
    sx, sy = fw / w, fh / h
    return (cols[0] * sx, rows[0] * sy, (cols[-1] + 1) * sx, (rows[-1] + 1) * sy)


TURN_SETTLE_S = 1.2       # v32 default (v34 uses 0.6 when V34_TURNS_V3 is True)
TURN_SETTLE_MAX_S = 4.0   # v32 default (v34 uses 2.5 when V34_TURNS_V3 is True)
TURN_QUIET_S = 3.0        # motion later than this after a move, with no input, means the game is live
TURN_LIVE_EPS = 0.008     # ... when the screen changes by more than this (mean |diff|, 0..1)
MERGE_GAME_RE = re.compile(r'\b(2048|merge|combine tiles|double|threes)\b', re.I)
TURN_BRIEF_RE = re.compile(r'\b(turn[- ]based|turns?|dungeon|roguelike|puzzle|limited moves?|battery|'
                           r'sokoban|chess|board|solitaire|card|golf|putt|word|riddle|type|minesweeper|sudoku)\b', re.I)
_SCORE_KW_RE = re.compile(
    r'(?:score|points?|pts|dollars?|money|cash|gold|wave|solved|sum\s+of\s+levels|'
    r'total\s+levels?|holes?\s+completed|cards?\s+on\s+foundations?|highscore|best)\s*[:=≈~]?\s*\$?\s*'
    r'(-?\d[\d,]*(?:\.\d+)?)\s*([KMB])?(?![a-zA-Z])', re.I)
_SCORE_DOLLAR_RE = re.compile(r'\$\s*(-?\d[\d,]*(?:\.\d+)?)\s*([KMB])?(?![a-zA-Z])', re.I)
_SCORE_LEAD_RE = re.compile(r'^[~≈]?\s*(-?\d[\d,]*(?:\.\d+)?)\s*([KMB])?(?:\s*(?:$|\(|,|solved|cards?|holes?|pts|points?|kills?|waves?|laps?))', re.I)
_SCORE_NOISE_RE = re.compile(
    r'\b(?:P\d+/\d+|(?:hole|stage|floor|level|lives?|hp|enemies|tacadas|strokes?)\s*[:=]?\s*\d+(?:\s*(?:of|/)\s*\d+)?)\b', re.I)


def _parse_score_num(text):
    """Strictly extract primary numeric score from Coach SCORE line (ignores Hole 1 of 10, P6/6, Floor: 300)."""
    if not text:
        return None
    s = str(text).strip()
    if not s or s.startswith('?') or re.match(r'(?i)^(none|unknown|n/?a|-)$', s):
        return None
    def _val(m):
        try:
            v = float(m.group(1).replace(',', ''))
        except ValueError:
            return None
        return v * {'k': 1e3, 'm': 1e6, 'b': 1e9}.get((m.group(2) or '').lower(), 1.0)
    m = _SCORE_KW_RE.search(s)
    if m:
        return _val(m)
    m = _SCORE_DOLLAR_RE.search(s)
    if m:
        return _val(m)
    cleaned = _SCORE_NOISE_RE.sub('', s).strip(' ,;:-')
    m = _SCORE_LEAD_RE.match(cleaned)
    if m:
        return _val(m)
    return None

JOURNAL_N = 8             # coach replies kept as the coach's memory of this game
JOURNAL_FIELD_MAX = 400    # characters kept per field of a remembered reply
JOURNAL_MAX_CHARS = 4000   # the remembered replies shown per coach request (oldest dropped first)
JOURNAL_NOTE_MAX = 450     # characters per SCREEN / LEARNED / PLAN line in the actor's notes

DIFF_EPS = 24            # CHANGES image: a pixel changed when a channel moved by more than this (0-255)
DIFF_MIN_SHARE = 0.0005  # ... and the image is left out when fewer than this share of pixels changed


def _crop_scale_img(frame, fbox, max_side=IMG_SIDE):
    im = frame.crop(fbox) if fbox else frame.copy()
    side = max(im.size)
    if side < UPSCALE_TO:
        k = min(3, -(-UPSCALE_TO // max(1, side)))
        im = im.resize((im.size[0] * k, im.size[1] * k), Image.NEAREST)
    im.thumbnail((max_side, max_side))
    return im


def _diff_raw_images(prev, cur):
    try:
        a = np.asarray(prev.convert('RGB'), dtype=np.int16)
        b = np.asarray(cur.convert('RGB'), dtype=np.int16)
        if a.shape != b.shape:
            return None
        mask = np.abs(a - b).max(axis=2) > DIFF_EPS
        if mask.mean() < DIFF_MIN_SHARE:
            return None
        out = (b.mean(axis=2, keepdims=True).repeat(3, axis=2) * 0.18 + 12).astype(np.uint8)
        out[mask] = b[mask].astype(np.uint8)
        return Image.fromarray(out)
    except Exception as e:
        print('diff image error:', repr(e)[:120])
        return None


class QwenAgent:
    def __init__(self):
        self.last_elapsed = float('inf')
        self.desc = None
        self.game_epoch = 0
        self.table, self._tools_id = ToolTable([]), None
        self._new_game()

    def reset_game(self):
        self.last_elapsed = float('inf')
        self.desc = None
        self._new_game()

    # -- per-game state --------------------------------------------------------------------------------
    def _new_game(self):
        self.game_epoch = getattr(self, 'game_epoch', 0) + 1
        print('coach thinking so far:', COACH_STATS)
        self.steps = 0
        self.notes = ''
        self.reflections = deque(maxlen=REFLECT_KEEP)
        self._reflect_dirty = False
        self.big_before = None
        self.convo = CoachConvo()
        self.journal = []
        self.turn_hold, self.turn_ops, self.turn_until, self.turn_t = False, None, None, 0.0
        self.turn_live, self.turn_live_prev, self.turn_moves, self.turn_still = 0.0, 0.0, 0, 0
        self.last_prog_s = 0.0
        self.last_stall_frame_at = -float('inf')
        self.plan_t = None
        self.pending_plan = None
        self.coach_request_frame = None
        self.fresh_coach_move = None
        self.actor_reply = ''
        self.last_coach = ''
        self.log = deque(maxlen=8)          # {'t', 'cmd', 'change', 'active', 'key', 'ops', 'commit'}
        self.frames = deque(maxlen=48)      # (elapsed, jpeg bytes)
        self.prev_small = None
        self.frozen = 0
        self.scores = deque(maxlen=6)
        self.pointer = None
        self.use_sequence = True
        self.seq_refusals = 0
        self.last_tool = None
        self.noop = {}                      # screen_key -> set of commands that changed nothing there
        self.unstick_i = 0
        self.last_action = 'none'
        self.thought_s = 0.0
        self.mode = ''
        self.run_entry = None               # log entry whose program ran during the last interval
        self.next_entry = None              # sent last step; it starts at the next observation
        self.commit_until = -1.0
        self.lat_est = 0.4                  # game seconds from a model step to its program's start
        self.win_active = 0.0               # largest change since the last model step
        self.union, self.full = None, False
        self.box = self.fbox = None         # crop box in screen px / frame px, None = whole frame
        self.view_box = None
        self.ctl = None                     # the coach's running controller (Controller) or None
        self.ctl_cur = self.ctl_prev = None # controller views of this and the previous observation
        self.ctl_note = ''                  # why the last controller was rejected or dropped (told to the coach)
        self.ctl_events = []                # start / stop / reject events (diagnostic logs)
        self.ctl_track = CtlTracker()       # objects of the game area: the player (s.me()), static pixels
        self.ctl_vnow = None                # controller view of this observation (the tracker's)
        self.ctl_hist = deque(maxlen=4)
        self.skey_hist = deque(maxlen=16)
        self.turn_pre_frame = None
        self.best_score = None
        self.best_score_str = ''
        self.last_score_val = None
        self.last_score_up_t = 0.0
        self.flat_score_turns = 0

    # -- public interface ------------------------------------------------------------------------------
    def step(self, obs, tools):
        t0 = time.time()
        pad = T('ACT_SECONDS')
        try:
            action, pad = self._step(obs, tools)
        except Exception as e:
            print('agent error:', repr(e)[:300])
            action = Action('skip')
        self.thought_s = time.time() - t0
        time.sleep(max(0.0, pad - self.thought_s))
        return action

    def on_reload(self, el):
        """Browser reload/relaunch: isolate stale pre-reload coach & turn/ctl state while keeping LEARNED + reflections."""
        self.game_epoch = getattr(self, 'game_epoch', 0) + 1
        self.pending_plan = None
        if self.ctl is not None and self.ctl.on:
            self._ctl_stop('browser reload', el)
        self.turn_hold, self.turn_ops, self.turn_until, self.turn_t = False, None, None, 0.0
        self.turn_live = self.turn_live_prev = 0.0
        self.turn_still = 0
        self.pointer = None
        self.run_entry = self.next_entry = None
        self.commit_until = -1.0
        self.coach_request_frame = None
        self.fresh_coach_move = None
        self.prev_small = None
        self.frozen = 0
        self.win_active = 0.0
        self.big_before = None
        self.union = self.box = self.fbox = None
        self.full = False
        self.ctl_cur = self.ctl_prev = None
        self.ctl_hist.clear()
        self.skey_hist.clear()
        self.turn_pre_frame = None
        self.ctl_track.reset()
        # Keep only durable LEARNED rules across reload; drop stale SCREEN and PLAN
        self.notes = '\n'.join(s for s in self.notes.splitlines() if s.startswith('LEARNED:'))

    # -- play decision (Action-First: executes BEFORE firing any new background coach job) -------------
    def _decide_action(self, frame, info, el, delta, active, refused, W, H, small, skey):
        # 1. Coach-written controller plays every 0.2s tick between model replies
        if self.ctl is not None and self.ctl.on:
            res = self._ctl_step(frame, el, delta, refused, W, H, skey)
            if res is not None:
                return res

        # 2. Turns mode (0.399): the coach's ACT is the ONLY input until its next reply
        if self.turn_hold and not (self.ctl is not None and self.ctl.on):
            if el - self.turn_t > COACH_STALE_S + 15.0:
                self.turn_hold, self.turn_ops, self.turn_until = False, None, None
            elif self.turn_ops:
                ops, self.turn_ops = self.turn_ops, None
                self.mode = 'turn'
                self.turn_moves += 1
                if self.frames:
                    self.turn_pre_frame = self.frames[-1]
                act = self._send(ops, W, H, el, skey)
                settle = 0.6 if V34_TURNS_V3 else TURN_SETTLE_S
                self.turn_until = el + self.lat_est + self.last_prog_s + settle
                return act, 0.0
            else:
                quiet_s = 1.5 if V34_TURNS_V3 else TURN_QUIET_S
                if self.turn_until is not None and el >= self.turn_until + quiet_s:
                    self.turn_live = max(self.turn_live, active)
                    if V34_TURNS_V3 and active >= 0.015:
                        self.turn_hold, self.turn_ops, self.turn_until = False, None, None
                if self.turn_hold:
                    self.mode = 'turn-wait'
                    return Action('skip'), 0.0

        # 3. Let the timed part of the running program finish (up to 1.5s)
        if (self.run_entry is not None and el + self.lat_est < self.commit_until - 0.05
                and delta <= BIG_CHANGE and not refused):
            self.mode = 'commit'
            return Action('skip'), 0.0

        self.frozen = self.frozen + 1 if self.win_active < FROZEN_EPS else 0
        self.win_active = 0.0

        # 4. Guarded stall recovery (0.383 V6): try fresh, screen-verified Coach ACT once on stalls
        if not refused and (self.frozen >= 3 or self._looping()):
            move = self._take_stall_command(el, small, skey)
            if move:
                self.mode = 'coach-act'
                return self._send(move, W, H, el, skey), T('ACT_SECONDS')

        # 5. Scripted unstick probes (gated to menu / long freeze) or Fast Actor (with stall-only 2-frame)
        if (self.frozen >= UNSTICK_AFTER and self.frozen % 2 == 0
                and (coach_reads_menu(self.notes) or (self.frozen >= 60 and self.frozen % 8 == 0))):
            self.mode = 'unstick'
            text = UNSTICK[self.unstick_i % len(UNSTICK)]
            self.unstick_i += 1
        else:
            self.mode = 'act'
            try:
                images, prompt = self._actor_inputs(frame, info, el, refused, skey)
                text = MANAGER.generate(SYSTEM_ACT, images, prompt, '', T('ACT_MAX_TOKENS'), 'line')
            except Exception as e:
                print('actor error:', repr(e)[:160])
                text = ''

        ops = parse_program(text)
        if self.mode == 'act':
            self.actor_reply = text
        if self.mode == 'act' and not ops and self.frozen < 3:
            good = self._last_good()
            if good:
                ops, self.mode = good, 'repeat'
        return self._send(ops, W, H, el, skey), T('ACT_SECONDS')

    # -- core --------------------------------------------------------------------------------------------
    def _step(self, obs, tools):
        el = float(getattr(obs, 'elapsed_s', 0.0) or 0.0)
        info = getattr(obs, 'info', None) or {}
        desc = str(info.get('description', ''))
        _la = getattr(obs, 'last_action', None) or {}
        if el < self.last_elapsed - 0.5 or (el == self.last_elapsed and not _la and self.steps > 0) or (self.desc is not None and desc != self.desc):
            self._new_game()
        self.desc = desc
        self.last_elapsed = el
        if id(tools) != self._tools_id:
            self.table, self._tools_id = ToolTable(tools), id(tools)

        frame = Image.open(io.BytesIO(obs.image)).convert('RGB')
        W = int(info.get('width') or frame.size[0])
        H = int(info.get('height') or frame.size[1])

        small = _small(frame)
        delta = 1.0 if self.prev_small is None else float(np.abs(small - self.prev_small).mean())
        motion = 0.0
        recent = list(getattr(obs, 'frames', None) or [])
        if len(recent) >= 2:
            a, b = _jpeg_of(recent[0]), _jpeg_of(recent[-1])
            if a and b:
                motion = float(np.abs(_small(Image.open(io.BytesIO(b))) - _small(Image.open(io.BytesIO(a)))).mean())
        active = max(delta, motion) if self.prev_small is not None else 1.0
        if self.run_entry is not None and self.prev_small is not None:
            e = self.run_entry
            e['change'] = max(e['change'] or 0.0, delta)
            e['active'] = max(e['active'], active)
        ran = self.run_entry
        if self.next_entry is not None:
            self._finish(self.run_entry)
            self.run_entry, self.next_entry = self.next_entry, None
            self.lat_est = _clamp(0.7 * self.lat_est + 0.3 * (el - self.run_entry['t']), 0.2, 1.5)
            self.commit_until = el + self.run_entry['commit']
        self.win_active = max(self.win_active, active)
        self.turn_still = self.turn_still + 1 if active < FROZEN_EPS else 0
        self.prev_small = small
        skey = _screen_key(small)

        refused = _refusal(getattr(obs, 'last_action', None))
        if refused and self.last_tool == 'sequence':
            self.seq_refusals += 1
            if self.seq_refusals >= 3:
                self.use_sequence = False
        elif self.last_tool == 'sequence':
            self.seq_refusals = 0

        self._update_crop(frame, W, H)
        if delta > BIG_CHANGE and self.frames and self.steps > 2:
            self.big_before = (self.frames[-1][0], self.frames[-1][1], el)
            self.fresh_coach_move = None
            # Drop stale SCREEN & PLAN on big scene transitions so live Actor reacts to what is on screen now
            self.notes = '\n'.join(s for s in self.notes.splitlines() if s.startswith('LEARNED:'))
        self.frames.append((el, obs.image))
        try:
            held = ran['cmd'] if ran is not None and el - ran['t'] < 2.0 else None
            self.ctl_vnow = ctl_view(frame, self.fbox)
            if V34_CTL_V2:
                self.ctl_hist.append((self.ctl_vnow, el))
            self.ctl_track.update(self.ctl_vnow, el, held, scene_change=delta > BIG_CHANGE)
        except Exception as e:
            print('ctl tracker error:', repr(e)[:160])
            self.ctl_vnow = None
        self.steps += 1

        if not MANAGER.ready():
            self.mode = 'no-model'
            ops = parse_program(UNSTICK[self.unstick_i % len(UNSTICK)])
            self.unstick_i += 1
            return self._send(ops, W, H, el, None), 1.0

        # 1. Harvest finished background coach advice (protected by game_epoch & COACH_STALE_S)
        if self.pending_plan is not None:
            fut, fut_epoch, fut_t = self.pending_plan
            if fut.done():
                try:
                    advice = fut.result()
                except Exception as e:
                    print('coach error:', repr(e)[:200])
                    advice = ''
                self.pending_plan = None
                if fut_epoch == self.game_epoch and advice and el - fut_t <= COACH_STALE_S:
                    self._read_advice(advice, fut_t)

        # 2. Decide whether a new background coach request is due
        since = None if self.plan_t is None else el - self.plan_t
        need_plan = (since is None or since >= (CTL_PLAN_EVERY_S if self.ctl is not None and self.ctl.on
                                               else T('PLAN_EVERY_S'))
                     or (self.frozen >= 3 and since >= T('PLAN_MIN_GAP_S'))
                     or (delta > BIG_CHANGE and since >= T('PLAN_MIN_GAP_S'))
                     or (self._looping() and since >= T('PLAN_MIN_GAP_S')))
        if self.turn_hold and not (self.ctl is not None and self.ctl.on):
            still_req = 2 if V34_TURNS_V3 else 3
            settle_max = 2.5 if V34_TURNS_V3 else TURN_SETTLE_MAX_S
            need_plan = (self.turn_ops is None and self.turn_until is not None and el >= self.turn_until
                         and (self.turn_still >= still_req or el >= self.turn_until + settle_max))

        # 3. Action-First: execute ctl / turn / commit / stall-recover / act BEFORE firing Coach
        was_turn_hold = self.turn_hold
        action, pad = self._decide_action(frame, info, el, delta, active, refused, W, H, small, skey)
        if was_turn_hold and not self.turn_hold:
            need_plan = True   # turn_hold timed out back to live: wake Coach immediately

        # 4. Launch background coach off-thread after this turn's action is ready (zero prefill contention)
        if need_plan and self.pending_plan is None and BACKGROUND_COACH.available():
            self.coach_request_frame = (el, self.box, small)
            job = self._plan_request(info, el, refused)
            self.pending_plan = (BACKGROUND_COACH.start(job), self.game_epoch, el)
            self.plan_t = el

        return action, pad

    def _send(self, ops, W, H, el, skey):
        comp = Compiler(W, H, self.table, self.pointer, self.box)
        action = comp.compile(ops, self.use_sequence, turn_mode=(self.mode == 'turn'))
        self.last_prog_s = comp.committed_ms / 1000.0
        self.pointer = (comp.px, comp.py)
        self.last_tool = action.tool
        cmd = fmt_program(ops) or 'skip'
        self.last_action = f'[{self.mode}] {cmd}'
        if skey and ops and self.mode in ('act', 'repeat', 'coach-act', 'turn'):
            self.skey_hist.append(skey)
        commit_s = (min(comp.committed_ms / 1000.0, 2.5 if action.tool == 'drag' else COMMIT_MAX_S)
                    if action.tool in ('sequence', 'drag') and comp.committed_ms > 0 else 0.0)
        entry = {'t': el, 'cmd': cmd, 'change': None, 'active': 0.0, 'key': skey if ops else None,
                 'ops': ops if self.mode in ('act', 'repeat') and ops else None,
                 'commit': commit_s}
        self.log.append(entry)
        self.next_entry = entry
        return action

    def _finish(self, e):
        """A program was replaced: if the screen never moved while it ran, remember it did nothing here."""
        if e is not None and e['key'] and e['change'] is not None and e['active'] < FROZEN_EPS:
            self.noop.setdefault(e['key'], set()).add(e['cmd'])

    def _last_good(self):
        for e in reversed(list(self.log)[-5:]):
            if e['ops'] and e['change'] is not None and e['active'] >= FROZEN_EPS:
                return e['ops']
        return None

    # -- game-area crop --------------------------------------------------------------------------------
    def _update_crop(self, frame, W, H):
        if not CROP or self.full:
            self.box = self.fbox = None
            return
        b = content_box(frame)
        if b is None:                          # the game reaches the page edge: whole frame for this game
            self.full, self.box, self.fbox = True, None, None
            return
        u = self.union
        self.union = b if u is None else (min(u[0], b[0]), min(u[1], b[1]), max(u[2], b[2]), max(u[3], b[3]))
        fw, fh = frame.size
        x0, y0, x1, y1 = self.union
        x0, y0 = max(0.0, x0 - CROP_MARGIN * fw), max(0.0, y0 - CROP_MARGIN * fh)
        x1, y1 = min(float(fw), x1 + CROP_MARGIN * fw), min(float(fh), y1 + CROP_MARGIN * fh)
        if (x1 - x0 < CROP_MIN_SIDE * fw or y1 - y0 < CROP_MIN_SIDE * fh
                or (x1 - x0) * (y1 - y0) > (1 - CROP_MIN_CUT) * fw * fh):
            self.box = self.fbox = None
            return
        self.fbox = tuple(int(round(v)) for v in (x0, y0, x1, y1))
        sx, sy = W / fw, H / fh
        self.box = (int(round(x0 * sx)), int(round(y0 * sy)), int(round(x1 * sx)), int(round(y1 * sy)))

    def _view(self, frame):
        """What the model sees: cropped game area, upscaled if small, with cached 0-999 grid."""
        im = _crop_scale_img(frame, self.fbox, IMG_SIDE)
        self.view_box = self.box
        return grid_overlay(im) if GRID_OVERLAY else im

    def _looping(self):
        if len(self.log) >= 4:
            last = list(self.log)[-4:]
            same = len({e['cmd'] for e in last}) == 1
            changes = [e['change'] for e in last if e['change'] is not None]
            if same and bool(changes) and max(changes) < 0.02:
                return True
            if V34_CYCLE_LOOP and len(self.log) >= 6:
                cmds = [e['cmd'] for e in list(self.log)[-6:]]
                if cmds[0] == cmds[2] == cmds[4] and cmds[1] == cmds[3] == cmds[5] and cmds[0] != cmds[1]:
                    ch6 = [e['change'] for e in list(self.log)[-6:] if e['change'] is not None]
                    if ch6 and max(ch6) < 0.05:
                        return True
        if V34_CYCLE_LOOP and len(self.skey_hist) >= 6:
            sk = list(self.skey_hist)
            if sk[-6:-4] == sk[-4:-2] == sk[-2:] and sk[-2] != sk[-1]:
                return True
            if sk[-6:-3] == sk[-3:] and len(set(sk[-3:])) >= 2:
                return True
        return False

    # -- prompts ---------------------------------------------------------------------------------------
    def _brief(self, info):
        parts = []
        for key in ('title', 'genre'):
            if info.get(key):
                parts.append(f'{key.capitalize()}: {info[key]}')
        parts.append(f"Brief: {info.get('description', '')}")
        parts.append(f"Controls: {info.get('controls', '')}")
        return '\n'.join(parts)

    def _log_text(self, n):
        rows = []
        for e in list(self.log)[-n:]:
            ch = 'not seen yet' if e['change'] is None else f"{100 * e['change']:.1f}%"
            rows.append(f"  t={e['t']:.0f}s: {e['cmd'][:90]} -> screen change while it ran: {ch}")
        return '\n'.join(rows) if rows else '  (none yet)'

    def _warnings(self, refused, skey):
        w = []
        if refused:
            w.append(f'The game refused your previous input: {refused}')
        if self.frozen >= 3:
            w.append(f'The screen has not changed for {self.frozen} replies: your inputs are not working. '
                     'Try something different (click a visible button, Enter, Space, other keys).')
        if self._looping():
            w.append('You repeated the same input 4 times with almost no effect. Change it.')
        dead = sorted(self.noop.get(skey, ()))[:5]
        if dead:
            w.append('On this screen these inputs did nothing: ' + ' | '.join(d[:60] for d in dead))
        return '\n'.join(w)

    def _time(self, info, el):
        rem = info.get('remaining_s')
        return f'Game time: {el:.0f} s played' + (f', {float(rem):.0f} s left.' if rem is not None else '.')

    def _actor_inputs(self, frame, info, el, refused, skey):
        """Fast 1-frame Actor during live play; compact 384px prior frame ONLY when stalled (0.383 V6)."""
        current = self._view(frame)
        prompt = self._act_prompt(info, el, refused, skey)
        if (refused or not (self.frozen >= 3 or self._looping()) or coach_reads_menu(self.notes)
                or el - self.last_stall_frame_at < 5.0):
            return [current], prompt
        earlier = next(((t, j) for t, j in reversed(self.frames) if 1.5 <= el - t <= 5.0), None)
        if earlier is None:
            return [current], prompt
        try:
            t, jpeg = earlier
            previous = Image.open(io.BytesIO(jpeg)).convert('RGB')
            if self.fbox is not None:
                previous = previous.crop(self.fbox)
            previous.thumbnail((384, 384))
            self.last_stall_frame_at = el
            hint = (f'First image: {el - t:.1f} seconds ago. Second image: NOW. '
                    'Use the second image for coordinates. Compare your last inputs with what visibly changed.')
            return [previous, current], hint + '\n' + prompt
        except Exception as e:
            print('stall prev frame error:', repr(e)[:120])
            return [current], prompt

    def _act_prompt(self, info, el, refused, skey):
        text = [self._brief(info), self._time(info, el)]
        if self.notes:
            text.append('NOTES from your coach:\n' + self.notes)
        if self.reflections:
            text.append('LESSONS from earlier failed tries in this game (apply the change): '
                        + ' | '.join(r for _, r in self.reflections))
        text.append('Recent inputs (oldest first):\n' + self._log_text(4))
        w = self._warnings(refused, skey)
        if w:
            text.append('WARNING: ' + w)
        text.append('The screenshot is NOW. Your commands:')
        return '\n'.join(text)

    def _plan_request(self, info, el, refused):
        """Snapshot state in <1 ms on main thread; decode full-1024px frames, build CHANGES diff & call SGLang off-thread."""
        frames_snap = list(self.frames)
        fbox_snap = self.fbox
        has_turns = bool(self.convo.turns)
        head = ([] if has_turns else [self._brief(info)]) + [self._time(info, el)]
        if not has_turns:
            if self.journal:
                head.append(self._journal_text(el))
            elif self.notes:
                head.append('Your previous notes:\n' + self.notes)
        turn_mode_now = bool(self.turn_hold and not (self.ctl is not None and self.ctl.on))
        if self.scores:
            s_line = 'Score readings so far: ' + ', '.join(f'{t:.0f}s: {s}' for t, s in self.scores)
            if V34_SCORE_STAGNATION and self.best_score_str:
                s_line += f' (best so far: {self.best_score_str})'
            head.append(s_line)
        score_stagnant = (V34_SCORE_STAGNATION and not turn_mode_now
                          and self.flat_score_turns >= SCORE_STAGNANT_TURNS
                          and self.last_score_val is not None and el - self.last_score_up_t >= SCORE_STAGNANT_S
                          and not coach_reads_menu(self.notes))
        if score_stagnant:
            head.append(f'WARNING: SCORE STAGNANT for {el - self.last_score_up_t:.0f}s (stuck at '
                        f'{self.scores[-1][1] if self.scores else "?"}, best {self.best_score_str or "?"}). '
                        'Your current plan/controller is NOT raising the score! Diagnose why (missing upgrade/'
                        'wave/tab button? wrong target colour? stuck loop? wrong mechanic?) and PIVOT strategy now.')
        head.append('Recent inputs (oldest first):\n' + self._log_text(8))
        w = self._warnings(refused, _screen_key(self.prev_small) if self.prev_small is not None else '')
        if w:
            head.append('WARNING: ' + w)
        if self.turn_hold:
            t = (f'MODE turns: only your ACT lines play ({self.turn_moves} moves so far); nothing else touched '
                 'the game since your last reply.')
            if self.turn_live_prev >= TURN_LIVE_EPS:
                t += (f' But with no input the screen kept changing by itself (up to '
                      f'{100 * self.turn_live_prev:.1f}% a step): if things move on their own, the game is live.')
            head.append(t)
        head.append(self._ctl_brief(el))
        bb = self.big_before
        bb_due = bb is not None and (self.plan_t is None or bb[2] > self.plan_t)
        scr = next((l for l in (self.notes or '').splitlines() if l.upper().startswith('SCREEN')), '')
        if bb_due or DEATH_RE.search(scr):
            head.append('If the run just ended (game over, lost life, reset or failed level), fill REFLECT: '
                        'cause: <what ended the run>; change: <the one concrete change for the retry>.')
        if bb_due:
            self.big_before = None
        trims_before = self.convo.trims
        self._convo_trim(info, el)
        trimmed = self.convo.trims > trims_before
        if self.reflections and (not has_turns or trimmed or self._reflect_dirty):
            head.append('LESSONS from your earlier failed tries in this game (keep applying the change):\n'
                        + '\n'.join(f'- {r}' for _, r in self.reflections))
            self._reflect_dirty = False
        convo_ref = self.convo
        max_tok = T('PLAN_MAX_TOKENS')
        turn_pre_snap = self.turn_pre_frame if (V34_TURNS_V3 and turn_mode_now and has_turns) else None
        deep_live = (not has_turns or bb_due or score_stagnant or self.frozen >= 3 or self._looping()
                     or bool(self.ctl_note) or bool(refused))
        # In MODE: turns, keep turns snappy (COACH_THINK_FAST=1300) after turn 1 unless big scene change!
        routine_fast = (V34_ADAPTIVE_THINK and (
            (turn_mode_now and self.convo.turns >= 1 and not bb_due)
            or (not deep_live and self.ctl is not None and self.ctl.on)
        ))
        think_budget = COACH_THINK_FAST if routine_fast else COACH_THINK
        if routine_fast:
            head.append('Keep reasoning concise and decisive so you answer quickly.')

        def _worker():
            now_t, now_j = frames_snap[-1]
            chosen = []
            if V34_TURNS_V3 and turn_mode_now and has_turns:
                ages_wanted = ()
            else:
                ages_wanted = (3.0,) if has_turns else (8.0, 3.0)
            for age in ages_wanted:
                older = [f for f in frames_snap[:-1] if f[0] <= el - age + 0.6]
                if older and all(older[-1][0] != c[0] for c in chosen):
                    chosen.append(older[-1])
            raw_list = [(t, _crop_scale_img(Image.open(io.BytesIO(j)).convert('RGB'), fbox_snap, IMG_SIDE))
                        for t, j in chosen + [(now_t, now_j)]]
            lines = list(head)
            if bb_due and all(abs(t - bb[0]) > 0.5 for t, _ in raw_list):
                try:
                    bb_im = _crop_scale_img(Image.open(io.BytesIO(bb[1])).convert('RGB'), fbox_snap, IMG_SIDE)
                    raw_list = [(bb[0], bb_im)] + raw_list
                    lines.append(f'The screen changed completely at t={bb[2]:.0f}s (a game over, a new level or a '
                                 f'menu?). The FIRST image is the screen just before that, at t={bb[0]:.0f}s: '
                                 'check it for what happened - what ended the run, or what was completed.')
                except Exception as e:
                    print('death frame error:', repr(e)[:120])
            prev_for_diff = raw_list[-2][1] if len(raw_list) >= 2 else None
            if prev_for_diff is None and turn_pre_snap is not None:
                try:
                    prev_for_diff = _crop_scale_img(Image.open(io.BytesIO(turn_pre_snap[1])).convert('RGB'), fbox_snap, IMG_SIDE)
                except Exception:
                    prev_for_diff = None
            diff = _diff_raw_images(prev_for_diff, raw_list[-1][1]) if prev_for_diff is not None else None
            ages = ', '.join(f'{el - t:.0f} s ago' for t, _ in raw_list[:-1])
            out_imgs = [grid_overlay(im) if GRID_OVERLAY else im for _, im in raw_list]
            if diff is not None:
                out_imgs.append(grid_overlay(diff) if GRID_OVERLAY else diff)
                lines.append(f'Screenshots: {ages + ", " if ages else ""}NOW, then a CHANGES image: the pixels '
                             'that changed from the previous state to NOW in their own colours, everything '
                             'unchanged dark grey.')
            else:
                lines.append(f'Screenshots: {ages + ", " if ages else ""}NOW (last).'
                             + (' Nothing changed since before your last move.' if prev_for_diff is not None else ''))
            sys_p = SYSTEM_PLAN if (V34_CTL_V2 or V34_TURNS_V3) else SYSTEM_PLAN_V32
            return BACKGROUND_COACH.client.generate(
                sys_p, out_imgs, '\n'.join(lines), 'SCREEN:', max_tok, 'plan', think_budget, convo_ref)

        return _worker

    def _turn_advice(self, fields):
        """MODE: turns -> the coach's ACT is the only input until its next reply (turn-based games)."""
        mode = re.sub(r'[^a-z]', ' ', fields.get('MODE', '').lower()).split()
        ops = parse_program('ACT: ' + fields['ACT']) if fields.get('ACT') else []
        busy = self.ctl is not None and self.ctl.on
        self.turn_live_prev, self.turn_live = self.turn_live, 0.0
        mouse = any(o.get('op') in ('click', 'clicks', 'drag') or (o.get('op') == 'hold' and o.get('buttons'))
                    for o in ops)
        kb_turn_ok = False
        if V34_TURNS_V3 and not mouse and ops:
            ctx_txt = (self.desc or '') + ' ' + fields.get('SCREEN', '') + ' ' + fields.get('LEARNED', '')
            is_merge = bool(MERGE_GAME_RE.search(ctx_txt))
            has_type = any(o.get('op') in ('type', 'clear') for o in ops)
            kb_turn_ok = (not is_merge and self.turn_live_prev < TURN_LIVE_EPS
                          and (has_type or bool(TURN_BRIEF_RE.search(ctx_txt))))
        if mode and mode[0].startswith('turn') and ops and (mouse or kb_turn_ok) and not busy:
            self.turn_hold, self.turn_ops, self.turn_until = True, ops, None
            self.turn_t = self.last_elapsed
        else:
            self.turn_hold, self.turn_ops, self.turn_until = False, None, None

    def _convo_trim(self, info, el):
        """Cut a long conversation back to its last exchanges (one prefill, then appends are cached again)."""
        c = self.convo
        if c.tokens < CONVO_TRIM_AT or len(c.messages) < 2 * (CONVO_KEEP_PAIRS + 1):
            return
        kept = [json.loads(json.dumps(m)) for m in c.messages[-2 * CONVO_KEEP_PAIRS:]]
        for m in kept[:-2]:
            if m['role'] == 'user' and isinstance(m['content'], list):
                m['content'] = [p for p in m['content'] if p.get('type') == 'text']
        head = (self._brief(info) + '\n' + self._journal_text(el) + '\n(The earlier turns of this game were '
                'dropped to save memory; the replies listed above are yours from them.)\n\n')
        first = kept[0]
        if isinstance(first['content'], list):
            for p in first['content']:
                if p.get('type') == 'text':
                    p['text'] = head + p['text']
                    break
        else:
            first['content'] = head + str(first['content'])
        c.messages, c.tokens = kept, 0
        c.trims += 1
        COACH_STATS['trims'] += 1

    def _diff_image(self, prev, cur):
        """Changed pixels in colour on dark grey; None when (almost) nothing changed or sizes differ."""
        try:
            a = np.asarray(prev.convert('RGB'), dtype=np.int16)
            b = np.asarray(cur.convert('RGB'), dtype=np.int16)
            if a.shape != b.shape:
                return None
            mask = np.abs(a - b).max(axis=2) > DIFF_EPS
            if mask.mean() < DIFF_MIN_SHARE:
                return None
            out = (b.mean(axis=2, keepdims=True).repeat(3, axis=2) * 0.18 + 12).astype(np.uint8)
            out[mask] = b[mask].astype(np.uint8)
            return Image.fromarray(out)
        except Exception as e:
            print('diff image error:', repr(e)[:120])
            return None

    def _journal_text(self, el):
        """The coach's memory of this game: its last replies, oldest first, with their age."""
        rows = []
        for t, f in self.journal:
            parts = [f'{k}: {f[k]}' for k in ('SCREEN', 'SCORE', 'LEARNED', 'REFLECT', 'PLAN', 'MODE', 'ACT') if f.get(k)]
            rows.append(f'[{max(0.0, el - t):.0f} s ago] ' + ' | '.join(parts))
        while len(rows) > 1 and sum(len(r) + 1 for r in rows) > JOURNAL_MAX_CHARS:
            rows.pop(0)
        return ('Your replies so far in this game (oldest first; this is your memory of the game: build on '
                'what you established, and change it where the screenshots now contradict it):\n' + '\n'.join(rows))

    def _take_stall_command(self, elapsed, screen, screen_key):
        """Guarded stall recovery (0.383 V6): consume pending Coach ACT once if fresh, same crop/screen & not a known noop."""
        suggestion, self.fresh_coach_move = self.fresh_coach_move, None
        if suggestion is None:
            return None
        (sent, crop, reference), move = suggestion
        if (not 0 <= elapsed - sent <= 12 or crop != self.box
                or reference.shape != screen.shape
                or float(np.abs(reference - screen).mean()) >= 0.008
                or fmt_program(move) in self.noop.get(screen_key, ())):
            return None
        return move

    def _read_advice(self, out, el):
        self.last_coach = out
        fields = {}
        for line in out.splitlines():
            m = re.match(r'\s*\**\s*(SCREEN|SCORE|LEARNED|REFLECT|PLAN|MODE|ACT)\s*\**\s*:\s*(.*)', line, re.I)
            if m:
                fields[m.group(1).upper()] = m.group(2).strip()
        rf = fields.get('REFLECT', '').strip().strip('"').strip("'")
        if rf and not re.match(r'(?i)^(none|n/?a|-|no\b|nothing)', rf):
            rf = rf[:REFLECT_MAX]
            if all(rf != r for _, r in self.reflections):
                self.reflections.append((el, rf))
                self._reflect_dirty = True
        else:
            rf = ''
        notes = [f'{k}: {fields[k][:JOURNAL_NOTE_MAX]}' for k in ('SCREEN', 'LEARNED', 'PLAN') if fields.get(k)]
        kept = {k: fields[k][:JOURNAL_FIELD_MAX] for k in ('SCREEN', 'SCORE', 'LEARNED', 'PLAN', 'MODE', 'ACT')
                if fields.get(k)}
        if rf:
            kept['REFLECT'] = rf
        if kept:
            self.journal.append((el, kept))
            del self.journal[:-JOURNAL_N]
        if notes:
            self.notes = '\n'.join(notes)
        move = parse_program('ACT: ' + fields['ACT']) if fields.get('ACT') else []
        self.fresh_coach_move = (self.coach_request_frame, move) if self.coach_request_frame is not None and move else None
        self._ctl_advice(out)
        self._turn_advice(fields)
        sc = fields.get('SCORE', '').strip()
        if sc and sc != '?':
            self.scores.append((el, sc[:24]))
            if V34_SCORE_STAGNATION:
                val = _parse_score_num(sc)
                if val is not None:
                    if self.best_score is None or val > self.best_score:
                        self.best_score, self.best_score_str = val, sc[:24]
                    if self.last_score_val is None or val > self.last_score_val:
                        self.last_score_up_t = el
                        self.flat_score_turns = 0
                    elif val == self.last_score_val:
                        self.flat_score_turns += 1
                    else:
                        self.last_score_up_t = el
                        self.flat_score_turns = 0
                    self.last_score_val = val

    # -- coach-written controllers (variant C) ---------------------------------------------------------
    def _ctl_step(self, frame, el, delta, refused, W, H, skey):
        """One controller call; (action, pad) while it plays, None once it has handed back to the actor."""
        c = self.ctl
        why = ('scene change' if delta > BIG_CHANGE else
               'input refused: ' + refused[:60] if refused else
               'not renewed by the coach' if el - c.renewed > CTL_MAX_S else '')
        if not why:
            self.ctl_prev, self.ctl_cur = self.ctl_cur, (self.ctl_vnow if self.ctl_vnow is not None
                                                        else ctl_view(frame, self.fbox))
            c.still = c.still + 1 if ctl_still(self.ctl_cur, self.ctl_prev) else 0
            self.frozen, self.win_active = c.still, 0.0
            if c.still >= CTL_STILL:
                why = 'frozen screen'
        if not why:
            text, fail = c.call(self.ctl_cur, self.ctl_prev, el, self.ctl_track)
            self.mode = 'ctl'
            if fail:
                if c.errors < CTL_MAX_ERR:
                    self.last_action = '[ctl] error: ' + fail[:100]
                    return Action('skip'), 0.0
                why = 'error: ' + fail
            elif text.upper().startswith('DONE'):
                why = 'it returned DONE'
            elif not text and el - max(c.t0, c.last_t) > 5.0:
                why = 'no command for five seconds'
            elif not text or (text == c.last and el - c.last_t < CTL_RESEND_S
                              and text.lower().startswith(('hold ', 'keys ', 'move '))
                              and len(parse_program(text)) == 1
                              and parse_program(text)[0].get('ms') is None):
                self.last_action = '[ctl] (keep) ' + c.last
                return Action('skip'), 0.0
            else:
                ops = parse_program(text)
                if ops:
                    if text == c.last and self.run_entry and el + 0.20 < self.commit_until - 0.05:
                        return Action('skip'), 0.0
                    c.last, c.last_t = text, el
                    return self._send(ops, W, H, el, skey), 0.0
                c.errors += 1
                c.err = 'unreadable command ' + repr(text[:60])
                if c.errors < CTL_MAX_ERR:
                    self.last_action = '[ctl] ' + c.err
                    return Action('skip'), 0.0
                why = 'error: ' + c.err
        self._ctl_stop(why, el, drop=why.startswith('error'))
        return None

    def _ctl_stop(self, why, el, drop=False):
        c = self.ctl
        if c is None:
            return
        if c.on:
            self.ctl_events.append(f'stop {el:.1f}s after {c.n} calls: {why}')
        c.on, c.stopped, c.stop_t = False, why, el
        self.ctl_cur = self.ctl_prev = None
        if drop:
            self.ctl_note = f'your last controller was dropped: {why}'
            self.ctl = None

    def _ctl_advice(self, out):
        """The coach's CODE field (or bare fenced `def control(s):`): none / keep / a new controller."""
        m = re.search(r'(?im)^[ \t*#]*CODE[ \t*]*:', out)
        el = self.last_elapsed
        if m:
            rest = out[m.end():]
        elif V34_CTL_V2 and 'def control' in out:
            # Coach wrote a python block with def control(s): but omitted the CODE: label!
            idx = out.find('```')
            rest = out[idx:] if idx != -1 and 'def control' in out[idx:] else out[out.find('def control'):]
        else:
            return
        head = rest.strip().lower()
        if 'def control' not in rest:
            if head.startswith('keep') and self.ctl is not None:
                if not self.ctl.on:
                    self.ctl_events.append(f'resume {el:.1f}s')
                    self.ctl.still = 0
                self.ctl.on, self.ctl.renewed, self.ctl.errors = True, el, 0
            elif head.startswith(('none', 'no', 'stop', 'n/a', '-')) and self.ctl is not None:
                self._ctl_stop('the coach said none', el)
                self.ctl = None
            return
        code = ctl_source(rest)
        fn, err = ctl_compile(code)
        if fn is None:
            self.ctl_note = f'your last controller was rejected: {err}'
            self.ctl_events.append(f'reject {el:.1f}s: {err}\n{code[:1500]}')
            return
        if self.ctl is not None and self.ctl.src == code:
            if not self.ctl.on:
                self.ctl_events.append(f'resume {el:.1f}s (same code)')
                self.ctl.still = 0
            self.ctl.on, self.ctl.renewed, self.ctl.errors = True, el, 0
            return
        trial_note = ''
        if V34_CTL_V2 and self.ctl_hist:
            err_t, sample_cmds = self._ctl_trial(fn)
            if err_t:
                self.ctl_note = f'your new controller failed pre-flight trial (kept previous): {err_t}'
                self.ctl_events.append(f'trial-reject {el:.1f}s: {err_t}\n{code[:1500]}')
                return
            trial_note = f' (trial ok: {sample_cmds})'
        self.ctl = Controller(fn, code, el)
        self.ctl_note = ''
        self.ctl_cur = self.ctl_prev = None
        self.ctl_events.append(f'start {el:.1f}s{trial_note}:\n{code}')

    def _ctl_trial(self, fn):
        """Dry-run candidate controller on up to 3 recent frames (<5 ms) before replacing self.ctl."""
        hist = list(self.ctl_hist)
        if not hist:
            return '', []
        mem, cmds, last = {}, [], ''
        start_i = max(0, len(hist) - 3)
        for i in range(start_i, len(hist)):
            cur, t_cur = hist[i]
            prev = hist[i - 1][0] if i > 0 else None
            s = CtlState(cur, prev, mem, max(0.0, t_cur - hist[start_i][1]), i - start_i, last, self.ctl_track)
            t0 = _time.perf_counter()
            try:
                out = _limited(fn, (s,))
            except BaseException as e:
                return f'{type(e).__name__}: {str(e)[:100]}', cmds
            dt = _time.perf_counter() - t0
            if dt > CTL_SLOW_S:
                return f'slow call ({dt * 1000:.0f} ms > {CTL_SLOW_S * 1000:.0f} ms)', cmds
            if out is not None and not isinstance(out, str):
                return f'returned {type(out).__name__}, not str', cmds
            line = (out or '').strip().splitlines()[0].strip() if (out or '').strip() else ''
            if line and not line.upper().startswith('DONE') and not parse_program(line):
                return f'unreadable command {line[:60]!r}', cmds
            last = line or last
            cmds.append(line or '(keep)')
        return '', cmds

    def _ctl_brief(self, el):
        """Coach request text: colours and blobs of the game area now, and the controller's state."""
        parts = []
        try:
            tr = self.ctl_track
            if tr.view is not None:
                cur, prev = tr.view, tr.prev
            else:
                tr = None
                fr = list(self.frames)
                cur = ctl_view(Image.open(io.BytesIO(fr[-1][1])).convert('RGB'), self.fbox)
                prev = ctl_view(Image.open(io.BytesIO(fr[-2][1])).convert('RGB'), self.fbox) if len(fr) >= 2 else None
            parts.append('COLOURS now (approximate rgb, share of the game area, largest blobs as x,y wxh on the '
                         '0-999 grid; static = unchanged for 5 s):\n' + ctl_palette(cur, prev, tracker=tr))
        except Exception as e:
            print('ctl palette error:', repr(e)[:160])
        if self.ctl is not None:
            note_extra = f' | NOTE: {self.ctl_note}' if self.ctl_note else ''
            parts.append('CONTROLLER: ' + self.ctl.status(el) + note_extra + '\n' + self.ctl.src)
        else:
            parts.append('CONTROLLER: none' + (f' ({self.ctl_note})' if self.ctl_note else ''))
        return '\n'.join(parts)

    def _plan_images(self, el):
        """Frames ~8 s and ~3 s ago and now, all cut to the CURRENT game area, so every image (and the
        coordinates in the coach's notes) share one frame of reference with the actor's screenshot."""
        frames = list(self.frames)
        now = frames[-1]
        chosen = []
        for age in (8.0, 3.0):
            older = [f for f in frames[:-1] if f[0] <= el - age + 0.6]
            if older and all(older[-1][0] != c[0] for c in chosen):
                chosen.append(older[-1])
        return [(t, self._view(Image.open(io.BytesIO(j)).convert('RGB'))) for t, j in chosen + [now]]


#### [14] code ####
Path('/kaggle/working/o1').mkdir(parents=True, exist_ok=True)   # the agent's modules are written here by the next cells
sys.path.insert(0, '/kaggle/working/o1')


#### [15] code ####
%%writefile /kaggle/working/o1/o1_perception.py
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


#### [16] code ####
%%writefile /kaggle/working/o1/o1_actions.py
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


#### [17] code ####
%%writefile /kaggle/working/o1/o1_pickers.py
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


#### [18] code ####
%%writefile /kaggle/working/o1/o1_agent.py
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


#### [19] code ####
MODEL_AGENT = QwenAgent   # any agent with step(obs, tools), last_action, thought_s

import time
from o1_actions import InputState, starter_options
from o1_agent import START_PATIENCE_S, STATIC_DISTANCE, TwoTierAgent
from o1_perception import Scene


class _NoPicker:   # TwoTierAgent calls new_game() on its picker; model agent decides in step() instead
    def new_game(self):
        pass


class Agent(TwoTierAgent):
    """The start step from o1_agent in front of MODEL_AGENT (with reload & turn_hold safety)."""
    def __init__(self):
        super().__init__(None, _NoPicker(), options=starter_options())
        self.gemma = MODEL_AGENT()   # the model slot
        self.player = self.gemma

    def reset_game(self):
        self.last_elapsed = float('inf')
        self._new_game(None)

    def _new_game(self, info):
        super()._new_game(info)
        self.menu_tries_here = 0
        self.menu_was_on = False
        if getattr(self, 'gemma', None) is not None:
            if hasattr(self.gemma, 'reset_game'):
                self.gemma.reset_game()
            else:
                self.gemma.last_action = 'none'

    def step(self, obs, tools):
        began = time.time()
        last = getattr(obs, 'last_action', None) or {}
        drops = last.get('dropped', []) if isinstance(last, dict) else []
        reloaded = any(isinstance(d, dict) and d.get('code') in ('reload', 'relaunch') for d in drops)
        new_game = (obs.elapsed_s < self.last_elapsed
                    or (obs.elapsed_s == self.last_elapsed and not last and self.steps > 0))
        if new_game:
            self._new_game(obs.info)
        elif reloaded:
            self.inputs = InputState()
            self.previous = 'none'
            self.static_steps = 0
            self.last_scene = None
            self.menus = []
            self.learned = 0
            self.menu_now = None
            self.opening = None
            self.on_menu = False
            self.menu_since = obs.elapsed_s
            self.start_index = 0
            self.worked = None
            self.last_candidate = None
            self.menu_tries_here = 0
            self.menu_was_on = False
            if hasattr(self.gemma, 'on_reload'):
                self.gemma.on_reload(obs.elapsed_s)
        self.last_elapsed = obs.elapsed_s
        self.steps += 1
        scene = Scene(obs.image)
        self.static_steps = self.static_steps + 1 if (self.last_scene is not None and
                                                      scene.distance(self.last_scene) < STATIC_DISTANCE) else 0
        self.last_scene = scene
        self._fast_start = bool(globals().get('V34_FAST_START', True))
        self._menu_state(obs, scene)
        if self.on_menu and not getattr(self, 'menu_was_on', False):
            self.menu_tries_here = 0
        self.menu_was_on = self.on_menu
        ctl = getattr(self.gemma, 'ctl', None)
        notes = getattr(self.gemma, 'notes', '')
        if self._fast_start:
            # Hard anti-hijack rules (fixes progress_knight 90-step Pause click & pulsegrid 328-step loop!):
            # 1) Past 10s, ONLY run start step if Coach explicitly calls the screen a menu/game-over.
            # 2) Never run more than 5 tries on initial menu (2.0s) or 2 tries on repeat menu (0.8s).
            allow_window = (obs.elapsed_s <= 10.0) or coach_reads_menu(notes)
            max_tries = 2 if self.worked is not None else 5
            patience = 0.8 if self.worked is not None else 2.2
            can_probe = (self.on_menu and allow_window and not (ctl is not None and ctl.on)
                         and not getattr(self.gemma, 'turn_hold', False)
                         and self.menu_tries_here < max_tries
                         and obs.elapsed_s - self.menu_since < patience)
        else:
            patience = START_PATIENCE_S
            can_probe = (self.on_menu and not (ctl is not None and ctl.on)
                         and not getattr(self.gemma, 'turn_hold', False)
                         and (obs.elapsed_s <= PROBE_OPEN_S or coach_reads_menu(notes)))
        if can_probe:
            option = self._start_candidate(obs)
            if option is not None:
                self.menu_tries_here = getattr(self, 'menu_tries_here', 0) + 1
                self.previous = option.label
                self.step_s = time.time() - began
                w = int((obs.info or {}).get('width') or 640)
                h = int((obs.info or {}).get('height') or 640)
                return self.inputs.play(option, w, h, scene, self.world)
            if obs.elapsed_s - self.menu_since < patience:
                self.step_s = time.time() - began
                return Action('skip')
        action = self.gemma.step(obs, tools)
        self.previous = self.gemma.last_action
        self.step_s = time.time() - began
        return action

    # what the Play cell prints
    last_action = property(lambda self: self.previous)
    thought_s = property(lambda self: self.step_s)


#### [20] markdown ####
## Scripted solvers (sample games)

Each solver reads only the screenshot (numpy and PIL) and answers in milliseconds; each scores at or near 1.0 across
seeds in local 10-minute runs.

| File | Game |
|---|---|
| `dispatch.py` | Picks the solver for a game, or the fallback agent for any other game |
| `asteroid_capitalist.py` | Shooter: dodges by simulating the ship's physics, leads its shots, recognises and fits the boss |
| `blarglike.py` | Grid dungeon: reads the tiles and battery, plans flower catches over their random steps |
| `cavebots.py` | Seals the Core in a pocket whose attack stop cells stay on the grass, rebuilds the plug, flees a breach |
| `off_line.py` | Plans arrow-key moves around the falling squares, its speed rule checked against measured falls |
| `generic.py` | Fallback when no other agent is given (local runs) |
| `scripted_agent.py` | The scripted solvers alone, as an agent file for the smoke play |

#### [21] code ####
os.makedirs('/kaggle/working/solvers', exist_ok=True)
sys.path.insert(0, '/kaggle/working')


#### [22] code ####
%%writefile /kaggle/working/solvers/dispatch.py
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


#### [23] code ####
%%writefile /kaggle/working/solvers/__init__.py
"""Scripted solvers for the GGA sample games, and the dispatcher that picks one."""


#### [24] code ####
%%writefile /kaggle/working/solvers/asteroid_capitalist.py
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


#### [25] code ####
%%writefile /kaggle/working/solvers/blarglike.py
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


#### [26] code ####
%%writefile /kaggle/working/solvers/cavebots.py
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


#### [27] code ####
%%writefile /kaggle/working/solvers/generic.py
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


#### [28] code ####
%%writefile /kaggle/working/solvers/off_line.py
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


#### [29] code ####
%%writefile /kaggle/working/scripted_agent.py
"""Submission agent for local runs: scripted solvers for the sample games, solvers.generic otherwise."""
import os
import sys

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))

from solvers.dispatch import Agent  # noqa: E402,F401


#### [30] markdown ####
## The agent

The router: sample games to their solver, every other game to the start step + model agent.


#### [31] code ####
from solvers.dispatch import Agent as Dispatch, game_of
from gga.protocol import Action as _Action

StartStepAgent = Agent

# Which games this submission plays (everything else gets skip = 0 points):
#   'all'          sample games -> scripted solvers, hidden games -> start step + model (normal entry)
#   'hidden_only'  hidden part alone: LB x 16/12 = mean per hidden game (= what carries to private)
#   'samples_only' sample solvers only (no model needed)
MODE = 'all'
assert MODE in ('all', 'hidden_only', 'samples_only'), MODE
print('MODE =', MODE)


class Agent(Dispatch):
    """Sample games -> scripted solver; every other game -> start step + MODEL_AGENT (filtered by MODE)."""
    def __init__(self):
        super().__init__(fallback=StartStepAgent())

    def step(self, obs, tools):
        sample = game_of(obs) is not None
        if (MODE == 'hidden_only' and sample) or (MODE == 'samples_only' and not sample):
            return _Action('skip', {})
        return super().step(obs, tools)


#### [32] markdown ####
## 6. Submit

#### [33] code ####
# From GGA: QwenFN agent by nihilisticneuralnet (Version 4): https://www.kaggle.com/code/nihilisticneuralnet/gga-qwenfn-agent?scriptVersionId=373376666
# 6. Serve. Waits for the model up to SERVE_AT_S after notebook start (15 min is the hard limit), then serves anyway:
#    until the model answers the agent plays cheap scripted probes.
from kaggle_evaluation.gga.gga_inference_server import GGAInferenceServer

if chromium.wait():
    print('warning: Chromium install returned an error')
if RERUN or FULL_COMMIT:
    MANAGER.wait_until(SERVE_AT_S)
print(f'serving at {time.time() - NOTEBOOK_START_TIME:.0f}s, model={MANAGER.state}')
Path('/kaggle/working/agent.py').write_text('from __main__ import Agent\n')
GGAInferenceServer().run()


#### [34] code ####
if not RERUN:
    # 1. Fast unit verification of all Variant 1 (v32) components before GPU smoke play
    _ua = QwenAgent()
    _ua.coach_request_frame = (10.0, None, np.zeros((54, 96), np.float32))
    _ua._read_advice(
        "SCREEN: Puzzle board with 4 tiles\nSCORE: 120\nLEARNED: Click pairs to clear.\n"
        "REFLECT: cause: misclicked edge; change: aim at tile center\n"
        "PLAN: Click tile A then tile B.\nMODE: turns\nACT: click 320 410; click 610 410\nCODE: none", 10.0)
    assert _ua.turn_hold is True and len(_ua.turn_ops) == 2
    assert len(_ua.reflections) == 1 and 'misclicked edge' in _ua.reflections[0][1]
    assert 'LESSONS from earlier failed tries' in _ua._act_prompt({'description': 'd', 'controls': 'c'}, 11.0, '', 'k')

    # Mouse-guard: keyboard-only ACT stays live even if Coach says MODE: turns (e.g. 2048!)
    _ua._read_advice(
        "SCREEN: 2048 grid\nSCORE: 512\nLEARNED: Arrow keys slide.\nREFLECT: none\n"
        "PLAN: Alternate down/left.\nMODE: turns\nACT: tap ArrowDown; tap ArrowLeft\nCODE: none", 15.0)
    assert _ua.turn_hold is False and _ua.turn_ops is None

    # Sandbox: dict.fromkeys, Point(x,y), helper def, set/str all allowed; class/while blocked
    _src_ok = ctl_source("```python\ndef _clamp_x(v): return max(100, min(900, v))\n"
                         "def control(s):\n    keys = list(dict.fromkeys(['a', 'a', 'w']))\n"
                         "    seen = set(); seen.add('ok'.replace('k', 'K'))\n"
                         "    p = Point(_clamp_x(500), 400)\n    return f'hold {keys[0]}+Mouse {p.x} {p.y}'\n```")
    _fn, _err = ctl_compile(_src_ok)
    assert _fn is not None and not _err, _err
    _fn_bad, _err_bad = ctl_compile("class P: pass\ndef control(s): return ''")
    assert _fn_bad is None and 'ClassDef' in _err_bad

    # Commands: scroll & clear+type
    _ops = parse_program("click 500 500; clear; type HELLO; tap Enter")
    assert [o['op'] for o in _ops] == ['click', 'clear', 'type', 'tap']
    _sops = parse_program("scroll 400 600 -300")
    _tt = ToolTable([{'name': 'scroll', 'parameters': {'properties': {'x': {}, 'y': {}, 'delta_x': {}, 'delta_y': {}}, 'required': ['x', 'y', 'delta_y']}},
                     {'name': 'sequence', 'parameters': {'properties': {'steps': {'maxItems': 200, 'items': {'properties': {'keys': {}, 'buttons': {}, 'x': {}, 'y': {}, 'duration_ms': {}}, 'maximum': 10000}}}}}])
    _act_sc = Compiler(1600, 1000, _tt, None).compile(_sops, True)
    assert _act_sc.tool == 'scroll' and _act_sc.params['delta_y'] == -300
    # v34 checks: native drag, strict score parser, bare code fence parse, skills (dodge/steer/rot_steer), trial rollback
    _tt2 = ToolTable([
        {'name': 'drag', 'parameters': {'properties': {'x': {}, 'y': {}, 'x2': {}, 'y2': {}}}},
        {'name': 'scroll', 'parameters': {'properties': {'x': {}, 'y': {}, 'dy': {}}, 'required': ['x', 'y', 'dy']}},
        {'name': 'sequence', 'parameters': {'properties': {'steps': {'maxItems': 200, 'items': {'properties': {'keys': {}, 'buttons': {}, 'x': {}, 'y': {}, 'duration_ms': {}}, 'maximum': 10000}}}}},
    ])
    _cmp = Compiler(1600, 1000, _tt2, None)
    _ad = _cmp.compile(parse_program('drag 100 500 600 500'), True)
    assert _ad.tool == 'drag' and set(_ad.params) == {'x', 'y', 'x2', 'y2'} and _cmp.committed_ms >= 500
    assert _cmp.single({'op': 'scroll', 'xy': (500, 500), 'dy': 0}) is None
    assert _parse_score_num('Floor: 300, Score: 2') == 2.0
    assert _parse_score_num('Hole 1 of 10, 0 strokes') is None
    assert _parse_score_num('lap 1 fraction, P6/6') is None
    assert _parse_score_num('$1,250') == 1250.0 and _parse_score_num('Wave 4/20') == 4.0
    _img = np.zeros((160, 256, 3), dtype=np.int16)
    _img[70:86, 120:136] = (40, 210, 50)
    _st = CtlState(_img, _img.copy(), {}, 1.0, 1, '')
    assert len(_st.color('green')) == 1 and _st.steer((500, 500), (700, 500)) == 'd'
    assert _st.dodge([(560, 500)], (500, 500), r=150) == 'a'
    assert _st.rot_steer((500, 500), (0, -1), (700, 400)) == 'ArrowUp+ArrowRight'
    _ua.ctl_hist.append((_img, 1.0)); _ua.ctl_hist.append((_img, 1.2))
    _ua._ctl_advice('MODE: live\nACT: hold d\n```python\ndef control(s):\n    return "hold d"\n```')
    assert _ua.ctl is not None and _ua.ctl.on
    _prev_ctl = _ua.ctl
    _ua._ctl_advice('CODE: ```python\ndef control(s):\n    return str(1/0)\n```')
    assert _ua.ctl is _prev_ctl and 'failed pre-flight trial' in _ua.ctl_note
    print('V34_UNIT_CHECKS_OK', flush=True)

    # 2. Live GPU smoke & telemetry check on asteroid_capitalist (generalist path, bypassing sample solver)
    if FULL_COMMIT:
        from gga.game import Game
        from collections import Counter

        assert MANAGER.wait_until(1200), MANAGER.state
        game = Game('asteroid_capitalist')
        pilot = StartStepAgent()
        agent = pilot.gemma
        steps, replies = [], []
        matched = 0
        try:
            game.initialize({'minutes': 1.2})
            tools = game.tools()
            while not game.is_terminal():
                obs = game.get_observation()
                prev = agent.pointer
                old_steps = agent.steps
                action = pilot.step(obs, tools)
                game.handle_tool(action.tool, action.params)
                mode = agent.mode if agent.steps != old_steps else 'opening'
                row = dict(t=obs.elapsed_s, seconds=round(pilot.step_s, 4), mode=mode,
                           command=pilot.previous, tool=action.tool, params=action.params)
                if mode == 'act':
                    ops = parse_program(agent.actor_reply)
                    if ops and action.tool != 'skip':
                        expected = Compiler(obs.info['width'], obs.info['height'], agent.table,
                                            prev, agent.box).compile(ops, agent.use_sequence)
                        valid = (expected.tool, expected.params) == (action.tool, action.params)
                        row.update(response=agent.actor_reply, matched=valid)
                        matched += int(valid)
                if agent.last_coach and (not replies or replies[-1]['text'] != agent.last_coach):
                    replies.append(dict(t=obs.elapsed_s, text=agent.last_coach))
                if matched == 1 and row.get('matched'):
                    Path('first-model-input.jpg').write_bytes(obs.image)
                if mode == 'ctl' and action.tool != 'skip' and not Path('first-controller-input.jpg').exists():
                    Path('first-controller-input.jpg').write_bytes(obs.image)
                steps.append(row)
        finally:
            game.stop()
        normalized = game.get_score()
        raw_score = getattr(game, 'best_value', None)
        summary = dict(
            game='asteroid_capitalist', raw_score=raw_score, normalized_score=normalized,
            decisions=dict(Counter(r['mode'] for r in steps)), matched_actor_actions=matched,
            coach_replies=len(replies), reflections=len(agent.reflections),
            responses_with_function=sum('def control(' in r['text'] for r in replies),
            executed_controller_actions=sum(t['mode'] == 'ctl' and t['tool'] != 'skip' for t in steps),
        )
        Path('game-trace.json').write_text(json.dumps(dict(
            summary=summary, turns=steps, coach=replies, events=agent.ctl_events,
            reflections=list(agent.reflections), server=COACH_STATS), default=str))
        print(summary, flush=True)
        print('coach thinking so far:', COACH_STATS, flush=True)
        assert matched and any('PLAN:' in r['text'] for r in replies), summary

        # 3. Quick sample solver dispatch sanity check on off_line (3s)
        d_agent = Agent()
        g2 = Game('off_line')
        d_steps = 0
        try:
            g2.initialize({'minutes': 0.05})
            t2 = g2.tools()
            while not g2.is_terminal():
                o2 = g2.get_observation()
                a2 = d_agent.step(o2, t2)
                g2.handle_tool(a2.tool, a2.params)
                d_steps += 1
        finally:
            g2.stop()
        print(f'Dispatch sample solver check (off_line): {d_steps} steps, score={g2.get_score()}', flush=True)
