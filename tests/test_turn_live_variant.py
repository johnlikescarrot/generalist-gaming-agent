from __future__ import annotations

import ast
import json
import unittest
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
BASELINE = ROOT / "submissions" / "baseline-v1" / "gga-agent-0-429.ipynb"
CANDIDATE = ROOT / "submissions" / "v4_turn_live_bailout" / "gga-v4-turn-live-bailout.ipynb"


def source(cell: dict) -> str:
    value = cell.get("source", "")
    return "".join(value) if isinstance(value, list) else str(value)


def code_cells(path: Path) -> list[str]:
    notebook = json.loads(path.read_text(encoding="utf-8"))
    return [source(cell) for cell in notebook.get("cells", []) if cell.get("cell_type") == "code"]


class TurnLiveCandidateTests(unittest.TestCase):
    def test_candidate_is_one_behavioral_code_cell_delta_from_top_public_baseline(self):
        baseline = code_cells(BASELINE)
        candidate = code_cells(CANDIDATE)
        self.assertEqual(len(candidate), len(baseline))
        changed = [(old, new) for old, new in zip(baseline, candidate) if old != new]
        self.assertEqual(len(changed), 1, "keep this candidate a one-cell, one-factor experiment")

        patched_cell = changed[0][1]
        self.assertIn("TURN_LIVE_FRAMES = 4", patched_cell)
        self.assertIn("if self.turn_live_frames >= TURN_LIVE_FRAMES:", patched_cell)
        self.assertIn("self.turn_hold, self.turn_ops, self.turn_until = False, None, None", patched_cell)
        self.assertNotIn("turn_replays", patched_cell, "the unscored V34 replay cap is intentionally not bundled")
        ast.parse(patched_cell)

    def test_live_motion_counter_is_reset_in_per_game_state(self):
        patched_cell = next(cell for cell in code_cells(CANDIDATE) if "class QwenAgent" in cell)
        tree = ast.parse(patched_cell)
        qwen = next(node for node in tree.body if isinstance(node, ast.ClassDef) and node.name == "QwenAgent")
        new_game = next(
            node for node in qwen.body
            if isinstance(node, (ast.FunctionDef, ast.AsyncFunctionDef)) and node.name == "_new_game"
        )
        reset_found = any(
            isinstance(node, ast.Assign)
            and any(
                isinstance(target, ast.Attribute)
                and isinstance(target.value, ast.Name)
                and target.value.id == "self"
                and target.attr == "turn_live_frames"
                for target in node.targets
            )
            and isinstance(node.value, ast.Constant)
            and node.value.value == 0
            for node in new_game.body
        )
        self.assertTrue(reset_found, "one Agent instance is reused across games; reset state per game")

    def test_candidate_metadata_remains_offline_gpu_competition_kernel(self):
        metadata_path = CANDIDATE.parent / "kernel-metadata.json"
        metadata = json.loads(metadata_path.read_text(encoding="utf-8"))
        self.assertEqual(metadata["code_file"], CANDIDATE.name)
        self.assertIs(metadata["enable_gpu"], True)
        self.assertIs(metadata["enable_internet"], False)
        self.assertEqual(metadata["competition_sources"], ["generalist-gaming-agent"])
        self.assertTrue(metadata["dataset_sources"])
        self.assertTrue(metadata["model_sources"])
        self.assertTrue(metadata["kernel_sources"])


if __name__ == "__main__":
    unittest.main()
