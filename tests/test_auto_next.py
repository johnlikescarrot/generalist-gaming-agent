from __future__ import annotations

import importlib.util
import sys
import unittest
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
SPEC = importlib.util.spec_from_file_location("auto_next", ROOT / "scripts" / "auto_next.py")
if SPEC is None or SPEC.loader is None:  # pragma: no cover
    raise RuntimeError("cannot load auto_next.py")
auto_next = importlib.util.module_from_spec(SPEC)
sys.modules.setdefault("auto_next", auto_next)
SPEC.loader.exec_module(auto_next)


class AutoNextTests(unittest.TestCase):
    def test_candidates_are_ordered_by_priority(self):
        rows = auto_next.candidates()
        self.assertTrue(rows, "research/candidates.json must not be empty")
        priorities = [int(row.get("priority", 999)) for row in rows]
        self.assertEqual(priorities, sorted(priorities))
        for row in rows:
            self.assertTrue((ROOT / row["dir"]).is_dir(), row["dir"])
            self.assertTrue(auto_next.candidate_notebook(row).is_file(), row["dir"])

    def test_pending_and_quota_counting(self):
        rows = [
            {"status": "SubmissionStatus.PENDING", "date": "2026-01-01 00:00:00.0", "publicScore": ""},
            {"status": "SubmissionStatus.COMPLETE", "date": "2026-01-01 00:00:00.0", "publicScore": "0.403"},
        ]
        self.assertEqual(auto_next.pending_count(rows), 1)
        self.assertEqual(auto_next.used_today(rows), 0)  # dates are in the past

    def test_ref_of_accepts_full_refs(self):
        self.assertEqual(auto_next.ref_of("owner/slug"), "owner/slug")


if __name__ == "__main__":
    unittest.main()
