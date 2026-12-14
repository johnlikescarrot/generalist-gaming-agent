"""Render gameplay videos with a live right-side telemetry info panel (HUD).

Produces a side-by-side video `[ Game Viewport | Right Info Panel ]` synchronized
to `steps.jsonl` and `episode.json`, displaying live score, game clock, active
agent/mode, actions, held inputs, click/drag crosshair markers, latency/health
metrics, Coach brain (`SCREEN` / `LEARNED` / `PLAN` / `MODE`), AutoPILOT controller
status, and rolling recent action history.

Works both locally (system `ffmpeg` with `libx264` -> `.mp4`) and offline on Kaggle
(Playwright's bundled `ffmpeg-linux` with `libvpx` -> `.webm`, or `cv2.VideoWriter`).

CLI usage:
    .venv/bin/python -m dev_tools.video_hud runs/<run>/<game> --out hud.mp4 --fps 8
"""
from __future__ import annotations

import argparse
import bisect
import json
import math
import shutil
import subprocess
from dataclasses import dataclass
from pathlib import Path
from typing import Any

import cv2
import numpy as np
from PIL import Image, ImageDraw, ImageFont

# ---- Palette (clean dark telemetry HUD) --------------------------------------------------------------
BG_PANEL = (14, 17, 23)
BG_CARD = (22, 27, 36)
BG_CARD_ALT = (18, 22, 30)
BORDER_CARD = (46, 56, 74)
DIVIDER_COLOR = (56, 189, 248)

TEXT_PRIMARY = (241, 245, 249)
TEXT_SECONDARY = (156, 169, 189)
TEXT_DIM = (107, 119, 140)

ACCENT_CYAN = (56, 189, 248)
ACCENT_GREEN = (52, 211, 153)
ACCENT_AMBER = (251, 191, 36)
ACCENT_RED = (248, 113, 113)
ACCENT_PURPLE = (192, 132, 252)
ACCENT_INDIGO = (129, 140, 248)
ACCENT_ORANGE = (251, 146, 60)
ACCENT_TEAL = (45, 212, 191)

MODE_COLORS: dict[str, tuple[int, int, int]] = {
    "act": (37, 99, 235),
    "repeat": (59, 130, 246),
    "turn": (147, 51, 234),
    "turn-wait": (99, 102, 241),
    "ctl": (16, 185, 129),
    "commit": (71, 85, 105),
    "menu-probe": (217, 119, 6),
    "unstick": (234, 88, 12),
    "no-model": (220, 38, 38),
    "solver": (13, 148, 136),
    "loading": (51, 65, 85),
}

STATE_COLORS: dict[str, tuple[int, int, int]] = {
    "playing": (22, 163, 74),
    "menu": (217, 119, 6),
    "game_over": (220, 38, 38),
    "gameover": (220, 38, 38),
    "ended": (220, 38, 38),
    "won": (16, 185, 129),
}


@dataclass
class _Fonts:
    title: ImageFont.ImageFont
    section: ImageFont.ImageFont
    body: ImageFont.ImageFont
    body_bold: ImageFont.ImageFont
    mono: ImageFont.ImageFont
    small: ImageFont.ImageFont


def _find_ttf(candidates: tuple[str, ...]) -> str | None:
    for path in candidates:
        if Path(path).is_file():
            return path
    return None


def _load_fonts() -> _Fonts:
    sans_reg = _find_ttf((
        "/usr/share/fonts/truetype/dejavu/DejaVuSans.ttf",
        "/usr/share/fonts/truetype/liberation/LiberationSans-Regular.ttf",
        "/usr/share/fonts/truetype/freefont/FreeSans.ttf",
    ))
    sans_bold = _find_ttf((
        "/usr/share/fonts/truetype/dejavu/DejaVuSans-Bold.ttf",
        "/usr/share/fonts/truetype/liberation/LiberationSans-Bold.ttf",
        "/usr/share/fonts/truetype/freefont/FreeSansBold.ttf",
    )) or sans_reg
    mono_reg = _find_ttf((
        "/usr/share/fonts/truetype/dejavu/DejaVuSansMono.ttf",
        "/usr/share/fonts/truetype/liberation/LiberationMono-Regular.ttf",
        "/usr/share/fonts/truetype/freefont/FreeMono.ttf",
    )) or sans_reg

    def _font(path: str | None, size: int) -> ImageFont.ImageFont:
        if path:
            try:
                return ImageFont.truetype(path, size)
            except Exception:
                pass
        return ImageFont.load_default()

    return _Fonts(
        title=_font(sans_bold, 16),
        section=_font(sans_bold, 11),
        body=_font(sans_reg, 12),
        body_bold=_font(sans_bold, 12),
        mono=_font(mono_reg, 11),
        small=_font(sans_reg, 11),
    )


def _text_width(draw: ImageDraw.ImageDraw, text: str, font: ImageFont.ImageFont) -> float:
    try:
        return float(draw.textlength(text, font=font))
    except Exception:
        bbox = draw.textbbox((0, 0), text, font=font)
        return float(bbox[2] - bbox[0])


