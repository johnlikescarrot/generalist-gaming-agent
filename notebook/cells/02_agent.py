# %% [3] The agent: deterministic policy first, model as an advisor
# Design notes (see docs/analysis-of-top-entries.md):
#  * Private LB = 16 hidden games, no sample game. A hidden game that never
#    starts scores 0, so the first job is always "get past the menu".
#  * Reply latency is the dominant cost, so every reply is a `sequence` that
#    keeps inputs flowing for 0.5-1 s while the next decision is made.
#  * The model is asked short questions ("which key starts this?", "a command
#    line that keeps you alive"), never per-frame control.
import io, json, math, re, time, hashlib, collections
from dataclasses import dataclass, field

import numpy as np
from PIL import Image, ImageDraw
from gga.protocol import Action

NAMED = ("ArrowLeft", "ArrowRight", "ArrowUp", "ArrowDown", "Space", "Enter", "Escape",
         "Shift", "Tab", "KeyW", "KeyA", "KeyS", "KeyD", "KeyR", "KeyE", "KeyQ", "KeyF",
         "KeyZ", "KeyX", "KeyC", "KeyJ", "KeyK", "KeyP", "KeyM", "Digit1", "Digit2",
         "Backspace", "Delete", "Home", "End", "Minus", "Equal", "Comma", "Period")
ARROWS = ["ArrowLeft", "ArrowRight", "ArrowUp", "ArrowDown"]
WASD = ["KeyW", "KeyA", "KeyS", "KeyD"]
_tiny = Image.new("RGB", (64, 40), (0, 0, 0))     # placeholder image before the first frame

SYSTEM_PROMPT = (
    "You play an unseen real-time browser game from screenshots. The game keeps running while you "
    "think and the score is in-game progress; doing nothing scores 0. "
    "Answer with ONE line of commands and nothing else. Coordinates are on a 0-999 grid over the "
    "screenshot (x left->right, y top->bottom).\n"
    "Commands: click X Y | dclick X Y | move X Y | drag X1 Y1 X2 Y2 | scroll X Y DY | "
    "tap KEY | hold KEY [MS] | hold KEY+KEY [MS] | hold KEY+Mouse X Y [MS]. "
    "Keys: w a s d r e q space enter escape tab arrowleft arrowright arrowup arrowdown 1 2 3 f. "
    "Chain with ';' for a short program.\n"
    "If a menu, pause or game-over screen is visible, get back into play: click its button or tap "
    "the key it names. If recent inputs changed nothing, do something different."
)


def _small(img: Image.Image, side: int = 48) -> np.ndarray:
    g = img.convert("L")
    g.thumbnail((side, side))
    return np.asarray(g, dtype=np.float32) / 255.0


def _change(a: np.ndarray | None, b: np.ndarray | None) -> float:
    if a is None or b is None or a.shape != b.shape:
        return 1.0
    return float(np.abs(a - b).mean())


def _grid_overlay(img: Image.Image) -> Image.Image:
    """Faint 0-999 axis grid: a cheap grounding aid for the model's coordinates."""
    im = img.copy()
    d = ImageDraw.Draw(im, "RGBA")
    w, h = im.size
    for i in range(1, 10):
        x, y = int(w * i / 10), int(h * i / 10)
        d.line([(x, 0), (x, h)], fill=(255, 0, 255, 70), width=1)
        d.line([(0, y), (w, y)], fill=(255, 0, 255, 70), width=1)
    return im


def content_box(img: Image.Image) -> tuple[int, int, int, int] | None:
    """The game area inside a flat-coloured page background, if there is one."""
    a = np.asarray(img.convert("RGB"))
    h, w, _ = a.shape
    corners = np.concatenate([a[0, :4], a[0, -4:], a[-1, :4], a[-1, -4:],
                              a[:4, 0], a[-4:, 0], a[:4, -1], a[-4:, -1]])
    bg = np.median(corners, axis=0)
    diff = np.abs(a.astype(np.int16) - bg.astype(np.int16)).max(-1)
    mask = diff > 24
    rows = np.nonzero(mask.mean(1) > 0.02)[0]
    cols = np.nonzero(mask.mean(0) > 0.02)[0]
    if len(rows) < 8 or len(cols) < 8:
        return None
    y0, y1, x0, x1 = rows[0], rows[-1] + 1, cols[0], cols[-1] + 1
    if (y1 - y0) * (x1 - x0) < 0.15 * w * h:
        return None
    if (y1 - y0) >= 0.98 * h and (x1 - x0) >= 0.98 * w:
        return None
    return int(x0), int(y0), int(x1), int(y1)


