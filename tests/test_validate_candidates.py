import json
import tempfile
import unittest
from pathlib import Path
from unittest.mock import patch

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

    def test_validate_candidate_accepts_named_notebook_in_multi_notebook_directory(self):
        with tempfile.TemporaryDirectory() as temporary:
            root = Path(temporary)
            directory = root / "submissions" / "v1"
            directory.mkdir(parents=True)
            code = "from pathlib import Path\nPath('/kaggle/working/agent.py').write_text('class Agent: pass')\nfrom kaggle_evaluation.gga.gga_inference_server import GGAInferenceServer\nGGAInferenceServer().run()\n"
            for name in ("chosen.ipynb", "extra.ipynb"):
                (directory / name).write_text(
                    json.dumps({"cells": [{"cell_type": "code", "source": ["%%writefile /kaggle/working/agent.py\n", "class Agent: pass\n"]}, {"cell_type": "code", "source": [code]}]}),
                    encoding="utf-8",
                )
            (directory / "kernel-metadata.json").write_text(json.dumps({
                "kernel_type": "notebook", "enable_gpu": True, "enable_internet": False,
                "competition_sources": ["generalist-gaming-agent"], "dataset_sources": ["d/p"],
                "model_sources": ["m/model"], "kernel_sources": ["k/kernel"],
            }), encoding="utf-8")
            candidate = {"candidate": "v1", "dir": "submissions/v1", "notebook": "chosen.ipynb"}
            with patch.object(validation, "ROOT", root):
                result = validation.validate_candidate(candidate)
            self.assertTrue(result["notebook"].endswith("chosen.ipynb"))

    def test_compile_notebook_rejects_syntax_errors(self):
        notebook = {"cells": [{"cell_type": "code", "source": ["def broken(:\n"]}]}
        with tempfile.TemporaryDirectory() as temporary:
            path = Path(temporary) / "candidate.ipynb"
            path.write_text(json.dumps(notebook), encoding="utf-8")
            with self.assertRaisesRegex(ValueError, "does not compile"):
                validation.compile_notebook(path)


if __name__ == "__main__":
    unittest.main()
