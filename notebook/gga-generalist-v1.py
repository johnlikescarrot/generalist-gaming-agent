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


# %% [2] Policy model: offline vLLM server on the attached VLM, with a safe fallback
# The score is dominated by reply latency (a perfect player loses ~60% of its
# score at 0.4 s of delay), so this cell keeps the *load* short and the
# *decode* small: one image, <= 24 output tokens, greedy, no thinking.
# If no usable model is attached the notebook still plays: the agent's fast
# scripted policy runs alone.
import glob, json, os, re, shutil, signal, socket, subprocess, threading, time, urllib.request
from pathlib import Path

MODEL_PORT = 8001
MODEL_URL = f"http://127.0.0.1:{MODEL_PORT}"
SERVE_LOG = str(WORK / "serve.log")
MODEL_INFO = {"state": "starting", "name": None, "path": None}

def _is_model_dir(p: Path) -> bool:
    return (p / "config.json").is_file() and any(p.glob("*.safetensors")) or \
           (p / "config.json").is_file() and (p / "model.safetensors.index.json").is_file()

def find_models():
    """Every attached Hugging Face style model directory, smallest first."""
    hits = {}
    for cfg in IN.rglob("config.json"):
        d = cfg.parent
        try:
            j = json.loads(cfg.read_text())
        except Exception:
            continue
        if "architectures" not in j:
            continue
        size = sum(f.stat().st_size for f in d.glob("*.safetensors")) + \
               (10**12 if any(d.glob("*.gguf")) else 0)
        hits[str(d)] = {"dir": str(d), "size": size, "arch": j.get("architectures"),
                        "model_type": j.get("model_type"), "text_config": j.get("text_config", {}).get("model_type")}
    return sorted(hits.values(), key=lambda x: x["size"])

MODELS = find_models()
print(json.dumps(MODELS, indent=1)[:2000] or "no model attached")

def _health(timeout=1.5):
    try:
        with urllib.request.urlopen(f"{MODEL_URL}/health", timeout=timeout) as r:
            return r.status == 200
    except Exception:
        return False

def launch(model_dir: str, max_len: int = 4096, gpu_frac: float = 0.90):
    args = [
        sys.executable, "-m", "vllm.entrypoints.openai.api_server",
        "--model", model_dir, "--served-model-name", "policy",
        "--port", str(MODEL_PORT), "--host", "127.0.0.1",
        "--max-model-len", str(max_len), "--gpu-memory-utilization", str(gpu_frac),
        "--limit-mm-per-prompt", "image=1", "--disable-log-requests",
        "--dtype", "bfloat16",
    ]
    log = open(SERVE_LOG, "a")
    print("$", " ".join(args))
    return subprocess.Popen(args, stdout=log, stderr=subprocess.STDOUT,
                            start_new_session=True)

PROC = None
if KNOBS["USE_MODEL"] and MODELS:
    # prefer a vision model that fits comfortably in 96 GB (<= 20 GB of weights)
    cand = [m for m in MODELS if m["size"] <= 20e9] or MODELS[:1]
    PROMPT_CAP = time.time() + 11.5 * 60      # leave 3.5 min of the 15 min budget
    for m in cand:
        if time.time() > PROMPT_CAP:
            break
        try:
            PROC = launch(m["dir"])
        except Exception as e:
            print("launch failed:", e)
            continue
        while time.time() < PROMPT_CAP:
            if _health():
                MODEL_INFO.update(state="ready", name=m.get("arch"), path=m["dir"])
                break
            if PROC.poll() is not None:
                print("server exited", PROC.returncode)
                break
            time.sleep(3)
        if MODEL_INFO["state"] == "ready":
            break
        with contextlib.suppress(Exception):
            os.killpg(PROC.pid, signal.SIGKILL)
        PROC = None
print("model:", MODEL_INFO)


def _data_url(jpeg_bytes: bytes) -> str:
    import base64
    return "data:image/jpeg;base64," + base64.b64encode(jpeg_bytes).decode()


