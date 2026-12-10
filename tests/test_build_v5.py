"""The v5 candidate must rebuild byte-identically and keep its patch contract.

Guards three failure modes that would silently cost a GPU slot:
  * the committed notebook drifting away from the builder (a hand edit);
  * a patch that stops matching after a base update (a silent no-op);
  * a code cell that does not parse (a kernel that dies before serving).
"""
import json
import pathlib
import unittest

import build_v5

ROOT = pathlib.Path(__file__).resolve().parents[1]


class BuildV5Tests(unittest.TestCase):
    def test_committed_notebook_is_in_sync_with_builder(self):
        notebook = ROOT / "submissions" / "v5-guards" / "gga-agent-v5-guards.ipynb"
        self.assertTrue(notebook.is_file(), f"missing {notebook}")
        base = json.loads(build_v5.BASE.read_text(encoding="utf-8"))
        rebuilt = json.loads(build_v5.BASE.read_text(encoding="utf-8"))
        build_v5.apply_patches(rebuilt)
        build_v5.insert_guard_cell(rebuilt)
        rebuilt["cells"].insert(0, {
            "cell_type": "markdown",
            "metadata": {"arena": "provenance"},
            "source": build_v5.PROVENANCE.splitlines(keepends=True),
        })
        committed = json.loads(notebook.read_text(encoding="utf-8"))
        self.assertEqual(len(committed["cells"]), len(rebuilt["cells"]))
        self.assertEqual(committed["cells"], rebuilt["cells"])
        self.assertGreaterEqual(len(base["cells"]) + 2, len(rebuilt["cells"]))

    def test_every_patch_declares_its_hit_count(self):
        for name, anchor, replacement, expect in build_v5.PATCHES:
            self.assertTrue(anchor.strip(), name)
            self.assertNotEqual(anchor, replacement, name)
            self.assertGreaterEqual(expect, 1, name)

    def test_guard_cell_parses_and_only_rebinds_methods(self):
        compile(build_v5.GUARD_CELL, "guard", "exec")
        self.assertIn("QwenAgent.step = _v5_step", build_v5.GUARD_CELL)
        self.assertIn("QwenAgent._new_game = _v5_new_game", build_v5.GUARD_CELL)
        self.assertNotIn("GGAInferenceServer", build_v5.GUARD_CELL)

    def test_metadata_points_at_the_built_notebook(self):
        folder = ROOT / "submissions" / "v5-guards"
        meta = json.loads((folder / "kernel-metadata.json").read_text(encoding="utf-8"))
        self.assertTrue((folder / meta["code_file"]).is_file())
        self.assertEqual(meta["id"], "sonnguyen10/" + meta["id"].split("/", 1)[1])
        self.assertEqual(meta["machine_shape"], "NvidiaRtxPro6000")
        self.assertFalse(meta["enable_internet"])
        self.assertTrue(meta["enable_gpu"])
        self.assertEqual(meta["competition_sources"], ["generalist-gaming-agent"])
        self.assertIn("dfranzen/pennyroyal-v253", meta["dataset_sources"])


if __name__ == "__main__":
    unittest.main()
