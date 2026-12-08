#!/usr/bin/env python3
"""Build a submission notebook by forking a top-scoring public entry and applying
a declared set of surgical patches.

Patches are (regex, replacement) pairs applied to the concatenated code cells,
plus optional whole-cell injections. Every patch must match, so a silent no-op
can never ship. Provenance (upstream ref + version + our patch list) is recorded
in the notebook's first markdown cell and in a sidecar JSON.

Usage:
    python scripts/build_variant.py --spec submissions/variants/<name>.json
"""
from __future__ import annotations

import argparse
import json
import re
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
COMPETITION = "generalist-gaming-agent"


def find_notebook(base_dir: str) -> Path:
    d = ROOT / base_dir
    nbs = sorted(d.glob("*.ipynb"))
    if not nbs:
        raise SystemExit(f"no notebook under {d}")
    return nbs[0]


def slugify(title: str) -> str:
    """Kaggle derives the kernel ref slug from the title; they must agree or the
    push fails with 'Your kernel title does not resolve to the specified id'."""
    s = re.sub(r"[^a-z0-9]+", "-", title.lower()).strip("-")
    return s[:80]


def cell_source(cell) -> str:
    s = cell.get("source", "")
    return s if isinstance(s, str) else "".join(s)


def set_source(cell, text: str) -> None:
    # keep nbformat-compatible line list
    lines = text.splitlines(keepends=True)
    cell["source"] = lines


def apply_patch(nb: dict, patch: dict) -> None:
    """Apply patch['find'] -> patch['replace'] to every code cell.

    patch['expect']: how many code cells must contain a match (default: at
    least one). patch['once']: replace only the first match overall.
    """
    find = patch["find"]
    repl = patch.get("replace", "")
    pattern = re.compile(find, re.M)
    hits = 0
    replaced_cells = 0
    once = patch.get("once", False)
    for cell in nb.get("cells", []):
        if cell.get("cell_type") != "code":
            continue
        src = cell_source(cell)
        if not pattern.search(src):
            continue
        replaced_cells += 1
        if once and hits:
            continue
        new, n = pattern.subn(repl, src, count=1 if once else 0)
        hits += n
        if new != src:
            set_source(cell, new)
    expect = patch.get("expect", 1)
    if replaced_cells < expect:
        raise SystemExit(
            f"patch '{patch.get('name', find[:60])}' matched {replaced_cells} code "
            f"cells (expected >= {expect}); refusing to ship a silent no-op"
        )
    print(f"  patched '{patch.get('name', find[:50])}': {hits} occurrence(s) in "
          f"{replaced_cells} cell(s)")


def inject_cell(nb: dict, spec: dict) -> None:
    """Insert a code cell before/after the cell matching an anchor regex."""
    anchor = re.compile(spec["anchor"])
    idx = None
    for i, cell in enumerate(nb.get("cells", [])):
        if cell.get("cell_type") == "code" and anchor.search(cell_source(cell)):
            idx = i
            break
    if idx is None:
        raise SystemExit(f"inject anchor not found: {spec['anchor'][:80]}")
    where = spec.get("where", "before")
    pos = idx if where == "before" else idx + 1
    new_cell = {
        "cell_type": "code",
        "execution_count": None,
        "metadata": {},
        "outputs": [],
        "source": spec["code"].splitlines(keepends=True),
    }
    nb["cells"].insert(pos, new_cell)
    print(f"  injected cell at {pos} ({spec.get('name', 'unnamed')})")


def provenance(nb: dict, spec: dict) -> None:
    lines = [
        "## " + spec["title"],
        "",
        f"Fork of `{spec['base_ref']}` with declared patches applied by "
        f"`scripts/build_variant.py`.",
        "",
        "Patch set:",
    ]
    for p in spec.get("patches", []):
        lines.append(f"- `{p.get('name', p['find'][:60])}`: {p.get('why', '').strip()}")
    for c in spec.get("inject", []):
        lines.append(f"- inject `{c.get('name', '')}`: {c.get('why', '').strip()}")
    if spec.get("notes"):
        lines += ["", spec["notes"]]
    cell = {
        "cell_type": "markdown",
        "metadata": {},
        "source": ("\n".join(lines) + "\n").splitlines(keepends=True),
    }
    nb["cells"].insert(0, cell)


