"""Offline sanity tests for notebook/agent.py (no Kaggle harness needed)."""
import importlib.util, io, random, sys
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
spec = importlib.util.spec_from_file_location("gga_agent", ROOT / "notebook" / "agent.py")
mod = importlib.util.module_from_spec(spec); sys.modules["gga_agent"] = mod; spec.loader.exec_module(mod)

class Action:
    def __init__(self, tool, params=None):
        self.tool, self.params = tool, params or {}
    def __repr__(self): return f"Action({self.tool},{self.params})"

class Obs:
    def __init__(self, elapsed, image=None, controls="", description="", last_action=None, remaining=600):
        self.info = {"width": 640, "height": 480, "controls": controls,
                     "description": description, "remaining_s": remaining}
        self.elapsed_s = elapsed; self.remaining_s = remaining
        self.image = image; self.frames = []; self.history = []; self.last_action = last_action

def jpeg(value, size=(64, 48)):
    from PIL import Image
    img = Image.new("L", size, value % 256)
    buf = io.BytesIO(); img.save(buf, "JPEG"); return buf.getvalue()

TOOLS = [{"name": n} for n in ("click","move","drag","scroll","press_key","hold_keys",
                               "key_down","key_up","wait","sequence","skip")]

def run(controls, frames=60, seed=0):
    rng = random.Random(seed)
    a = mod.Agent(); a.rng = random.Random(seed)
    used = []
    for i in range(frames):
        obs = Obs(elapsed=i * 0.2, image=jpeg(rng.randrange(256)), controls=controls)
        act = a.step(obs, TOOLS)
        assert act is not None
        assert act.tool in {t["name"] for t in TOOLS}, act
        used.append(act.tool)
    return a, used

def test_no_exceptions_and_variety():
    a, used = run("Arrow keys to move, Space to jump", 80)
    assert len(set(used)) >= 3, used

def test_static_screen_unstick():
    a = mod.Agent()
    same = jpeg(10)
    for i in range(40):
        act = a.step(Obs(elapsed=i*0.2, image=same, controls="click to start"), TOOLS)
        assert act is not None
    assert a.static_run >= mod.Agent.STUCK_FRAMES

def test_new_game_reset():
    a = mod.Agent()
    for i in range(10):
        a.step(Obs(elapsed=i*0.2, image=jpeg(i*7), controls="wasd"), TOOLS)
    before = a.obs_count
    a.step(Obs(elapsed=0.0, image=jpeg(3), controls="wasd"), TOOLS)
    assert a.obs_count == 1, (before, a.obs_count)
    assert a.game_index == 1

def test_missing_fields_degrade():
    a = mod.Agent()
    class Empty: pass
    act = a.step(Empty(), [])
    assert act is not None

def test_sequence_path():
    a = mod.Agent()
    a.build_macros(["ArrowLeft","ArrowRight"])
    m = a.macros["seq:ArrowLeft/ArrowRight"]
    act = a.render(m, [{"name":"sequence"},{"name":"hold_keys"}])
    assert act.tool == "sequence" and len(act.params["steps"]) == 2

def test_schema_aware_params():
    a = mod.Agent()
    tools = [{"name": "hold_keys", "parameters": {"properties": {"key": {"type": "string"},
                                                                  "duration": {"type": "integer"}}}},
             {"name": "click", "parameters": {"properties": {"x": {}, "y": {}}}},
             {"name": "skip"}]
    a.learn_schemas(tools)
    a.build_macros(["ArrowLeft", "ArrowRight"])
    act = a.render(a.macros["hold:ArrowLeft"], tools)
    assert "key" in act.params and "duration" in act.params, act.params


def test_commitment_skips_after_program():
    a = mod.Agent()
    a.build_macros(["ArrowLeft", "ArrowRight"])
    saw_skip = 0
    for i in range(40):
        act = a.step(Obs(elapsed=i * 0.2, image=jpeg(i * 13), controls="Arrow keys to move"), TOOLS)
        if act.tool == "skip":
            saw_skip += 1
    assert saw_skip >= 1, "committed programs should be followed by skip replies"


def test_refusal_demotes_macro():
    a = mod.Agent()
    a.build_macros(["ArrowLeft", "ArrowRight"])
    obs = Obs(elapsed=0.0, image=jpeg(1), controls="Arrow keys")
    a.step(obs, TOOLS)
    used = a.last_macro
    obs2 = Obs(elapsed=0.2, image=jpeg(2), controls="Arrow keys", last_action={"refused": "bad point"})
    a.step(obs2, TOOLS)
    assert used in a.refused_macros


if __name__ == "__main__":
    import traceback
    fails = 0
    for name, fn in sorted(globals().items()):
        if name.startswith("test_") and callable(fn):
            try:
                fn(); print("PASS", name)
            except Exception:
                fails += 1; print("FAIL", name); traceback.print_exc()
    sys.exit(1 if fails else 0)
