#!/usr/bin/env python3
"""Build our competition notebook from a collected entry, with explicit patches.

The public leaderboard's top notebooks are forks of one lineage. Rather than
rewrite ~7k lines of a working real-time agent, we start from the highest
scoring collected entry and apply a small, documented, individually revertible
set of changes (see PATCHES). Each build writes:

    notebooks/<name>/<name>.ipynb
    notebooks/<name>/kernel-metadata.json   (id rewritten to our Kaggle account)
    notebooks/<name>/CHANGELOG.md          (which patches were applied)
    notebooks/<name>/cells/*.py            (extracted code cells, for review)

Usage:
    python scripts/build_notebook.py --base entries/01_.../x.ipynb \
        --name gga-v1 --id sonnguyen10/gga-v1 --patch serve-earlier ...
"""
from __future__ import annotations

import argparse
import json
import re
import shutil
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
NOTEBOOKS = ROOT / "notebooks"


def load_code_cells(nb: dict) -> list[str]:
    return ["".join(c["source"]) for c in nb["cells"] if c["cell_type"] == "code"]


def set_cell(nb: dict, code_index: int, new_source: str) -> None:
    seen = -1
    for c in nb["cells"]:
        if c["cell_type"] != "code":
            continue
        seen += 1
        if seen == code_index:
            c["source"] = new_source.splitlines(keepends=True)
            return
    raise IndexError(code_index)


# --------------------------------------------------------------------------- #
# patches: (cell index, old, new, description). Each is verified to apply.
# --------------------------------------------------------------------------- #
def patch_serve_earlier(nb: dict) -> str:
    """Start serving earlier so a slow model start cannot blow the 15 min cap."""
    src = load_code_cells(nb)[0]
    old = "SERVE_AT_S = 13.5 * 60"
    new = "SERVE_AT_S = 12.0 * 60"
    if old not in src:
        return "skipped (pattern not found)"
    set_cell(nb, 0, src.replace(old, new))
    return "ok (13.5min -> 12.0min)"


def patch_full_commit_off(nb: dict) -> str:
    """Commit runs skip launching the 125B model: faster iteration, same rerun path."""
    src = load_code_cells(nb)[0]
    old = "FULL_COMMIT = True   # True: start the model server in the commit run too (a full smoke test)"
    new = "FULL_COMMIT = False   # True: start the model server in the commit run too (a full smoke test)"
    if old not in src:
        return "skipped (pattern not found)"
    set_cell(nb, 0, src.replace(old, new))
    return "ok (commit run = no model launch)"


def patch_solver_selfcheck(nb: dict) -> str:
    """Add a startup self-check of the scripted solvers.

    The four sample games are half of the public leaderboard; a broken solver
    import would silently cost a whole game. This imports every solver module
    and prints a one-line verdict into the run log (visible in `kaggle kernels
    logs`), so a regression shows up before we spend a submission.
    """
    code_cells = ["".join(c["source"]) for c in nb["cells"] if c["cell_type"] == "code"]
    idx = next((i for i, c in enumerate(code_cells)
                if "%%writefile /kaggle/working/scripted_agent.py" in c), None)
    if idx is None:
        return "skipped (scripted_agent cell not found)"
    cell = load_code_cells(nb)[idx]
    check = '''
# --- solver self-check (added) -------------------------------------------------
# Import every scripted solver once and report load time; a broken solver costs a
# whole sample game (half of the public LB), so surface it in the run log.
import importlib, time as _t
for _m in ("solvers.dispatch", "solvers.asteroid_capitalist", "solvers.blarglike",
           "solvers.cavebots", "solvers.off_line", "solvers.generic"):
    _s = _t.time()
    try:
        importlib.import_module(_m)
        print(f"[selfcheck] {_m}: ok {(_t.time()-_s)*1000:.0f}ms")
    except Exception as _e:  # noqa: BLE001
        print(f"[selfcheck] {_m}: FAILED {_e!r}")
'''
    if "[selfcheck]" in cell:
        return "skipped (already present)"
    set_cell(nb, idx, cell + check)
    return "ok"


