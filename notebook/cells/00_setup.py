# %% [1] Config, competition inputs, browser kit
# Deterministic setup. Nothing here touches the GPU, and every path is
# discovered from /kaggle/input so the same code works in commit and rerun.
import os, sys, time, json, random, subprocess, threading, warnings, contextlib
from pathlib import Path

T0 = time.time()
os.environ.setdefault("PYTHONHASHSEED", "0")
os.environ.setdefault("TOKENIZERS_PARALLELISM", "false")
WORK = Path("/kaggle/working"); WORK.mkdir(parents=True, exist_ok=True)
RERUN = os.getenv("KAGGLE_IS_COMPETITION_RERUN", "").strip().lower() in {"1", "true"}
IN = Path("/kaggle/input")

def find_dir(preferred, *patterns):
    if preferred and Path(preferred).is_dir():
        return Path(preferred)
    for pat in patterns:
        hits = sorted({p.parent for p in IN.rglob(pat)})
        if hits:
            return hits[0]
    return None

# competition dataset: holds gga/ (harness + protocol) and kit/ (offline wheels)
HARNESS = next(IN.rglob("gga/protocol.py")).parents[1]
KIT = next(IN.rglob("kit/wheels")).parent
print("harness:", HARNESS, "\nkit:", KIT)

# ---- offline browser: Playwright wheel + Chromium + system deps from kit/ -----
chromium_job = subprocess.Popen(
    f"cp -r {KIT}/browsers /tmp && chmod -R +x /tmp/browsers && "
    f"(dpkg -i {KIT}/debs/*.deb > /dev/null 2>&1 || true)", shell=True)
subprocess.run(f"pip install -q --no-index --find-links {KIT}/wheels playwright",
               shell=True, check=False)
subprocess.Popen(["Xvfb", ":99", "-screen", "0", "1920x1080x24"],
                 stdout=subprocess.DEVNULL, stderr=subprocess.DEVNULL)
sys.path.insert(0, str(HARNESS))
os.environ.update(GGA_ROOT=str(HARNESS), GGA_SEED="0", DISPLAY=":99",
                  PLAYWRIGHT_BROWSERS_PATH="/tmp/browsers")

random.seed(0)
try:
    import numpy as np
    np.random.seed(0)
except Exception:
    pass
warnings.filterwarnings("ignore")

# ---- knobs (one place, so an A/B run is a single number) ---------------------
KNOBS = dict(
    ACTOR_SECONDS=0.12,      # reply padding; the game runs at 20 fps, so this is < 3 frames
    PROGRAM_MS=700,          # length of each scripted/commanded interlude
    PLAN_EVERY_S=12.0,
    OPENING_ROUNDS=3,
    USE_MODEL=True,
    MODEL_PICK="lfm25vl",    # see 01_model_server
)
print(f"setup done at {time.time() - T0:.0f}s")
