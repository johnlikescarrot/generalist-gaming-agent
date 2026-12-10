#!/usr/bin/env python3
"""Runtime & reproducibility tests for submissions/v6-apex/gga-agent-v6-apex.ipynb."""
from __future__ import annotations

import io
import json
import pathlib
import subprocess
import sys
import types
import unittest
from types import SimpleNamespace

try:
    import numpy as np
    from PIL import Image
except ImportError:
    np = None  # type: ignore[assignment]
    Image = None  # type: ignore[assignment]

ROOT = pathlib.Path(__file__).resolve().parents[1]
NB_PATH = ROOT / "submissions" / "v6-apex" / "gga-agent-v6-apex.ipynb"


def _load_v6_namespace() -> dict:
    nb = json.loads(NB_PATH.read_text(encoding="utf-8"))
    code_cells = ["".join(c.get("source", [])) for c in nb["cells"] if c.get("cell_type") == "code"]

    class Action:
        def __init__(self, tool: str, args: dict | None = None):
            self.tool = tool
            self.args = args or {}

    if "gga" not in sys.modules:
        gga_mod = types.ModuleType("gga")
        proto_mod = types.ModuleType("gga.protocol")
        proto_mod.Action = Action  # type: ignore[attr-defined]
        gga_mod.protocol = proto_mod  # type: ignore[attr-defined]
        sys.modules["gga"] = gga_mod
        sys.modules["gga.protocol"] = proto_mod

    class FakeBackend:
        timing = dict(ACT_SECONDS=0.0, PLAN_SECONDS=0.0, PLAN_EVERY_S=15.0, PLAN_MIN_GAP_S=6.0,
                      ACT_MAX_TOKENS=56, PLAN_MAX_TOKENS=1000)

        def __init__(self):
            self.state = "ready"
            self.calls = []

        def ready(self):
            return True

        def generate(self, system, images, text, prefill, max_new, mode, budget=None, convo=None):
            self.calls.append((mode, budget, len(images), text[:120]))
            if mode == "line":
                return "tap ArrowRight"
            return "SCREEN: Playfield\nSCORE: 100\nLEARNED: ok\nPLAN: move\nMODE: live\nACT: click 500 500\nCODE: none"

    ns: dict = {
        "__name__": "__main__",
        "np": np,
        "Action": Action,
        "MANAGER": FakeBackend(),
        "NOTEBOOK_START_TIME": 0.0,
        "FLASH_URL": "http://127.0.0.1:8001",
        "SERVED_MODEL_NAME": "flashnext",
        "FLASH_ARGS": None,
        "FLASH_PROC": None,
        "_flash_healthy": lambda timeout=1.5: False,
        "show_log_tail": lambda: None,
        "launch_flash": lambda: None,
    }
    # Execute Cell 10 (model backend) and Cell 13 (agent) in our mocked namespace
    exec(compile(code_cells[2], "v6_cell10", "exec"), ns)
    ns["MANAGER"] = FakeBackend()
    exec(compile(code_cells[3], "v6_cell13", "exec"), ns)
    return ns


def _jpeg_bytes(arr: np.ndarray) -> bytes:
    buf = io.BytesIO()
    Image.fromarray(arr.astype(np.uint8)).save(buf, format="JPEG", quality=90)
    return buf.getvalue()


