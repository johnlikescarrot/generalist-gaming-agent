#!/usr/bin/env python3
"""Build our competition notebook from the best pulled top entry.

The public notebooks are reused with their credits intact (Kaggle's code-sharing
rules); this script only re-assembles the notebook so it can be pushed from this
repository, adds an honest "what changed in this version" header, and applies an
optional patch layer (notebook/patches.json).

Usage:  python scripts/build_notebook.py [--entry ozertuu__gga-agent-0-429]
"""
from __future__ import annotations

import argparse
import json
import os
from datetime import datetime, timezone
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
ENTRIES = ROOT / "research" / "entries"
NOTEBOOK_DIR = ROOT / "notebook"
OUT_NB = NOTEBOOK_DIR / "gga_generalist_agent.ipynb"
OUT_META = NOTEBOOK_DIR / "kernel-metadata.json"
SLUG = "gga-generalist-agent"
TITLE = "GGA Generalist Agent"

OUR_HEADER = """# {title}

Our submission build, driven from a GitHub Actions pipeline that pulls the public top entries,
reviews them statically and re-pushes the strongest stack with our own improvements.

**Base:** [{entry}](https://www.kaggle.com/code/{entry}) (public score {score}) — pulled from the
competition code listing on {date}. The base notebook's own credits and cells are kept unchanged
further down; the sample-game solvers, the SGLang Qwen3.8-Flash-Next server and the stateful
thinking coach are its authors' work, credited in the cells that follow.

**Changes in this version**

{changes}

Pipeline state and analysis live in the companion repository
`johnlikescarrot/generalist-gaming-agent` (`research/`, `docs/`).
"""


def load_entry(entry: str) -> tuple[Path, dict]:
    src = ENTRIES / entry
    nbs = sorted(src.glob("*.ipynb"))
    if not nbs:
        raise SystemExit(f"no notebook in {src}")
    meta = json.loads((src / "kernel-metadata.json").read_text())
    score = (src / "SCORE.txt").read_text().strip() if (src / "SCORE.txt").exists() else ""
    score = score or "n/a (listing did not report a score)"
    return nbs[0], {**meta, "display_score": score}


def best_entry() -> str:
    """Highest public score among fully pulled entries."""
    best, best_score = None, float("-inf")
    for d in sorted(ENTRIES.iterdir()):
        nbs = list(d.glob("*.ipynb"))
        if not nbs:
            continue
        try:
            score = float((d / "SCORE.txt").read_text().strip() or 0)
        except ValueError:
            score = 0.0
        if score > best_score:
            best, best_score = d.name, score
    if best is None:
        raise SystemExit("no entries pulled yet")
    return best


def apply_patches(nb: dict, patches: list[dict]) -> tuple[dict, list[str]]:
    """Patches are applied by matching a unique substring of a cell's source."""
    applied = []
    for patch in patches:
        needle = patch["match"]
        hits = [c for c in nb["cells"] if needle in "".join(c["source"])]
        if len(hits) != 1:
            applied.append(f"SKIPPED ({len(hits)} matches): {patch.get('note', needle[:60])}")
            continue
        cell = hits[0]
        src = "".join(cell["source"])
        src = src.replace(patch["old"], patch["new"], 1) if patch.get("old") else src + patch["append"]
        cell["source"] = src
        applied.append(f"applied: {patch.get('note', needle[:60])}")
    return nb, applied


def main() -> int:
    ap = argparse.ArgumentParser()
    ap.add_argument("--entry", default=None)
    ap.add_argument("--changes", default=None, help="markdown bullet list for the header")
    ap.add_argument("--patch", default=None, help="preset name under notebook/patches/")
    args = ap.parse_args()

    entry = args.entry or best_entry()
    nb_path, meta = load_entry(entry)
    nb = json.loads(nb_path.read_text())

    patches_file = NOTEBOOK_DIR / "patches.json"
    if args.patch:
        cand = NOTEBOOK_DIR / "patches" / (args.patch if args.patch.endswith(".json") else args.patch + ".json")
        if not cand.exists():
            raise SystemExit(f"no such patch preset: {cand}")
        patches_file = cand
    applied = []
    if patches_file.exists():
        nb, applied = apply_patches(nb, json.loads(patches_file.read_text()))

    changes = args.changes
    if changes is None:
        cf = NOTEBOOK_DIR / "changes.md"
        changes = cf.read_text() if cf.exists() else "- Baseline reproduction of the best public stack; no behavioural change yet."
    if applied:
        changes += "\n\nPatch log:\n" + "\n".join(f"- `{a}`" for a in applied)

    header = {
        "cell_type": "markdown",
        "metadata": {},
        "source": OUR_HEADER.format(
            title=TITLE, entry=entry, score=meta.get("display_score", "?"),
            date=datetime.now(timezone.utc).strftime("%Y-%m-%d %H:%M UTC"),
            changes=changes.strip(),
        ).splitlines(keepends=True),
    }
    nb["cells"] = [header] + nb["cells"]

    NOTEBOOK_DIR.mkdir(parents=True, exist_ok=True)
    OUT_NB.write_text(json.dumps(nb, indent=1, ensure_ascii=False))
    (NOTEBOOK_DIR / "BUILD.txt").write_text(
        f"entry={entry}\npatch={args.patch or 'none'}\ncells={len(nb['cells'])}\n"
        f"built={datetime.now(timezone.utc).isoformat()}\napplied={applied}\n")

    user = os.environ.get("GGA_USER", "").strip()
    if not user:
        uf = ROOT / ".gga/username.txt"
        user = uf.read_text().strip() if uf.exists() else ""
    if not user:
        raise SystemExit("no Kaggle username: run scripts/whoami.py first or set GGA_USER")
    out_meta = {
        "id": f"{user}/{SLUG}",
        "title": TITLE,
        "code_file": OUT_NB.name,
        "language": "python",
        "kernel_type": "notebook",
        "is_private": False,
        "enable_gpu": True,
        "enable_tpu": False,
        "enable_internet": False,
        "keywords": meta.get("keywords", ["gpu"]),
        "dataset_sources": meta.get("dataset_sources", []),
        "kernel_sources": meta.get("kernel_sources", []),
        "competition_sources": ["generalist-gaming-agent"],
        "model_sources": meta.get("model_sources", []),
        "docker_image": meta.get("docker_image"),
        "machine_shape": meta.get("machine_shape", "NvidiaRtxPro6000"),
    }
    OUT_META.write_text(json.dumps({k: v for k, v in out_meta.items() if v is not None}, indent=2) + "\n")
    print(f"built {OUT_NB.relative_to(ROOT)} from {entry} ({len(nb['cells'])} cells) -> {out_meta['id']}")
    for a in applied:
        print(" ", a)
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
