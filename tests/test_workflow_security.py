from __future__ import annotations

import base64
import os
import re
import subprocess
import sys
import tempfile
import unittest
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
WORKFLOWS = ROOT / ".github" / "workflows"
TOKEN_LITERAL = re.compile(r"KGAT_[A-Za-z0-9_-]{20,}")
BASE64_CANDIDATE = re.compile(r"(?<![A-Za-z0-9+/])[A-Za-z0-9+/]{24,}={0,2}(?![A-Za-z0-9+/])")


def contains_encoded_kaggle_token(text: str) -> bool:
    """Detect base64-wrapped Kaggle credentials without exposing the value."""
    for candidate in BASE64_CANDIDATE.findall(text):
        padded = candidate + "=" * ((-len(candidate)) % 4)
        try:
            decoded = base64.b64decode(padded, validate=True)
        except (ValueError, base64.binascii.Error):
            continue
        if b"KGAT_" in decoded:
            return True
    return False


class WorkflowSecurityTests(unittest.TestCase):
    def test_no_kaggle_token_literal_or_dispatch_input(self):
        token_inputs = re.compile(r"^\s+kaggle_(?:api_)?token\s*:", re.MULTILINE)
        token_input_refs = re.compile(r"inputs\.kaggle_(?:api_)?token", re.IGNORECASE)
        encoded_token_env = re.compile(r"^\s*KAGGLE_TOK_B64\s*:\s*[A-Za-z0-9+/=]{20,}", re.MULTILINE)
        inline_secret_fallback = re.compile(r"secrets\.KAGGLE_API_TOKEN\s*\|\|\s*['\"]")
        for path in WORKFLOWS.glob("*.yml"):
            text = path.read_text(encoding="utf-8")
            with self.subTest(workflow=path.name):
                self.assertIsNone(TOKEN_LITERAL.search(text), "credential-like literal found in workflow")
                self.assertIsNone(token_inputs.search(text), "Kaggle token must not be a dispatch input")
                self.assertIsNone(token_input_refs.search(text), "workflow must not resolve Kaggle credentials from inputs")
                self.assertIsNone(encoded_token_env.search(text), "encoded Kaggle token found in workflow")
                self.assertIsNone(inline_secret_fallback.search(text), "inline credential fallback found")

    def test_no_base64_encoded_kaggle_token_in_workflows(self):
        for path in WORKFLOWS.glob("*.yml"):
            with self.subTest(workflow=path.name):
                self.assertFalse(
                    contains_encoded_kaggle_token(path.read_text(encoding="utf-8")),
                    "base64-encoded Kaggle token found in workflow",
                )

    def test_encoded_token_detector_catches_a_synthetic_token_shape(self):
        encoded = base64.b64encode(b"KGAT_" + b"x" * 24).decode("ascii")
        self.assertTrue(contains_encoded_kaggle_token(f"TOKEN_B64: {encoded}"))
        self.assertFalse(contains_encoded_kaggle_token("ordinary workflow text"))

    def test_workflow_token_bindings_use_only_the_repository_secret(self):
        for path in WORKFLOWS.glob("*.yml"):
            for line_number, line in enumerate(path.read_text(encoding="utf-8").splitlines(), 1):
                if not re.match(r"^\s*KAGGLE_API_TOKEN\s*:", line):
                    continue
                value = line.split(":", 1)[1].strip()
                with self.subTest(workflow=path.name, line=line_number):
                    self.assertEqual(value, "${{ secrets.KAGGLE_API_TOKEN }}")

    def test_kaggle_environment_helper_has_no_encoded_token_fallback(self):
        helper = (ROOT / "scripts" / "kaggle_env.sh").read_text(encoding="utf-8")
        self.assertNotIn("KAGGLE_TOK_B64", helper)
        self.assertIn("KAGGLE_API_TOKEN is required", helper)

    def test_kaggle_env_refuses_missing_or_malformed_secret(self):
        helper = ROOT / "scripts" / "kaggle_env.sh"
        for token in (None, "not-a-kaggle-token"):
            with self.subTest(token_present=token is not None), tempfile.TemporaryDirectory() as home:
                env = os.environ.copy()
                env["HOME"] = home
                env.pop("KAGGLE_API_TOKEN", None)
                if token is not None:
                    env["KAGGLE_API_TOKEN"] = token
                result = subprocess.run(
                    ["bash", "-c", f"source {helper}"],
                    cwd=ROOT,
                    env=env,
                    capture_output=True,
                    text=True,
                    check=False,
                )
                self.assertNotEqual(result.returncode, 0)
                self.assertFalse((Path(home) / ".kaggle" / "access_token").exists())

    def test_auth_and_workflow_edits_do_not_auto_run_legacy_kaggle_jobs(self):
        for name in ("analyze_entries.yml", "fetch_entries.yml"):
            text = (WORKFLOWS / name).read_text(encoding="utf-8")
            with self.subTest(workflow=name):
                self.assertNotIn(f"      - '.github/workflows/{name}'", text)
        hpa = (WORKFLOWS / "gga_hpa_run.yml").read_text(encoding="utf-8")
        self.assertNotIn("      - 'scripts/kaggle_env.sh'", hpa)
        self.assertNotIn("      - '.github/workflows/gga_hpa_run.yml'", hpa)

    def test_submission_is_manual_and_opt_in(self):
        push_submit = (WORKFLOWS / "push-submit.yml").read_text(encoding="utf-8")
        publish_submit = (WORKFLOWS / "publish-submit.yml").read_text(encoding="utf-8")
        gga = (WORKFLOWS / "gga.yml").read_text(encoding="utf-8")
        self.assertIn("default: false", push_submit)
        self.assertNotIn("eval ", push_submit)
        self.assertNotIn("success() || failure()", publish_submit)
        self.assertNotRegex(gga, re.compile(r"^  push:", re.MULTILINE))
        self.assertIn("secrets.KAGGLE_API_TOKEN", gga)

    def test_submission_workflow_supplies_known_kernel_owner(self):
        workflow = (WORKFLOWS / "submit-candidate.yml").read_text(encoding="utf-8")
        self.assertIn("KAGGLE_USERNAME: ${{ secrets.KAGGLE_USERNAME || 'sonnguyen10' }}", workflow)

    def test_push_script_rejects_paths_outside_submissions(self):
        result = subprocess.run(
            [
                sys.executable,
                str(ROOT / "scripts" / "push_and_submit.py"),
                "--dir",
                "../../tmp",
                "--title",
                "test",
                "--slug",
                "valid-slug",
                "--wait-min",
                "1",
            ],
            cwd=ROOT,
            capture_output=True,
            text=True,
            check=False,
        )
        self.assertNotEqual(result.returncode, 0)
        self.assertIn("repository", result.stderr + result.stdout)

    def test_publish_script_rejects_paths_outside_repository(self):
        # The helper is deliberately exercised in a subprocess so its top-level
        # CLI/import state cannot trigger any Kaggle API operation.
        command = (
            "from scripts.kaggle_publish import repository_path; "
            "repository_path('../../tmp', 'NOTEBOOK_PATH')"
        )
        result = subprocess.run(
            [sys.executable, "-c", command],
            cwd=ROOT,
            capture_output=True,
            text=True,
            check=False,
        )
        self.assertNotEqual(result.returncode, 0)
        self.assertIn("repository", result.stderr + result.stdout)


if __name__ == "__main__":
    unittest.main()