def main() -> int:
    ap = argparse.ArgumentParser()
    ap.add_argument("--spec", required=True)
    ap.add_argument("--out", default="")
    args = ap.parse_args()

    spec_path = ROOT / args.spec
    spec = json.loads(spec_path.read_text())
    name = spec["name"]
    out_dir = ROOT / (args.out or f"submissions/{name}")
    out_dir.mkdir(parents=True, exist_ok=True)

    nb_path = find_notebook(spec["base_dir"])
    nb = json.loads(nb_path.read_text(errors="replace"))
    print(f"base: {nb_path.relative_to(ROOT)}")
    print(f"cells: {len(nb.get('cells', []))}")

    for patch in spec.get("patches", []):
        apply_patch(nb, patch)
    for spec_cell in spec.get("inject", []):
        inject_cell(nb, spec_cell)
    provenance(nb, spec)

    slug = spec["slug"]
    derived = slugify(spec["title"])
    if slug != derived:
        print(f"NOTE: slug {slug!r} does not match the title slug {derived!r}; "
              f"using {derived!r} (Kaggle requires the id to resolve to the title)")
        slug = derived
    nb_out = out_dir / f"{slug}.ipynb"
    nb_out.write_text(json.dumps(nb, ensure_ascii=False))

    base_meta_path = nb_path.parent / "kernel-metadata.json"
    base_meta = json.loads(base_meta_path.read_text()) if base_meta_path.exists() else {}
    meta = {
        "id": f"{spec['username']}/{slug}",
        "title": spec["title"],
        "code_file": nb_out.name,
        "language": "python",
        "kernel_type": "notebook",
        "is_private": not spec.get("public", False),
        "enable_gpu": True,
        "enable_tpu": False,
        "enable_internet": False,
        "keywords": ["gpu"],
        "dataset_sources": base_meta.get("dataset_sources", []),
        "kernel_sources": base_meta.get("kernel_sources", []),
        "competition_sources": [COMPETITION],
        "model_sources": base_meta.get("model_sources", []),
    }
    if base_meta.get("docker_image"):
        meta["docker_image"] = base_meta["docker_image"]
    if base_meta.get("machine_shape"):
        meta["machine_shape"] = base_meta["machine_shape"]
    # The built-in SGLang cache builder notebook supplies the model weights cache.
    if spec.get("extra_kernel_sources"):
        for k in spec["extra_kernel_sources"]:
            if k not in meta["kernel_sources"]:
                meta["kernel_sources"].append(k)
    # A private kernel cannot use another user's private kernel source; keep as-is.
    (out_dir / "kernel-metadata.json").write_text(json.dumps(meta, indent=2) + "\n")

    sidecar = {
        "name": name,
        "slug": slug,
        "slug_from_title": slugify(spec["title"]),
        "title": spec["title"],
        "base_ref": spec["base_ref"],
        "base_dir": spec["base_dir"],
        "base_meta": base_meta,
        "patches": [p.get("name") for p in spec.get("patches", [])],
        "inject": [c.get("name") for c in spec.get("inject", [])],
        "hypothesis": spec.get("hypothesis", ""),
        "expected": spec.get("expected", ""),
        "kernel_id": meta["id"],
        "notebook_bytes": nb_out.stat().st_size,
    }
    (out_dir / "variant.json").write_text(json.dumps(sidecar, indent=2) + "\n")
    try:
        shown = nb_out.relative_to(ROOT)
    except ValueError:
        shown = nb_out
    print(f"wrote {shown} ({nb_out.stat().st_size} bytes)")
    print(f"kernel id: {meta['id']}")
    return 0


if __name__ == "__main__":
    sys.exit(main())