def ask_model(system: str, jpeg_bytes: bytes, prompt: str, max_tokens: int = 24,
              timeout: float = 6.0, temperature: float = 0.0) -> str:
    """One cheap call: one image, short greedy answer, hard timeout."""
    if MODEL_INFO["state"] != "ready":
        return ""
    body = {
        "model": "policy",
        "messages": [
            {"role": "system", "content": system},
            {"role": "user", "content": [
                {"type": "image_url", "image_url": {"url": _data_url(jpeg_bytes)}},
                {"type": "text", "text": prompt},
            ]},
        ],
        "temperature": temperature, "top_p": 1.0, "max_tokens": int(max_tokens),
        "stop": ["\n"], "chat_template_kwargs": {"enable_thinking": False},
    }
    req = urllib.request.Request(f"{MODEL_URL}/v1/chat/completions",
                                data=json.dumps(body).encode(),
                                headers={"Content-Type": "application/json"})
    try:
        with urllib.request.urlopen(req, timeout=timeout) as r:
            d = json.loads(r.read())
        msg = d["choices"][0]["message"]
        return (msg.get("content") or "").strip()
    except Exception as e:
        print("model call failed:", repr(e)[:160])
        return ""


# %% [3] The agent
# Why this shape (see docs/analysis-of-top-entries.md):
#  * The private leaderboard is 16 hidden games and contains no sample game, so
#    a hidden game that never gets past its title screen contributes 0. The
#    first job of every step is therefore "get into play and keep inputs
#    flowing", and that job must never depend on a model being alive.
#  * Reply latency is the dominant cost in this competition, so every reply is
#    a `sequence` program that covers 0.4-1.0 s of game time while the next
#    decision is made. Menus/pauses/turn-based games are the exception: there a
#    single tap per reply is correct, which the policy detects from the frame
#    diff (a still screen that only changes right after an input is turn-based).
#  * The brief (obs.info["description"] / ["controls"]) is free, reliable
#    information: it names the keys. We parse it to pick the key set instead of
#    guessing, which is the single cheapest generalisation to unseen games.
import collections
import io
import json
import math
import re
import time
import hashlib

import numpy as np
from PIL import Image, ImageDraw

from gga.protocol import Action

NAMED = ("ArrowLeft", "ArrowRight", "ArrowUp", "ArrowDown", "Space", "Enter", "Escape",
         "Shift", "Tab", "KeyW", "KeyA", "KeyS", "KeyD", "KeyR", "KeyE", "KeyQ", "KeyF",
         "KeyZ", "KeyX", "KeyC", "KeyJ", "KeyK", "KeyP", "KeyM", "Digit1", "Digit2",
         "Backspace", "Delete")

SYSTEM_PROMPT = (
    "You are an expert video-game player controlling a real-time browser game from screenshots. "
    "The game keeps running while you think, so act decisively and keep inputs going; the score "
    "counts in-game progress, and doing nothing scores 0. Answer with ONE line of commands and "
    "nothing else. Coordinates are on a 0-999 grid over the screenshot.\n"
    "Commands: click X Y | dclick X Y | clicks X Y N | move X Y | drag X1 Y1 X2 Y2 | "
    "scroll X Y DY | tap KEY [N] | hold KEY [MS] | hold KEY+KEY [MS] | hold KEY+Mouse X Y [MS]. "
    "Keys: w a s d r e q space enter escape tab arrowleft arrowright arrowup arrowdown 1 2 3. "
    "Chain with ';' for a short program. If a menu, pause or game-over screen shows, get back into "
    "play (click its button or tap the key it names). If your inputs changed nothing, do something "
    "different."
)

# ---------------------------------------------------------------------------
# frame helpers
# ---------------------------------------------------------------------------


def _small(img, side=40):
    g = img.convert("L")
    g.thumbnail((side, side))
    return np.asarray(g, dtype=np.float32) / 255.0


def _diff(a, b):
    if a is None or b is None or a.shape != b.shape:
        return 1.0
    return float(np.abs(a - b).mean())


def _grid_overlay(img):
    im = img.copy()
    d = ImageDraw.Draw(im, "RGBA")
    w, h = im.size
    for i in range(1, 10):
        x, y = int(w * i / 10), int(h * i / 10)
        d.line([(x, 0), (x, h)], fill=(255, 0, 255, 70), width=1)
        d.line([(0, y), (w, y)], fill=(255, 0, 255, 70), width=1)
    return im


