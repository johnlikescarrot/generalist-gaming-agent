import importlib.util
import json
import subprocess
import tempfile
import types
import unittest
from pathlib import Path
from unittest.mock import patch

ROOT = Path(__file__).resolve().parents[1]


def load_module(name, path):
    spec = importlib.util.spec_from_file_location(name, path)
    module = importlib.util.module_from_spec(spec)
    assert spec and spec.loader
    spec.loader.exec_module(module)
    return module


collector = load_module("collect_top10", ROOT / "tools" / "collect_top10.py")
analyzer = load_module("analyze_top10", ROOT / "tools" / "analyze_top10.py")


class CollectionHelpersTest(unittest.TestCase):
    def test_parse_json_with_pagination_prefix(self):
        text = 'Next Page Token = abc123\n[{"ref":"owner/entry","title":"Top"}]'
        rows = collector.parse_kernel_list(text)
        self.assertEqual(rows[0]["ref"], "owner/entry")
        self.assertEqual(rows[0]["title"], "Top")

    def test_parse_kernel_object_envelope(self):
        text = json.dumps({"kernels": [{"ref": "https://www.kaggle.com/code/a/b"}]})
        rows = collector.parse_kernel_list(text)
        self.assertEqual(rows[0]["ref"], "a/b")

    def test_score_enrichment_pins_best_public_version(self):
        fake = types.SimpleNamespace(
            fetch_public_score=lambda ref: {"score": 0.429, "best_version": 7, "source": ref}
        )
        with patch.dict("sys.modules", {"kaggle_utils": fake}):
            row = collector.enrich_public_score({"ref": "owner/entry"})
        self.assertEqual(row["numeric_score"], 0.429)
        self.assertEqual(row["best_version"], 7)
        self.assertEqual(row["download_ref"], "owner/entry/7")

    def test_cli_retries_429_with_capped_backoff(self):
        collector._LAST_KAGGLE_CALL = 0.0
        limited = subprocess.CompletedProcess(["kaggle"], 1, stdout="", stderr="429 Too Many Requests")
        success = subprocess.CompletedProcess(["kaggle"], 0, stdout="ok", stderr="")
        with (
            patch.object(collector.subprocess, "run", side_effect=[limited, success]) as run,
            patch.object(collector.time, "sleep") as sleep,
        ):
            result = collector.run_kaggle(
                ["kernels", "list"], env={"KAGGLE_PACE_SECONDS": "0"}, token="secret"
            )
        self.assertEqual(run.call_count, 2)
        sleep.assert_called_once_with(60)
        self.assertEqual(result.returncode, 0)
        self.assertEqual(result.rate_limit_retries, 1)

    def test_output_download_follows_page_tokens(self):
        with tempfile.TemporaryDirectory() as tmp:
            root = Path(tmp)
            calls = []

            def fake_run(args, *, env, token, cwd=None):
                calls.append(args)
                if len(calls) == 1:
                    return subprocess.CompletedProcess(args, 0, stdout="Next page token: p2\n", stderr="")
                (root / "outputs" / "second.csv").write_text("x\n", encoding="utf-8")
                return subprocess.CompletedProcess(args, 0, stdout="", stderr="")

            with patch.object(collector, "run_kaggle", side_effect=fake_run):
                status = collector.download_kernel_outputs(
                    "owner/kernel", root / "outputs", root / "logs", {}, "secret"
                )
        self.assertTrue(status["ok"])
        self.assertEqual(status["pages"], 2)
        self.assertEqual(status["files"], 1)
        self.assertIn(["--page-token", "p2"], [calls[1][i:i + 2] for i in range(len(calls[1]) - 1)])

    def test_reject_path_traversal(self):
        with self.assertRaises(ValueError):
            collector.canonical_kernel_ref("owner/../../secret")
        self.assertNotIn("/", collector.safe_component("../../unsafe/path"))

    def test_list_ignores_rows_without_usable_ref(self):
        rows = collector.parse_kernel_list('[{"title":"bad"},{"ref":"author/good"}]')
        self.assertEqual([row["ref"] for row in rows], ["author/good"])


class StaticAnalysisTest(unittest.TestCase):
    def test_notebook_imports_are_read_without_execution(self):
        with tempfile.TemporaryDirectory() as tmp:
            root = Path(tmp)
            entry_dir = root / "entry"
            source = entry_dir / "source"
            source.mkdir(parents=True)
            notebook = {
                "cells": [
                    {"cell_type": "markdown", "source": ["do not execute"]},
                    {"cell_type": "code", "source": ["import numpy as np\n", "from PIL import Image\n"]},
                ]
            }
            (source / "agent.ipynb").write_text(json.dumps(notebook), encoding="utf-8")
            entry = {"rank": 1, "ref": "owner/entry", "directory": "entry", "source_download": {"ok": True}}
            result = analyzer.analyze_entry(root, entry)
            self.assertEqual(result["imports"], {"PIL": 1, "numpy": 1})
            self.assertEqual(result["source_download_ok"], True)
            self.assertEqual(result["files"][0]["extension"], ".ipynb")

    def test_term_counts_are_static_and_case_insensitive(self):
        code = "# Image frame; keyboard action;\nstate = observation"
        counts = {
            category: sum(code.lower().count(term) for term in terms)
            for category, terms in analyzer.TERMS.items()
        }
        self.assertGreater(counts["vision"], 0)
        self.assertGreater(counts["control"], 0)
        self.assertGreater(counts["state"], 0)


if __name__ == "__main__":
    unittest.main()