class V6ApexTests(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.ns = _load_v6_namespace() if (np is not None and Image is not None) else {}

    def test_reproducible_build_check(self):
        proc = subprocess.run([sys.executable, str(ROOT / "scripts" / "build_v6_apex.py"), "--check"],
                              capture_output=True, text=True, check=False)
        self.assertEqual(proc.returncode, 0, proc.stdout + proc.stderr)

    def test_kernel_metadata_is_valid(self):
        meta = json.loads((ROOT / "submissions" / "v6-apex" / "kernel-metadata.json").read_text(encoding="utf-8"))
        self.assertEqual(meta["id"], "sonnguyen10/gga-agent-v6-apex")
        self.assertEqual(meta["code_file"], "gga-agent-v6-apex.ipynb")
        self.assertTrue(meta["enable_gpu"])
        self.assertFalse(meta["enable_internet"])
        self.assertIn("generalist-gaming-agent", meta["competition_sources"])

    @unittest.skipIf(np is None or Image is None, "numpy/Pillow required for runtime agent simulation")
    def test_blob_indexing_0_to_6_and_keys(self):
        Blob = self.ns["Blob"]
        b = Blob(100, 200, 30, 40, 25, 85, 180, 115, 220, 250, 10, 20, static=True)
        self.assertEqual((b[0], b[1], b[2], b[3], b[4], b[5], b[6]),
                         (100, 200, 30, 40, 25, (250, 10, 20), True))
        self.assertEqual(b["static"], True)
        self.assertEqual(b["rgb"], (250, 10, 20))

    @unittest.skipIf(np is None or Image is None, "numpy/Pillow required for runtime agent simulation")
    def test_ctl_state_helpers_and_template(self):
        CtlState = self.ns["CtlState"]
        arr = np.zeros((160, 160, 3), dtype=np.int16)
        arr[20:40, 20:40] = (230, 30, 30)      # red block
        arr[100:120, 100:120] = (30, 220, 40)  # green block
        # Textured patch for FFT template test
        for y in range(60, 84):
            for x in range(60, 84):
                arr[y, x] = (220 if (x + y) % 2 == 0 else 40, 180, 50)
        s = CtlState(arr, arr.copy(), {"_plan_view": arr.copy()}, 1.0, 1, "")
        reds = s.color("red")
        greens = s.color("green")
        self.assertTrue(reds and greens)
        self.assertTrue(s.steer((100, 100), (300, 300)))
        self.assertIn("Arrow", s.rot_steer((100, 100), (1, 0), (100, 300)))
        self.assertEqual(s.dodge(reds, (reds[0].x + 20, reds[0].y), r=200) != "", True)
        ix, iy = s.lead(reds[0], greens[0], speed=500.0)
        self.assertTrue(0 <= ix <= 999 and 0 <= iy <= 999)
        ix2, iy2 = s.lead(reds[0], 0.2)
        self.assertTrue(0 <= ix2 <= 999 and 0 <= iy2 <= 999)
        g = s.grid(0, 0, 999, 999, 4, 4)
        self.assertEqual(len(g), 4)
        path = s.bfs([[True, True, False], [False, True, True]], (0, 0), (1, 2))
        self.assertEqual(path, [(0, 0), (0, 1), (1, 1), (1, 2)])
        tpl_hits = s.template(450, 450, w=150, h=150, thresh=0.5)
        self.assertTrue(len(tpl_hits) >= 1)

    @unittest.skipIf(np is None or Image is None, "numpy/Pillow required for runtime agent simulation")
    def test_compiler_drag_and_scroll_guard(self):
        Compiler = self.ns["Compiler"]
        ToolTable = self.ns["ToolTable"]
        tools = ToolTable([
            {"name": "drag", "parameters": {"properties": {"x": {}, "y": {}, "x2": {}, "y2": {}}}},
            {"name": "scroll", "parameters": {"properties": {"x": {}, "y": {}, "dy": {}}}},
            {"name": "sequence", "parameters": {"properties": {"steps": {"maxItems": 20}}}},
        ])
        c = Compiler(1000, 1000, tools, None)
        a_drag = c.compile(self.ns["parse_program"]("drag 100 100 500 500"), True)
        self.assertEqual(a_drag.tool, "drag")
        self.assertIn("x2", a_drag.args)
        self.assertGreater(c.committed_ms, 0)
        a_zero = c.compile(self.ns["parse_program"]("scroll 500 500 0"), True)
        self.assertEqual(a_zero.tool, "skip")
        a_scroll = c.compile(self.ns["parse_program"]("scroll 500 500 200"), True)
        self.assertEqual(a_scroll.tool, "scroll")
        self.assertEqual(a_scroll.args["dy"], 200)

    @unittest.skipIf(np is None or Image is None, "numpy/Pillow required for runtime agent simulation")
    def test_v43_turn_abort_and_read_advice_and_on_reload(self):
        QwenAgent = self.ns["QwenAgent"]
        ag = QwenAgent()
        # Resilient markdown parsing + REFLECT + bare fenced controller rescue
        sample_reply = (
            "**SCREEN**: Dungeon floor 2\n"
            "**SCORE**: Level 2, 1,250 pts\n"
            "**LEARNED**: Red skulls hurt on contact.\n"
            "**REFLECT**: Stepped into spike trap without checking floor.\n"
            "**PLAN**: Dodge skulls and move right.\n"
            "**MODE**: `live`\n"
            "**ACT**: `tap ArrowRight`\n"
            "```python\n"
            "def control(s):\n"
            "    return 'hold d'\n"
            "```\n"
        )
        ag.last_elapsed = 12.0
        ag._read_advice(sample_reply, 12.0, allow_actions=True)
        self.assertEqual(ag.best_score_val, 1250.0)
        self.assertEqual(len(ag.reflections), 1)
        self.assertIsNotNone(ag.ctl)
        self.assertIn("Dungeon floor 2", ag.notes)

        # on_reload keeps LEARNED notes and best_score_val while resetting transient timers
        ag.turn_hold = True
        ag.on_reload(15.0)
        self.assertFalse(ag.turn_hold)
        self.assertIn("Dungeon floor 2", ag.notes)
        self.assertEqual(ag.best_score_val, 1250.0)

        # V43 live-frame bailout releases turn_hold after 3 live frames
        ag.ctl = None
        ag.desc = "test"
        ag.turn_hold = True
        ag.turn_ops = None
        ag.turn_until = 1.0
        ag.plan_t = 2.0
        ag.last_elapsed = 2.0
        f1 = np.zeros((120, 120, 3), dtype=np.uint8)
        f2 = np.full((120, 120, 3), 200, dtype=np.uint8)
        ag.prev_small = self.ns["_small"](Image.fromarray(f1))
        tools = [{"name": "skip", "parameters": {}}, {"name": "click", "parameters": {"properties": {"x": {}, "y": {}}}}]
        for k in range(3):
            arr = f2 if k % 2 == 0 else f1
            obs = SimpleNamespace(image=_jpeg_bytes(arr), elapsed_s=3.0 + k * 0.25,
                                  info={"width": 120, "height": 120, "description": "test"},
                                  frames=[], last_action={})
            ag.step(obs, tools)
        self.assertFalse(ag.turn_hold)
        self.assertEqual(ag.mode, "turn-abort")

        # Two-frame actor context (act_prev) and DEATH_RE prompt trigger
        ag.turn_hold = False
        ag.frozen = 0
        ag.notes = "SCREEN: Game Over - try again?"
        ag.plan_t = 999.0
        ag.pending_plan = None
        ag.act_prev = (4.0, _jpeg_bytes(f1))
        obs2 = SimpleNamespace(image=_jpeg_bytes(f2), elapsed_s=5.0,
                               info={"width": 120, "height": 120, "description": "test"},
                               frames=[], last_action={})
        ag.step(obs2, tools)
        self.assertEqual(ag.mode, "act")
        self.assertEqual(self.ns["MANAGER"].calls[-1][2], 2)
        _, _, ptxt, _, _, _, _, _ = ag._plan_request({"width": 120, "height": 120, "description": "test"}, 6.0, "")
        self.assertIn("ONE concrete change", ptxt)

    @unittest.skipIf(np is None or Image is None, "numpy/Pillow required for runtime agent simulation")
    def test_coach_cache_fb_preserves_user_turn(self):
        FlashNextBackend = self.ns["FlashNextBackend"]
        CoachConvo = self.ns["CoachConvo"]
        be = FlashNextBackend("http://127.0.0.1:8001", "flashnext")
        posts = []

        def fake_post_full(body, timeout):
            posts.append(body)
            if len(posts) == 1:
                return {"finish_reason": "length", "message": {"content": "", "reasoning_content": "step 1"}}, {
                    "prompt_tokens": 100, "completion_tokens": 2000}
            return {"finish_reason": "stop", "message": {"content": "SCREEN: ok\nACT: skip"}}, {
                "prompt_tokens": 120, "completion_tokens": 20}

        be._post_full = fake_post_full
        convo = CoachConvo()
        img = Image.new("RGB", (32, 32), (0, 0, 0))
        out = be._converse(convo, "SYS", [img], "USER_PROMPT", "SCREEN:", 200, think_budget=1300)
        self.assertIn("SCREEN: ok", out)
        self.assertEqual(len(posts), 2)
        # Fallback appended assistant+user instead of mutating original user text
        self.assertEqual(posts[1]["messages"][1]["content"][-1]["text"], "USER_PROMPT")
        self.assertEqual(posts[1]["messages"][-2]["role"], "assistant")
        self.assertEqual(posts[1]["messages"][-1]["role"], "user")


if __name__ == "__main__":
    unittest.main()