def content_box(img):
    """The game area inside a flat page background (3 of the 4 sample games)."""
    a = np.asarray(img.convert("RGB"))
    h, w, _ = a.shape
    edge = np.concatenate([a[0, :4], a[0, -4:], a[-1, :4], a[-1, -4:],
                           a[:4, 0], a[-4:, 0], a[:4, -1], a[-4:, -1]])
    bg = np.median(edge, axis=0)
    diff = np.abs(a.astype(np.int16) - bg.astype(np.int16)).max(-1)
    mask = diff > 24
    rows = np.nonzero(mask.mean(1) > 0.02)[0]
    cols = np.nonzero(mask.mean(0) > 0.02)[0]
    if len(rows) < 8 or len(cols) < 8:
        return None
    y0, y1, x0, x1 = int(rows[0]), int(rows[-1] + 1), int(cols[0]), int(cols[-1] + 1)
    if (y1 - y0) * (x1 - x0) < 0.12 * w * h:
        return None
    if (y1 - y0) >= 0.985 * h and (x1 - x0) >= 0.985 * w:
        return None
    return x0, y0, x1, y1


# ---------------------------------------------------------------------------
# brief -> controls
# ---------------------------------------------------------------------------
_ARROW_WORDS = ("arrow", "cursor key", "direction key", "up/down/left/right")
_WASD_WORDS = ("wasd", "w/a/s/d", "w a s d", "w, a, s, d")
_CLICK_WORDS = ("click", "tap the", "press the button", "mouse")
_TURN_WORDS = ("turn-based", "each move", "one move", "per move", "grid", "step", "tile")
_RESTART_WORDS = ("press r", "'r'", "\"r\"", "restart", "retry", "play again", "new game")


def controls_of(info):
    text = f"{info.get('description', '')} {info.get('controls', '')}".lower()
    keys = []
    if any(w in text for w in _WASD_WORDS):
        keys += ["KeyW", "KeyA", "KeyS", "KeyD"]
    if any(w in text for w in _ARROW_WORDS) or not keys:
        keys += ["ArrowUp", "ArrowDown", "ArrowLeft", "ArrowRight"]
    return {
        "text": text,
        "keys": keys,
        "wasd": any(w in text for w in _WASD_WORDS),
        "arrows": any(w in text for w in _ARROW_WORDS),
        "clicks": any(w in text for w in _CLICK_WORDS),
        "turns": any(w in text for w in _TURN_WORDS),
        "restart": any(w in text for w in _RESTART_WORDS),
        "space": "space" in text or "jump" in text,
        "shoot": any(w in text for w in ("fire", "shoot", "mouse to aim")),
    }


