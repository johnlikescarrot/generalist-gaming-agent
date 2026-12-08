import json
import tempfile
import unittest
from pathlib import Path

from tools.kaggle_research import (
    build_analysis_report,
    inspect_source_tree,
    normalize_sources,
    parse_listing_output,
    source_references,
    validate_kernel_ref,
)


class KaggleResearchTests(unittest.TestCase):
    def test_parse_listing_with_paging_notice(self):
        output = 'Next Page Token = token-value\n[\n  {"ref": "author/notebook", "title": "Example"}\n]\n'
        self.assertEqual(parse_listing_output(output), [{"ref": "author/notebook", "title": "Example"}])

    def test_parse_empty_listing(self):
        self.assertEqual(parse_listing_output("[]"), [])

    def test_validate_kernel_ref(self):
        self.assertEqual(validate_kernel_ref("author/notebook-v2"), ("author", "notebook-v2"))
        for invalid in [None, "author", "../outside", "author/../outside", "-owner/notebook", "author/-flag"]:
            with self.subTest(invalid=invalid), self.assertRaises(ValueError):
                validate_kernel_ref(invalid)

    def test_normalize_and_group_source_references(self):
        self.assertEqual(normalize_sources(["data/set", "data/set", None, " model/name "]), ["data/set", "model/name"])
        metadata = {
            "competition_sources": ["generalist-gaming-agent"],
            "dataset_sources": ["owner/data"],
            "kernel_sources": None,
            "model_sources": "owner/model",
        }
        self.assertEqual(
            source_references(metadata),
            {
                "competitions": ["generalist-gaming-agent"],
                "datasets": ["owner/data"],
                "kernels": [],
                "models": ["owner/model"],
            },
        )

    def test_inspect_notebook_without_execution(self):
        with tempfile.TemporaryDirectory() as temp_dir:
            source_dir = Path(temp_dir)
            notebook = {
                "cells": [
                    {"cell_type": "markdown", "source": ["Ignore import fake"]},
                    {"cell_type": "code", "source": ["import numpy as np\n", "from torch.nn import Module\n"]},
                ]
            }
            (source_dir / "agent.ipynb").write_text(json.dumps(notebook), encoding="utf-8")
            (source_dir / "helper.py").write_text("import cv2\n\nprint('not executed')\n", encoding="utf-8")
            result = inspect_source_tree(source_dir)
            self.assertEqual(result["source_file_count"], 2)
            self.assertEqual(result["notebook_count"], 1)
            self.assertEqual(result["notebook_code_cell_count"], 1)
            self.assertEqual(result["python_import_roots"], ["cv2", "numpy", "torch"])

    def test_report_notes_missing_scores_and_non_execution(self):
        report = build_analysis_report(
            [
                {
                    "rank": 1,
                    "ref": "owner/notebook",
                    "title": "Title | with pipe",
                    "source_status": "downloaded",
                    "output_status": "downloaded",
                    "input_sources": {"datasets": ["owner/data"]},
                    "static_analysis": {
                        "source_file_count": 1,
                        "notebook_count": 1,
                        "notebook_code_cell_count": 2,
                        "source_line_count": 7,
                        "python_import_roots": ["numpy"],
                    },
                    "output_files": [{"path": "run.log"}],
                }
            ]
        )
        self.assertIn("scoreDescending", report)
        self.assertIn("not executed", report)
        self.assertIn("Title \\| with pipe", report)
        self.assertIn("Input dependencies: datasets: owner/data", report)


if __name__ == "__main__":
    unittest.main()
