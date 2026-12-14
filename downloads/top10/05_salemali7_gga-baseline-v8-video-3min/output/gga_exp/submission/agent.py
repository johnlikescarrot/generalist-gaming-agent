"""GGA 0.429 submission entry point (Cells 19 + 31 verbatim + HUD telemetry)."""
import os
import sys
from pathlib import Path

_HERE = str(Path(__file__).resolve().parent)
_ROOT = str(Path(__file__).resolve().parent.parent)
for _p in (_HERE, _ROOT):
    if _p not in sys.path:
        sys.path.insert(0, _p)

from gga.protocol import Action  # noqa: E402
from submission.gga388_qwen import PROBE_OPEN_S, QwenAgent, coach_reads_menu  # noqa: E402

MODEL_AGENT = QwenAgent   # any agent with step(obs, tools), last_action, thought_s

import time
from o1_actions import starter_options
from o1_agent import START_PATIENCE_S, STATIC_DISTANCE, TwoTierAgent
from o1_perception import Scene


class _NoPicker:   # TwoTierAgent calls new_game() on its picker; Gemma decides in step() instead
    def new_game(self):
        pass


class Agent(TwoTierAgent):
    """The start step from o1_agent in front of the starter's Gemma agent (GemmaAgent above)."""
    def __init__(self):
        super().__init__(None, _NoPicker(), options=starter_options())
        self.gemma = MODEL_AGENT()   # the model slot

    def reset_game(self):
        self.last_elapsed = float('inf')
        self._new_game(None)

    def _new_game(self, info):
        super()._new_game(info)
        if getattr(self, 'gemma', None) is not None:
            if hasattr(self.gemma, 'reset_game'):
                self.gemma.reset_game()
            else:
                self.gemma.last_action = 'none'

    def step(self, obs, tools):
        began = time.time()
        la = getattr(obs, 'last_action', None) or {}
        restarted = any(d.get('code') in ('reload', 'relaunch') for d in (la.get('dropped') or []))
        if restarted or obs.elapsed_s < self.last_elapsed or (obs.elapsed_s == self.last_elapsed and not la and self.steps > 0):
            self._new_game(obs.info)
        self.last_elapsed = obs.elapsed_s
        self.steps += 1
        scene = Scene(obs.image)
        self.static_steps = self.static_steps + 1 if (self.last_scene is not None and
                                                      scene.distance(self.last_scene) < STATIC_DISTANCE) else 0
        self.last_scene = scene
        self._menu_state(obs, scene)
        ctl = getattr(self.gemma, 'ctl', None)
        if (self.on_menu and not (ctl is not None and ctl.on) and not getattr(self.gemma, 'turn_hold', False)   # no menu probes while a controller plays
                and (obs.elapsed_s <= PROBE_OPEN_S or coach_reads_menu(getattr(self.gemma, 'notes', '')))):
            if obs.elapsed_s < getattr(self, 'start_hold_until', -1e9):
                self.previous = 'wait-countdown'
                self.step_s = time.time() - began
                return Action('skip')            # start key just changed the screen: let countdown/transition finish
            option = self._start_candidate(obs)
            if option is not None:
                self.previous = option.label
                self.step_s = time.time() - began
                return self.inputs.play(option, int((obs.info or {}).get('width') or 640), int((obs.info or {}).get('height') or 640), scene, self.world)
            if obs.elapsed_s - self.menu_since < START_PATIENCE_S:
                self.step_s = time.time() - began
                return Action('skip')            # between two candidates: let the last one take effect
        action = self.gemma.step(obs, tools)
        self.previous = self.gemma.last_action
        self.step_s = time.time() - began
        return action

    # what the Play cell prints
    last_action = property(lambda self: self.previous)
    thought_s = property(lambda self: self.step_s)


from solvers.dispatch import Agent as Dispatch

StartStepAgent = Agent


def _json_safe_val(val):
    if val is None or isinstance(val, (bool, int)):
        return val
    if isinstance(val, float):
        return round(val, 3)
    if isinstance(val, str):
        return val[:120]
    if isinstance(val, (tuple, list)) and len(val) <= 4:
        out = []
        for item in val:
            if isinstance(item, (bool, int)):
                out.append(item)
            elif isinstance(item, float):
                out.append(round(item, 1))
            elif isinstance(item, str):
                out.append(item[:32])
            else:
                return f"len={len(val)}"
        return out
    if isinstance(val, (tuple, list, dict, set)):
        return f"len={len(val)}"
    return None


