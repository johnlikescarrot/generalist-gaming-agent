"""task_full must push with execution: a --no-run version cannot be submitted.

CreateCodeSubmission answers 400 for a kernel version that never wrote the
competition outputs (observed twice on 2026-12-10), so the full task has to run
the notebook on the GPU before waiting and submitting. This guards the flag
against a silent regression back to --no-run.
"""
import pathlib
import unittest

ROOT = pathlib.Path(__file__).resolve().parents[1]
SRC = (ROOT / "scripts" / "ops_task.py").read_text(encoding="utf-8")


def _task_full_body() -> str:
    start = SRC.index("def task_full(")
    end = SRC.index("\ndef ", start + 1)
    return SRC[start:end]


class OpsTaskFullTests(unittest.TestCase):
    def test_full_pushes_with_execute(self):
        body = _task_full_body()
        self.assertIn("execute=True", body)
        self.assertNotIn("execute=False", body)
        # main() calls task_full(..., execute=True); the kwarg must exist.
        self.assertIn("execute: bool = True", body)

    def test_full_waits_for_the_run_before_submitting(self):
        body = _task_full_body()
        self.assertIn("wait_version", body)
        self.assertIn("task_submit", body)
        self.assertLess(body.index("wait_version"), body.index("task_submit"))

    def test_full_retries_a_blocked_gpu_slot(self):
        body = _task_full_body()
        self.assertIn("blocked_gpu_slots", body)
        self.assertIn("time.sleep(120)", body)

    def test_full_repushes_after_a_failed_run(self):
        body = _task_full_body()
        self.assertIn("attempts = 3", body)
        self.assertIn("re-pushing", body)


if __name__ == "__main__":
    unittest.main()
