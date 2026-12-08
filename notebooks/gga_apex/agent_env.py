"""Runtime knobs for the GGA APEX agent (`GGA_*` environment variables).

This cell runs after every module is defined and mutates the constants the agent
reads at call time, so one notebook build can be evaluated under several
configurations. With no variables set it changes nothing (exact baseline).

Set a knob by editing DEFAULTS below (Kaggle notebooks may run without internet,
so the configuration is baked into the notebook rather than set at runtime).
"""
import os

DEFAULTS = {
    # name                      value   type    effect
    "FULL_COMMIT":            (False, bool, "load the model in the commit run too"),
    "SERVE_AT_S":             (13.0 * 60, float, "start serving this many seconds after notebook start"),
    "ACT_SECONDS":            (None, float, "actor reply slot (None = backend default)"),
    "PLAN_EVERY_S":           (None, float, "coach re-plan interval"),
    "COMMIT_MAX_S":           (None, float, "timed part of a program runs this long"),
    "TURN_SETTLE_S":          (None, float, "turns mode settle time"),
    "CTL_MAX_S":              (None, float, "controller lifetime without renewal"),
    "CROP":                   (None, bool, "send only the game area"),
    "COACH_THINK":            (None, float, "coach thinking tokens"),
}

REPORT = {}


def _coerce(raw, default):
    if isinstance(default, bool):
        return str(raw).strip().lower() in {"1", "true", "yes", "on"}
    if isinstance(default, float):
        try:
            return float(raw)
        except (TypeError, ValueError):
            return default
    return raw


def apply(globals_map):
    for name, (default, _typ, _doc) in DEFAULTS.items():
        env_name = f"GGA_{name}"
        if name not in globals_map:
            continue
        # a None default with no override means "leave what the backend chose"
        if default is None and env_name not in os.environ:
            continue
        target = _coerce(os.environ.get(env_name, default), default)
        current = globals_map[name]
        if target != current:
            globals_map[name] = target
            REPORT[name] = {"from": current, "to": target}
    print("GGA knobs:", REPORT or "baseline")


apply(globals())