# ---------------------------------------------------------------------------
# the agent
# ---------------------------------------------------------------------------
class Agent:
    """A deterministic ladder of policies with frame-diff feedback.

    Policy order (each one is tried until the screen responds, then repeated):
      opening      a click in the middle, Enter/Space/Escape, then each key
      play         brief-driven movement, cycling direction so the avatar
                   cannot be pinned in a corner, with periodic jumps/fire
      still        the screen did not move for a while: go back up the ladder
    """

    def __init__(self):
        self.games = 0
        self._reset({})
        self.stats = collections.Counter()

    # -- lifecycle ---------------------------------------------------------
    def _reset(self, info):
        self.games += 1
        self.steps = 0
        self.ctl = controls_of(info)
        self.desc = info.get("description", "")
        self.prev = None
        self.prev_jpeg = None
        self.change = 1.0
        self.still = 0
        self.phase = "opening"
        self.opening = self._opening_program()
        self.opening_i = 0
        self.best_gain = 0.0
        self.dir_i = 0
        self.dir_age = 0
        self.last_cmd = ""
        self.lat_est = 0.45
        self.journal = collections.deque(maxlen=8)
        self.recover_i = 0
        self.plan_cmd = ""
        self.plan_at = -1e9
        self.plan_gain = 0.0
        self.scene_hash = None
        self.scenes = collections.Counter()

    def reset_game(self):
        self._reset({"description": self.desc})

    def _opening_program(self):
        """Start-screen candidates, cheapest first, informed by the brief."""
        out = ["click 500 500", "click 500 620", "click 500 380"]
        prose = self.ctl["text"]
        if any(w in prose for w in ("any key", "press space", "press enter", "press any")):
            out = ["tap space", "tap enter"] + out
        out += ["tap enter", "tap space", "tap escape"]
        if self.ctl["restart"]:
            out.append("tap r")
        out += ["click 150 150", "click 850 150", "click 150 850", "click 850 850"]
        out += ["tap 1", "tap 2", "tap 3", "tap e"]
        return out

    def _restarted(self, obs):
        la = getattr(obs, "last_action", None) or {}
        return any((d or {}).get("code") in ("reload", "relaunch") for d in (la.get("dropped") or []))

    # -- decision ----------------------------------------------------------
    def step(self, obs, tools):
        t0 = time.perf_counter()
        info = getattr(obs, "info", None) or {}
        el = float(getattr(obs, "elapsed_s", 0.0) or 0.0)
        try:
            frame = Image.open(io.BytesIO(obs.image)).convert("RGB")
        except Exception:
            return Action("skip")
        W = int(info.get("width") or frame.size[0])
        H = int(info.get("height") or frame.size[1])
        small = _small(frame)
        change = _diff(self.prev, small)
        self.change = change
        started = self.steps == 0 or self._restarted(obs)
        if started and self.steps:
            self._reset(info)
        if self.steps == 0 and info.get("description"):
            self.ctl = controls_of(info)
            self.opening = self._opening_program()
        self.prev = small
        self.prev_jpeg = obs.image
        self.steps += 1
        grown = change > 0.0015
        self.still = 0 if grown else self.still + 1
        self.scene_hash = hashlib.blake2b(small.tobytes(), digest_size=6).hexdigest()
        self.scenes[self.scene_hash] += 1

        self._frame, self._info = frame, info
        cmd = self._decide(el, grown, W, H)
        action = _compile(cmd, W, H)
        self.last_cmd = cmd
        self.journal.append((round(el, 1), cmd[:48], round(change, 3), self.phase))
        self._pad(t0)
        return action

    def _pad(self, t0):
        spent = time.perf_counter() - t0
        time.sleep(max(0.0, KNOBS["ACTOR_SECONDS"] - spent))

    def _decide(self, el, grown, W, H):
        # 1) opening ladder
        if self.phase == "opening":
            if grown and self.opening_i > 1:
                # something responded: stay in play, remember the winner
                self.phase = "play"
                self.stats["opened_by_" + self.opening[max(0, self.opening_i - 1)].split()[0]] += 1
            elif self.opening_i >= len(self.opening):
                self.phase = "play"
            else:
                cmd = self.opening[self.opening_i]
                self.opening_i += 1
                return cmd

        # 2) a frozen screen is the main failure mode: try the cheapest fixes
        #    first (another direction), then the recover ladder (menus, restart).
        if self.phase == "recover":
            self.recover_i += 1
            if grown or self.recover_i >= 8:
                self.phase = "play"
                self.recover_i = 0
            else:
                return self._recover(el)
        if self.still == 2:
            self.dir_i += 1                      # same key did nothing: turn
        if self.still >= 6:
            self.phase = "recover"
            self.recover_i = 0
            return self._recover(el)

        # 3) the model advisor, every PLAN_EVERY_S of game time or when stuck
        if (MODEL_INFO.get("state") == "ready"
                and (el - self.plan_at > KNOBS["PLAN_EVERY_S"] or self.still >= 3)):
            cmd = ask_policy(self._frame, self._info, el, self.journal)
            self.plan_at = el
            if cmd and _compile(cmd, 1600, 1000).tool != "skip":
                self.plan_cmd = cmd
                self.plan_gain = self.change
                self.stats["model_cmds"] += 1
                return cmd
        # keep a model command that visibly worked, until it stops working
        if self.plan_cmd and self.plan_gain > 0.004 and self.still < 6:
            return self.plan_cmd

        # 4) play: brief-driven movement, direction cycling
        return self._play(el)

    def _recover(self, el):
        """Screen is not moving: restart / menu keys / clicks, in rotation."""
        seq = ["tap r", "tap enter", "tap space", "tap escape",
               "click 500 500", "click 500 300", "click 500 700",
               "tap 1", "tap n", "tap c"]
        i = self.recover_i % len(seq)
        return seq[i]

    def _play(self, el):
        keys = self.ctl["keys"]
        self.dir_age += 1
        # cycle direction every ~1.5 s so the avatar cannot be pinned in a corner
        if self.dir_age % 12 == 0:
            self.dir_i = (self.dir_i + 1) % len(keys)
        k = keys[self.dir_i % len(keys)] if keys else "ArrowRight"
        # turn-based games: one tap per reply, then let the screen settle
        if self.ctl["turns"] and not self.ctl["arrows"] and not self.ctl["wasd"]:
            return f"tap {_short(k)}"
        ms = KNOBS["PROGRAM_MS"]
        parts = [f"hold {_short(k)} {ms}"]
        # shooters: keep firing while moving
        if self.ctl["shoot"]:
            parts.append("hold Mouse 500 500 200")
        # platformers / action: a jump or a confirm key every other program
        elif self.ctl["space"] and self.steps % 4 == 0:
            parts.append("tap space")
        # click-based games: a click every few programs
        elif self.ctl["clicks"] and self.steps % 5 == 0:
            parts.append("click 500 500")
        return "; ".join(parts)


