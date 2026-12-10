"""The v6-union candidate must rebuild byte-identically and keep its patch contract.

Guards three failure modes that would silently cost a GPU slot:
  * the committed notebook drifting away from the builder (a hand edit);
  * a patch that stops matching after a base update (a silent no-op);
  * a code cell that does not parse (a kernel that dies before serving).
"""
import json
import pathlib
import unittest

import build_v6_union

ROOT = pathlib.Path(__file__).resolve().parents[1]


class BuildV6Tests(unittest.TestCase):
    def test_committed_notebook_is_in_sync_with_builder(self):
        notebook = ROOT / "submissions" / "v6-union" / "gga-agent-v6-union.ipynb"
        self.assertTrue(notebook.is_file(), f"missing {notebook}")
        base = json.loads(build_v6_union.BASE.read_text(encoding="utf-8"))
        build_v6_union.apply_patches(base)
        build_v6_union.insert_cells(base)
        committed = json.loads(notebook.read_text(encoding="utf-8"))
        self.assertEqual(committed["cells"], base["cells"])

    def test_every_patch_declares_its_hit_count(self):
        for name, find, replace, expect in build_v6_union.PATCHES:
            self.assertTrue(find.strip(), name)
            self.assertNotEqual(find, replace, name)
            self.assertGreaterEqual(expect, 1, name)

    def test_settle_windows_are_the_verified_values(self):
        nb = json.loads(build_v6_union.BASE.read_text(encoding="utf-8"))
        build_v6_union.apply_patches(nb)
        src = "".join(nb["cells"][build_v6_union._agent_cell_index(nb)]["source"])
        self.assertIn("TURN_SETTLE_S = 0.8", src)
        self.assertIn("TURN_SETTLE_MAX_S = 3.0", src)
        self.assertIn("TURN_REPLAY_MAX = 6", src)
        self.assertNotIn("TURN_SETTLE_S = 1.2", src)

    def test_ladder_cell_parses_and_only_rebinds_methods(self):
        compile(build_v6_union.LADDER_CELL, "ladder", "exec")
        self.assertIn("QwenAgent.step = _v6_step", build_v6_union.LADDER_CELL)
        self.assertIn("QwenAgent._new_game = _v6_new_game", build_v6_union.LADDER_CELL)
        self.assertNotIn("GGAInferenceServer", build_v6_union.LADDER_CELL)

    def test_metadata_points_at_the_built_notebook(self):
        folder = ROOT / "submissions" / "v6-union"
        meta = json.loads((folder / "kernel-metadata.json").read_text(encoding="utf-8"))
        self.assertTrue((folder / meta["code_file"]).is_file())
        self.assertTrue(meta["id"].endswith("/gga-agent-v6-union"))


if __name__ == "__main__":
    unittest.main()
