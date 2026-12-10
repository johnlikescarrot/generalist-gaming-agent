"""The v5 driver must parse Kaggle's CSV exactly and never submit a missing version.

These are the two failure modes that cost real quota in the live run: a score row
read from the wrong column, and a submission posted for a version that never ran.
"""
import pathlib
import tempfile
import unittest

import v5_submit

CSV = (
    "ref,fileName,date,description,status,publicScore,privateScore\n"
    "59568506,submission.parquet,2026-12-08 22:25:35.660000,GGA variant,SubmissionStatus.COMPLETE,0.403,\n"
    "59555397,submission.parquet,2026-12-08 16:11:14.737000,probe,SubmissionStatus.COMPLETE,0.369,\n"
    "59560000,submission.parquet,2026-12-10 09:00:00.000000,queued run,SubmissionStatus.PENDING,,\n"
)


class QuotaParsingTests(unittest.TestCase):
    def setUp(self):
        self._tmp = tempfile.TemporaryDirectory()
        self._old_ops = v5_submit.OPS
        v5_submit.OPS = pathlib.Path(self._tmp.name)

    def tearDown(self):
        v5_submit.OPS = self._old_ops
        self._tmp.cleanup()

    def _fake_run(self, args, timeout=600, pace=True):
        self.assertEqual(args[:3], ["kaggle", "competitions", "submissions"])
        return 0, CSV

    def test_columns_are_read_by_header(self):
        original = v5_submit.run
        v5_submit.run = self._fake_run
        try:
            q = v5_submit.quota()
        finally:
            v5_submit.run = original
        self.assertEqual([r["ref"] for r in q["rows"]], ["59568506", "59555397", "59560000"])
        self.assertEqual(q["rows"][0]["public"], "0.403")
        self.assertEqual(q["rows"][0]["status"], "SubmissionStatus.COMPLETE")
        self.assertEqual(q["pending"], 1)
        self.assertEqual(q["today"], 0 if not v5_submit.time.strftime("%Y-%m-%d") == "2026-12-10" else 1)

    def test_daily_cap_and_pending_count_from_the_same_rows(self):
        original = v5_submit.run
        v5_submit.run = self._fake_run
        try:
            q = v5_submit.quota()
        finally:
            v5_submit.run = original
        self.assertLessEqual(q["today"], 5)
        self.assertEqual(len(q["rows"]), 3)


class StateFileTests(unittest.TestCase):
    def test_records_are_namespaced_by_slug_and_mode(self):
        """Several candidates share the workflow, so no record may collide."""
        import os
        saved = {k: os.environ.get(k) for k in ("MODE", "SLUG")}
        try:
            os.environ["SLUG"] = "gga-agent-v5-guards"
            os.environ["MODE"] = "status"
            status = v5_submit.state_path().name
            os.environ["MODE"] = "full"
            full = v5_submit.state_path().name
            os.environ["SLUG"] = "gga-agent-v5-synthesis"
            other = v5_submit.state_path().name
            self.assertEqual(status, "gga-agent-v5-guards_status.json")
            self.assertEqual(full, "gga-agent-v5-guards_state.json")
            self.assertEqual(other, "gga-agent-v5-synthesis_state.json")
            self.assertNotEqual(status, full)
        finally:
            for k, v in saved.items():
                if v is None:
                    os.environ.pop(k, None)
                else:
                    os.environ[k] = v


class ScriptShapeTests(unittest.TestCase):
    def test_submit_requires_a_version_that_ran(self):
        src = pathlib.Path(v5_submit.__file__).read_text(encoding="utf-8")
        self.assertIn('if state != "complete":', src)
        self.assertIn('"-f", "submission.parquet"', src)
        self.assertIn("daily submission cap reached", src)
        self.assertNotIn("KGAT_", src)


if __name__ == "__main__":
    unittest.main()


class TransientErrorTests(unittest.TestCase):
    LOG = (
        "rerun=True\nserver interpreter: /usr/bin/python3.12\n"
        "Precaching: loaded 211 files (6.70 GB) in 3.28 seconds.\n"
        "AssertionError: CUDA unavailable\n"
    )

    def test_cuda_signature_is_recognised(self):
        self.assertEqual(v5_submit.transient_signature(self.LOG), "cuda unavailable")
        self.assertEqual(v5_submit.transient_signature("RuntimeError: CUDA driver invalid"), "cuda driver")

    def test_a_real_code_error_is_not_transient(self):
        self.assertEqual(v5_submit.transient_signature("NameError: name 'QwenAgent' is not defined"), "")

    def test_full_mode_rerolls_the_worker_before_giving_up(self):
        src = pathlib.Path(v5_submit.__file__).read_text(encoding="utf-8")
        self.assertIn("re-rolling the worker with a new version", src)
        self.assertIn("MAX_KERNEL_ATTEMPTS", src)
        self.assertIn("not submitting a version that did not run", src)
        self.assertIn("waiting 10 min for the pending slot", src)


class LogModeTests(unittest.TestCase):
    def test_log_mode_reports_the_signature_without_submitting(self):
        src = pathlib.Path(v5_submit.__file__).read_text(encoding="utf-8")
        self.assertIn('if mode == "log":', src)
        self.assertIn('step("log", signature=sig', src)
        # log mode must return before any submit path
        self.assertLess(src.index('if mode == "log":'), src.index('    ok = submit(ref, version)'))


class ReadyVersionTests(unittest.TestCase):
    def test_only_the_version_that_ran_is_remembered(self):
        import json
        import os
        import tempfile
        saved = {k: os.environ.get(k) for k in ("SLUG",)}
        old_ops = v5_submit.OPS
        try:
            with tempfile.TemporaryDirectory() as tmp:
                v5_submit.OPS = pathlib.Path(tmp)
                os.environ["SLUG"] = "gga-agent-v5-guards"
                self.assertIsNone(v5_submit.recall_ready("sonnguyen10/gga-agent-v5-guards"))
                v5_submit.remember_ready("sonnguyen10/gga-agent-v5-guards", 7)
                self.assertEqual(v5_submit.recall_ready("sonnguyen10/gga-agent-v5-guards"), 7)
                # a different kernel must not reuse it
                self.assertIsNone(v5_submit.recall_ready("sonnguyen10/gga-agent-v5-synthesis"))
                data = json.loads(v5_submit.ready_path().read_text())
                self.assertEqual(data["version"], 7)
        finally:
            v5_submit.OPS = old_ops
            for k, v in saved.items():
                if v is None:
                    os.environ.pop(k, None)
                else:
                    os.environ[k] = v


class AuditModeTests(unittest.TestCase):
    def test_audit_mode_never_pushes_or_submits(self):
        src = pathlib.Path(v5_submit.__file__).read_text(encoding="utf-8")
        self.assertIn('if mode == "audit":', src)
        self.assertLess(src.index('if mode == "audit":'), src.index('    if mode == "log":'))
        self.assertLess(src.index('if mode == "audit":'), src.index('    ok = submit(ref, version)'))

    def test_audit_refs_env_is_wired(self):
        wf = pathlib.Path(".github/workflows/v5-submit.yml").read_text(encoding="utf-8")
        self.assertIn("AUDIT_REFS: ${{ inputs.audit_refs }}", wf)
        self.assertIn("audit", wf)
