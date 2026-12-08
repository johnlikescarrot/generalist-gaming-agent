"""Generalist gaming agent: exploration-first bandit policy over generic macros.

Why this design
---------------
The competition rewards *progress per game* on 32 unseen browser games with a
200 ms decision grid, a 90 s per-decision budget and 15 minutes of startup. A
large vision-language model is the obvious choice but costs startup time per
game and can stall past the decision budget; it also cannot learn the specific
game faster than a few seconds of interaction.

This agent instead treats the harness itself as the teacher:

* **Self-supervised reward.** After every reply the harness shows the resulting
  frame. Coarse 10x10 luminance deltas give a dense reward ("did my input change
  the world?") that separates productive inputs from dead ones within seconds.
* **UCB1 bandit over generic macros** (`hold_keys`, timed `sequence`, `click`,
  `drag`, `scroll`, `wait`), pruned by the controls brief. Every game gets its
  own bandit, so nothing learned in game 1 leaks into game 7.
* **Commitment.** Inputs keep running until the next reply replaces them, so a
  timed hold/sequence is followed by `skip` replies so it can finish playing
  out (the "let timed programs finish" lesson from public write-ups).
* **Unstick ladder.** Static screens (menus, intros, level-complete overlays)
  are detected by the same delta tracker and resolved by escalating
  click/Enter/Space/arrow/scroll probes.
* **Saliency clicks.** For pointer games, the click target is the highest
  local-contrast cell not recently clicked, which finds buttons and puzzle
  pieces without any model.
* **Self-repair.** Tool parameters are derived from the advertised JSON
  schemas when present, refusals (reported in `obs.last_action`) demote the
  offending macro, and every code path is wrapped so an unexpected harness
  revision degrades to `skip` rather than ending the game.
"""

from __future__ import annotations

import io
import math
import random
import re

try:  # Pillow ships with the competition image; keep a fallback anyway.
    from PIL import Image
except Exception:  # pragma: no cover
    Image = None

try:
    from gga.protocol import Action, Observation, ToolSpec  # noqa: F401
except Exception:  # pragma: no cover - unit tests import this module bare
    Action = None  # type: ignore
    Observation = None  # type: ignore
    ToolSpec = None  # type: ignore


NAMED_HINTS = ["ArrowLeft", "ArrowRight", "ArrowUp", "ArrowDown", "Space", "Enter",
               "Escape", "Shift", "Control", "Tab", "Backspace"]

CONTROL_PATTERNS = [
    (r"arrow\s*keys?|\barrows\b|←|→|↑|↓", ["ArrowLeft", "ArrowRight", "ArrowUp", "ArrowDown"]),
    (r"\bwasd\b", ["w", "a", "s", "d"]),
    (r"\bspace(?:bar)?\b|\bjump\b", ["Space"]),
    (r"\benter\b|\bselect\b|\bstart\b|\bconfirm\b", ["Enter"]),
    (r"\bescape\b|\besc\b|\bpause\b", ["Escape"]),
    (r"\bshift\b", ["Shift"]),
    (r"\bctrl\b|\bcontrol\b", ["Control"]),
]

POINTER_PATTERNS = r"\bmouse\b|\bclick\b|\bdrag\b|\bscroll\b|\bcursor\b|\bpointer\b|\btap\b"


def _get(obj, name, default=None):
    """Attribute or mapping access that never raises."""
    try:
        if obj is None:
            return default
        if isinstance(obj, dict):
            return obj.get(name, default)
        return getattr(obj, name, default)
    except Exception:
        return default