# ---------------------------------------------------------------------------
# command language -> gga actions
# ---------------------------------------------------------------------------
_KEY_ALIAS = {
    "space": "Space", "spc": "Space", "enter": "Enter", "return": "Enter", "esc": "Escape",
    "escape": "Escape", "tab": "Tab", "shift": "Shift", "up": "ArrowUp", "down": "ArrowDown",
    "left": "ArrowLeft", "right": "ArrowRight", "arrowup": "ArrowUp", "arrowdown": "ArrowDown",
    "arrowleft": "ArrowLeft", "arrowright": "ArrowRight", "w": "KeyW", "a": "KeyA", "s": "KeyS",
    "d": "KeyD", "r": "KeyR", "e": "KeyE", "q": "KeyQ", "f": "KeyF", "z": "KeyZ", "x": "KeyX",
    "c": "KeyC", "j": "KeyJ", "k": "KeyK", "p": "KeyP", "m": "KeyM", "n": "KeyN",
    "backspace": "Backspace", "1": "Digit1", "2": "Digit2", "3": "Digit3", "4": "Digit4",
    "5": "Digit5", "6": "Digit6", "7": "Digit7", "8": "Digit8", "9": "Digit9",
}


def _short(key):
    return {"ArrowUp": "arrowup", "ArrowDown": "arrowdown", "ArrowLeft": "arrowleft",
            "ArrowRight": "arrowright", "KeyW": "w", "KeyA": "a", "KeyS": "s", "KeyD": "d",
            "Space": "space", "Enter": "enter", "Escape": "escape"}.get(key, key.lower())


def _key(tok):
    t = tok.strip().strip("\"'.,:;()[]{}").lower()
    if not t:
        return None
    if t in _KEY_ALIAS:
        return _KEY_ALIAS[t]
    if len(t) == 1 and t.isprintable():
        return t
    for k in NAMED:
        if k.lower() == t:
            return k
    return None


def _xy(tx, ty, W, H):
    x = max(0.0, min(999.0, float(tx)))
    y = max(0.0, min(999.0, float(ty)))
    return int(round(x * (W - 1) / 999.0)), int(round(y * (H - 1) / 999.0))


_VERB_ALIAS = {"lclick": "click", "rightclick": "rclick", "rclick": "rclick",
               "dblclick": "dclick", "doubleclick": "dclick", "hover": "move",
               "aim": "move", "swipe": "drag", "wheel": "scroll", "keys": "hold",
               "sleep": "wait", "idle": "wait", "noop": "wait", "skip": "wait"}

_VERBS = ("clicks", "click", "rclick", "lclick", "dclick", "dblclick", "doubleclick",
          "move", "hover", "aim", "drag", "swipe", "scroll", "wheel", "tap", "press",
          "hold", "keys", "key", "wait", "sleep", "idle", "clear", "type", "skip", "noop")


def _pick_line(text):
    text = (text or "").replace("`", " ").replace("*", " ")
    m = re.search(r"ACT\s*:\s*([^\n]*)", text)
    if m and m.group(1).strip():
        return m.group(1).strip()
    for line in text.splitlines():
        words = line.replace(";", " ").split()
        if words and words[0].lower().rstrip(":") in _VERBS:
            return line.strip()
    return text.strip().splitlines()[0] if text.strip() else ""


