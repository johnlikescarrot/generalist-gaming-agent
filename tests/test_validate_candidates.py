import json
import tempfile
import unittest
from pathlib import Path

import validate_candidates as validation


class ValidateCandidatesTests(unittest.TestCase):
    def test_compile_notebook_accepts_writefile_and_server_cells(self):
        notebook = {
            "cells": [
                {"cell_type": "code", "source": ["%%writefile /tmp/module.py\n", "value = 1\n"]},
                {
                    "cell_type": "code",
                    "source": [
                        "from pathlib import Path\n",
                        "Path('/kaggle/working/agent.py').write_text('from __main__ import Agent\\n')\n",
                        "from kaggle_evaluation.gga.gga_inference_server import GGAInferenceServer\n",
                        "GGAInferenceServer().run()\n",
                    ],
                },
            ]
        }
        with tempfile.TemporaryDirectory() as temporary:
            path = Path(temporary) / "candidate.ipynb"
            path.write_text(json.dumps(notebook), encoding="utf-8")
            result = validation.compile_notebook(path)
        self.assertEqual(result["code_cells"], 2)
        self.assertEqual(result["writefile_cells"], 1)
        self.assertEqual(len(result["sha256"]), 64)

    def test_compile_notebook_rejects_syntax_errors(self):
        notebook = {"cells": [{"cell_type": "code", "source": ["def broken(:\n"]}]}
        with tempfile.TemporaryDirectory() as temporary:
            path = Path(temporary) / "candidate.ipynb"
            path.write_text(json.dumps(notebook), encoding="utf-8")
            with self.assertRaisesRegex(ValueError, "does not compile"):
                validation.compile_notebook(path)

    def test_candidate_notebook_uses_metadata_code_file(self):
        with tempfile.TemporaryDirectory() as temporary:
            directory = Path(temporary)
            selected = directory / "selected.ipynb"
            (directory / "stale-copy.ipynb").write_text("{}", encoding="utf-8")
            selected.write_text("{}", encoding="utf-8")
            self.assertEqual(
                validation.candidate_notebook(directory, {"code_file": "selected.ipynb"}),
                selected,
            )
            with self.assertRaisesRegex(ValueError, "unsafe metadata code_file"):
                validation.candidate_notebook(directory, {"code_file": "../selected.ipynb"})


if __name__ == "__main__":
    unittest.main()
