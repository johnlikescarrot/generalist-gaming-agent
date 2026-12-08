#!/usr/bin/env python3
"""Assemble notebooks/gga_apex/kernel.ipynb from the reference entry + our overlay patches.

The reference notebook (top public entry, MIT-licensed competition code) is copied
cell by cell; `notebooks/gga_apex/overlay.py` applies additive patches identified by
anchor strings, and `notebooks/gga_apex/agent_env.py` is inserted as the last code
cell to tune runtime knobs via environment variables (no source rewrite needed).
"""
from __future__ import annotations

import json
import os
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
REF = ROOT / "research/entries/ozertuu__gga-agent-0-429/source/gga-agent-0-429.ipynb"
OUT = ROOT / "notebooks/gga_apex"


def md(text: str) -> dict:
    return {"cell_type": "markdown", "metadata": {}, "source": text.splitlines(keepends=True)}


def code(text: str) -> dict:
    return {"cell_type": "code", "execution_count": None, "metadata": {},
            "outputs": [], "source": text.splitlines(keepends=True)}


def main() -> int:
    nb = json.loads(REF.read_text())
    cells = [{"cell_type": c["cell_type"], "metadata": c.get("metadata", {}),
              "source": "".join(c["source"]), "outputs": c.get("outputs", []),
              **({"execution_count": None} if c["cell_type"] == "code" else {})}
             for c in nb["cells"]]

    sys.path.insert(0, str(ROOT / "notebooks/gga_apex"))
    import overlay  # noqa: PLC0415

    missing = overlay.check_anchors([c["source"] for c in cells])
    if missing:
        raise SystemExit(f"overlay anchors missing: {missing}")
    for cell in cells:
        cell["source"] = overlay.patch(cell["source"])

    header = (ROOT / "notebooks/gga_apex/header.md").read_text()
    # drop the reference's own serve cell: it blocks forever, so anything appended after it
    # would never run. Our serve cell is appended last, after the knob cell.
    kept = [c for c in cells if "GGAInferenceServer().run()" not in c["source"]]
    dropped = len(cells) - len(kept)
    if dropped != 1:
        raise SystemExit(f"expected exactly one reference serve cell, dropped {dropped}")
    out_cells = [md(header)] + [{"cell_type": c["cell_type"], "metadata": {},
                                 "source": c["source"].splitlines(keepends=True),
                                 **({"outputs": [], "execution_count": None} if c["cell_type"] == "code" else {})}
                                for c in kept]

    if os.environ.get("GGA_PATCH_FALLBACK", "1") != "0":
        out_cells = overlay.patch_fallback(out_cells)

    # env-tunable knobs, evaluated last so it can override constants imported earlier
    out_cells.append(code((ROOT / "notebooks/gga_apex/agent_env.py").read_text()))
    out_cells.append(md("## Serve\n\nOne instance plays all 32 games; the model server is already warm."))
    out_cells.append(code((ROOT / "notebooks/gga_apex/serve.py").read_text()))

    built = {"cells": out_cells,
             "metadata": nb.get("metadata", {}),
             "nbformat": nb.get("nbformat", 4),
             "nbformat_minor": nb.get("nbformat_minor", 5)}
    OUT.mkdir(parents=True, exist_ok=True)
    (OUT / "kernel.ipynb").write_text(json.dumps(built, indent=1) + "\n")
    meta = json.loads((ROOT / "notebooks/gga_apex/kernel-metadata.json").read_text())
    print(f"wrote {OUT/'kernel.ipynb'} with {len(out_cells)} cells")
    print("kernel id:", meta["id"], "| accelerator:", meta.get("machine_shape"))
    return 0


if __name__ == "__main__":
    sys.exit(main())
