"""A65 Cognita — a four-tier generalist gaming agent for the GGA competition.

Tier 0  scripted controllers (no model, 5 Hz)      -> plays instantly, genre-classified
Tier 1  coach-written `control(s)` controllers      -> 5 Hz, 75 s lease, renewed by the coach
Tier 2  actor: stateless, greedy, compact commands  -> one `sequence` program per reply
Tier 3  coach: stateful per-game conversation       -> SCREEN/SCORE/LEARNED/PLAN/MODE/ACT

Usage inside the competition notebook:
    write this file to /kaggle/working/agent.py, then start GGAInferenceServer().

The module is import-safe with no GPU: if no model server is reachable, the agent
keeps playing with Tier 0 + deterministic probes.
"""
from __future__ import annotations

import io
import json
import math
import os
import re
import subprocess
import time
import urllib.error
import urllib.request
from collections import deque

import numpy as np
from PIL import Image, ImageDraw

try:  # the competition harness
    from gga.protocol import Action, NAMED_KEYS  # type: ignore
except Exception:  # local testing / early start: shim them
    class Action:  # type: ignore
        def __init__(self, tool: str, params: dict | None = None):
            self.tool = tool
            self.params = params or {}

    NAMED_KEYS = {
        "ArrowLeft", "ArrowRight", "ArrowUp", "ArrowDown", "Space", "Enter",
        "Escape", "Tab", "Shift", "Control", "Alt", "Backspace", "Home", "End",
        "PageUp", "PageDown", "Insert", "Delete",
    }

try:
    from cognita_tier0 import Family, Tier0, g, screen_key, to_small
except Exception:  # when vendored inline into notebook.ipynb
    Family = None  # type: ignore
    Tier0 = None  # type: ignore

# --------------------------------------------------------------------------- config
MODEL_URL = os.environ.get("A65_MODEL_URL", "http://127.0.0.1:8001")
MODEL_NAME = os.environ.get("A65_MODEL_NAME", "flashnext")
ACTOR_MAX_TOKENS = 24
THINK_MAX_TOKENS = 140
PLAN_EVERY_S = 20.0
PLAN_MIN_GAP_S = 5.0
CTL_PLAN_EVERY_S = 6.0
CTL_MAX_S = 75.0
COACH_STALE_S = 75.0
CONVO_TRIM_TOKENS = 44000
JOURNAL_N = 8
GRID_OVERLAY = True
UNSTICK_AFTER = 6
ACT_SECONDS = 0.45       # fixed wall-clock slot for an actor reply (determinism)
PLAN_SECONDS = 1.6

KEY_ALIASES = {
    "space": "Space", "spacebar": "Space", "enter": "Enter", "return": "Enter",
    "esc": "Escape", "escape": "Escape", "tab": "Tab", "shift": "Shift",
    "ctrl": "Control", "control": "Control", "alt": "Alt", "backspace": "Backspace",
    "left": "ArrowLeft", "right": "ArrowRight", "up": "ArrowUp", "down": "ArrowDown",
}


def _key(name: str) -> str:
    n = name.strip()
    if n in NAMED_KEYS:
        return n
    low = KEY_ALIASES.get(n.lower())
    if low:
        return low
    if len(n) == 1:
        return n  # printable character
    return n[:1].upper() + n[1:]


# --------------------------------------------------------------------- commands
class Program:
    """Parsed command line -> list of timed steps for the `sequence` tool."""

    def __init__(self) -> None:
        self.steps: list[dict] = []
        self.ms = 0
        self.open_hold = False

    @property
    def empty(self) -> bool:
        return not self.steps