@dataclass
class Plan:
    text: str = ""
    forever: str = ""        # a command line replayed between model calls
    at: float = -1e9
    scene: str = ""
    opening: int = 0


class Agent:
    def __init__(self) -> None:
        self.epoch = 0
        self.last_elapsed = float("inf")
        self._new_game({})

    # ---- lifecycle ---------------------------------------------------------
    def _new_game(self, info: dict) -> None:
        self.epoch += 1
        self.steps = 0
        self.plan = Plan()
        self.prev = None
        self.prev_jpeg = None
        self.hashes = collections.deque(maxlen=6)
        self.frozen = 0
        self.last_cmd = ""
        self.last_change = 1.0
        self.journal = collections.deque(maxlen=6)
        self.scores = collections.deque(maxlen=6)
        self.desc = info.get("description", "")
        self.opening = []                  # scripted opening commands, consumed in order
        self.opening_build(info)
        self.model_spent = 0.0

    def opening_build(self, info: dict) -> None:
        """Every cheap, safe way to start an unseen game, most likely first."""
        seq = []
        if not self.plan.opening and RERUN is not None:
            pass
        seq += ["click 500 500", "click 500 600", "click 500 400"]
        seq += ["tap enter", "tap space", "tap escape"]
        seq += ["hold arrowright 300", "hold arrowleft 300", "hold arrowup 300", "hold arrowdown 300"]
        seq += ["hold KeyW 300", "hold KeyS 300", "hold KeyA 300", "hold KeyD 300"]
        seq += ["click 150 150", "click 850 150", "click 150 850", "click 850 850"]
        seq += ["tap r", "tap 1", "tap 2", "tap e", "tap q"]
        seq += ["move 500 300", "move 500 700"]
        self.opening = seq

    def _restarted(self, obs) -> bool:
        la = getattr(obs, "last_action", None) or {}
        return any((d or {}).get("code") in ("reload", "relaunch") for d in (la.get("dropped") or []))

    def reset_game(self) -> None:
        self.last_elapsed = float("inf")
        self.plan = Plan()
        self.opening = []
        self.prev = None

    # ---- the decision ------------------------------------------------------
    def step(self, obs, tools):
        t0 = time.perf_counter()
        info = getattr(obs, "info", None) or {}
        el = float(getattr(obs, "elapsed_s", 0.0) or 0.0)
        frame = Image.open(io.BytesIO(obs.image)).convert("RGB")
        W = int(info.get("width") or frame.size[0])
        H = int(info.get("height") or frame.size[1])
        small = _small(frame)
        change = _change(self.prev, small)
        self.last_change = change
        if self.prev_jpeg is None or _change(self.prev, small) > 0.004:
            self.hashes.append(hash(small.tobytes()))
        self.prev, self.prev_jpeg = small, obs.image
        self.steps += 1

        action = None
        changed = change > 0.004
        # 1) opening ladder: state-changing attempts, one at a time, until something moves
        if self.opening and getattr(self, "last_cmd", "") and not changed and \
                self.last_cmd in self.opening[:1]:
            self.opening.pop(0)
        if self.opening and (not changed or self.steps <= 2):
            cmd = self.opening[0]
            action = self._compile(cmd, W, H)
            self.last_cmd = cmd
            if changed and getattr(self, "last_change", 0) > 0.01:
                self.opening.pop(0)
            self._pad(t0)
            return action

        # 2) the game needs a decision from the model?
        want_model = MODEL_INFO.get("state") == "ready" and (
            self.plan.at < 0 or el - self.plan.at > KNOBS["PLAN_EVERY_S"] or
            (not changed and self.frozen >= 2))
        if want_model:
            cmd = self._ask(obs, frame, info, el, changed)
            if cmd:
                self.plan = Plan(text=cmd, forever=cmd, at=el,
                                 scene=hash(small.tobytes()), opening=0)
                action = self._compile(cmd, W, H)
                self.last_cmd = cmd
                self.journal.append((round(el, 1), cmd[:60], round(change, 3)))
                self._pad(t0)
                return action

        # 3) replay the plan (kept as a program that covers the next think time)
        cmd = self.plan.forever or ""
        if not cmd or (self.frozen >= 6 and cmd == self.last_cmd):
            cmd = self._probe(el)
            self.frozen = 0
        action = self._compile(cmd, W, H)
        self.last_cmd = cmd
        self.frozen = self.frozen + 1 if not changed else 0
        self._pad(t0)
        return action

    def _pad(self, t0: float) -> None:
        spent = time.perf_counter() - t0
        time.sleep(max(0.0, KNOBS["ACTOR_SECONDS"] - spent))

    def _probe(self, el: float) -> str:
        """Scripted exploration when the screen is frozen."""
        i = int(el / 6.0) % 4
        return [
            "hold arrowright 400; hold arrowright 400",
            "hold arrowdown 400; hold arrowleft 400",
            "tap space; hold arrowup 400",
            "click 500 500; hold arrowright 400",
        ][i]

    # ---- model question ----------------------------------------------------
    def _ask(self, obs, frame: Image.Image, info: dict, el: float, changed: bool) -> str:
        try:
            box = content_box(frame)
            view = frame.crop(box) if box else frame
            view.thumbnail((640, 400))
            img = _grid_overlay(view)
            buf = io.BytesIO(); img.save(buf, format="JPEG", quality=85)
            ctx = json.dumps({
                "brief": (info.get("description") or "")[:400],
                "controls": (info.get("controls") or "")[:300],
                "t": round(el, 1),
                "changed": changed,
                "recent": list(self.journal)[-3:],
                "plan": self.plan.text[:120],
            })
            out = ask_model(SYSTEM_PROMPT, buf.getvalue(), ctx, max_tokens=24, timeout=2.5)
            return _sanitise(out)
        except Exception as e:
            print("ask failed:", repr(e)[:160], flush=True)
            return ""

    # ---- command compiler --------------------------------------------------
    def _compile(self, cmd: str, W: int, H: int) -> Action:
        try:
            ops = []
            for part in str(cmd).split(";"):
                op = _parse(part.strip(), W, H)
                if op:
                    ops.append(op)
            if not ops:
                return Action("skip")
            if len(ops) == 1:
                return _single(ops[0])
            return _sequence(ops)
        except Exception as e:
            print("compile failed:", repr(e)[:160], flush=True)
            return Action("skip")


