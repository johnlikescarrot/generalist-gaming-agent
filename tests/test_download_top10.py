from __future__ import annotations

import io
import tempfile
import unittest
import zipfile
from pathlib import Path

import download_top10


class SafeKernelArchiveTests(unittest.TestCase):
    def _archive(self, filename: str, contents: str = "payload") -> bytes:
        buffer = io.BytesIO()
        with zipfile.ZipFile(buffer, "w", compression=zipfile.ZIP_DEFLATED) as archive:
            archive.writestr(filename, contents)
        return buffer.getvalue()

    def test_extracts_regular_relative_file(self):
        with tempfile.TemporaryDirectory() as temp_dir:
            destination = Path(temp_dir) / "kernel"
            with zipfile.ZipFile(io.BytesIO(self._archive("src/agent.py"))) as archive:
                download_top10.safe_extract_kernel_zip(archive, destination)
            self.assertEqual((destination / "src" / "agent.py").read_text(), "payload")

    def test_rejects_parent_traversal_without_writing_outside(self):
        with tempfile.TemporaryDirectory() as temp_dir:
            root = Path(temp_dir)
            destination = root / "kernel"
            outside = root / "escape.txt"
            with zipfile.ZipFile(io.BytesIO(self._archive("../escape.txt"))) as archive:
                with self.assertRaises(ValueError):
                    download_top10.safe_extract_kernel_zip(archive, destination)
            self.assertFalse(outside.exists())

    def test_rejects_windows_absolute_and_backslash_paths(self):
        for unsafe_name in ("C:/escape.txt", "folder\\..\\escape.txt"):
            with self.subTest(name=unsafe_name), tempfile.TemporaryDirectory() as temp_dir:
                with zipfile.ZipFile(io.BytesIO(self._archive(unsafe_name))) as archive:
                    with self.assertRaises(ValueError):
                        download_top10.safe_extract_kernel_zip(archive, Path(temp_dir) / "kernel")


if __name__ == "__main__":
    unittest.main()
