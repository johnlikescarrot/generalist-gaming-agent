from __future__ import annotations

import json
import tempfile
import unittest
from datetime import datetime, timedelta, timezone
from pathlib import Path
from unittest.mock import patch

import submit_candidate
from kaggle_utils import write_json


class SubmitCandidateTests(unittest.TestCase):
    def test_normalize_model_source(self):
        self.assertEqual(
            submit_candidate.normalize_model_source("owner/model"),
            "owner/model/transformers/default/1",
        )
        full = "owner/model/transformers/default/3"
        self.assertEqual(submit_candidate.normalize_model_source(full), full)

    def test_status_name(self):
        self.assertEqual(submit_candidate.status_name("KernelWorkerStatus.COMPLETE"), "COMPLETE")
        self.assertEqual(submit_candidate.status_name("KERNEL_WORKER_STATUS_RUNNING"), "RUNNING")

    def test_recent_submission_count_uses_rolling_24h(self):
        now = datetime(2026, 12, 8, 12, tzinfo=timezone.utc)
        rows = [
            {"date": (now - timedelta(hours=1)).isoformat()},
            {"date": (now - timedelta(hours=25)).isoformat()},
            {"date": (now - timedelta(hours=2)).isoformat()},
        ]
        self.assertEqual(submit_candidate.recent_submission_count(rows, now), 2)

    def test_prepare_kernel_dir_writes_private_offline_gpu_metadata(self):
        with tempfile.TemporaryDirectory() as tmp:
            root = Path(tmp)
            source = root / "submissions" / "v2"
            source.mkdir(parents=True)
            write_json(source / "gga-high-performance.ipynb", {"cells": []})
            write_json(source / "kernel-metadata.json", {"model_sources": ["owner/model"]})
            candidate = {"candidate": "v2", "dir": "submissions/v2"}
            with patch.object(submit_candidate, "ROOT", root):
                target, metadata = submit_candidate.prepare_kernel_dir(
                    candidate, "tester", "gga-high-performance-v2", "GGA high performance v2"
                )
            self.assertEqual(metadata["id"], "tester/gga-high-performance-v2")
            self.assertIs(metadata["is_private"], True)
            self.assertIs(metadata["enable_internet"], False)
            self.assertIs(metadata["enable_gpu"], True)
            self.assertEqual(metadata["machine_shape"], "NvidiaRtxPro6000")
            self.assertEqual(metadata["model_sources"], ["owner/model/transformers/default/1"])
            self.assertTrue((target / "kernel-metadata.json").exists())

    def test_candidate_notebook_selects_explicit_file_in_multi_notebook_directory(self):
        with tempfile.TemporaryDirectory() as tmp:
            root = Path(tmp)
            source = root / "submissions" / "v1"
            source.mkdir(parents=True)
            selected = source / "candidate.ipynb"
            selected.write_text("{}", encoding="utf-8")
            (source / "historical.ipynb").write_text("{}", encoding="utf-8")
            with patch.object(submit_candidate, "ROOT", root):
                result = submit_candidate.candidate_notebook(
                    {"candidate": "v1", "dir": "submissions/v1", "notebook": "candidate.ipynb"}
                )
            self.assertEqual(result, selected)

    def test_candidate_notebook_rejects_path_traversal(self):
        with tempfile.TemporaryDirectory() as tmp:
            root = Path(tmp)
            source = root / "submissions" / "v1"
            source.mkdir(parents=True)
            (root / "escape.ipynb").write_text("{}", encoding="utf-8")
            with patch.object(submit_candidate, "ROOT", root):
                with self.assertRaisesRegex(ValueError, "Invalid notebook path"):
                    submit_candidate.candidate_notebook(
                        {"candidate": "v1", "dir": "submissions/v1", "notebook": "../../escape.ipynb"}
                    )

    def test_select_candidate_skips_submitted_hash(self):
        with tempfile.TemporaryDirectory() as tmp:
            root = Path(tmp)
            source = root / "submissions" / "v2"
            source.mkdir(parents=True)
            notebook = source / "gga-high-performance.ipynb"
            write_json(notebook, {"cells": []})
            write_json(
                root / "research" / "candidates.json",
                [{"candidate": "v2", "dir": "submissions/v2", "priority": 1}],
            )
            digest = submit_candidate.notebook_hash(notebook)
            ledger = {"submissions": [{"notebook_sha256": digest, "submission_ref": 123}]}
            with patch.object(submit_candidate, "ROOT", root), patch.object(submit_candidate, "CANDIDATES", root / "research" / "candidates.json"):
                self.assertIsNone(submit_candidate.select_candidate("", ledger))
                self.assertEqual(submit_candidate.select_candidate("v2", ledger)["candidate"], "v2")


if __name__ == "__main__":
    unittest.main()
