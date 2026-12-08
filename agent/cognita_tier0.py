"""A65 Cognita — Tier-0 scripted perception + controllers for GGA.

This module is deliberately model-free: it decides and acts from pixels alone.
It is the first thing `Agent.step` consults, so an unseen game starts playing
immediately instead of waiting 20-60 s for an LLM to figure out the genre.

Everything here is pure numpy/PIL and deterministic (the competition rewards
run-to-run reproducibility: same actions at the same game times = same score).
"""
from __future__ import annotations

import hashlib
import math
from collections import deque

import numpy as np
from PIL import Image

# --------------------------------------------------------------------------- grids
# The competition's action space is a 0-999 grid over the viewport.
G = 1000.0


def g(x: float, y: float) -> tuple[int, int]:
    """Clamp a normalised (0..1) position to the 0-999 action grid."""
    return (int(round(max(0.0, min(1.0, x)) * 999)),
            int(round(max(0.0, min(1.0, y)) * 999)))


# --------------------------------------------------------------- image utilities
def to_small(frame: Image.Image, side: int = 96) -> np.ndarray:
    """Small grayscale thumbnail (fast frame-diff / screen hashing)."""
    im = frame.convert("L")
    w, h = im.size
    s = min(w, h)
    im = im.crop(((w - s) // 2, (h - s) // 2, (w + s) // 2, (h + s) // 2)).resize((side, side))
    return np.asarray(im, dtype=np.int16)


def frame_delta(a: np.ndarray | None, b: np.ndarray) -> float:
    if a is None:
        return 1.0
    return float(np.abs(a - b).mean() / 255.0)


def screen_key(small: np.ndarray, cells: int = 8) -> str:
    """Coarse perceptual hash: which of an 8x8 grid of cells are 'bright'."""
    h = small.shape[0]
    step = max(1, h // cells)
    blocks = small[:cells * step, :cells * step].reshape(cells, step, cells, step).mean(axis=(1, 3))
    thr = float(np.median(blocks))
    bits = (blocks > thr).astype(np.uint8).flatten()
    return hashlib.blake2b(bits.tobytes(), digest_size=8).hexdigest()


def colour_stats(frame: Image.Image, n: int = 6) -> list[tuple[tuple[int, int, int], float]]:
    """Dominant colours (k-means-free: quantise to 32 levels) with their share."""
    im = frame.convert("RGB").resize((64, 64))
    a = np.asarray(im, dtype=np.int16) // 32
    flat = a.reshape(-1, 3)
    keys, counts = np.unique(flat, axis=0, return_counts=True)
    order = np.argsort(-counts)[:n]
    total = float(len(flat))
    return [((int(keys[i][0]) * 32 + 16, int(keys[i][1]) * 32 + 16, int(keys[i][2]) * 32 + 16),
             float(counts[i]) / total) for i in order]


def _saturated(frame: Image.Image, n: int = 3) -> list[tuple[int, int, int]]:
    """A few vivid colours present in the frame (balls, enemies, pickups)."""
    a = np.asarray(frame.convert("RGB").resize((64, 64)), dtype=np.int16)
    mx = a.max(axis=2)
    mn = a.min(axis=2)
    sat = (mx - mn)
    mask = sat > 70
    if mask.sum() < 6:
        return []
    flat = a[mask]
    # crude 3-way split by dominant channel
    out: list[tuple[int, int, int]] = []
    for ch in range(3):
        sel = flat[np.argmax(flat, axis=1) == ch]
        if len(sel) >= 6:
            out.append((int(sel[:, 0].mean()), int(sel[:, 1].mean()), int(sel[:, 2].mean())))
    return out[:n]


def _content(frame: Image.Image, side: int = 128) -> np.ndarray:
    """RGB view of the WHOLE frame, long side = `side` (int16, 0-255).

    A centred square crop loses objects near the edges (a paddle parked at
    x=0 of a 480x640 viewport), so the aspect ratio is preserved instead.
    """
    im = frame.convert("RGB")
    w, h = im.size
    f = side / float(max(w, h))
    return np.asarray(im.resize((max(1, int(round(w * f))), max(1, int(round(h * f)))),
                                Image.BILINEAR), dtype=np.int16)


def _components(mask: np.ndarray) -> list[dict]:
    """Blob descriptors from a boolean mask (4-connected, iterative)."""
    if mask.sum() < 4:
        return []
    h, w = mask.shape
    lab = np.zeros((h, w), dtype=np.int32)
    out: list[dict] = []
    cur = 0
    for y0 in range(h):
        row = mask[y0]
        if not row.any():
            continue
        for x0 in range(w):
            if not row[x0] or lab[y0, x0]:
                continue
            cur += 1
            stack = [(y0, x0)]
            lab[y0, x0] = cur
            ys: list[int] = []
            xs: list[int] = []
            while stack:
                cy, cx = stack.pop()
                ys.append(cy)
                xs.append(cx)
                for dy, dx in ((1, 0), (-1, 0), (0, 1), (0, -1)):
                    ny, nx = cy + dy, cx + dx
                    if 0 <= ny < h and 0 <= nx < w and mask[ny, nx] and not lab[ny, nx]:
                        lab[ny, nx] = cur
                        stack.append((ny, nx))
            n = len(xs)
            if n < 3:
                continue
            out.append({
                "x": (sum(xs) / n) / w,
                "y": (sum(ys) / n) / h,
                "w": (max(xs) - min(xs) + 1) / w,
                "h": (max(ys) - min(ys) + 1) / h,
                "n": n,
                "area": n / float(w * h),
            })
    out.sort(key=lambda b: -b["n"])
    return out[:24]


def blobs_of(frame: Image.Image, rgb: tuple[int, int, int], tol: int = 34,
             side: int = 128) -> list[dict]:
    """Connected blobs of a colour (largest first) in normalised 0..1 coordinates."""
    a = _content(frame, side)
    mask = np.abs(a - np.array(rgb, dtype=np.int16)).max(axis=2) <= tol
    out = _components(mask)
    for b in out:
        b["rgb"] = rgb
    return out


def objects(frame: Image.Image, tol: int = 34, side: int = 128, max_bg: float = 0.30) -> list[dict]:
    """All salient objects: blobs of every colour that is NOT the dominant background.

    Replaces quantised colour buckets (which merge a 14 px ball into its own
    background) with an exact pairwise distance to the frame's median colour plus
    a scan of the vivid colours actually present.
    """
    a = _content(frame, side)
    flat = a.reshape(-1, 3)
    med = np.median(flat, axis=0)
    found: dict[str, dict] = {}
    colours: list[tuple[int, int, int]] = []
    # vivid colours (balls, enemies, pickups); lower the bar when the frame is small
    mx = flat.max(axis=1)
    mn = flat.min(axis=1)
    for thr in (60, 40, 25):
        vivid = flat[(mx - mn) > thr]
        if len(vivid) >= 4:
            for ch in range(3):
                sel = vivid[np.argmax(vivid, axis=1) == ch]
                if len(sel) >= 3:
                    colours.append(tuple(int(v) for v in np.median(sel, axis=0)))
            break
    # bright regions (paddles, players, UI)
    for thr in (55, 35, 20):
        bright = flat[flat.mean(axis=1) > float(med.mean()) + thr]
        if len(bright) >= 4:
            colours.append(tuple(int(v) for v in np.median(bright, axis=0)))
            break
    # large uniform blocks that are not the page colour (platforms, walls)
    for c in colours[:8]:
        for b in blobs_of(frame, c, tol=tol, side=side):  # type: ignore[arg-type]
            if b["area"] < 0.0003 or b["area"] > max_bg:
                continue
            key = f"{int(b['x']*40)}:{int(b['y']*40)}:{b['n']//8}"
            found.setdefault(key, b)
    out = sorted(found.values(), key=lambda b: -b["n"])
    for b in out:
        b.setdefault("static", False)
    return out[:24]


# ------------------------------------------------------------------ game families
class Family:
    PADDLE = "paddle"        # one horizontal mover + a falling ball/object
    LANE = "lane"            # vertical scroller, obstacles come down
    CLICKER = "clicker"      # static button(s); score grows with clicks
    SLIDE = "slide"          # 2048-like grid; keys merge tiles
    PLATFORM = "platform"    # side view, move right + jump
    SHOOTER = "shooter"      # top-down arena, aim and fire
    PUZZLE = "puzzle"        # static, mouse-driven
    UNKNOWN = "unknown"


def classify(frame: Image.Image, controls: str) -> tuple[str, dict]:
    """Cheap, conservative genre guess from pixels + the brief's controls text.

    Returns (family, evidence). Only high-confidence guesses are returned as a
    non-UNKNOWN family; the model still gets to override everything.
    """
    ev: dict = {}
    ctl = (controls or "").lower()
    stats = colour_stats(frame)
    ev["top_colours"] = [(c, round(s, 3)) for c, s in stats[:4]]
    a = np.asarray(frame.convert("RGB").resize((64, 64)), dtype=np.int16)
    # static-ness is decided by the caller (frame history); here: structure only
    edges = float(np.abs(np.diff(a.mean(axis=2), axis=0)).mean())
    ev["edge_energy"] = round(edges, 3)

    words = {
        Family.PADDLE: ("arrowleft arrowright", "paddle", "catch"),
        Family.LANE: ("arrowup arrowdown", "dodge", "lane"),
        Family.SLIDE: ("merge", "2048", "tile"),
        Family.PLATFORM: ("jump", "arrowup space", "platform"),
        Family.SHOOTER: ("shoot", "fire", "mouse", "aim"),
        Family.CLICKER: ("click", "buy", "upgrade", "money"),
    }
    scores = {f: 0.0 for f in words}
    for fam, keys in words.items():
        for k in keys:
            if k in ctl:
                scores[fam] += 1.0
                ev.setdefault("controls_hits", []).append(k)
    lr_only = ("arrowleft" in ctl and "arrowright" in ctl
               and "arrowup" not in ctl and "arrowdown" not in ctl
               and "mouse" not in ctl and "space" not in ctl)
    ev["lr_only"] = lr_only
    if lr_only:
        scores[Family.PADDLE] += 2.0
    best = max(scores, key=lambda f: scores[f])
    conf = scores[best]
    ev["scores"] = {k: v for k, v in scores.items() if v}
    if conf < 2.0:
        return Family.UNKNOWN, ev
    return best, ev


# --------------------------------------------------------------- controllers
class Controller:
    """A deterministic policy that maps (frame, state) -> one command line."""

    name = "base"

    def __init__(self) -> None:
        self.mem: dict = {}
        self.t = 0.0

    def reset(self) -> None:
        self.mem.clear()
        self.t = 0.0

    def control(self, frame: Image.Image, dt: float = 0.2) -> str:
        raise NotImplementedError


class PaddleController(Controller):
    """Paddle / catcher / breakout: keep the paddle under the falling object.

    Roles are geometric, not colour-based: the *player* is the wide low blob, the
    *target* the smallest blob above it that is moving.
    """

    name = "paddle"

    def control(self, frame: Image.Image, dt: float = 0.2) -> str:
        objs = objects(frame, tol=40)
        if not objs:
            return "hold ArrowRight 400"
        # player: wide and low
        low_pool = [b for b in objs if b["y"] > 0.5] or objs
        player = max(low_pool, key=lambda b: b["w"] * 3.0 + b["y"])
        self.mem["player"] = player
        # target: above the player, smaller than it, prefer the lowest such blob
        ups = [b for b in objs
               if b is not player and b["y"] < player["y"] - 0.04
               and b["w"] < max(0.25, player["w"] * 0.9)]
        tgt = max(ups, key=lambda b: b["y"]) if ups else None
        if tgt is None:
            # no falling object visible: sweep gently to find one
            self.mem["sweep"] = self.mem.get("sweep", 0) + 1
            return "hold ArrowRight 300" if self.mem["sweep"] % 4 < 2 else "hold ArrowLeft 300"
        dx = tgt["x"] - player["x"]
        dead = max(0.020, player["w"] * 0.30)
        if abs(dx) < dead:
            return "wait 100"
        return "hold ArrowRight 260" if dx > 0 else "hold ArrowLeft 260"


class LaneController(Controller):
    """Vertical dodger / runner: pick the emptiest horizontal band and hold toward it."""

    name = "lane"

    def control(self, frame: Image.Image, dt: float = 0.2) -> str:
        im = frame.convert("L").resize((48, 48))
        a = np.asarray(im, dtype=np.int16)
        # player usually sits near the bottom third; obstacles near the top
        cols = a[: int(48 * 0.62)].mean(axis=0)
        bottom = a[int(48 * 0.72):].mean(axis=0)
        pcol = int(np.argmax(bottom))
        # penalise columns with bright (obstacle) pixels above
        cost = cols.astype(float)
        for i in range(max(0, pcol - 6), min(48, pcol + 7)):
            cost[i] += 18.0  # prefer not to wander far
        target = int(np.argmin(cost))
        d = target - pcol
        if abs(d) <= 1:
            return ""
        if abs(d) <= 3:
            return "hold ArrowRight" if d > 0 else "hold ArrowLeft"
        return "hold ArrowRight" if d > 0 else "hold ArrowLeft"


class ClickerController(Controller):
    """Idle/clicker: hammer the biggest 'button-looking' region, sweep the panel for upgrades."""

    name = "clicker"

    def control(self, frame: Image.Image, dt: float = 0.2) -> str:
        w, h = frame.size
        a = np.asarray(frame.convert("L").resize((64, 64)), dtype=np.int16)
        # centre-of-mass of the brightest connected area
        thr = float(a.mean() + a.std())
        mask = a >= thr
        if mask.sum() < 8:
            return f"clicks 500 500 8"
        ys, xs = np.nonzero(mask)
        cx = float(xs.mean()) / 64.0
        cy = float(ys.mean()) / 64.0
        x, y = g(cx, cy)
        n = 8
        # sweep a small grid of panel positions every few seconds to buy upgrades
        phase = int(self.t / 2.5) % 6
        if phase == 0:
            return f"clicks {x} {y} 10"
        spot = [(820, 300), (820, 420), (820, 540), (180, 300), (180, 420), (500, 940)][phase - 1]
        return f"clicks {x} {y} 6; click {spot[0]} {spot[1]}"


class SlideController(Controller):
    """2048-like: corner strategy — Down, Left, Down, Left, Right every 4th."""

    name = "slide"
    SEQ = ("ArrowDown", "ArrowLeft", "ArrowDown", "ArrowLeft", "ArrowRight")

    def control(self, frame: Image.Image, dt: float = 0.2) -> str:
        i = int(self.mem.get("i", 0))
        self.mem["i"] = i + 1
        return f"tap {self.SEQ[i % len(self.SEQ)]}"


class PlatformController(Controller):
    """Side-scroller: run right, jump on high edge energy ahead."""

    name = "platform"

    def control(self, frame: Image.Image, dt: float = 0.2) -> str:
        a = np.asarray(frame.convert("L").resize((64, 64)), dtype=np.int16)
        ahead = a[:, 40:56]
        below = a[44:58, 40:56]
        obst = float(np.abs(np.diff(below, axis=0)).mean())
        jump = obst > 12.0
        if jump:
            return "hold ArrowRight+Space 260; hold ArrowRight"
        return "hold ArrowRight"


class ShooterController(Controller):
    """Top-down arena: aim at the nearest moving blob, hold fire, drift to stay mobile."""

    name = "shooter"

    def __init__(self) -> None:
        super().__init__()
        self.prev = None

    def control(self, frame: Image.Image, dt: float = 0.2) -> str:
        small = to_small(frame, 96)
        if self.prev is None:
            self.prev = small
            return "hold w+Mouse 500 400"
        diff = np.abs(small - self.prev)
        self.prev = small
        ys, xs = np.nonzero(diff > 40)
        if len(xs) < 4:
            return "hold d+Mouse 700 400 300; hold w+Mouse 500 400"
        cx = float(xs.mean()) / 96.0
        cy = float(ys.mean()) / 96.0
        x, y = g(cx, cy)
        move = "d" if (self.t % 3.0) < 1.5 else "a"
        return f"hold {move}+Mouse {x} {y}"


CONTROLLERS: dict[str, type[Controller]] = {
    Family.PADDLE: PaddleController,
    Family.LANE: LaneController,
    Family.CLICKER: ClickerController,
    Family.SLIDE: SlideController,
    Family.PLATFORM: PlatformController,
    Family.SHOOTER: ShooterController,
}

# A fixed probe cycle for frozen screens (deterministic: no random seeds).
UNSTICK = (
    "click 500 500", "tap Enter", "tap Space", "click 500 620", "click 500 760",
    "tap ArrowDown; tap Enter", "click 500 380", "hold ArrowRight 600; tap ArrowUp",
    "click 500 880", "click 320 500", "clicks 500 500 6", "tap Escape",
)


class Tier0:
    """Scripted front-end: classifies the game, installs a controller, plays at 5 Hz.

    Motion detection is relative: a frame counts as *changed* when its delta is a
    meaningful fraction of the recent maximum. Absolute thresholds fail both ways --
    a 14x14 ball on a 480x640 frame moves only 0.0006 of the pixels, while a static
    menu is exactly 0.0.
    """

    def __init__(self) -> None:
        self.family = Family.UNKNOWN
        self.controller: Controller | None = None
        self.evidence: dict = {}
        self.unstick_i = 0
        self.frozen = 0
        self.prev_small: np.ndarray | None = None
        self.still_frames = 0
        self.active_frames = 0
        self.installed_at: float | None = None
        self.tried: set[str] = set()
        self.deltas: deque = deque(maxlen=25)

    def reset(self) -> None:
        self.__init__()

    def probe(self, frame: Image.Image, controls: str, elapsed: float) -> None:
        """Called once per game at the first observation: pick a family."""
        self.family, self.evidence = classify(frame, controls)
        ct = CONTROLLERS.get(self.family)
        if ct is not None:
            self.controller = ct()
            self.installed_at = elapsed
            self.tried.add(self.family)

    def step(self, frame: Image.Image, elapsed: float) -> tuple[str, str]:
        """Return (command_line, mode) where mode is one of tier0/unstick/none."""
        small = to_small(frame, 96)
        delta = frame_delta(self.prev_small, small)
        self.prev_small = small
        self.deltas.append(delta)
        ref = max(self.deltas) if self.deltas else 0.0
        moved = delta > max(1e-6, ref * 0.25)
        if moved:
            self.still_frames = 0
            self.active_frames += 1
        else:
            self.still_frames += 1
        # frozen = nothing moved at all for several consecutive observations
        self.frozen = self.frozen + 1 if delta < 2e-6 else 0

        # frozen screen: probe deterministically
        if self.frozen >= 3:
            cmd = UNSTICK[self.unstick_i % len(UNSTICK)]
            self.unstick_i += 1
            return cmd, "unstick"

        # early death/restart: re-classify once the screen looks like a menu
        if self.controller is not None and elapsed - (self.installed_at or 0) > 6:
            if self.active_frames < 3:
                # controller produces no motion -> try a probe once, then keep
                if len(self.tried) <= len(CONTROLLERS):
                    self.frozen += 1
        if self.controller is None:
            return "", "none"
        return self.controller.control(frame), "tier0"
