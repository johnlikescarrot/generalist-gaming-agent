"""Runtime knobs for the APEX agent (env `GGA_*`), applied after all cells are defined.

Everything here mutates module-level constants that the agent reads at call time, so
a single notebook build can be scored under several configurations by editing the
defaults below. Unknown/absent variables change nothing.
"""
import os


def _f(name, default):
    raw = os.environ.get(name)
    if raw in (None, ""):
        return default
    try:
        return float(raw)
    except ValueError:
        return default


def _b(name, default):
    raw = os.environ.get(name)
    if raw in (None, ""):
        return default
    return raw.strip().lower() in {"1", "true", "yes", "on"}


KNOBS = [
    # (variable, target module, attribute, type)
    ("GGA_ACT_SECONDS", None, "ACT_SECONDS", float),
    ("GGA_PLAN_EVERY_S", None, "PLAN_EVERY_S", float),
    ("GGA_COMMIT_MAX_S", None, "COMMIT_MAX_S", float),
    ("GGA_TURN_SETTLE_S", None, "TURN_SETTLE_S", float),
    ("GGA_CTL_MAX_S", None, "CTL_MAX_S", float),
    ("GGA_CROP", None, "CROP", bool),
    ("GGA_COACH_THINK", None, "COACH_THINK", float),
]

REPORT = {}


def apply_knobs(globals_map):
    """Override module-level constants that the harness reads every step."""
    for var, _mod, attr, typ in KNOBS:
        if attr not in globals_map:
            continue
        default = globals_map[attr]
        new = _b(var, default) if typ is bool else _f(var, default)
        if new != default:
            globals_map[attr] = new
            REPORT[attr] = {"from": default, "to": new}
    print("APEX knobs:", REPORT or "baseline")
    return REPORT


apply_knobs(globals())