def _parse(line, W, H):
    line = (line or "").strip()
    if not line:
        return None
    m = re.match(r"^([a-z]+)\s*(.*)$", line, re.I)
    if not m:
        return None
    verb, rest = m.group(1).lower(), m.group(2).strip()
    verb = _VERB_ALIAS.get(verb, verb)
    toks = [t for chunk in rest.replace(",", " ").split() for t in chunk.split("+") if t]
    try:
        if verb == "rclick" and len(toks) >= 2:
            x, y = _xy(toks[0], toks[1], W, H)
            return {"keys": [], "buttons": ["right"], "x": x, "y": y, "ms": 60, "n": 1}
        if verb in ("click", "dclick", "clicks", "move") and len(toks) >= 2:
            x, y = _xy(toks[0], toks[1], W, H)
            if verb == "move":
                return {"move": (x, y), "ms": 100}
            n = 1
            if verb == "dclick":
                n = 2
            elif verb == "clicks" and len(toks) >= 3 and toks[2].lstrip("-").isdigit():
                n = max(1, min(30, int(toks[2])))
            return {"keys": [], "buttons": ["left"], "x": x, "y": y, "ms": 45, "n": n}
        if verb == "scroll" and len(toks) >= 3:
            x, y = _xy(toks[0], toks[1], W, H)
            return {"scroll": (x, y, int(float(toks[2]))), "ms": 60}
        if verb == "drag" and len(toks) >= 4:
            x1, y1 = _xy(toks[0], toks[1], W, H)
            x2, y2 = _xy(toks[2], toks[3], W, H)
            return {"drag": (x1, y1, x2, y2), "ms": 160}
        if verb in ("tap", "press"):
            k = _key(toks[0]) if toks else None
            n = int(toks[1]) if len(toks) > 1 and toks[1].isdigit() else 1
            if not k:
                return None
            return {"keys": [k], "buttons": [], "ms": 90, "n": max(1, min(30, n))}
        if verb in ("hold", "key"):
            ms = KNOBS["PROGRAM_MS"]
            keys, btn, nums = [], [], []
            for t in toks:
                low = t.lower()
                if "mouse" in low or low in ("lmb",):
                    btn = ["left"]
                elif re.fullmatch(r"-?\d+(\.\d+)?", t):
                    nums.append(t)
                else:
                    k = _key(t)
                    if k:
                        keys.append(k)
            if nums:
                ms = max(60, min(2000, int(float(nums[-1]))))
            op = {"keys": keys[:8], "buttons": btn, "ms": ms}
            if btn and len(nums) >= 3:
                x, y = _xy(nums[0], nums[1], W, H)
                op["x"], op["y"], op["ms"] = x, y, max(60, min(2000, int(float(nums[2]))))
            elif btn and len(nums) == 2:
                x, y = _xy(nums[0], nums[1], W, H)
                op["x"], op["y"] = x, y
            if not keys and not btn:
                return None
            return op
        if verb == "wait":
            return {"keys": [], "buttons": [], "ms": int(float(toks[0])) if toks else 200}
        if verb == "clear":
            return {"clear": True, "ms": 100}
        if verb == "type" and toks:
            return {"type": "".join(rest.split()), "ms": 100}
    except Exception:
        return None
    return None


def _click_steps(op):
    step = {"keys": [], "buttons": op.get("buttons") or ["left"], "x": op["x"], "y": op["y"],
            "duration_ms": int(op.get("ms", 45))}
    return [dict(step) for _ in range(int(op.get("n", 1)))]


def _single(op):
    if "move" in op:
        x, y = op["move"]
        return Action("move", {"x": x, "y": y})
    if op.get("n", 1) > 1 and op.get("buttons"):
        return Action("sequence", {"steps": _click_steps(op)[:200]})
    if "scroll" in op:
        x, y, dy = op["scroll"]
        return Action("scroll", {"x": x, "y": y, "dy": dy})
    if "drag" in op:
        x1, y1, x2, y2 = op["drag"]
        return Action("drag", {"x": x1, "y": y1, "x2": x2, "y2": y2})
    if op.get("buttons") and "x" in op:
        if op.get("keys") or op.get("ms", 0) > 200:
            return Action("sequence", {"steps": [{
                "keys": op.get("keys", []), "buttons": op["buttons"],
                "x": op["x"], "y": op["y"], "duration_ms": int(op.get("ms", 45))}]})
        return Action("click", {"x": op["x"], "y": op["y"]})
    if op.get("keys"):
        if len(op["keys"]) == 1 and op.get("n", 1) == 1 and op.get("ms", 0) <= 120:
            return Action("press_key", {"key": op["keys"][0]})
        return Action("hold_keys", {"keys": op["keys"], "duration_ms": int(op.get("ms", 300))})
    if op.get("clear"):
        return Action("sequence", {"steps": [{"keys": ["Control", "KeyA"], "duration_ms": 60},
                                            {"keys": ["Backspace"], "duration_ms": 60}]})
    if op.get("type"):
        return Action("sequence", {"steps": [{"keys": [c], "duration_ms": 60}
                                             for c in op["type"][:24]]})
    return Action("wait", {"duration_ms": int(op.get("ms", 200))})


