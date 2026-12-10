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


class StatePublicationTests(unittest.TestCase):
    def _state(self, pending: int, scores: list[str]) -> dict:
        rows = [
            {"ref": str(i), "status": "SubmissionStatus.PENDING" if i < pending else "SubmissionStatus.COMPLETE",
             "publicScore": "", "date": "2026-01-01 00:00:00.0", "description": "d"}
            for i in range(pending)
        ] + [
            {"ref": f"s{i}", "status": "SubmissionStatus.COMPLETE", "publicScore": s,
             "date": "2026-01-01 00:00:00.0", "description": "d"}
            for i, s in enumerate(scores)
        ]
        return {"at": "2026-01-01T00:00:00Z", "pending": pending, "used_today": 1,
                "best_public": 0.403, "submissions": rows}

    def test_fingerprint_tracks_pending_and_scores(self):
        a = auto_next.fingerprint(self._state(2, ["0.403"]))
        b = auto_next.fingerprint(self._state(1, ["0.403"]))
        c = auto_next.fingerprint(self._state(2, ["0.403", "0.450"]))
        self.assertNotEqual(a, b)
        self.assertNotEqual(a, c)
        self.assertEqual(a, auto_next.fingerprint(self._state(2, ["0.403"])))

    def test_write_state_only_is_idempotent(self):
        import tempfile

        with tempfile.TemporaryDirectory() as tmp:
            saved = auto_next.OPS
            auto_next.OPS = Path(tmp)
            try:
                state = self._state(2, ["0.403"])
                auto_next.write_state_only(state, "t1", "b")
                first = (Path(tmp) / "pr_title.txt").read_text().strip()
                (Path(tmp) / "pr_title.txt").unlink()
                auto_next.write_state_only(state, "t2", "b")
                self.assertFalse((Path(tmp) / "pr_title.txt").exists())
                auto_next.write_state_only(self._state(1, ["0.403"]), "t3", "b")
                self.assertTrue((Path(tmp) / "pr_title.txt").exists())
                self.assertEqual(first, "t1")
            finally:
                auto_next.OPS = saved

    def test_scores_file_is_score_ordered(self):
        import tempfile

        with tempfile.TemporaryDirectory() as tmp:
            saved = auto_next.OPS
            auto_next.OPS = Path(tmp)
            try:
                rows = [
                    {"ref": "1", "status": "SubmissionStatus.COMPLETE", "publicScore": "0.321",
                     "date": "2026-01-01", "description": "low"},
                    {"ref": "2", "status": "SubmissionStatus.COMPLETE", "publicScore": "0.403",
                     "date": "2026-01-02", "description": "high"},
                    {"ref": "3", "status": "SubmissionStatus.PENDING", "publicScore": "",
                     "date": "2026-01-03", "description": "waiting"},
                ]
                auto_next.write_scores(rows)
                text = (Path(tmp) / "scores.md").read_text()
                self.assertLess(text.index("0.403"), text.index("0.321"))
                self.assertLess(text.index("0.321"), text.index("pending"))
            finally:
                auto_next.OPS = saved


class SubmitPathTests(unittest.TestCase):
    """A --no-run save cannot be submitted; the flow must really run the kernel."""

    SOURCE = (ROOT / "scripts" / "auto_next.py").read_text(encoding="utf-8")

    def test_push_executes_the_notebook(self):
        body = self.SOURCE[self.SOURCE.index("def submit_candidate("):]
        push_lines = [line for line in body.splitlines() if '"kernels", "push"' in line]
        self.assertTrue(push_lines, "submit_candidate must push the kernel")
        for line in push_lines:
            self.assertNotIn("--no-run", line)

    def test_waits_for_the_version_before_submitting(self):
        body = self.SOURCE[self.SOURCE.index("def submit_candidate("):]
        self.assertIn('"kernels", "status"', body)
        self.assertLess(body.index('"kernels", "status"'), body.index('"competitions", "submit"'))

    def test_retries_when_the_gpu_pool_is_busy(self):
        body = self.SOURCE[self.SOURCE.index("def submit_candidate("):]
        self.assertIn("Maximum batch GPU session count", body)
        self.assertIn("time.sleep(180)", body)