def parse_program(line: str) -> Program:
    """`hold ArrowRight 400; click 500 300; tap Space 2` -> Program."""
    p = Program()
    if not line:
        return p
    for raw in str(line).replace(",", ";").split(";"):
        cmd = raw.strip()
        if not cmd:
            continue
        bits = cmd.split()
        verb = bits[0].lower()
        try:
            if verb == "click" and len(bits) >= 3:
                x, y = int(float(bits[1])), int(float(bits[2]))
                n = int(float(bits[3])) if len(bits) > 3 else 1
                p.steps.append({"tool": "click", "x": x, "y": y, "n": min(max(n, 1), 40)})
                p.ms += 70 * min(max(n, 1), 40)
            elif verb == "clicks" and len(bits) >= 4:
                x, y = int(float(bits[1])), int(float(bits[2]))
                n = int(float(bits[3]))
                p.steps.append({"tool": "click", "x": x, "y": y, "n": min(max(n, 1), 40)})
                p.ms += 70 * min(max(n, 1), 40)
            elif verb == "move" and len(bits) >= 3:
                x, y = int(float(bits[1])), int(float(bits[2]))
                ms = int(float(bits[3])) if len(bits) > 3 else 0
                p.steps.append({"tool": "move", "x": x, "y": y, "ms": ms})
                p.ms += ms
            elif verb == "drag" and len(bits) >= 5:
                p.steps.append({"tool": "drag",
                                "x1": int(float(bits[1])), "y1": int(float(bits[2])),
                                "x2": int(float(bits[3])), "y2": int(float(bits[4]))})
                p.ms += 220
            elif verb in ("tap", "press"):
                keys = bits[1].split("+") if len(bits) > 1 else ["Enter"]
                n = int(float(bits[2])) if len(bits) > 2 else 1
                for _ in range(min(max(n, 1), 20)):
                    for k in keys:
                        p.steps.append({"tool": "press_key", "key": _key(k)})
                    p.ms += 90
            elif verb == "hold":
                # hold KEYS[+Mouse] X Y [MS]   or   hold KEYS[+KEYS] [MS]
                keys: list[str] = []
                mouse: list[int] | None = None
                ms = 0
                for b in bits[1:]:
                    if "mouse" in b.lower():
                        mouse = []
                        keys.extend(k for k in b.split("+") if k.lower() != "mouse")
                    elif re.fullmatch(r"-?\d+(\.\d+)?", b):
                        v = int(float(b))
                        if mouse is not None and len(mouse) < 2:
                            mouse.append(v)
                        else:
                            ms = v
                    else:
                        keys.extend(k for k in b.split("+") if k.lower() != "mouse")
                if mouse is not None:
                    pos = mouse + [500] * (2 - len(mouse))
                    p.steps.append({"tool": "key_down", "keys": [_key(k) for k in keys],
                                    "mouse": [pos[0], pos[1]]})
                    if ms:
                        p.steps.append({"tool": "wait", "ms": ms})
                        p.ms += ms
                        p.open_hold = False
                    else:
                        p.ms += 260
                    continue
                if ms:
                    p.steps.append({"tool": "hold_keys", "keys": [_key(k) for k in keys], "ms": ms})
                    p.ms += ms
                else:
                    p.steps.append({"tool": "hold_keys", "keys": [_key(k) for k in keys], "ms": 260})
                    p.ms += 260
            elif verb == "wait":
                ms = int(float(bits[1])) if len(bits) > 1 else 100
                p.steps.append({"tool": "wait", "ms": ms})
                p.ms += ms
        except (ValueError, IndexError):
            continue
    return p


def compile_action(prog: Program, tools: dict) -> "Action":
    """Program -> the narrowest tool available in this harness build."""
    usable = [s for s in prog.steps
              if s["tool"] in tools or (s["tool"] == "hold_keys" and "hold_keys" in tools)]
    if not usable:
        return Action("skip")
    if "sequence" in tools and len(usable) >= 1:
        return Action("sequence", {"steps": usable[:200]})
    s = usable[0]
    t = s["tool"]
    if t == "click":
        return Action("click", {"x": s["x"], "y": s["y"]})
    if t == "move":
        return Action("move", {"x": s["x"], "y": s["y"]})
    if t == "drag":
        return Action("drag", {"x1": s["x1"], "y1": s["y1"], "x2": s["x2"], "y2": s["y2"]})
    if t == "press_key":
        return Action("press_key", {"key": s["key"]})
    if t == "hold_keys":
        return Action("hold_keys", {"keys": s["keys"]})
    if t == "key_down":
        return Action("key_down", {"keys": s["keys"]})
    if t == "wait":
        return Action("wait", {"duration_ms": s["ms"]})
    return Action("skip")