def _sequence(ops):
    steps = []
    for op in ops[:10]:
        if "move" in op:
            x, y = op["move"]
            steps.append({"keys": [], "buttons": [], "x": x, "y": y,
                          "duration_ms": int(op.get("ms", 100))})
            continue
        if "scroll" in op or "drag" in op or op.get("clear") or op.get("type"):
            steps.append({"keys": [], "buttons": [], "duration_ms": 60})
            continue
        if op.get("n", 1) > 1 and op.get("buttons"):
            steps.extend(_click_steps(op))
            continue
        step = {"keys": op.get("keys", [])[:8], "buttons": op.get("buttons", []),
                "duration_ms": int(op.get("ms", 200))}
        if "x" in op:
            step["x"], step["y"] = op["x"], op["y"]
        steps.append(step)
    if not steps:
        return Action("skip")
    return Action("sequence", {"steps": steps[:200]})


def _compile(cmd, W, H):
    try:
        cmd = _pick_line(str(cmd)) if "ACT:" in str(cmd) else str(cmd)
        ops = [o for o in (_parse(p, W, H) for p in re.split(r"[;|]", cmd)) if o]
        if not ops:
            return Action("skip")
        return _single(ops[0]) if len(ops) == 1 else _sequence(ops)
    except Exception as e:
        print("compile failed:", repr(e)[:160], flush=True)
        return Action("skip")


def _sanitise(text):
    t = (text or "").strip().split("\n")[0]
    t = re.sub(r"```.*?```", "", t, flags=re.S)
    t = re.sub(r"^command\s*:\s*", "", t, flags=re.I)
    t = re.sub(r"[^A-Za-z0-9 ;+._,-]", " ", t)
    if not any(t.lower().startswith(v) for v in _VERBS):
        m = re.search(r"\b(" + "|".join(_VERBS) + r")\b.*", t, re.I)
        t = m.group(0) if m else ""
    return t.strip()[:140]


def ask_policy(frame, info, el, journal):
    """Optional model advisor; returns a command line or ''."""
    if MODEL_INFO.get("state") != "ready":
        return ""
    try:
        box = content_box(frame)
        view = frame.crop(box) if box else frame
        view.thumbnail((640, 400))
        buf = io.BytesIO()
        _grid_overlay(view).save(buf, format="JPEG", quality=85)
        ctx = json.dumps({"brief": (info.get("description") or "")[:400],
                          "controls": (info.get("controls") or "")[:300],
                          "t": round(el, 1), "recent": list(journal)[-4:]})
        return _sanitise(ask_model(SYSTEM_PROMPT, buf.getvalue(), ctx, max_tokens=24, timeout=2.5))
    except Exception as e:
        print("advisor failed:", repr(e)[:160], flush=True)
        return ""


# %% [last] Serve
# The inference server imports /kaggle/working/agent.py and constructs Agent()
# once, before game 1 (that construction is inside the 15 min startup budget).
# Off a competition rerun the server writes a placeholder submission.parquet so
# this version is submittable; the scored file comes from the rerun gateway.
from kaggle_evaluation.gga.gga_inference_server import GGAInferenceServer
with contextlib.suppress(Exception):
    chromium_job.wait(timeout=120)
print(f"serving at {time.time() - T0:.0f}s, model={MODEL_INFO}")
(WORK / "agent.py").write_text(
    "import sys\n"
    "sys.path.insert(0, str(__import__('pathlib').Path('/kaggle/input').rglob('gga/protocol.py').__next__().parents[1]))\n"
    "from __main__ import Agent\n")
GGAInferenceServer().run()
