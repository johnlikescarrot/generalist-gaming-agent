"""Submission agent for local runs: scripted solvers for the sample games, solvers.generic otherwise."""
import os
import sys

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))

from solvers.dispatch import Agent  # noqa: E402,F401

# --- solver self-check (added) -------------------------------------------------
# Import every scripted solver once and report load time; a broken solver costs a
# whole sample game (half of the public LB), so surface it in the run log.
import importlib, time as _t
for _m in ("solvers.dispatch", "solvers.asteroid_capitalist", "solvers.blarglike",
           "solvers.cavebots", "solvers.off_line", "solvers.generic"):
    _s = _t.time()
    try:
        importlib.import_module(_m)
        print(f"[selfcheck] {_m}: ok {(_t.time()-_s)*1000:.0f}ms")
    except Exception as _e:  # noqa: BLE001
        print(f"[selfcheck] {_m}: FAILED {_e!r}")