class FrameTracker:
    """Dependency-free frame differencing and saliency on a coarse grid."""

    def __init__(self, grid: int = 10, size: int = 80):
        self.grid = grid
        self.size = size
        self.prev = None
        self.cells = None            # last downsampled grid, for saliency
        self.clicked = set()         # saliency cells already clicked this game

    def analyse(self, image_bytes):
        """Return a grid x grid luminance list, or None."""
        if not image_bytes:
            return None
        try:
            if Image is None:
                return None
            img = Image.open(io.BytesIO(image_bytes)).convert("L")
            img = img.resize((self.size, self.size))
            px = img.load()
            step = self.size // self.grid
            cells = []
            for gy in range(self.grid):
                row = gy * step
                for gx in range(self.grid):
                    col = gx * step
                    total, count = 0, 0
                    for y in range(row, row + step, 2):
                        for x in range(col, col + step, 2):
                            total += px[x, y]
                            count += 1
                    cells.append(total / max(1, count))
            return cells
        except Exception:
            return None

    def update(self, image_bytes):
        """Return (changed_fraction, mean_abs_delta) versus the previous frame."""
        cells = self.analyse(image_bytes)
        self.cells = cells
        if cells is None:
            return (0.0, 0.0) if self.prev is not None else (1.0, 0.0)
        if self.prev is None or len(self.prev) != len(cells):
            self.prev = cells
            return 1.0, 0.0
        diffs = [abs(a - b) for a, b in zip(cells, self.prev)]
        self.prev = cells
        return sum(1 for d in diffs if d > 6) / len(diffs), sum(diffs) / len(diffs)

    def saliency_point(self):
        """Normalized (x, y) of the most visually interesting unclicked cell."""
        if not self.cells:
            return None
        g = self.grid
        best, best_score = None, -1.0
        for gy in range(1, g - 1):
            for gx in range(1, g - 1):
                i = gy * g + gx
                centre = self.cells[i]
                neigh = (self.cells[i - 1] + self.cells[i + 1] +
                         self.cells[i - g] + self.cells[i + g]) / 4.0
                score = abs(centre - neigh)
                if (gx, gy) in self.clicked:
                    score *= 0.15
                if score > best_score:
                    best, best_score = (gx, gy), score
        if best is None:
            return None
        return ((best[0] + 0.5) / g, (best[1] + 0.5) / g)


class Macro:
    """A reusable action template scored by the bandit."""

    __slots__ = ("name", "kind", "keys", "point", "drag", "duration_ms", "n", "r", "value")

    def __init__(self, name, kind, keys=(), point=None, drag=None, duration_ms=400):
        self.name = name
        self.kind = kind
        self.keys = tuple(keys)
        self.point = point
        self.drag = drag
        self.duration_ms = duration_ms
        self.n = 0
        self.r = 0.0
        self.value = 0.0

    @property
    def committed(self):
        return self.kind in ("hold", "sequence", "wait", "scroll")

    def ucb(self, total):
        if self.n == 0:
            return 1e9
        return self.r / self.n + 0.45 * math.sqrt(math.log(max(2, total)) / self.n)


