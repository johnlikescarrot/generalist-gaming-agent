from __future__ import annotations

import json
import tempfile
import unittest
from pathlib import Path
from types import SimpleNamespace
from unittest.mock import patch

import archive_top10
from kaggle_utils import retry_call
from kaggle_utils import file_inventory, safe_ref, write_json


class FakeApi:
    def __init__(self, pages):
        self.pages = pages
        self.pulls = []

    def kernels_list(self, **kwargs):
        return self.pages[kwargs["page"] - 1]

    def kernels_pull(self, kernel, path, metadata=False):
        self.pulls.append((kernel, path, metadata))
        destination = Path(path)
        destination.mkdir(parents=True, exist_ok=True)
        write_json(destination / "kernel-metadata.json", {"id": "test/notebook"})
        (destination / "notebook.ipynb").write_text('{"cells": []}', encoding="utf-8")


def kernel(ref, version=1):
    return SimpleNamespace(
        ref=ref,
        title=f"Title {ref}",
        author=ref.split("/")[0],
        language="python",
        kernel_type="notebook",
        current_version_number=version,
        competition_data_sources=["generalist-gaming-agent"],
        dataset_data_sources=["dfranzen/pennyroyal-v253"],
        model_data_sources=[],
        kernel_data_sources=[],
    )


class ArchiveTests(unittest.TestCase):
    def test_safe_ref(self):
        self.assertEqual(safe_ref("owner/notebook"), "owner/notebook")
        for bad in ("../x", "/absolute", "owner/slug/extra", "owner slug/x"):
            with self.assertRaises(ValueError):
                safe_ref(bad)

    def test_ranked_list_paginates_and_deduplicates(self):
        api = FakeApi([[kernel("a/one"), kernel("a/one")], [kernel("b/two"), kernel("c/three")]])
        rows = archive_top10.list_ranked(api, count=3, page_size=2)
        self.assertEqual([row.ref for row in rows], ["a/one", "b/two", "c/three"])

    def test_ranked_list_fails_when_not_enough_results(self):
        api = FakeApi([[kernel("a/one")], []])
        with self.assertRaises(RuntimeError):
            archive_top10.list_ranked(api, count=2, page_size=2)

    def test_entry_archives_best_and_latest_sources(self):
        api = FakeApi([])
        with tempfile.TemporaryDirectory() as tmp, patch(
            "archive_top10.fetch_public_score",
            return_value={"score": 0.429, "best_version": 21, "script_version_id": 123},
        ):
            record = archive_top10.archive_entry(
                api, 1, kernel("owner/notebook", version=22), Path(tmp), 1024, True, None
            )
            self.assertTrue(record["source_ok"])
            self.assertEqual(record["best_ref"], "owner/notebook/21")
            self.assertEqual(record["public_score"], 0.429)
            self.assertEqual([row[0] for row in api.pulls], ["owner/notebook/21", "owner/notebook"])
            self.assertEqual(len(record["inventory"]), 4)  # 2 x (metadata + notebook)
            self.assertTrue((Path(tmp) / "01-owner-notebook" / "entry.json").exists())

    def test_file_inventory_hashes_content(self):
        with tempfile.TemporaryDirectory() as tmp:
            path = Path(tmp) / "a.txt"
            path.write_text("abc", encoding="utf-8")
            rows = file_inventory(Path(tmp))
            self.assertEqual(rows[0]["bytes"], 3)
            self.assertEqual(
                rows[0]["sha256"],
                "ba7816bf8f01cfea414140de5dae2223b00361a396177a9cb410ff61f20015ad",
            )

    def test_retry_call_honors_retry_after(self):
        calls = []

        class Response:
            status_code = 429
            headers = {"Retry-After": "3"}

        class RateLimited(Exception):
            response = Response()

        def flaky():
            calls.append(1)
            if len(calls) == 1:
                raise RateLimited("rate limited")
            return "ok"

        with patch("kaggle_utils.time.sleep") as sleep:
            self.assertEqual(retry_call(flaky, attempts=2, base_delay=1), "ok")
        sleep.assert_called_once_with(3.0)


if __name__ == "__main__":
    unittest.main()
