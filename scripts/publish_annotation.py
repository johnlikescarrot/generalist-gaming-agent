#!/usr/bin/env python3
"""Publish text files as GitHub Actions check-run annotations.

This is the reliable read channel from the sandbox: annotations are readable
through the public check-runs API and need no extra repository permissions.
"""
from __future__ import annotations

import pathlib
import sys
import urllib.parse


def emit(path: pathlib.Path, title: str = "", level: str = "error", chunk: int = 6000) -> None:
    if not path.exists():
        return
    text = path.read_text(errors="replace")
    lines = text.splitlines() or [""]
    # Re-assemble into <=chunk-char pieces on line boundaries
    buf: list[str] = []
    size = 0
    pieces: list[str] = []
    for line in lines:
        line = line.replace("%", "%25").replace("\r", "%0D").replace("\n", "%0A")
        if size + len(line) + 1 > chunk and buf:
            pieces.append("\n".join(buf))
            buf, size = [], 0
        buf.append(line)
        size += len(line) + 1
    if buf:
        pieces.append("\n".join(buf))
    for i, piece in enumerate(pieces[:40]):
        head = f"{title}{path.name} [{i+1}/{len(pieces)}]"
        print(f"::{level} title={head}::{piece}")


def main() -> int:
    level = sys.argv[1] if len(sys.argv) > 1 else "error"
    for arg in sys.argv[2:]:
        emit(pathlib.Path(arg), level=level)
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
