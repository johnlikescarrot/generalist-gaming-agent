import json
import tempfile
import unittest
from pathlib import Path

import complete_top10_bundle as completion


class CompleteTop10BundleTests(unittest.TestCase):
    def test_resolve_entry_dir_handles_bundle_prefixed_paths(self):
        with tempfile.TemporaryDirectory() as temporary:
            root = Path(temporary) / "top10"
            entry = {"dir": "top10/01_owner_slug"}
            self.assertEqual(
                completion.resolve_entry_dir(root, entry),
                root / "01_owner_slug",
            )

    def test_completeness_and_reports_require_notebook_and_metadata(self):
        with tempfile.TemporaryDirectory() as temporary:
            root = Path(temporary) / "top10"
            entry_dir = root / "01_owner_slug"
            entry_dir.mkdir(parents=True)
            entry = {
                "rank": 1,
                "ref": "owner/slug",
                "public_score": 0.429,
                "dir": "top10/01_owner_slug",
            }

            before = completion.completeness(entry, root)
            self.assertFalse(before["source_complete"])

            (entry_dir / "notebook.ipynb").write_text(
                json.dumps({"cells": [{"cell_type": "code", "source": ["print('ok')"]}]}),
                encoding="utf-8",
            )
            (entry_dir / "kernel-metadata.json").write_text("{}", encoding="utf-8")
            output = entry_dir / "output"
            output.mkdir()
            (output / "serve.log").write_text("complete\n", encoding="utf-8")

            row = completion.completeness(entry, root)
            self.assertTrue(row["source_complete"])
            self.assertEqual(row["notebook_count"], 1)
            self.assertEqual(row["metadata_count"], 1)
            self.assertEqual(row["output_count"], 1)
            self.assertEqual(row["log_count"], 1)

            index = {"kernels": [entry]}
            completion.write_reports(root, index, [row])
            self.assertTrue((root / "COMPLETENESS.json").exists())
            self.assertTrue((root / "COMPLETENESS.md").exists())
            self.assertTrue(index["completeness"]["all_sources_complete"])


if __name__ == "__main__":
    unittest.main()
