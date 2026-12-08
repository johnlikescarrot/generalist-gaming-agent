"""Additive patches applied to the reference notebook's cells.

Each patch is matched by an exact anchor that exists in the reference entry; if an
anchor is missing the build fails loudly instead of silently producing a baseline
notebook. Everything here is provenance-safe: the upstream logic is unchanged
unless a `GGA_*` switch (in agent_env.py) turns the override on at runtime.
"""
from __future__ import annotations

PATCHES: list[tuple[str, str, str]] = [
    # (name, anchor, replacement)
]


def patch(source: str) -> str:
    for name, anchor, replacement in PATCHES:
        if anchor in source:
            source = source.replace(anchor, replacement, 1)
    return source


def check_anchors(sources: list[str]) -> list[str]:
    missing = []
    for name, anchor, _ in PATCHES:
        if not any(anchor in s for s in sources):
            missing.append(name)
    return missing