# ------------------------------------------------------------------- the model
class ModelClient:
    """OpenAI-compatible client for a local SGLang/vLLM server. Fails soft."""

    def __init__(self, url: str, name: str) -> None:
        if not url.startswith("http"):
            url = "http://" + url
        self.url = url.rstrip("/")
        self.name = name
        self.ok: bool | None = None

    def health(self, timeout: float = 2.0) -> bool:
        try:
            with urllib.request.urlopen(self.url + "/health", timeout=timeout) as r:
                self.ok = r.status == 200
        except Exception:
            try:
                with urllib.request.urlopen(self.url + "/v1/models", timeout=timeout) as r:
                    self.ok = r.status == 200
            except Exception:
                self.ok = False
        return bool(self.ok)

    def chat(self, messages: list[dict], max_tokens: int = 64, stop: list[str] | None = None,
             temperature: float = 0.0, timeout: float = 30.0,
             images: list[bytes] | None = None) -> tuple[str, dict]:
        content: list[dict] | str
        if images:
            content = [{"type": "text", "text": messages[-1]["content"]}]
            for im in images:
                b64 = _b64(im)
                content.append({"type": "image_url",
                                "image_url": {"url": f"data:image/jpeg;base64,{b64}"}})
            msgs = messages[:-1] + [{"role": messages[-1]["role"], "content": content}]
        else:
            msgs = messages
        body = {
            "model": self.name, "messages": msgs, "max_tokens": max_tokens,
            "temperature": temperature, "top_p": 0.95 if temperature > 0 else 1.0,
            "stop": stop or [], "stream": False,
        }
        req = urllib.request.Request(self.url + "/v1/chat/completions",
                                     data=json.dumps(body).encode(),
                                     headers={"Content-Type": "application/json"})
        try:
            with urllib.request.urlopen(req, timeout=timeout) as r:
                d = json.loads(r.read())
            ch = (d.get("choices") or [{}])[0]
            msg = ch.get("message") or {}
            text = msg.get("content") or ""
            if isinstance(text, list):
                text = " ".join(p.get("text", "") for p in text if isinstance(p, dict))
            if not text and msg.get("reasoning_content"):
                text = msg["reasoning_content"]
            return text, d.get("usage") or {}
        except Exception as e:  # noqa: BLE001
            return "", {"error": repr(e)[:200]}


def _b64(b: bytes) -> str:
    import base64
    return base64.b64encode(b).decode()


# ------------------------------------------------------------------- perception
def grid_overlay(frame: Image.Image) -> Image.Image:
    """Faint 0-999 axis grid: the axis-grid grounding scaffold."""
    if not GRID_OVERLAY:
        return frame
    im = frame.convert("RGB").copy()
    d = ImageDraw.Draw(im)
    w, h = im.size
    for i in range(1, 10):
        x = int(w * i / 10)
        y = int(h * i / 10)
        d.line([(x, 0), (x, h)], fill=(255, 0, 255, 40), width=1)
        d.line([(0, y), (w, y)], fill=(255, 0, 255, 40), width=1)
        d.text((x + 2, 2), str(i * 100), fill=(255, 0, 255))
        d.text((2, y + 1), str(i * 100), fill=(255, 0, 255))
    return im


def content_box(frame: Image.Image, tol: int = 20) -> tuple | None:
    """Bounding box of the game area when the page around it is one flat colour."""
    fw, fh = frame.size
    k = 4 if min(fw, fh) >= 400 else 1
    a = np.asarray(frame.reduce(k) if k > 1 else frame, dtype=np.int16)
    h, w, _ = a.shape
    ring = np.concatenate([a[:2].reshape(-1, 3), a[-2:].reshape(-1, 3),
                           a[:, :2].reshape(-1, 3), a[:, -2:].reshape(-1, 3)])
    bg = np.median(ring, axis=0)
    if (np.abs(ring - bg).max(1) > tol).mean() > 0.03:
        return None
    mask = np.abs(a - bg).max(2) > tol
    rows = np.flatnonzero(mask.sum(1) >= 2)
    cols = np.flatnonzero(mask.sum(0) >= 2)
    if rows.size == 0 or cols.size == 0:
        return None
    sx, sy = fw / w, fh / h
    return (cols[0] * sx, rows[0] * sy, (cols[-1] + 1) * sx, (rows[-1] + 1) * sy)