def _truncate_px(draw: ImageDraw.ImageDraw, text: str, font: ImageFont.ImageFont, max_w: float) -> str:
    if not text or _text_width(draw, text, font) <= max_w:
        return text
    ell = "..."
    lo, hi = 0, len(text)
    while lo < hi:
        mid = (lo + hi + 1) // 2
        if _text_width(draw, text[:mid] + ell, font) <= max_w:
            lo = mid
        else:
            hi = mid - 1
    return (text[:lo].rstrip() + ell) if lo > 0 else ell


def _wrap_text(
    draw: ImageDraw.ImageDraw,
    text: str,
    font: ImageFont.ImageFont,
    max_w: float,
    max_lines: int,
) -> list[str]:
    clean = " ".join(str(text or "").split())
    if not clean or max_lines <= 0:
        return []
    words = clean.split(" ")
    lines: list[str] = []
    cur = ""
    for w in words:
        cand = f"{cur} {w}".strip() if cur else w
        if _text_width(draw, cand, font) <= max_w:
            cur = cand
        else:
            if cur:
                lines.append(cur)
                if len(lines) >= max_lines:
                    lines[-1] = _truncate_px(draw, lines[-1] + " " + w, font, max_w)
                    return lines
            cur = _truncate_px(draw, w, font, max_w) if _text_width(draw, w, font) > max_w else w
    if cur:
        if len(lines) >= max_lines:
            lines[-1] = _truncate_px(draw, lines[-1] + " " + cur, font, max_w)
        else:
            lines.append(cur)
    return lines[:max_lines]


def _format_params(tool: str, params: dict[str, Any] | None) -> str:
    p = params or {}
    if tool == "skip":
        return "skip"
    if tool in ("click", "move"):
        btn = f" {p['button']}" if p.get("button") and p["button"] != "left" else ""
        return f"{tool} ({p.get('x', '?')}, {p.get('y', '?')}){btn}"
    if tool == "drag":
        return f"drag ({p.get('x')},{p.get('y')})->({p.get('x2')},{p.get('y2')})"
    if tool == "scroll":
        return f"scroll ({p.get('x')},{p.get('y')}) dy={p.get('dy', 0)}"
    if tool == "press_key":
        ms = p.get("hold_ms")
        return f"press {p.get('key', '?')}" + (f" {ms}ms" if ms else "")
    if tool == "hold_keys":
        keys = "+".join(str(k) for k in (p.get("keys") or []))
        return f"hold {keys} {p.get('duration_ms', '')}ms"
    if tool in ("key_down", "key_up"):
        return f"{tool} {p.get('key', '?')}"
    if tool == "wait":
        return f"wait {p.get('duration_ms', '?')}ms"
    if tool == "sequence":
        steps = p.get("steps") or []
        parts = []
        for s in steps[:3]:
            ks = "+".join(s.get("keys") or [])
            bs = "+".join(s.get("buttons") or [])
            xy = f"@{s['x']},{s['y']}" if "x" in s and "y" in s else ""
            dur = s.get("duration_ms")
            dur_f = s.get("duration_frames")
            dur_s = f"{dur}ms" if dur else (f"{dur_f}f" if dur_f else "")
            seg = " ".join(x for x in (ks, bs, xy, dur_s) if x)
            parts.append(seg or "idle")
        more = f" +{len(steps) - 3}" if len(steps) > 3 else ""
        return f"seq[{len(steps)}]: " + "; ".join(parts) + more
    return f"{tool} {json.dumps(p)}"[:80]


def _extract_pointer_target(step: dict[str, Any]) -> tuple[tuple[int, int] | None, tuple[int, int] | None, str]:
    """Return ((x, y), (x2, y2) or None, kind) if the step targets a pointer location."""
    tool = str(step.get("tool") or "")
    p = step.get("params") or {}
    if tool in ("click", "move", "scroll") and "x" in p and "y" in p:
        return (int(p["x"]), int(p["y"])), None, tool
    if tool == "drag" and all(k in p for k in ("x", "y", "x2", "y2")):
        return (int(p["x"]), int(p["y"])), (int(p["x2"]), int(p["y2"])), "drag"
    if tool == "sequence":
        for s in p.get("steps") or []:
            if "x" in s and "y" in s:
                kind = "click" if (s.get("buttons") or []) else "move"
                return (int(s["x"]), int(s["y"])), None, kind
    return None, None, ""


def load_timeline(episode_path: Path | None, steps_path: Path) -> tuple[dict[str, Any], list[float], list[dict[str, Any]]]:
    """Load episode metadata and steps.jsonl, returning (episode, video_times, enriched_steps)."""
    ep: dict[str, Any] = {}
    if episode_path is not None and episode_path.is_file():
        try:
            ep = json.loads(episode_path.read_text())
        except Exception:
            ep = {}

    raw_steps: list[dict[str, Any]] = []
    if steps_path.is_file():
        for line in steps_path.read_text().splitlines():
            line = line.strip()
            if not line:
                continue
            try:
                raw_steps.append(json.loads(line))
            except Exception:
                continue

    video_start_s = float(ep.get("video_start_s") or 0.0)
    cur_score: float | None = None
    best_score: float | None = None
    cur_value: Any = None
    best_value: float | None = None
    cur_state: str = ""
    refused_total = 0

    times: list[float] = []
    enriched: list[dict[str, Any]] = []

    for rec in raw_steps:
        if rec.get("score") is not None:
            try:
                cur_score = float(rec["score"])
                best_score = cur_score if best_score is None else max(best_score, cur_score)
            except Exception:
                pass
        if rec.get("value") is not None:
            cur_value = rec["value"]
            if isinstance(cur_value, (int, float)):
                best_value = float(cur_value) if best_value is None else max(best_value, float(cur_value))
        if rec.get("state"):
            cur_state = str(rec["state"])
        if rec.get("ok") is False:
            refused_total += 1

        game_t = rec.get("action_sent_s")
        if game_t is None:
            game_t = rec.get("elapsed_s") or 0.0
        wall_t = rec.get("action_sent_wall_s")
        t_ref = float(wall_t) if wall_t is not None else float(game_t)
        t_vid = max(0.0, t_ref - video_start_s)
        if times and t_vid < times[-1]:
            t_vid = times[-1]

        item = dict(rec)
        item["_t_vid"] = t_vid
        item["_score"] = cur_score
        item["_best_score"] = best_score
        item["_value"] = cur_value
        item["_best_value"] = best_value
        item["_state"] = cur_state
        item["_refused_total"] = refused_total
        times.append(t_vid)
        enriched.append(item)

    return ep, times, enriched


