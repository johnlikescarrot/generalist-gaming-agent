"""v9-union must stay a reproducible superset of v7-synthesis and v6-complete."""
from __future__ import annotations

import json
import unittest
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
V9 = ROOT / "submissions" / "v9-union" / "gga-agent-v9-union.ipynb"
V7 = ROOT / "submissions" / "v7-synthesis" / "gga-v7-synthesis.ipynb"
V6 = ROOT / "submissions" / "v6-complete" / "gga-agent-v6-complete.ipynb"


def code(path: Path) -> str:
    nb = json.loads(path.read_text(encoding="utf-8"))
    parts = []
    for cell in nb["cells"]:
        if cell.get("cell_type") != "code":
            continue
        src = cell.get("source", "")
        parts.append("".join(src) if isinstance(src, list) else src)
    return "\n".join(parts)


class V9UnionTests(unittest.TestCase):
    def test_notebook_exists_and_is_valid_metadata(self):
        self.assertTrue(V9.is_file())
        meta = json.loads((V9.parent / "kernel-metadata.json").read_text())
        self.assertEqual(meta["id"], "sonnguyen10/gga-agent-v9-union")
        self.assertTrue(meta["enable_gpu"])
        self.assertFalse(meta["enable_internet"])
        self.assertEqual(meta["code_file"], V9.name)

    def test_contains_every_v7_marker(self):
        text = code(V9)
        for marker in ("ctl_color_mask", "def bfs", "def row_x", "def grid", "REFLECT",
                       "SCORE_STAGNANT", "ENDGAME_S", "UNSTICK"):
            self.assertIn(marker, text, marker)

    def test_contains_every_v6_only_hunk(self):
        text = code(V9)
        for marker in ("V5_TAP_GAP", "gap_ms = 140", "_v5_turn", "V5_ADAPTIVE_THINK",
                       "COACH_THINK_FAST", "V5_DEATH_LEARNED", "DEATH_RE", "V5_DRAG_FIX"):
            self.assertIn(marker, text, marker)

    def test_no_credential_literal(self):
        self.assertNotIn("KGAT_", V9.read_text(encoding="utf-8"))

    def test_v9_agent_cell_is_v7_plus_v6(self):
        v9 = code(V9)
        v7 = code(V7)
        v6 = code(V6)
        self.assertGreater(len(v9), len(v7))
        self.assertGreater(len(v9), len(v6))


if __name__ == "__main__":
    unittest.main()