def prepare_image(frame: Image.Image, box: tuple | None, upscale: int = 448) -> Image.Image:
    if box is not None:
        left, top, right, bottom = box
        pad_x = (right - left) * 0.03
        pad_y = (bottom - top) * 0.03
        frame = frame.crop((max(0, int(left - pad_x)), max(0, int(top - pad_y)),
                            min(frame.size[0], int(right + pad_x)),
                            min(frame.size[1], int(bottom + pad_y))))
    w, h = frame.size
    long_side = max(w, h)
    if long_side < upscale:
        f = min(3, max(2, int(upscale / max(1, long_side))))
        frame = frame.resize((w * f, h * f), Image.LANCZOS)
    return frame


# ------------------------------------------------------------------ the agent
SYSTEM_ACT = """You are an expert video-game player controlling a real-time browser game from screenshots. \
The game keeps running while you think, so act decisively and keep inputs going. The score counts in-game \
progress (points, money, levels, distance, ...); doing nothing scores 0.

Commands (0-999 grid over the screenshot; MS = milliseconds):
  click X Y | clicks X Y N | move X Y [MS] | drag X1 Y1 X2 Y2
  tap KEY [N] | hold KEYS [MS] | hold KEYS+Mouse X Y [MS] | wait MS
KEYS are joined with + (hold ArrowRight+Space 400). A hold with no MS keeps going until your next reply.

How to play well:
- Follow the brief, the controls, and the NOTES from your coach.
- If a title/menu/pause/level-complete/game-over screen shows, click its button or press the key it names.
- Click exactly on the centre of buttons and targets.
- If recent inputs caused no visible change, do something different.
- The magenta grid lines are a coordinate aid, not part of the game.
Reply with ONE line of commands and nothing else."""

SYSTEM_PLAN = """You are an expert video-game player and coach for a real-time browser game you have never seen. \
You get screenshots from the last seconds (oldest first, last is NOW), the brief, your previous notes, and a \
log of recent inputs with how much the screen changed after each. Work out how this game is played and how to \
score more, then give the next inputs.

Tactics by genre:
- Clicker/idle/tycoon: click the main resource fast, buy every affordable upgrade, check every tab; never reset.
- Tower defence: build beside the path near its start and bends, upgrade, call the next wave early.
- 2048/merge: alternate Down and Left; a third direction when nothing moves.
- Platformer/runner: move toward the goal, jump gaps and hazards, collect items.
- Shooter/arena: keep firing at the nearest enemy, keep moving, dodge, grab power-ups.
- Racing: hold accelerate, follow the road; top-down racers rotate with Left/Right.
- Puzzle/board: deliberate moves, never repeat a no-op, restart a hopeless level.
- Card/solitaire: aces to foundations, uncover facedown cards, build alternating colours.
- Tutorials: do exactly what the text says; the game waits for it.
- Menus/game over: click Play/Start/Retry or press Enter/Space at once.

Reflect like a coach reviewing a replay: if the score stopped rising or a life was lost, say in LEARNED what \
caused it and how to avoid it.

MODE says who plays between your replies. live: the game moves on its own, or many quick moves beat a few \
careful ones: a fast player repeats your PLAN several times a second. turns: nothing changes until an input is \
made and each move counts: then ONLY your ACT runs, once, exactly as written.

This is one conversation for the whole game: build on what you established.

Reply in exactly this format, one short line each:
SCREEN: what is on screen now
SCORE: the score, money or level shown, or ?
LEARNED: rules and facts established (carry earlier ones forward) and what your last inputs did
PLAN: the best concrete tactic for the next 30 seconds
MODE: live or turns
ACT: one line of commands to run now"""


class Journal:
    """One game's coach conversation: user turns + replies kept for context."""

    def __init__(self) -> None:
        self.turns: list[dict] = []

    def add_user(self, text: str) -> None:
        self.turns.append({"role": "user", "content": text})

    def add_assistant(self, text: str) -> None:
        self.turns.append({"role": "assistant", "content": text})

    def messages(self, system: str) -> list[dict]:
        return [{"role": "system", "content": system}] + self.turns

    def trim(self, keep: int = 10) -> None:
        if len(self.turns) > keep * 2:
            self.turns = self.turns[-(keep * 2):]