def _attach_hud_meta(action, solver_obj, obs):
    """Attach lightweight JSON-safe HUD telemetry to action.meta outside competition reruns."""
    if os.getenv("KAGGLE_IS_COMPETITION_RERUN"):
        return action
    if not isinstance(action, Action) or solver_obj is None:
        return action
    try:
        hud = {}
        held = getattr(obs, "held", None) or {}
        hud["held_keys"] = [str(k)[:24] for k in (held.get("keys") or [])[:8]]
        hud["held_buttons"] = [str(b)[:16] for b in (held.get("buttons") or [])[:4]]
        ptr = held.get("pointer")
        if isinstance(ptr, (list, tuple)) and len(ptr) == 2:
            hud["pointer"] = [int(round(ptr[0])), int(round(ptr[1]))]
        hud["prog_left_s"] = round(float(getattr(obs, "program_left_s", 0.0) or 0.0), 2)

        gemma = getattr(solver_obj, "gemma", None)
        if gemma is not None:
            prev = str(getattr(solver_obj, "previous", "") or "")
            g_last = str(getattr(gemma, "last_action", "") or "")
            is_menu_probe = bool(getattr(solver_obj, "on_menu", False)) and (prev != g_last or action.tool == "skip" and prev == "")
            hud["agent"] = "StartStep" if is_menu_probe else type(gemma).__name__
            hud["mode"] = "menu-probe" if is_menu_probe else str(getattr(gemma, "mode", "act") or "act")
            hud["cmd"] = (prev or g_last)[:180]
            hud["on_menu"] = bool(getattr(solver_obj, "on_menu", False))
            hud["static_steps"] = int(getattr(solver_obj, "static_steps", 0) or 0)
            hud["step_ms"] = round(float(getattr(solver_obj, "step_s", 0.0) or 0.0) * 1000.0, 1)

            journal = getattr(gemma, "journal", None) or []
            latest = journal[-1][1] if journal else {}
            plan_t = getattr(gemma, "plan_t", None)
            pending = getattr(gemma, "pending_plan", None)
            pending_fut = pending[0] if isinstance(pending, tuple) else pending
            convo = getattr(gemma, "convo", None)
            hud["coach"] = {
                "screen": str(latest.get("SCREEN", ""))[:220],
                "score": str(latest.get("SCORE", ""))[:48],
                "learned": str(latest.get("LEARNED", ""))[:260],
                "plan": str(latest.get("PLAN", ""))[:260],
                "mode": str(latest.get("MODE", ""))[:32],
                "act": str(latest.get("ACT", ""))[:140],
                "thinking": bool(pending_fut is not None and not pending_fut.done()),
                "plan_age_s": round(max(0.0, float(obs.elapsed_s) - float(plan_t)), 1) if plan_t is not None else None,
                "turns": int(getattr(convo, "turns", 0) or 0) if convo is not None else 0,
                "tokens": int(getattr(convo, "tokens", 0) or 0) if convo is not None else 0,
                "trims": int(getattr(convo, "trims", 0) or 0) if convo is not None else 0,
            }
            hud["turns_mode"] = {
                "hold": bool(getattr(gemma, "turn_hold", False)),
                "moves": int(getattr(gemma, "turn_moves", 0) or 0),
                "still": int(getattr(gemma, "turn_still", 0) or 0),
                "live": round(float(getattr(gemma, "turn_live", 0.0) or 0.0), 4),
            }
            ctl = getattr(gemma, "ctl", None)
            hud["ctl"] = {
                "on": bool(ctl is not None and getattr(ctl, "on", False)),
                "calls": int(getattr(ctl, "calls", 0) or 0) if ctl is not None else 0,
                "errs": int(getattr(ctl, "errs", 0) or 0) if ctl is not None else 0,
            }
            log_q = getattr(gemma, "log", None)
            last_e = log_q[-1] if log_q else None
            box = getattr(gemma, "box", None)
            hud["health"] = {
                "frozen": int(getattr(gemma, "frozen", 0) or 0),
                "lat_est": round(float(getattr(gemma, "lat_est", 0.0) or 0.0), 2),
                "crop": box is not None,
                "crop_box": [round(float(v), 1) for v in box] if box is not None else None,
                "use_seq": bool(getattr(gemma, "use_sequence", True)),
                "seq_refusals": int(getattr(gemma, "seq_refusals", 0) or 0),
                "active": round(float(last_e.get("active", 0.0) or 0.0), 4) if isinstance(last_e, dict) else None,
                "change": round(float(last_e["change"]), 4) if isinstance(last_e, dict) and last_e.get("change") is not None else None,
            }
        else:
            mod_name = type(solver_obj).__module__.split(".")[-1]
            hud["agent"] = f"Solver:{mod_name}"
            hud["mode"] = "solver"
            info = {}
            for attr in ("phase", "state", "cmd", "pos", "vel", "home_x", "powerups", "boss_last", "level", "turn", "moves", "score", "lives"):
                if hasattr(solver_obj, attr):
                    v = _json_safe_val(getattr(solver_obj, attr))
                    if v is not None:
                        info[attr] = v
            if info:
                hud["solver_info"] = info

        if action.meta is None:
            action.meta = {}
        action.meta["hud"] = hud
    except Exception:
        pass
    return action


class _StartStepWithHud(StartStepAgent):
    def step(self, obs, tools):
        action = super().step(obs, tools)
        return _attach_hud_meta(action, self, obs)


class Agent(Dispatch):
    """Sample games -> scripted solver; every other game -> start step + MODEL_AGENT."""
    def __init__(self):
        super().__init__(fallback=StartStepAgent())

    def _new_solver(self, obs):
        if os.environ.get("GGA_USE_SAMPLE_SOLVERS", "1").strip() == "0":
            return self.fallback
        return super()._new_solver(obs)

    def step(self, obs, tools):
        action = super().step(obs, tools)
        return _attach_hud_meta(action, self.solver, obs)


if os.environ.get("GGA_USE_SAMPLE_SOLVERS", "1").strip() == "0":
    Agent = _StartStepWithHud