class Agent:
    # ---- tuning -----------------------------------------------------------
    STUCK_FRAMES = 3          # consecutive static frames before unstick probes
    MAX_REPEAT = 2            # same macro this many times in a row => rotate
    EXPLORE_FRACTION = 0.6    # share of the game clock spent exploring
    REFUSAL_PENALTY = 2.5     # reward subtracted when the harness refuses a macro
    HOLD_MS = 700             # nominal hold length; committed via `skip` replies
    SKIP_BUDGET = 2           # extra `skip` replies that let a program finish

    def __init__(self):
        self.rng = random.Random(20261208)
        self.tracker = FrameTracker()
        self.schemas = {}
        self.reset()

    # ------------------------------------------------------------------ state
    def reset(self):
        self.tracker = FrameTracker()
        self.macros = {}
        self.macro_list = []
        self.total = 0
        self.obs_count = 0
        self.static_run = 0
        self.last_macro = None
        self.repeat = 0
        self.skip_left = 0
        self.width = 640
        self.height = 480
        self.game_index = 0
        self.best_macro = None
        self.best_value = -1.0
        self._last_elapsed = 0.0
        self.refused_macros = set()
        self.pointer_game = False

    # -------------------------------------------------------- control brief
    def parse_controls(self, text):
        text = text or ""
        keys = []
        for pattern, found in CONTROL_PATTERNS:
            if re.search(pattern, text, flags=re.IGNORECASE):
                keys.extend(found)
        for hint in NAMED_HINTS:
            if re.search(rf"\b{re.escape(hint)}\b", text, flags=re.IGNORECASE):
                keys.append(hint)
        seen, ordered = set(), []
        for key in keys:
            if key.lower() not in seen:
                seen.add(key.lower())
                ordered.append(key)
        self.pointer_game = bool(re.search(POINTER_PATTERNS, text, flags=re.IGNORECASE))
        return ordered

    # ------------------------------------------------------------- schemas
    def learn_schemas(self, tools):
        """Map tool name -> set of parameter names, from advertised schemas."""
        learned = {}
        for tool in tools or []:
            name = _get(tool, "name") or _get(tool, "tool")
            if not isinstance(name, str):
                continue
            schema = None
            for attr in ("parameters", "schema", "input_schema", "json_schema", "params"):
                candidate = _get(tool, attr)
                if isinstance(candidate, dict):
                    schema = candidate
                    break
            if schema is None:
                continue
            props = schema.get("properties") or schema.get("params") or {}
            if isinstance(props, dict) and props:
                learned[name] = set(props)
        if learned:
            self.schemas = learned
        return self.schemas

    def param(self, tool, options):
        """Pick the advertised parameter name for a semantic slot."""
        props = self.schemas.get(tool)
        if props:
            for option in options:
                if option in props:
                    return option
        return options[0]

    # ------------------------------------------------------------- macro set
    def build_macros(self, keys):
        """Create the macro library for a fresh game, pruned by the brief."""
        keys = keys or ["ArrowLeft", "ArrowRight", "ArrowUp", "ArrowDown"]
        movement = [k for k in keys if k.lower() in
                    {"arrowleft", "arrowright", "arrowup", "arrowdown", "w", "a", "s", "d"}]
        action_keys = [k for k in keys if k not in movement] or ["Space", "Enter"]
        macros = []

        for key in movement[:6]:
            macros.append(Macro(f"hold:{key}", "hold", keys=(key,), duration_ms=self.HOLD_MS))
        for key in (action_keys + movement)[:8]:
            macros.append(Macro(f"tap:{key}", "press", keys=(key,)))
        if len(movement) >= 2:
            horizontal = [k for k in movement if k.lower() in {"arrowleft", "arrowright", "a", "d"}]
            vertical = [k for k in movement if k.lower() in {"arrowup", "arrowdown", "w", "s"}]
            if horizontal and vertical:
                macros.append(Macro(f"hold:{vertical[0]}+{horizontal[0]}", "hold",
                                    keys=(vertical[0], horizontal[0]), duration_ms=self.HOLD_MS))
            if len(horizontal) >= 2:
                macros.append(Macro(f"seq:{horizontal[0]}/{horizontal[1]}", "sequence",
                                    keys=(horizontal[0], horizontal[1]), duration_ms=450))
        if self.pointer_game or not movement:
            macros.append(Macro("click:salient", "salient", point=(0.5, 0.5)))
            macros.append(Macro("click:center", "click", point=(0.5, 0.5)))
            for name, (fx, fy) in {"up": (0.5, 0.25), "down": (0.5, 0.72), "left": (0.25, 0.5),
                                   "right": (0.75, 0.5), "ul": (0.3, 0.3), "dl": (0.3, 0.7),
                                   "ur": (0.7, 0.3), "dr": (0.7, 0.7)}.items():
                macros.append(Macro(f"click:{name}", "click", point=(fx, fy)))
            macros.append(Macro("drag:h", "drag", point=(0.3, 0.5), drag=(0.7, 0.5)))
            macros.append(Macro("drag:v", "drag", point=(0.5, 0.3), drag=(0.5, 0.7)))
            macros.append(Macro("scroll:down", "scroll", point=(0.5, 0.5), duration_ms=700))
            macros.append(Macro("scroll:up", "scroll", point=(0.5, 0.5), duration_ms=-700))
        macros.append(Macro("wait:400", "wait", duration_ms=400))
        self.macro_list = macros
        self.macros = {m.name: m for m in macros}
        return macros

    # ------------------------------------------------------------- rendering
    def tool_names(self, tools):
        names = set()
        for tool in tools or []:
            name = _get(tool, "name") or _get(tool, "tool")
            if isinstance(name, str):
                names.add(name)
        return names

    def point_for(self, frac):
        x = int(round(max(1, min(self.width - 2, frac[0] * self.width))))
        y = int(round(max(1, min(self.height - 2, frac[1] * self.height))))
        return x, y

    def _action(self, tool, params):
        if Action is not None:
            try:
                return Action(tool=tool, params=params)
            except TypeError:
                return Action(tool, params)
        return type("Action", (), {"tool": tool, "params": params})()

    def render(self, macro, tools):
        """Turn a macro into a harness Action honouring the advertised tools."""
        names = self.tool_names(tools) or {"click", "move", "drag", "scroll", "press_key",
                                           "hold_keys", "key_down", "key_up", "wait",
                                           "sequence", "skip"}

        def has(tool):
            return tool in names

        kind = macro.kind
        if kind == "hold" and has("hold_keys"):
            keys = [self.param("hold_keys", ["keys", "key"] + ([] if len(macro.keys) > 1 else []))]
            params = {keys[0]: list(macro.keys)}
            params[self.param("hold_keys", ["duration_ms", "duration", "ms"])] = macro.duration_ms
            return self._action("hold_keys", params)
        if kind == "sequence" and has("sequence"):
            steps = []
            for key in macro.keys:
                steps.append({"tool": "hold_keys",
                              "params": {"keys": [key], "duration_ms": macro.duration_ms}})
            key_name = self.param("sequence", ["steps", "actions", "program", "items"])
            return self._action("sequence", {key_name: steps})
        if kind == "salient" and has("click"):
            point = self.tracker.saliency_point() or macro.point
            x, y = self.point_for(point)
            if self.tracker.cells:
                g = self.tracker.grid
                self.tracker.clicked.add((min(g - 1, int(point[0] * g)),
                                          min(g - 1, int(point[1] * g))))
            return self._action("click", {self.param("click", ["x"]): x,
                                          self.param("click", ["y"]): y})
        if kind == "click" and has("click"):
            x, y = self.point_for(macro.point)
            return self._action("click", {self.param("click", ["x"]): x,
                                          self.param("click", ["y"]): y})
        if kind == "drag" and has("drag"):
            x1, y1 = self.point_for(macro.point)
            x2, y2 = self.point_for(macro.drag)
            p = self.param
            return self._action("drag", {p("drag", ["x"]): x1, p("drag", ["y"]): y1,
                                         p("drag", ["x2", "to_x", "end_x"]): x2,
                                         p("drag", ["y2", "to_y", "end_y"]): y2})
        if kind == "scroll" and has("scroll"):
            x, y = self.point_for(macro.point)
            p = self.param
            return self._action("scroll", {p("scroll", ["x"]): x, p("scroll", ["y"]): y,
                                           p("scroll", ["dy", "delta_y", "amount", "delta"]):
                                           macro.duration_ms})
        if kind == "wait" and has("wait"):
            name = self.param("wait", ["duration_ms", "duration", "ms"])
            return self._action("wait", {name: abs(macro.duration_ms)})
        if macro.keys and has("press_key"):
            p = self.param("press_key", ["key", "keys"])
            value = [macro.keys[0]] if p == "keys" else macro.keys[0]
            return self._action("press_key", {p: value})
        if macro.keys and has("key_down"):
            return self._action("key_down", {self.param("key_down", ["key", "keys"]):
                                             macro.keys[0]})
        return self.skip()

    def skip(self):
        return self._action("skip", {})

    # ------------------------------------------------------------- selection
    def choose(self, elapsed_s, remaining_s):
        explore = True
        if remaining_s:
            explore = elapsed_s < remaining_s * self.EXPLORE_FRACTION
        pool = [m for m in self.macro_list if m.name != self.last_macro] or list(self.macro_list)
        untried = [m for m in pool if m.n == 0]
        if untried and (explore or self.total < len(self.macro_list) * 2):
            return self.rng.choice(untried)
        if not explore and self.best_macro and self.best_macro not in self.refused_macros:
            return self.macros.get(self.best_macro, pool[0])
        return max(pool, key=lambda m: m.ucb(self.total))

    def update_stats(self, macro, reward):
        if macro is None:
            return
        macro.n += 1
        macro.r += reward
        self.total += 1
        macro.value = macro.r / macro.n
        if macro.value > self.best_value and macro.n >= 2 and macro.name not in self.refused_macros:
            self.best_value, self.best_macro = macro.value, macro.name

    # ------------------------------------------------------------------ step
    def step(self, obs, tools):
        try:
            return self._step(obs, tools)
        except Exception:
            try:
                return self.skip()
            except Exception:
                return None

    def _step(self, obs, tools):
        info = _get(obs, "info", {}) or {}
        elapsed = float(_get(obs, "elapsed_s", 0.0) or 0.0)
        remaining = _get(obs, "remaining_s", None) or _get(info, "remaining_s", None)
        try:
            remaining = float(remaining) if remaining is not None else None
        except Exception:
            remaining = None
        self.width = int(_get(info, "width", self.width) or self.width)
        self.height = int(_get(info, "height", self.height) or self.height)

        # A new game starts when `elapsed_s` drops back near zero.
        if self.obs_count and elapsed < self._last_elapsed - 1e-6:
            self.reset()
            self.game_index += 1
        self._last_elapsed = elapsed
        self.obs_count += 1

        if not self.macro_list:
            self.learn_schemas(tools)
            brief = f"{_get(info, 'controls', '') or ''} {_get(info, 'description', '') or ''}"
            self.build_macros(self.parse_controls(brief))

        # ---- credit the macro that produced the current frame.
        changed, delta = self.tracker.update(_get(obs, "image", None))
        if self.last_macro:
            reward = changed + min(1.0, delta / 24.0) * 0.5
            if changed < 0.01:
                reward -= 0.05
            self.update_stats(self.macros.get(self.last_macro), reward)

        # ---- a refusal is strong evidence the macro is unusable.
        last = _get(obs, "last_action", None)
        refused = (_get(last, "refused", None) or _get(last, "error", None)
                   or _get(last, "reason", None) or _get(last, "message", None))
        if refused and self.last_macro:
            self.update_stats(self.macros.get(self.last_macro), -self.REFUSAL_PENALTY)
            self.refused_macros.add(self.last_macro)
            self.skip_left = 0

        self.static_run = self.static_run + 1 if changed < 0.005 else 0

        # ---- let a committed program play out instead of cutting it short.
        if self.skip_left > 0:
            self.skip_left -= 1
            return self.skip()

        # ---- unstick ladder for menus, intros and level-complete overlays.
        if self.static_run >= self.STUCK_FRAMES:
            ladder = ["click:center", "tap:Enter", "tap:Space", "tap:ArrowRight",
                      "click:down", "scroll:down", "click:salient", "tap:Escape"]
            step = self.static_run // self.STUCK_FRAMES - 1
            macro = self.macros.get(ladder[min(len(ladder) - 1, step)])
            if macro is None:
                macro = self.macro_list[step % len(self.macro_list)]
            self.last_macro = macro.name
            return self.render(macro, tools)

        macro = self.choose(elapsed, remaining)
        if macro.name == self.last_macro:
            self.repeat += 1
            if self.repeat > self.MAX_REPEAT:
                alternatives = [m for m in self.macro_list if m.name != macro.name]
                if alternatives:
                    macro = self.rng.choice(alternatives)
                self.repeat = 0
        else:
            self.repeat = 0
        self.last_macro = macro.name
        if macro.committed:
            self.skip_left = self.SKIP_BUDGET
        return self.render(macro, tools)


if __name__ == "__main__":  # pragma: no cover - manual smoke test
    class _Obs:
        info = {"width": 640, "height": 480, "description": "Collect coins.",
                "controls": "Arrow keys to move, Space to jump, click to select"}
        elapsed_s = 0.0
        remaining_s = 600.0
        image = None
        last_action = None

    agent, act = Agent(), None
    act = agent.step(_Obs(), [{"name": n} for n in ("click", "press_key", "hold_keys", "skip")])
    print(agent.parse_controls(_Obs.info["controls"]), act)
