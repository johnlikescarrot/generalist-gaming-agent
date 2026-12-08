#!/usr/bin/env python3
"""Static checks for the built notebook (no GGA runtime needed).

- every code cell compiles
- the reference serve cell is gone and exactly one serve cell exists, last
- the knob cell precedes the serve cell
- the metadata points at the pinned accelerator and the competition data
"""
import json
import os
import py_compile
import sys
import tempfile
from pathlib import Path

NB = Path("notebooks/gga_apex/kernel.ipynb")
META = Path("notebooks/gga_apex/kernel-metadata.json")


def main() -> int:
    nb = json.loads(NB.read_text())
    cells = [{"type": c["cell_type"], "src": "".join(c["source"])} for c in nb["cells"]]
    problems = []

    for i, c in enumerate(cells):
        if c["type"] != "code":
            continue
        src = c["src"]
        first = src.split("\n", 1)[0]
        body = "\n".join(src.split("\n")[1:]) if first.startswith("%%writefile") else src
        if not first.startswith("%%writefile"):
            body = "\n".join(l for l in body.split("\n") if not l.lstrip().startswith(("%", "!")))
        with tempfile.NamedTemporaryFile("w", suffix=".py", delete=False) as f:
            f.write(body)
            path = f.name
        try:
            py_compile.compile(path, doraise=True)
        except Exception as exc:  # noqa: BLE001
            problems.append(f"cell {i} does not compile: {exc}")
        finally:
            os.unlink(path)

    serve = [i for i, c in enumerate(cells) if "GGAInferenceServer().run()" in c["src"]]
    if len(serve) != 1:
        problems.append(f"expected 1 serve cell, found {len(serve)}")
    elif serve[0] != len(cells) - 1:
        problems.append("serve cell must be last")
    knob = [i for i, c in enumerate(cells) if "GGA knobs" in c["src"]]
    if len(knob) != 1:
        problems.append(f"expected 1 knob cell, found {len(knob)}")
    elif serve and knob and knob[0] > serve[0]:
        problems.append("knob cell must run before the blocking serve cell")

    meta = json.loads(META.read_text())
    if meta.get("machine_shape") != "NvidiaRtxPro6000":
        problems.append("machine_shape must be NvidiaRtxPro6000")
    if meta.get("competition_sources") != ["generalist-gaming-agent"]:
        problems.append("competition data must be attached")
    if meta.get("enable_internet"):
        problems.append("internet must be off")

    print("cells:", len(cells), "code:", sum(1 for c in cells if c["type"] == "code"))
    for p in problems:
        print("PROBLEM:", p)
    return 1 if problems else 0


if __name__ == "__main__":
    sys.exit(main())
