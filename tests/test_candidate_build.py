from __future__ import annotations

import json
import subprocess
import sys
import unittest
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]


class CandidateBuildTests(unittest.TestCase):
    def test_kernel_metadata_targets_the_candidate(self):
        metadata = json.loads((ROOT / "notebook/kernel-metadata.json").read_text())
        self.assertEqual(metadata["code_file"], "gga_submission.ipynb")
        self.assertTrue((ROOT / "notebook" / metadata["code_file"]).is_file())

    def test_checked_in_submission_is_reproducible(self):
        result = subprocess.run(
            [sys.executable, "ci/build_candidate.py", "--check"],
            cwd=ROOT,
            capture_output=True,
            text=True,
            check=False,
        )
        self.assertEqual(result.returncode, 0, result.stdout + result.stderr)
        self.assertIn("reproducible and in sync", result.stdout)

    def test_v5_synthesis_candidate_is_reproducible(self):
        result = subprocess.run(
            [sys.executable, "scripts/build_v5_synthesis.py", "--check"],
            cwd=ROOT,
            capture_output=True,
            text=True,
            check=False,
        )
        self.assertEqual(result.returncode, 0, result.stdout + result.stderr)
        self.assertIn("reproducible and in sync", result.stdout)


if __name__ == "__main__":
    unittest.main()