# ---------------------------------------------------------------------------
# command language -> gga actions
_KEY_ALIAS = {
    "space": "Space", "spc": "Space", "enter": "Enter", "return": "Enter", "esc": "Escape",
    "escape": "Escape", "tab": "Tab", "shift": "Shift", "up": "ArrowUp", "down": "ArrowDown",
    "left": "ArrowLeft", "right": "ArrowRight", "arrowup": "ArrowUp", "arrowdown": "ArrowDown",
    "arrowleft": "ArrowLeft", "arrowright": "ArrowRight", "w": "KeyW", "a": "KeyA", "s": "KeyS",
    "d": "KeyD", "r": "KeyR", "e": "KeyE", "q": "KeyQ", "f": "KeyF", "z": "KeyZ", "x": "KeyX",
    "c": "KeyC", "j": "KeyJ", "k": "KeyK", "p": "KeyP", "m": "KeyM", "backspace": "Backspace",
    "1": "Digit1", "2": "Digit2", "3": "Digit3", "4": "Digit4", "5": "Digit5",
}


def _key(tok: str) -> str | None:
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


def _xy(tok_x: str, tok_y: str, W: int, H: int) -> tuple[int, int]:
    x = max(0, min(999, float(tok_x)))
    y = max(0, min(999, float(tok_y)))
    return int(x * (W - 1) / 999), int(y * (H - 1) / 999)


