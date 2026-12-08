#!/usr/bin/env python3
"""Emit file contents as workflow annotations (readable through the checks API)."""
import pathlib, sys

def esc(s: str) -> str:
    return s.replace("%", "%25").replace("\r", "").replace("\n", "%0A")

for arg in sys.argv[1:]:
    p = pathlib.Path(arg)
    if not p.exists():
        continue
    text = p.read_text(errors="replace")
    for i in range(0, min(len(text), 20000), 6000):
        print(f"::{ 'warning' } title={p.name}[{i//6000}]::{esc(text[i:i+6000])}")