class CognitaAgent:
    """The `Agent` class the harness instantiates once and reuses for 32 games."""

    def __init__(self) -> None:
        self.tier0 = Tier0() if Tier0 else None
        self.client = ModelClient(MODEL_URL, MODEL_NAME)
        self.last_elapsed = float("inf")
        self.desc = None
        self.tools: dict = {}
        self._tools_id = None
        self.thought_s = 0.0
        self._new_game()
        self._wait_for_model()
        print("[cognita] ready; model:", self.client.ok)

    # ------------------------------------------------------------------ startup
    def _wait_for_model(self, budget_s: float | None = None) -> None:
        budget_s = float(os.environ.get("A65_MODEL_WAIT_S", budget_s if budget_s is not None else 720))
        t0 = time.time()
        while time.time() - t0 < budget_s:
            if self.client.health(timeout=3.0):
                try:  # warm up so the first game does not pay the prefill cost
                    self.client.chat([{"role": "user", "content": "hi"}], max_tokens=1, timeout=60)
                except Exception:
                    pass
                return
            time.sleep(5.0)

    # ------------------------------------------------------------------- state
    def _new_game(self) -> None:
        if self.tier0:
            self.tier0.reset()
        self.steps = 0
        self.journal = Journal()
        self.notes = ""
        self.log: deque = deque(maxlen=8)
        self.frames: deque = deque(maxlen=6)
        self.prev_small = None
        self.frozen = 0
        self.noop: dict[str, set[str]] = {}
        self.unstick_i = 0
        self.plan_t = None
        self.pending_plan = None
        self.run_entry = None
        self.next_entry = None
        self.lat_est = 0.4
        self.mode = ""
        self.mode_live = True
        self.tier0_until = 0.0
        self.ctl_src = None
        self.ctl_ns = None
        self.ctl_until = 0.0
        self.ctl_err = 0
        self.seq_refusals = 0
        self.use_sequence = True
        self.score_seen: deque = deque(maxlen=6)
        self.box = None
        self.turn_ops = None
        self.turn_until = 0.0
        self.best = 0.0

    # -------------------------------------------------------------- harness API
    def step(self, obs, tools) -> "Action":
        t0 = time.time()
        try:
            action, pad = self._step(obs, tools)
        except Exception as e:  # noqa: BLE001
            print("[cognita] step error:", repr(e)[:300])
            action, pad = Action("skip"), 0.0
        self.thought_s = time.time() - t0
        if pad > self.thought_s:
            time.sleep(pad - self.thought_s)
        return action

    # ------------------------------------------------------------------- core
    def _step(self, obs, tools) -> tuple["Action", float]:
        el = float(getattr(obs, "elapsed_s", 0.0) or 0.0)
        info = getattr(obs, "info", None) or {}
        desc = str(info.get("description", ""))
        controls = str(info.get("controls", ""))
        receipt = getattr(obs, "last_action", None) or {}
        dropped = receipt.get("dropped") or []
        restarted = any(d.get("code") in ("reload", "relaunch") for d in dropped if isinstance(d, dict))

        if restarted or el < self.last_elapsed - 0.5 or (self.desc is not None and desc != self.desc):
            self._new_game()
            if self.tier0:
                frame0 = Image.open(io.BytesIO(obs.image)).convert("RGB")
                self.tier0.probe(frame0, controls, el)
        self.desc = desc
        self.last_elapsed = el
        if id(tools) != self._tools_id:
            self.tools = {getattr(t, "name", str(t)): t for t in tools}
            self._tools_id = id(tools)

        frame = Image.open(io.BytesIO(obs.image)).convert("RGB")
        W = int(info.get("width") or frame.size[0])
        H = int(info.get("height") or frame.size[1])
        small = to_small(frame)
        delta = 1.0 if self.prev_small is None else float(np.abs(small - self.prev_small).mean() / 255.0)
        if self.run_entry is not None and self.prev_small is not None:
            self.run_entry["change"] = max(self.run_entry.get("change") or 0.0, delta)
        ran = self.run_entry
        if self.next_entry is not None:
            self.run_entry, self.next_entry = self.next_entry, None
            self.lat_est = _clamp(0.7 * self.lat_est + 0.3 * (el - self.run_entry["t"]), 0.2, 1.5)
        self.prev_small = small
        if not hasattr(self, "deltas"):
            self.deltas = deque(maxlen=25)
        self.deltas.append(delta)
        _ref = max(self.deltas) if self.deltas else 0.0
        _quiet = delta < max(1.5e-6, _ref * 0.05)
        self.frozen = self.frozen + 1 if (_quiet and len(self.deltas) > 6) else 0
        self.steps += 1
        self.frames.append((el, obs.image))
        skey = screen_key(small)

        refused = bool(receipt.get("dropped"))
        if refused and ran and ran.get("tool") == "sequence":
            self.seq_refusals += 1
            if self.seq_refusals >= 3:
                self.use_sequence = False
        elif ran and ran.get("tool") == "sequence":
            self.seq_refusals = 0

        self._update_box(frame)

        # ---- Tier 1: a coach-written controller is playing
        if self.ctl_ns is not None:
            cmd = self._run_controller(frame, el)
            if cmd is not None:
                return self._send(cmd, el, source="ctl", pad=0.0)

        # ---- Tier 0: scripted controllers (only until the model proves itself)
        if self.tier0 is not None and self.tier0.controller is not None:
            cmd, why = self.tier0.step(frame, el)
            if why == "unstick":
                return self._send(cmd, el, source="unstick", pad=0.0)
            if why == "tier0" and cmd:
                # keep tier-0 in charge while the model is cold or the game is time-critical
                if not self.client.ok or self.steps < 12:
                    return self._send(cmd, el, source="tier0", pad=0.0)

        # ---- model not ready: deterministic probes
        if not self.client.ok:
            self.client.health(timeout=1.0)
            if not self.client.ok:
                cmd = _UNSTICK[self.unstick_i % len(_UNSTICK)]
                self.unstick_i += 1
                return self._send(cmd, el, source="cold-unstick", pad=0.0)

        # ---- frozen: probe
        if self.frozen >= UNSTICK_AFTER:
            cmd = _UNSTICK[self.unstick_i % len(_UNSTICK)]
            self.unstick_i += 1
            self.frozen = 0
            return self._send(cmd, el, source="unstick", pad=0.0)

        # ---- Tier 3: ask the coach for a plan (background-free, bounded)
        since = None if self.plan_t is None else el - self.plan_t
        period = CTL_PLAN_EVERY_S if self.ctl_ns is not None else PLAN_EVERY_S
        need_plan = (since is None or since >= period
                     or (self.frozen >= 3 and (since or 0) >= PLAN_MIN_GAP_S)
                     or (delta > 0.08 and (since or 0) >= PLAN_MIN_GAP_S))
        if need_plan:
            self.plan_t = el
            plan = self._ask_coach(obs, frame, desc, controls, el, skey)
            if plan is not None:
                self.notes = plan["notes"]
                if plan.get("mode"):
                    self.mode = plan["mode"]
                    self.mode_live = plan["mode"] != "turns"
                self._maybe_install_controller(plan.get("code"), el)
                if plan.get("act"):
                    self.turn_ops = plan["act"] if not self.mode_live else None
                    if self.turn_ops:
                        self.turn_until = el + 3.0
                        return self._send(plan["act"], el, source="coach-act", pad=PLAN_SECONDS)

        # ---- turns mode: chain the coach's move, do not let the actor interfere
        if not self.mode_live and self.turn_ops and el < self.turn_until:
            return self._send(self.turn_ops, el, source="turn", pad=0.0)

        # ---- Tier 2: the stateless actor
        act = self._ask_actor(obs, frame, desc, controls, el, skey)
        if act:
            return self._send(act, el, source="actor", pad=ACT_SECONDS)
        return Action("skip"), 0.0

    # ------------------------------------------------------------------ helpers
    def _update_box(self, frame: Image.Image) -> None:
        if self.steps % 25 == 1 or self.box is None:
            self.box = content_box(frame)

    def _send(self, cmd: str, el: float, source: str, pad: float) -> tuple["Action", float]:
        prog = parse_program(cmd)
        if prog.empty:
            return Action("skip"), pad
        key = f"{source}:{cmd}"
        if self.noop.get(_screen_hash(self), set()) and cmd in self.noop[_screen_hash(self)]:
            # known no-op here: perturb deterministically instead of wasting the reply
            cmd = _UNSTICK[self.unstick_i % len(_UNSTICK)]
            self.unstick_i += 1
            prog = parse_program(cmd)
            if prog.empty:
                return Action("skip"), pad
        action = compile_action(prog, self.tools) if self.use_sequence else compile_action(prog, {})
        self.last_action = cmd
        self.next_entry = {"t": el, "cmd": cmd, "change": None, "commit": min(1.5, prog.ms / 1000.0),
                           "tool": getattr(action, "tool", "")}
        self.log.append({"t": round(el, 2), "cmd": cmd, "source": source})
        return action, pad

    def _frame_for_model(self, frame: Image.Image) -> bytes:
        im = prepare_image(frame, self.box)
        im = grid_overlay(im)
        im = im.resize((im.size[0] // 2 * 2, im.size[1] // 2 * 2))
        buf = io.BytesIO()
        im.save(buf, format="JPEG", quality=78)
        return buf.getvalue()

    def _situation(self, desc: str, controls: str, el: float, skey: str) -> str:
        log = " | ".join(f"{e['t']:.1f}s {e['cmd']} (delta {e.get('change')})" for e in self.log)
        notes = self.notes or "(none yet)"
        return (f"BRIEF: {desc[:700]}\nCONTROLS: {controls[:400]}\n"
                f"GAME TIME: {el:.1f}s  SCREEN KEY: {skey}\n"
                f"COACH NOTES:\n{notes[:1600]}\nRECENT INPUTS: {log or '(none)'}")

    def _ask_coach(self, obs, frame, desc, controls, el, skey) -> dict | None:
        imgs = [b for _, b in list(self.frames)[-3:]]
        if not imgs and getattr(obs, "image", None):
            imgs = [obs.image]
        user = ("The screenshots are the last seconds of play, oldest first, the last one is NOW "
                "(a magenta 0-999 grid marks the coordinates).\n" + self._situation(desc, controls, el, skey))
        if self.journal.turns:
            self.journal.add_user(user)
        else:
            self.journal.add_user(user)
        text, usage = self.client.chat(self.journal.messages(SYSTEM_PLAN),
                                       max_tokens=THINK_MAX_TOKENS,
                                       timeout=45.0, images=imgs)
        if not text.strip():
            self.journal.turns.pop() if self.journal.turns else None
            return None
        self.journal.add_assistant(text)
        self.journal.trim()
        plan = _parse_coach(text)
        plan["raw"] = text
        return plan

    def _ask_actor(self, obs, frame, desc, controls, el, skey) -> str:
        img = self._frame_for_model(frame)
        user = self._situation(desc, controls, el, skey)
        text, _ = self.client.chat([{"role": "system", "content": SYSTEM_ACT},
                                    {"role": "user", "content": user}],
                                   max_tokens=ACTOR_MAX_TOKENS, stop=["\n"], timeout=12.0,
                                   images=[img])
        line = (text or "").strip().split("\n")[0]
        line = re.sub(r"^```.*?```$", "", line).strip()
        return line if re.search(r"(click|tap|hold|move|drag|wait|clicks)", line) else ""

    # ------------------------------------------------------------- controllers
    def _maybe_install_controller(self, code: str | None, el: float) -> None:
        if not code:
            return
        if code.strip().lower() in ("none", "stop"):
            self.ctl_ns, self.ctl_src = None, None
            return
        if code.strip().lower() == "keep":
            self.ctl_until = el + CTL_MAX_S
            return
        if len(code) > 3000:
            return
        ns: dict = {}
        try:
            exec(compile(code, "<control>", "exec"), {"np": np, "math": math, "Image": Image}, ns)
            if "control" not in ns:
                return
        except Exception:
            return
        self.ctl_ns, self.ctl_src, self.ctl_until, self.ctl_err = ns, code, el + CTL_MAX_S, 0

    def _run_controller(self, frame: Image.Image, el: float) -> str | None:
        if self.ctl_ns is None:
            return None
        if el > self.ctl_until:
            self.ctl_ns = None
            return None
        try:
            s = _CtlView(frame, self.box, self)
            n0 = time.time()
            out = self.ctl_ns["control"](s)
            if time.time() - n0 > 0.12:
                raise TimeoutError("slow controller")
            self.ctl_err = 0
            if not isinstance(out, str):
                return None
            if out.strip().upper() == "DONE":
                self.ctl_ns = None
                return None
            return out.strip()
        except Exception:
            self.ctl_err += 1
            if self.ctl_err >= 3:
                self.ctl_ns = None
            return None


class _CtlView:
    """The `s` object handed to a coach-written controller."""

    def __init__(self, frame: Image.Image, box: tuple | None, agent: CognitaAgent) -> None:
        self.frame = frame
        self.box = box
        self.agent = agent
        self.mem: dict = agent.ctl_ns.setdefault("__mem__", {}) if agent.ctl_ns else {}
        self.t = float(getattr(agent, "last_elapsed", 0.0))

    def find(self, rgb, tol: int = 30):
        from cognita_tier0 import blobs_of

        class B:
            def __init__(self, d):
                self.x, self.y = int(d["x"] * 999), int(d["y"] * 999)
                self.w, self.h, self.n, self.rgb = d["w"], d["h"], d["n"], d["rgb"]
                self.static = False

        return [B(d) for d in blobs_of(self.frame, tuple(rgb), tol=tol)]

    def me(self):
        return self.mem.get("me")

    def moving(self):
        return []

    def nearest(self, blobs, x, y):
        if not blobs:
            return None
        return min(blobs, key=lambda b: (b.x - x) ** 2 + (b.y - y) ** 2)

    def dist(self, a, b):
        ax, ay = (a.x, a.y) if hasattr(a, "x") else a
        bx, by = (b.x, b.y) if hasattr(b, "x") else b
        return math.hypot(ax - bx, ay - by)

    def lead(self, blob, dt: float = 0.2):
        return blob

    def send(self, line: str) -> str:
        return line


_UNSTICK = (
    "click 500 500", "tap Enter", "tap Space", "click 500 620", "click 500 760",
    "tap ArrowDown; tap Enter", "click 500 380", "hold ArrowRight 600; tap ArrowUp",
    "click 500 880", "click 320 500", "clicks 500 500 6", "tap Escape",
)


def _clamp(v: float, lo: float, hi: float) -> float:
    return max(lo, min(hi, v))


def _screen_hash(agent: CognitaAgent) -> str:
    return str(getattr(agent, "_skey", ""))


def _parse_coach(text: str) -> dict:
    out = {"screen": "", "score": "", "learned": "", "plan": "", "mode": "", "act": "", "code": None}
    code = None
    m = re.search(r"CODE:\s*(.*?)(?:\n```python(.*?)```|\Z)", text, re.S | re.I)
    if m:
        head = (m.group(1) or "").strip()
        body = m.group(2)
        code = body if body else head
    for line in text.splitlines():
        mm = re.match(r"\s*(SCREEN|SCORE|LEARNED|PLAN|MODE|ACT)\s*:\s*(.*)", line, re.I)
        if not mm:
            continue
        k, v = mm.group(1).lower(), mm.group(2).strip()
        if k in out:
            out[k] = v
    notes = []
    if out["screen"]:
        notes.append("SCREEN: " + out["screen"][:400])
    if out["score"]:
        notes.append("SCORE: " + out["score"][:120])
    if out["learned"]:
        notes.append("LEARNED: " + out["learned"][:700])
    if out["plan"]:
        notes.append("PLAN: " + out["plan"][:700])
    out["notes"] = "\n".join(notes)
    out["code"] = code
    out["act"] = out["act"][:300]
    out["mode"] = out["mode"].lower() if out["mode"].lower() in ("live", "turns") else ""
    return out


# the harness looks for a class named Agent
Agent = CognitaAgent