def _parse(line: str, W: int, H: int) -> dict | None:
    line = (line or "").strip()
    if not line:
        return None
    m = re.match(r"^([a-z]+)\s*(.*)$", line, re.I)
    if not m:
        return None
    verb, rest = m.group(1).lower(), m.group(2).strip()
    toks = [t for chunk in rest.replace(",", " ").split() for t in chunk.split("+")]
    try:
        if verb in ("click", "dclick", "clicks", "move") and len(toks) >= 2:
            x, y = _xy(toks[0], toks[1], W, H)
            if verb == "move":
                return {"move": (x, y), "ms": 100}
            n = 1
            if verb == "dclick":
                n = 2
            elif verb == "clicks" and len(toks) >= 3 and toks[2].isdigit():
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
            return {"keys": [k], "buttons": [], "ms": 90, "n": max(1, min(20, n))}
        if verb in ("hold", "key"):
            ms = KNOBS["PROGRAM_MS"]
            for t in toks:
                if t.isdigit():
                    ms = max(60, min(1800, int(t)))
            keys, btn, xy = [], [], None
            for t in toks:
                low = t.lower()
                if "mouse" in low or low in ("lmb", "left"):
                    btn = ["left"]
                elif re.fullmatch(r"-?\d+(\.\d+)?", t):
                    continue
                else:
                    k = _key(t)
                    if k:
                        keys.append(k)
            nums = [t for t in toks if re.fullmatch(r"-?\d+(\.\d+)?", t)]
            if btn and len(nums) >= 2:
                xy = _xy(nums[0], nums[1], W, H)
            if not keys and not btn:
                return None
            op = {"keys": keys[:4], "buttons": btn, "ms": ms}
            if xy:
                op["x"], op["y"] = xy
            return op
        if verb == "wait":
            return {"keys": [], "buttons": [], "ms": int(toks[0]) if toks else 200}
    except Exception:
        return None
    return None


def _single(op: dict) -> Action:
    if "move" in op:
        x, y = op["move"]
        return Action("move", {"x": x, "y": y})
    if op.get("n", 1) > 1 and op.get("buttons"):
        step = {"keys": op.get("keys", []), "buttons": op["buttons"], "duration_ms": int(op.get("ms", 45))}
        if "x" in op:
            step["x"], step["y"] = op["x"], op["y"]
        return Action("sequence", {"steps": [dict(step) for _ in range(int(op["n"]))]})
    if "scroll" in op:
        x, y, dy = op["scroll"]
        return Action("scroll", {"x": x, "y": y, "dy": dy})
    if "drag" in op:
        x1, y1, x2, y2 = op["drag"]
        return Action("drag", {"x": x1, "y": y1, "x2": x2, "y2": y2})
    if op.get("buttons") and "x" in op:
        step = {"keys": op.get("keys", []), "buttons": op["buttons"],
                "x": op["x"], "y": op["y"], "duration_ms": int(op.get("ms", 45))}
        if op.get("keys") or op.get("ms", 0) > 200:
            return Action("sequence", {"steps": [step]})
        return Action("click", {"x": op["x"], "y": op["y"]})
    if op.get("keys"):
        if len(op["keys"]) == 1 and op.get("n", 1) == 1 and op.get("ms", 0) <= 120:
            return Action("press_key", {"key": op["keys"][0]})
        return Action("hold_keys", {"keys": op["keys"], "duration_ms": int(op.get("ms", 300))})
    return Action("wait", {"duration_ms": int(op.get("ms", 200))})


def _sequence(ops: list[dict]) -> Action:
    steps = []
    for op in ops[:8]:
        if "move" in op:
            x, y = op["move"]
            steps.append({"keys": [], "buttons": [], "x": x, "y": y, "duration_ms": int(op.get("ms", 100))})
            continue
        if "scroll" in op or "drag" in op:
            steps.append({"keys": [], "buttons": [], "duration_ms": 80})
            continue
        step = {"keys": op.get("keys", [])[:4], "buttons": op.get("buttons", []),
                "duration_ms": int(op.get("ms", 200))}
        if "x" in op:
            step["x"], step["y"] = op["x"], op["y"]
        for _ in range(op.get("n", 1) - 1):
            steps.append(dict(step))
        steps.append(step)
    if not steps:
        return Action("skip")
    return Action("sequence", {"steps": steps[:200]})


def _sanitise(text: str) -> str:
    t = (text or "").strip().split("\n")[0]
    t = re.sub(r"```.*?```", "", t, flags=re.S)
    t = re.sub(r"^command\s*:\s*", "", t, flags=re.I)
    t = re.sub(r"[^A-Za-z0-9 ;+._,-]", " ", t)
    verbs = ("clicks", "click", "dclick", "move", "drag", "scroll", "tap", "press", "hold", "key", "wait")
    if not any(t.lower().startswith(v) for v in verbs):
        m = re.search(r"\b(" + "|".join(verbs) + r")\b.*", t, re.I)
        t = m.group(0) if m else ""
    return t.strip()[:120]
