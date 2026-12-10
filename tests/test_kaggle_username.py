from __future__ import annotations

import os
import sys
import tempfile
import unittest
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parents[1] / "scripts"))


class UsernameResolutionTests(unittest.TestCase):
    def setUp(self):
        os.environ["KAGGLE_API_TOKEN"] = "dummy-token-for-tests"
        os.environ.pop("KAGGLE_USERNAME", None)

    def test_reads_dot_gga_username_file(self):
        import kaggle_session

        with tempfile.TemporaryDirectory() as tmp:
            root = Path(tmp)
            (root / ".gga").mkdir()
            (root / ".gga" / "username.txt").write_text("someone\n", encoding="utf-8")
            cwd = Path.cwd()
            os.chdir(root)
            try:
                self.assertEqual(kaggle_session._username_from_repo_files(), "someone")
            finally:
                os.chdir(cwd)

    def test_env_username_wins_over_files(self):
        import kaggle_session

        os.environ["KAGGLE_USERNAME"] = "from-env"
        try:
            self.assertEqual(kaggle_session.resolve_username("dummy", discover=False), "from-env")
        finally:
            os.environ.pop("KAGGLE_USERNAME", None)

    def test_manual_api_requires_a_username(self):
        import kaggle_session

        with tempfile.TemporaryDirectory() as tmp:
            cwd = Path.cwd()
            os.chdir(tmp)  # no committed state files here
            try:
                with self.assertRaises(kaggle_session.KaggleAuthError):
                    kaggle_session.manual_api(token="dummy", discover_username=False)
            finally:
                os.chdir(cwd)


if __name__ == "__main__":
    unittest.main()
