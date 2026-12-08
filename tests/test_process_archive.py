from __future__ import annotations

import json
import tempfile
import unittest
from pathlib import Path

from process_archive import build_candidate, code_of, select_entries, summarize, validate_candidate
from kaggle_utils import write_json


def make_notebook(path: Path, ref: str = "owner/notebook"):
    notebook = {
        "cells": [
            {"cell_type": "markdown", "source": [f"# Derived from {ref}\n"], "metadata": {}},
            {
                "cell_type": "code",
                "source": ["%%writefile /kaggle/working/agent.py\n", "from gga.protocol import Action\n", "class Agent:\n", "    def step(self, obs, tools):\n", "        return Action(tool='skip', params={})\n"],
                "metadata": {},
                "outputs": [],
                "execution_count": None,
            },
            {
                "cell_type": "code",
                "source": ["from kaggle_evaluation.gga.gga_inference_server import GGAInferenceServer\n", "server = GGAInferenceServer()\n", "server.run()\n"],
                "metadata": {},
                "outputs": [],
                "execution_count": None,
            },
        ],
        "metadata": {},
        "nbformat": 4,
        "nbformat_minor": 5,
    }
    write_json(path, notebook)
    write_json(path.parent / "kernel-metadata.json", {"id": ref, "dataset_sources": ["dfranzen/pennyroyal-v253"]})


class ProcessArchiveTests(unittest.TestCase):
    def test_summarize_detects_backbone(self):
        with tempfile.TemporaryDirectory() as tmp:
            path = Path(tmp) / "owner" / "notebook.ipynb"
            path.parent.mkdir()
            make_notebook(path)
            notebook = json.loads(path.read_text())
            notebook["cells"][1]["source"].insert(0, "COACH_CTX = 64000\nACT_SECONDS = 0.25\n")
            write_json(path, notebook)
            row = summarize(path, "owner/notebook", 0.429)
            self.assertTrue(row["has_agent_write"])
            self.assertTrue(row["has_server"])
            self.assertEqual(row["constants"]["COACH_CTX"], "64000")
            self.assertEqual(row["score"], 0.429)

    def test_select_entries_matches_metadata(self):
        with tempfile.TemporaryDirectory() as tmp:
            path = Path(tmp) / "flat.ipynb"
            make_notebook(path, "owner/notebook")
            selected, unmatched = select_entries([path], [{"ref": "owner/notebook", "score": 0.429}])
            self.assertEqual(selected[0]["ref"], "owner/notebook")
            self.assertFalse(selected[0].get("missing", False))
            self.assertEqual(unmatched, [])

    def test_candidate_preserves_policy_and_adds_guard(self):
        with tempfile.TemporaryDirectory() as tmp:
            root = Path(tmp)
            path = root / "flat.ipynb"
            make_notebook(path, "owner/notebook")
            selected, _ = select_entries([path], [{"ref": "owner/notebook", "score": 0.429}])
            output = root / "candidate"
            result = build_candidate(selected, output)
            self.assertEqual(result["baseline"]["ref"], "owner/notebook")
            validate_candidate(output)
            code = code_of(json.loads((output / "gga-high-performance.ipynb").read_text()))
            self.assertIn("_gga_v2_guard_action", code)
            self.assertIn("super().step(obs, tools)", code)
            metadata = json.loads((output / "kernel-metadata.json").read_text())
            self.assertIs(metadata["enable_internet"], False)
            self.assertNotIn("id", metadata)


if __name__ == "__main__":
    unittest.main()
