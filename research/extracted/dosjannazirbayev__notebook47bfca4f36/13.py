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
