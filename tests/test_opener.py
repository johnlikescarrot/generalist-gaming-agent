"""Offline tests for the v3 opener guard (no Kaggle, no GPU).

Run:  python3 tests/test_opener.py
Builds a module from the notebook cell exactly as Kaggle would execute it, stubs
`gga.protocol` and `solvers.dispatch`, and checks the invariants that keep a game scored:
  * a frozen screen gets deterministic probes and the model is never asked;
  * the instant the screen moves, the probes are abandoned and the model owns every step;
  * all emitted coordinates/keys are inside the viewport / valid;
  * the sample games keep their scripted solvers;
  * a later freeze spends a small, bounded number of probes.
"""
import json
import sys
import types
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(ROOT / "tests"))
import stub_gga  # noqa: E402
import stub_dispatch  # noqa: E402

# present the stubs under the import names the notebook uses
_gga = types.ModuleType("gga")
_gga.protocol = stub_gga
sys.modules["gga"] = _gga
sys.modules["gga.protocol"] = stub_gga
_solv = types.ModuleType("solvers")
sys.modules["solvers"] = _solv
sys.modules["solvers.dispatch"] = stub_dispatch


def load():
    nb = json.loads((ROOT / "notebooks" / "v2.ipynb").read_text())
    guard = [''.join(c["source"]) for c in nb["cells"] if "class OpenerGuard" in ''.join(c["source"])][0]
    guard = "\n".join(l for l in guard.split("\n") if not l.startswith("%%writefile"))
    router = [''.join(c["source"]) for c in nb["cells"] if "solvers.opener import Router" in ''.join(c["source"])][0]
    mod = types.ModuleType("solvers.opener")
    exec(compile(guard, "<opener>", "exec"), mod.__dict__)
    sys.modules["solvers.opener"] = mod
    return mod, router


def main() -> int:
    from stub_gga import Action, Observation, Echo

    mod, router_src = load()
    Router = mod.Router
    W, H = 800, 600

    def obs(img, t, extra=None):
        info = {"width": W, "height": H}
        info.update(extra or {})
        return Observation(image=img, elapsed_s=t, info=info, last_action={})

    # 1 frozen title screen -> probes only, model never asked
    echo = Echo()
    r = Router(echo)
    frozen = [(a := r.step(obs(b"title", i * .2), [])).tool for i in range(6)]
    assert echo.calls == 0, "model must not be asked while the screen is frozen"
    assert all(t != "wait" for t in frozen), frozen
    print("ok 1 frozen screen gets probes:", frozen)

    # 2 the same game goes live -> probes abandoned, model owns every step
    before = echo.calls
    for i in range(20):
        r.step(obs(f"f{i}".encode(), 1.2 + i * .2), [])
    assert echo.calls - before == 20, f"model owned {echo.calls - before}/20 live steps"
    print("ok 2 probes abandoned on movement; model owns 20/20 live steps")

    # 3 bounds and key validity
    r2 = Router(Echo())
    seen = [((a := r2.step(obs(b"same", i * .2), [])).tool, a.params) for i in range(14)]
    for tool, p in seen:
        if tool == "click":
            assert 0 <= p["x"] < W and 0 <= p["y"] < H, p
        else:
            assert tool == "press_key" and isinstance(p["key"], str) and p["key"], (tool, p)
    print("ok 3 all probes in bounds:", [p.get("key") or f"click{p['x']},{p['y']}" for _, p in seen[:5]])

    # 4/5 composition exactly as the notebook defines it
    g = {"Agent": stub_dispatch.Agent, "Dispatch": stub_dispatch.Agent}
    exec(router_src, g)
    agent = g["Agent"]()
    assert all(agent.step(obs(b"t", 0.0, {"game_id": "off_line"}), []).tool == "skip" for _ in range(5))
    print("ok 4 sample games keep their scripted solver")
    acts = [agent.step(obs(b"menu", 0.0, {"description": "unseen"}), []).tool for _ in range(6)]
    assert acts[0] == "press_key", acts
    print("ok 5 unseen game starts with a probe:", acts)

    # 6 a later freeze spends few probes and then hands back
    r3 = Router(Echo())
    r3.guard.reset()
    for i in range(6):
        r3.step(obs(f"a{i}".encode(), 50 + i * .2), [])
    still = [r3.step(obs(b"dead", 53 + i * .2), []).tool for i in range(60)]
    probes = sum(1 for t in still if t != "wait")
    # bounded: MAX_ATTEMPTS(6) episodes x RESTART_STEPS(3) probes, then the guard gives up
    assert probes <= 6 * 3, probes
    assert r3.guard.attempts <= 6, r3.guard.attempts
    tail = still[-10:]
    assert all(t == "wait" for t in tail), tail
    print("ok 6 mid-game freeze: ", probes, "bounded probes, then the model keeps the lead")

    print("ALL OPENER TESTS PASSED")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