def _draw_pill(
    draw: ImageDraw.ImageDraw,
    x: int,
    y: int,
    text: str,
    bg: tuple[int, int, int],
    font: ImageFont.ImageFont,
    fg: tuple[int, int, int] = TEXT_PRIMARY,
    pad_x: int = 7,
    pad_y: int = 2,
) -> int:
    tw = int(math.ceil(_text_width(draw, text, font)))
    h = 18
    w = tw + pad_x * 2
    draw.rounded_rectangle([x, y, x + w, y + h], radius=5, fill=bg)
    draw.text((x + pad_x, y + pad_y), text, fill=fg, font=font)
    return x + w


def render_hud_panel(
    panel_w: int,
    panel_h: int,
    episode: dict[str, Any],
    steps: list[dict[str, Any]],
    step_idx: int,
    t_vid: float,
    fonts: _Fonts,
) -> np.ndarray:
    """Render the right-side info box for step_idx (-1 before first step) as an RGB numpy array."""
    img = Image.new("RGB", (panel_w, panel_h), BG_PANEL)
    draw = ImageDraw.Draw(img)

    # Left accent divider bar
    draw.rectangle([0, 0, 2, panel_h], fill=DIVIDER_COLOR)

    pad = 12
    x0 = pad + 2
    x1 = panel_w - pad
    inner_w = x1 - x0
    y = 10

    game_name = str(episode.get("game") or "GAME").upper()
    budget_s = float(episode.get("minutes") or 0.0) * 60.0
    step = steps[step_idx] if 0 <= step_idx < len(steps) else None
    meta = (step.get("meta") or {}) if step else {}
    hud = meta.get("hud") if isinstance(meta.get("hud"), dict) else {}

    # =========================================================================
    # CARD 1: GAME HEADER & SCORE PROGRESS
    # =========================================================================
    c1_h = 74
    draw.rounded_rectangle([x0, y, x1, y + c1_h], radius=7, fill=BG_CARD, outline=BORDER_CARD, width=1)

    el_s = float(step.get("elapsed_s") or 0.0) if step else 0.0
    clock_str = f"t={el_s:.1f}s" + (f" / {budget_s:.0f}s" if budget_s > 0 else "")
    step_str = f"step #{step['step']}" if step else f"vid {t_vid:.1f}s"

    title_txt = _truncate_px(draw, game_name, fonts.title, inner_w - 150)
    draw.text((x0 + 10, y + 7), title_txt, fill=TEXT_PRIMARY, font=fonts.title)
    cw = _text_width(draw, clock_str, fonts.mono)
    draw.text((x1 - 10 - cw, y + 10), clock_str, fill=ACCENT_CYAN, font=fonts.mono)

    score = step.get("_score") if step else None
    best_sc = step.get("_best_score") if step else None
    raw_val = step.get("_value") if step else None
    state_str = ((step.get("_state") if step else None) or ("loading" if step is None else "active")).lower()

    sc_txt = f"SCORE {score:.3f}" if isinstance(score, (int, float)) else "SCORE --"
    if isinstance(best_sc, (int, float)) and isinstance(score, (int, float)) and best_sc > score + 1e-4:
        sc_txt += f" (best {best_sc:.3f})"
    if raw_val is not None:
        sc_txt += f" | raw {raw_val}"
    draw.text((x0 + 10, y + 30), _truncate_px(draw, sc_txt, fonts.body_bold, inner_w - 100), fill=ACCENT_GREEN, font=fonts.body_bold)

    st_bg = STATE_COLORS.get(state_str, (51, 65, 85))
    st_w = int(math.ceil(_text_width(draw, state_str.upper(), fonts.section))) + 14
    _draw_pill(draw, x1 - 10 - st_w, y + 29, state_str.upper(), st_bg, fonts.section)

    # Progress bar (score 0..1) + step number
    bar_x0 = x0 + 10
    bar_x1 = x1 - 88
    bar_y = y + 54
    draw.rounded_rectangle([bar_x0, bar_y, bar_x1, bar_y + 10], radius=4, fill=(32, 40, 54))
    frac = max(0.0, min(1.0, float(score))) if isinstance(score, (int, float)) else 0.0
    if frac > 0.0:
        fill_x = bar_x0 + max(6, int((bar_x1 - bar_x0) * frac))
        bar_col = ACCENT_GREEN if frac >= 0.5 else ACCENT_CYAN
        draw.rounded_rectangle([bar_x0, bar_y, fill_x, bar_y + 10], radius=4, fill=bar_col)
    sw = _text_width(draw, step_str, fonts.mono)
    draw.text((x1 - 10 - sw, y + 52), step_str, fill=TEXT_SECONDARY, font=fonts.mono)

    y += c1_h + 8

    # =========================================================================
    # CARD 2: ENGINE, MODE, COACH & CONTROLLER STATUS
    # =========================================================================
    c2_h = 72
    draw.rounded_rectangle([x0, y, x1, y + c2_h], radius=7, fill=BG_CARD, outline=BORDER_CARD, width=1)

    agent_name = str(hud.get("agent") or ("Loading..." if step is None else "Agent"))
    mode_name = str(hud.get("mode") or (meta.get("mode") if isinstance(meta, dict) else None) or ("loading" if step is None else "step"))
    mode_bg = MODE_COLORS.get(mode_name.lower(), (59, 130, 246))

    nx = _draw_pill(draw, x0 + 10, y + 8, agent_name[:22], (38, 49, 68), fonts.section, fg=TEXT_PRIMARY)
    nx = _draw_pill(draw, nx + 6, y + 8, mode_name.upper()[:14], mode_bg, fonts.section, fg=TEXT_PRIMARY)
    if hud.get("on_menu"):
        _draw_pill(draw, nx + 6, y + 8, "MENU", (180, 83, 9), fonts.section, fg=TEXT_PRIMARY)

    coach = hud.get("coach") if isinstance(hud.get("coach"), dict) else {}
    ctl = hud.get("ctl") if isinstance(hud.get("ctl"), dict) else {}
    turns_m = hud.get("turns_mode") if isinstance(hud.get("turns_mode"), dict) else {}

    if coach:
        thinking = bool(coach.get("thinking"))
        age = coach.get("plan_age_s")
        age_s = f"{age:.0f}s" if isinstance(age, (int, float)) else "-"
        coach_str = f"COACH: THINKING ({age_s})" if thinking else f"COACH: Ready ({age_s} ago)"
        coach_col = ACCENT_AMBER if thinking else ACCENT_GREEN
        draw.text((x0 + 10, y + 32), coach_str, fill=coach_col, font=fonts.small)

        ctl_on = bool(ctl.get("on"))
        ctl_str = f"CTL: ON ({ctl.get('calls', 0)}c/{ctl.get('errs', 0)}e)" if ctl_on else "CTL: OFF"
        ctl_col = ACCENT_GREEN if ctl_on else TEXT_DIM
        ctl_w = _text_width(draw, ctl_str, fonts.small)
        draw.text((x1 - 10 - ctl_w, y + 32), ctl_str, fill=ctl_col, font=fonts.small)

        tok_k = float(coach.get("tokens") or 0) / 1000.0
        ctx_str = f"CTX: {coach.get('turns', 0)}t | {tok_k:.1f}k/44k | {coach.get('trims', 0)} trims"
        if turns_m.get("hold") or (turns_m.get("moves") or 0) > 0:
            t_tag = "HOLD" if turns_m.get("hold") else "LIVE"
            ctx_str += f"  |  TURNS:{t_tag} ({turns_m.get('moves', 0)}m)"
        draw.text((x0 + 10, y + 50), _truncate_px(draw, ctx_str, fonts.mono, inner_w - 20), fill=TEXT_SECONDARY, font=fonts.mono)
    else:
        sub_txt = "Scripted deterministic solver active" if mode_name == "solver" else "Waiting for episode steps..."
        if hud.get("solver_info"):
            sub_txt = f"Solver telemetry active ({len(hud['solver_info'])} fields)"
        draw.text((x0 + 10, y + 33), _truncate_px(draw, sub_txt, fonts.small, inner_w - 20), fill=TEXT_SECONDARY, font=fonts.small)
        prog_left = hud.get("prog_left_s")
        if prog_left is not None:
            draw.text((x0 + 10, y + 50), f"program_left: {prog_left:.2f}s", fill=TEXT_DIM, font=fonts.mono)

    y += c2_h + 8

    # =========================================================================
    # CARD 3: LIVE ACTION, INPUTS & PERFORMANCE METRICS
    # =========================================================================
    c3_h = 92
    draw.rounded_rectangle([x0, y, x1, y + c3_h], radius=7, fill=BG_CARD, outline=BORDER_CARD, width=1)
    draw.text((x0 + 10, y + 6), "LIVE ACTION & INPUTS", fill=ACCENT_CYAN, font=fonts.section)

    if step is not None:
        ok = step.get("ok", True)
        err = step.get("error")
        dropped = step.get("dropped")
        replaced = step.get("replaced")
        if ok is False:
            st_label, st_col = "REFUSED", (220, 38, 38)
        elif dropped:
            st_label, st_col = "DROPPED", (234, 88, 12)
        elif replaced:
            st_label, st_col = "REPLACED", (180, 83, 9)
        else:
            st_label, st_col = "OK", (22, 163, 74)
        rw = int(math.ceil(_text_width(draw, st_label, fonts.section))) + 14
        _draw_pill(draw, x1 - 10 - rw, y + 4, st_label, st_col, fonts.section)

        cmd_txt = str(hud.get("cmd") or _format_params(str(step.get("tool") or ""), step.get("params")))
        draw.text((x0 + 10, y + 24), _truncate_px(draw, "> " + cmd_txt, fonts.body_bold, inner_w - 20), fill=TEXT_PRIMARY, font=fonts.body_bold)

        tool_line = _format_params(str(step.get("tool") or ""), step.get("params"))
        if err:
            tool_line += f"  ERR: {err}"
        draw.text((x0 + 10, y + 42), _truncate_px(draw, tool_line, fonts.mono, inner_w - 20), fill=ACCENT_RED if err else TEXT_SECONDARY, font=fonts.mono)

        held_keys = hud.get("held_keys") or []
        held_btns = hud.get("held_buttons") or []
        ptr = hud.get("pointer")
        held_parts = []
        if held_keys:
            held_parts.append("keys:" + "+".join(held_keys[:4]))
        if held_btns:
            held_parts.append("btn:" + "+".join(held_btns))
        if ptr:
            held_parts.append(f"ptr:({ptr[0]},{ptr[1]})")
        held_txt = " | ".join(held_parts) if held_parts else "held: none"
        draw.text((x0 + 10, y + 58), _truncate_px(draw, held_txt, fonts.mono, inner_w - 20), fill=TEXT_DIM, font=fonts.mono)

        reply_ms = float(step.get("reply_s") or 0.0) * 1000.0
        lag_f = step.get("latency_frames")
        lag_s = f"{lag_f}f" if lag_f is not None else "-"
        health = hud.get("health") if isinstance(hud.get("health"), dict) else {}
        frozen = health.get("frozen", 0)
        act_m = health.get("active")
        mot_s = f" | mot:{act_m * 100:.1f}%" if isinstance(act_m, (int, float)) else ""
        ref_tot = step.get("_refused_total", 0)
        met_txt = f"lat:{reply_ms:.0f}ms | lag:{lag_s} | frz:{frozen} | ref:{ref_tot}{mot_s}"
        met_col = ACCENT_AMBER if reply_ms > 450 else TEXT_SECONDARY
        draw.text((x0 + 10, y + 74), _truncate_px(draw, met_txt, fonts.mono, inner_w - 20), fill=met_col, font=fonts.mono)
    else:
        draw.text((x0 + 10, y + 34), "Waiting for first game observation...", fill=TEXT_DIM, font=fonts.body)

    y += c3_h + 8

    # =========================================================================
    # CARD 4: COACH BRAIN / SOLVER STATE (DYNAMIC HEIGHT)
    # =========================================================================
    remaining_h = panel_h - y - 10
    c5_min_h = 104
    c4_h = max(110, remaining_h - c5_min_h - 8)
    draw.rounded_rectangle([x0, y, x1, y + c4_h], radius=7, fill=BG_CARD, outline=BORDER_CARD, width=1)

    cy = y + 7
    if coach and any(coach.get(k) for k in ("screen", "learned", "plan", "mode")):
        hdr = "COACH BRAIN"
        if coach.get("mode"):
            hdr += f"  [MODE: {str(coach['mode']).upper()}]"
        if coach.get("score") and coach.get("score") != "?":
            hdr += f"  VLM_SC: {coach['score']}"
        draw.text((x0 + 10, cy), _truncate_px(draw, hdr, fonts.section, inner_w - 20), fill=ACCENT_PURPLE, font=fonts.section)
        cy += 18

        fields = [
            ("SCREEN", coach.get("screen"), ACCENT_CYAN, 2),
            ("LEARNED", coach.get("learned"), ACCENT_AMBER, 2),
            ("PLAN", coach.get("plan"), ACCENT_GREEN, 3),
        ]
        for label, val, col, max_ln in fields:
            if not val or cy + 14 > y + c4_h - 6:
                continue
            avail_lines = min(max_ln, max(1, (y + c4_h - 6 - cy) // 14))
            wrapped = _wrap_text(draw, f"{label}: {val}", fonts.small, inner_w - 20, avail_lines)
            for idx_l, line in enumerate(wrapped):
                if cy + 14 > y + c4_h - 4:
                    break
                if idx_l == 0 and line.startswith(label + ":"):
                    lw = _text_width(draw, label + ":", fonts.section)
                    draw.text((x0 + 10, cy), label + ":", fill=col, font=fonts.section)
                    draw.text((x0 + 10 + lw, cy), line[len(label) + 1:], fill=TEXT_PRIMARY, font=fonts.small)
                else:
                    draw.text((x0 + 10, cy), line, fill=TEXT_PRIMARY, font=fonts.small)
                cy += 14
            cy += 3
    elif hud.get("solver_info"):
        draw.text((x0 + 10, cy), "SOLVER STATE", fill=ACCENT_TEAL, font=fonts.section)
        cy += 18
        sinfo = hud["solver_info"]
        items = list(sinfo.items())
        col_w = (inner_w - 24) // 2
        for idx_i, (k, v) in enumerate(items):
            row, col_i = divmod(idx_i, 2)
            ry = cy + row * 18
            if ry + 16 > y + c4_h - 6:
                break
            rx = x0 + 10 + col_i * (col_w + 4)
            txt = _truncate_px(draw, f"{k}: {v}", fonts.mono, col_w)
            draw.text((rx, ry), txt, fill=TEXT_PRIMARY, font=fonts.mono)
    else:
        draw.text((x0 + 10, cy), "AGENT NOTES & CONTEXT", fill=ACCENT_PURPLE, font=fonts.section)
        cy += 18
        note = ""
        if isinstance(meta, dict):
            note = str(meta.get("note") or meta.get("reasoning") or meta.get("text") or "")
        if not note:
            note = (
                "Coach reply pending — fast actor / start-step probes running."
                if coach else "No extra coach notes logged for this step."
            )
        for line in _wrap_text(draw, note, fonts.small, inner_w - 20, max(2, (c4_h - 30) // 15)):
            draw.text((x0 + 10, cy), line, fill=TEXT_SECONDARY, font=fonts.small)
            cy += 15

    y += c4_h + 8

    # =========================================================================
    # CARD 5: RECENT STEPS TIMELINE
    # =========================================================================
    c5_h = max(60, panel_h - y - 10)
    draw.rounded_rectangle([x0, y, x1, y + c5_h], radius=7, fill=BG_CARD_ALT, outline=BORDER_CARD, width=1)
    draw.text((x0 + 10, y + 6), "RECENT STEPS (NEWEST FIRST)", fill=TEXT_SECONDARY, font=fonts.section)

    ry = y + 23
    max_rows = max(1, (c5_h - 28) // 15)
    if step_idx >= 0:
        start_i = max(0, step_idx - max_rows + 1)
        recent = list(reversed(steps[start_i:step_idx + 1]))
        for r_i, rs in enumerate(recent):
            if ry + 14 > y + c5_h - 4:
                break
            rmeta = rs.get("meta") or {}
            rhud = rmeta.get("hud") if isinstance(rmeta.get("hud"), dict) else {}
            rmode = rhud.get("mode") or rs.get("tool") or ""
            rcmd = rhud.get("cmd") or _format_params(str(rs.get("tool") or ""), rs.get("params"))
            t_r = float(rs.get("elapsed_s") or 0.0)
            flag = " ERR" if rs.get("ok") is False else ""
            row_txt = f"#{rs['step']:<3d} {t_r:4.1f}s {rcmd}{flag}"
            col = ACCENT_RED if flag else (TEXT_PRIMARY if r_i == 0 else TEXT_SECONDARY)
            draw.text((x0 + 10, ry), _truncate_px(draw, row_txt, fonts.mono, inner_w - 20), fill=col, font=fonts.mono)
            ry += 15
    else:
        draw.text((x0 + 10, ry), "No steps executed yet.", fill=TEXT_DIM, font=fonts.mono)

    return np.asarray(img, dtype=np.uint8)


def _draw_game_overlays(
    game_rgb: np.ndarray,
    orig_w: int,
    orig_h: int,
    step: dict[str, Any] | None,
    draw_crosshair: bool = True,
) -> np.ndarray:
    """Draw optional click/drag crosshair and active crop-box outline onto the resized game frame."""
    if step is None or not draw_crosshair or orig_w <= 0 or orig_h <= 0:
        return game_rgb

    gh, gw = game_rgb.shape[:2]
    sx = gw / float(orig_w)
    sy = gh / float(orig_h)

    meta = step.get("meta") or {}
    hud = meta.get("hud") if isinstance(meta.get("hud"), dict) else {}
    health = hud.get("health") if isinstance(hud.get("health"), dict) else {}
    crop_box = health.get("crop_box")

    pt1, pt2, kind = _extract_pointer_target(step)
    if pt1 is None and not crop_box:
        return game_rgb

    out = game_rgb.copy()
    if isinstance(crop_box, (list, tuple)) and len(crop_box) == 4:
        bx0 = max(0, min(gw - 1, int(round(crop_box[0] * sx))))
        by0 = max(0, min(gh - 1, int(round(crop_box[1] * sy))))
        bx1 = max(0, min(gw - 1, int(round(crop_box[2] * sx))))
        by1 = max(0, min(gh - 1, int(round(crop_box[3] * sy))))
        if bx1 > bx0 + 4 and by1 > by0 + 4:
            cv2.rectangle(out, (bx0, by0), (bx1, by1), (217, 70, 239), 1, cv2.LINE_AA)

    if pt1 is not None:
        x = max(0, min(gw - 1, int(round(pt1[0] * sx))))
        y = max(0, min(gh - 1, int(round(pt1[1] * sy))))
        color = (251, 191, 36) if kind == "click" else ((52, 211, 153) if kind == "drag" else (56, 189, 248))
        cv2.circle(out, (x, y), 13, (0, 0, 0), 3, cv2.LINE_AA)
        cv2.circle(out, (x, y), 13, color, 2, cv2.LINE_AA)
        cv2.circle(out, (x, y), 3, color, -1, cv2.LINE_AA)
        cv2.line(out, (x - 18, y), (x - 6, y), color, 2, cv2.LINE_AA)
        cv2.line(out, (x + 6, y), (x + 18, y), color, 2, cv2.LINE_AA)
        cv2.line(out, (x, y - 18), (x, y - 6), color, 2, cv2.LINE_AA)
        cv2.line(out, (x, y + 6), (x, y + 18), color, 2, cv2.LINE_AA)
        if pt2 is not None:
            x2 = max(0, min(gw - 1, int(round(pt2[0] * sx))))
            y2 = max(0, min(gh - 1, int(round(pt2[1] * sy))))
            cv2.arrowedLine(out, (x, y), (x2, y2), color, 2, cv2.LINE_AA, tipLength=0.18)

    return out


def _ffmpeg_has_encoder(ffmpeg_path: str, encoder: str) -> bool:
    try:
        res = subprocess.run(
            [ffmpeg_path, "-hide_banner", "-encoders"],
            capture_output=True,
            text=True,
            timeout=5,
            check=False,
        )
        return encoder in res.stdout
    except Exception:
        return False


def _select_encoder(
    out_path: Path | None,
    out_dir: Path | None,
    stem: str,
    ffmpeg_bin: str | Path | None = None,
) -> tuple[str, str | None, Path]:
    """Choose best offline encoder: ('libx264' | 'libvpx' | 'cv2', ffmpeg_exe, resolved_out_path)."""
    candidates: list[str] = []
    sys_ff = shutil.which("ffmpeg")
    if sys_ff:
        candidates.append(sys_ff)
    if ffmpeg_bin and Path(ffmpeg_bin).is_file():
        fb = str(ffmpeg_bin)
        if fb not in candidates:
            candidates.append(fb)
    for root in (Path("/tmp/browsers"), Path(__file__).resolve().parent.parent / "kit" / "browsers"):
        if root.is_dir():
            for p in root.rglob("ffmpeg-linux"):
                if p.is_file() and str(p) not in candidates:
                    candidates.append(str(p))

    want_ext = out_path.suffix.lower() if out_path is not None else ""

    if want_ext != ".webm":
        for exe in candidates:
            if _ffmpeg_has_encoder(exe, "libx264"):
                dst = out_path if out_path is not None else (out_dir / f"{stem}.mp4")
                return "libx264", exe, dst

    for exe in candidates:
        if _ffmpeg_has_encoder(exe, "libvpx"):
            if out_path is not None:
                dst = out_path if out_path.suffix.lower() == ".webm" else out_path.with_suffix(".webm")
            else:
                dst = out_dir / f"{stem}.webm"
            return "libvpx", exe, dst

    dst = out_path if out_path is not None else (out_dir / f"{stem}.mp4")
    return "cv2", None, dst


def render_episode_hud_video(
    game_dir: Path,
    *,
    out_path: Path | None = None,
    out_dir: Path | None = None,
    stem: str | None = None,
    fps: int = 8,
    target_h: int = 540,
    panel_w: int = 480,
    draw_crosshair: bool = True,
    ffmpeg_bin: str | Path | None = None,
    video_path: Path | None = None,
    steps_path: Path | None = None,
    episode_path: Path | None = None,
) -> Path | None:
    """Render an episode's gameplay video with a live right-side info panel.

    Returns the written video Path (`.mp4` or `.webm`), or None if no source video exists.
    """
    game_dir = Path(game_dir)
    if episode_path is None:
        episode_path = game_dir / "episode.json"
    if steps_path is None:
        steps_path = game_dir / "steps.jsonl"

    if video_path is None:
        vdir = game_dir / "video"
        cands = sorted(vdir.glob("*.webm")) if vdir.is_dir() else []
        if not cands and vdir.is_dir():
            cands = sorted(vdir.glob("*.mp4"))
        if not cands:
            return None
        video_path = cands[-1]
    elif not Path(video_path).is_file():
        return None

    episode, times, steps = load_timeline(episode_path, steps_path)
    if "game" not in episode:
        episode["game"] = stem or game_dir.name

    cap = cv2.VideoCapture(str(video_path))
    if not cap.isOpened():
        return None

    orig_w = int(cap.get(cv2.CAP_PROP_FRAME_WIDTH) or 0)
    orig_h = int(cap.get(cv2.CAP_PROP_FRAME_HEIGHT) or 0)
    src_fps = float(cap.get(cv2.CAP_PROP_FPS) or 25.0)
    if src_fps <= 0.1 or src_fps > 120.0:
        src_fps = 25.0

    # Peek first frame if dimensions weren't reported in header
    ok0, first_bgr = cap.read()
    if not ok0 or first_bgr is None:
        cap.release()
        return None
    if orig_w <= 0 or orig_h <= 0:
        orig_h, orig_w = first_bgr.shape[:2]

    out_h = max(360, int(target_h) & ~1)
    game_w = max(240, int(round(orig_w * (out_h / float(orig_h)))) & ~1)
    p_w = max(320, int(panel_w) & ~1)
    total_w = (game_w + p_w) & ~1
    out_fps = max(1, min(int(fps), int(round(src_fps))))

    out_stem = stem or str(episode.get("game") or game_dir.name)
    if out_path is None and out_dir is None:
        out_dir = game_dir
    if out_dir is not None:
        Path(out_dir).mkdir(parents=True, exist_ok=True)
    if out_path is not None:
        Path(out_path).parent.mkdir(parents=True, exist_ok=True)

    enc_kind, ff_exe, final_path = _select_encoder(out_path, out_dir, out_stem, ffmpeg_bin=ffmpeg_bin)
    fonts = _load_fonts()

    ff_proc: subprocess.Popen | None = None
    cv_writer: cv2.VideoWriter | None = None

    if enc_kind == "libx264" and ff_exe:
        cmd = [
            ff_exe, "-y", "-loglevel", "error",
            "-f", "rawvideo", "-vcodec", "rawvideo", "-pix_fmt", "rgb24",
            "-s", f"{total_w}x{out_h}", "-r", str(out_fps), "-i", "-",
            "-c:v", "libx264", "-preset", "veryfast", "-crf", "26",
            "-pix_fmt", "yuv420p", "-movflags", "+faststart",
            "-an", str(final_path),
        ]
        ff_proc = subprocess.Popen(cmd, stdin=subprocess.PIPE, stderr=subprocess.PIPE)
    elif enc_kind == "libvpx" and ff_exe:
        cmd = [
            ff_exe, "-y", "-loglevel", "error",
            "-f", "rawvideo", "-vcodec", "rawvideo", "-pix_fmt", "rgb24",
            "-s", f"{total_w}x{out_h}", "-r", str(out_fps), "-i", "-",
            "-c:v", "libvpx", "-b:v", "1200k", "-crf", "30",
            "-deadline", "realtime", "-cpu-used", "4",
            "-pix_fmt", "yuv420p", "-an", str(final_path),
        ]
        ff_proc = subprocess.Popen(cmd, stdin=subprocess.PIPE, stderr=subprocess.PIPE)
    else:
        fourcc = cv2.VideoWriter_fourcc(*"mp4v")
        cv_writer = cv2.VideoWriter(str(final_path), fourcc, float(out_fps), (total_w, out_h))

    panel_cache: dict[int, np.ndarray] = {}
    canvas = np.empty((out_h, total_w, 3), dtype=np.uint8)

    def _write_frame(bgr: np.ndarray, t_vid: float) -> None:
        idx = bisect.bisect_right(times, t_vid) - 1 if times else -1
        rgb = cv2.cvtColor(bgr, cv2.COLOR_BGR2RGB)
        if rgb.shape[1] != game_w or rgb.shape[0] != out_h:
            interp = cv2.INTER_AREA if rgb.shape[0] > out_h else cv2.INTER_LINEAR
            rgb = cv2.resize(rgb, (game_w, out_h), interpolation=interp)

        step_obj = steps[idx] if 0 <= idx < len(steps) else None
        rgb = _draw_game_overlays(rgb, orig_w, orig_h, step_obj, draw_crosshair=draw_crosshair)

        if idx < 0:
            panel = render_hud_panel(p_w, out_h, episode, steps, -1, t_vid, fonts)
        else:
            panel = panel_cache.get(idx)
            if panel is None:
                panel = render_hud_panel(p_w, out_h, episode, steps, idx, t_vid, fonts)
                if len(panel_cache) > 8:
                    panel_cache.clear()
                panel_cache[idx] = panel

        canvas[:, :game_w, :] = rgb
        canvas[:, game_w:game_w + p_w, :] = panel
        if ff_proc is not None and ff_proc.stdin is not None:
            ff_proc.stdin.write(canvas.tobytes())
        elif cv_writer is not None:
            cv_writer.write(cv2.cvtColor(canvas, cv2.COLOR_RGB2BGR))

    written = 0
    try:
        dt_out = 1.0 / float(out_fps)
        next_t = 0.0
        frame_i = 0
        cur_bgr: np.ndarray | None = first_bgr
        while cur_bgr is not None:
            t_vid = frame_i / src_fps
            if t_vid + 1e-6 >= next_t:
                _write_frame(cur_bgr, t_vid)
                written += 1
                next_t += dt_out
                while next_t <= t_vid - dt_out:
                    next_t += dt_out
            frame_i += 1
            ok, next_bgr = cap.read()
            cur_bgr = next_bgr if ok and next_bgr is not None else None
    finally:
        cap.release()
        if ff_proc is not None:
            if ff_proc.stdin is not None:
                try:
                    ff_proc.stdin.close()
                except Exception:
                    pass
            ff_proc.wait()
        if cv_writer is not None:
            cv_writer.release()

    if written == 0 or not final_path.is_file() or final_path.stat().st_size == 0:
        return None
    return final_path


def main() -> None:
    ap = argparse.ArgumentParser(description=__doc__)
    ap.add_argument("game_dir", type=Path, help="Episode directory containing episode.json, steps.jsonl, video/")
    ap.add_argument("--out", type=Path, default=None, help="Output video path (.mp4 or .webm)")
    ap.add_argument("--fps", type=int, default=8, help="Output FPS (default: 8)")
    ap.add_argument("--height", type=int, default=540, help="Output video height in px (default: 540)")
    ap.add_argument("--panel-width", type=int, default=480, help="Right info panel width in px (default: 480)")
    ap.add_argument("--no-crosshair", action="store_true", help="Disable pointer click/drag overlay on game frame")
    args = ap.parse_args()

    out = render_episode_hud_video(
        args.game_dir,
        out_path=args.out,
        fps=args.fps,
        target_h=args.height,
        panel_w=args.panel_width,
        draw_crosshair=not args.no_crosshair,
    )
    if out is None:
        raise SystemExit(f"Could not render HUD video from {args.game_dir}")
    print(f"Rendered HUD video -> {out} ({out.stat().st_size / 1024:.1f} KB)")


if __name__ == "__main__":
    main()