def patch_generic_fallback(nb: dict) -> str:
    """Give the unseen-game fallback a non-idle default instead of one dead hold.

    Upstream fallback presses Space/Enter/click then holds ArrowRight forever. A
    frozen screen then scores exactly 0. This version cycles a small probe set
    whenever the screen has not changed, so a hidden game whose inputs differ
    still gets attempts (screens are compared by a cheap 16x16 signature).
    """
    code_cells = ["".join(c["source"]) for c in nb["cells"] if c["cell_type"] == "code"]
    target = next((i for i, c in enumerate(code_cells)
                   if "%%writefile /kaggle/working/solvers/generic.py" in c), None)
    if target is None:
        return "skipped (generic.py cell not found)"
    new_body = '''"""Fallback for unseen games: probe the controls, then never idle on a frozen screen."""
import io

import numpy as np
from PIL import Image

from gga.protocol import Action

OPENING = ("Space", "Enter", "click")
# probes cycled when the screen stops changing (menus, unknown control schemes)
PROBES = (
    ("press_key", {"key": "Enter"}),
    ("press_key", {"key": "Space"}),
    ("click", {"x": 0.5, "y": 0.5}),
    ("click", {"x": 0.5, "y": 0.25}),
    ("press_key", {"key": "ArrowUp"}),
    ("press_key", {"key": "ArrowLeft"}),
    ("press_key", {"key": "ArrowRight"}),
    ("press_key", {"key": "ArrowDown"}),
    ("press_key", {"key": "w"}),
    ("press_key", {"key": "a"}),
    ("press_key", {"key": "d"}),
    ("press_key", {"key": "z"}),
    ("press_key", {"key": "x"}),
)
STATIC_EPS = 0.004


def _signature(jpeg):
    try:
        im = Image.open(io.BytesIO(jpeg)).convert("L").resize((16, 16))
        return np.asarray(im, dtype=np.float32) / 255.0
    except Exception:
        return None


class Solver:
    def __init__(self):
        self.turn = 0
        self.prev = None
        self.probe = 0
        self.still = 0

    def reset_game(self):
        self.__init__()

    def _mk(self, tool, params, width, height):
        p = dict(params)
        if "x" in p and isinstance(p["x"], float):
            p["x"] = int(round(p["x"] * (width - 1)))
        if "y" in p and isinstance(p["y"], float):
            p["y"] = int(round(p["y"] * (height - 1)))
        return Action(tool, p)

    def step(self, obs, tools):
        width = int(obs.info.get("width") or 640)
        height = int(obs.info.get("height") or 480)
        sig = _signature(getattr(obs, "image", None) or b"")
        if sig is not None and self.prev is not None and self.prev.shape == sig.shape:
            self.still = self.still + 1 if float(np.abs(sig - self.prev).mean()) < STATIC_EPS else 0
        self.prev = sig
        self.turn += 1
        if self.turn <= len(OPENING):
            opener = OPENING[self.turn - 1]
            if opener == "click":
                return Action("click", {"x": width // 2, "y": height // 2})
            return Action("press_key", {"key": opener})
        if self.still >= 2:                      # frozen: cycle probes instead of holding one key
            tool, params = PROBES[self.probe % len(PROBES)]
            self.probe += 1
            self.still = 0
            return self._mk(tool, params, width, height)
        return Action("sequence", {"steps": [{"keys": ["ArrowRight"], "duration_ms": 0}]})
'''
    set_cell(nb, target, "%%writefile /kaggle/working/solvers/generic.py\n" + new_body)
    return "ok (probe cycle on frozen screens)"


PATCHES = {
    "serve-earlier": patch_serve_earlier,
    "full-commit-off": patch_full_commit_off,
    "solver-selfcheck": patch_solver_selfcheck,
    "generic-fallback": patch_generic_fallback,
}


def main() -> None:
    ap = argparse.ArgumentParser()
    ap.add_argument("--base", required=True, help="path to the collected .ipynb to start from")
    ap.add_argument("--name", required=True, help="notebook name (folder + code_file)")
    ap.add_argument("--id", required=True, help="kaggle kernel id: <user>/<slug>")
    ap.add_argument("--title", default=None)
    ap.add_argument("--patch", action="append", default=[], choices=sorted(PATCHES))
    ap.add_argument("--datasets", default="dfranzen/pennyroyal-v253")
    ap.add_argument("--kernels", default="ozertuu/gga-sglang-cache-builder")
    ap.add_argument("--models", default=(
        "dfranzen/intel-qwen3.8-flash-next-w4a16-autoround/Transformers/default/1,"
        "dfranzen/albucino-qwen3-8-flash-next-drafter/Transformers/default/1"))
    args = ap.parse_args()

    base = Path(args.base)
    nb = json.loads(base.read_text())
    changelog = [f"# {args.name}", "", f"Base: `{base}`", ""]
    for p in args.patch:
        result = PATCHES[p](nb)
        changelog.append(f"- patch `{p}`: {result}")
        print(f"patch {p}: {result}")

    out = NOTEBOOKS / args.name
    (out / "cells").mkdir(parents=True, exist_ok=True)
    code_file = f"{args.name}.ipynb"
    (out / code_file).write_text(json.dumps(nb, indent=1))

    src_meta = base.parent / "kernel-metadata.json"
    meta = json.loads(src_meta.read_text()) if src_meta.exists() else {}
    meta.update(
        {
            "id": args.id,
            "title": args.title or args.name,
            "code_file": code_file,
            "language": "python",
            "kernel_type": "notebook",
            "is_private": False,
            "enable_gpu": True,
            "enable_tpu": False,
            "enable_internet": False,
            "keywords": ["gpu"],
            "dataset_sources": [d for d in args.datasets.split(",") if d],
            "kernel_sources": [k for k in args.kernels.split(",") if k],
            "competition_sources": ["generalist-gaming-agent"],
            "model_sources": [m for m in args.models.split(",") if m],
        }
    )
    meta.pop("id_no", None)
    (out / "kernel-metadata.json").write_text(json.dumps(meta, indent=2))

    for i, cell in enumerate(["".join(c["source"]) for c in nb["cells"] if c["cell_type"] == "code"]):
        body = cell
        if body.startswith("%%writefile"):
            body = body.split("\n", 1)[1] if "\n" in body else ""
        (out / "cells" / f"{i:02d}.py").write_text(body)

    (out / "CHANGELOG.md").write_text("\n".join(changelog) + "\n")
    print(f"wrote {out}")


if __name__ == "__main__":
    main()
