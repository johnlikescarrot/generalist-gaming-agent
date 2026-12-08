#!/usr/bin/env python3
import sys
def esc(s): return s.replace("%","%25").replace("\r","").replace("\n","%0A")
name = sys.argv[1] if len(sys.argv) > 1 else "STDIN"
data = sys.stdin.read()[-6000:]
print(f"::warning title={name}::{esc(data)}")
