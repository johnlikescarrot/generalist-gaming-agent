#!/usr/bin/env python3
"""Build a controller-capability candidate on the best public GGA notebook.

Base: `ozertuu/gga-agent-0-429` (public 0.429, highest-scoring entry in the
tracked 2026-12-10 refresh). Donor: a small, dependency-closed set of additions
from `dosjannazirbayev/notebook47bfca4f36` (v34, public 0.401).

Why this shape
--------------
All ten top entries are forks of one lineage: a Qwen3.8-Flash-Next SGLang
server, a fast actor, a stateful "thinking coach" and a coach-written 5 Hz pixel
controller driven by `CtlState` (`s.find`, `s.moving`, `s.me`, `s.lead`, ...).
The public spread from 0.386 to 0.429 is engineering fixes, not different
algorithms, and 16 of the 32 games are unseen, so the only defensible way up is:
keep the best-scoring base and add the pieces other entries measured as wins.

The 0.429 base's controller prompt already tells the coach to aim with `s.lead`
and to find objects by colour, but the base's `CtlState` has no colour finder and
its tracker has no velocity estimate, so those instructions fail with
AttributeError on unseen games and the coach falls back to blind input.  The
donor implements them.  This builder therefore merges, *dependency-closed*:

  * module level: `ctl_color_mask` (vectorised hue/saturation mask)
  * `CtlTracker`: `vel_of`
  * `CtlState`: `color`, `vel`, `lead`, `steer`, `dodge`, `rot_steer`, `box`,
    `row_x`, `grid`, `bfs` (plus whatever they call: `_kset`, `ctl_motion_mask`)
  * module level: the strict `_SCORE_*` parser + `_parse_score_num`

Guarantees (checked by scripts/verify_synth.py):
  * every cell still parses;
  * **no base line is deleted or rewritten** — this builder only inserts, so a
    score difference cannot come from quietly altered base logic;
  * each inserted method is a verbatim donor block, and every name it calls
    resolves to a base definition or another inserted block (fixpoint check);
  * prompts, SGLang configuration, the menu path, the turn cadence and the four
    practice-game solvers are byte-identical to the 0.429 base.

Usage
-----
    python scripts/build_synth.py --out submissions/synth-v1
    python scripts/verify_synth.py <notebook> --base-agent <base.ipynb> --show-diff
    python scripts/test_synth_features.py <notebook>
"""
from __future__ import annotations

import argparse
import json
import re
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
TOP = ROOT / "top10"
BASE_DIR = "01_ozertuu_gga-agent-0-429"
DONOR_DIR = "04_dosjannazirbayev_notebook47bfca4f36"
CELL_AGENT = 13

# what to merge, by unit ("Class.method" or a module-level name)
WANTED_CLASS = {
    "CtlTracker": ["vel_of"],
    "CtlState": ["color", "vel", "lead", "steer", "dodge", "rot_steer", "box", "row_x", "grid", "bfs"],
}
WANTED_MODULE = ["ctl_color_mask", "_parse_score_num"]
# constants _parse_score_num closes over (units_of treats a NAME = ... line as a unit)
EXTRA_CONSTS = ["_SCORE_KW_RE", "_SCORE_DOLLAR_RE", "_SCORE_LEAD_RE", "_SCORE_NOISE_RE"]

BUILTINS = set(dir(__builtins__)) | {
    "self", "None", "True", "False", "abs", "all", "any", "bool", "dict", "enumerate", "float",
    "int", "isinstance", "len", "list", "max", "min", "range", "round", "set", "sorted", "str",
    "sum", "tuple", "zip", "print", "repr", "type", "getattr", "hasattr", "super",
}


def nb_path(entry: str) -> Path:
    hits = sorted((TOP / entry).glob("*.ipynb"))
    if not hits:
        sys.exit(f"missing notebook for {entry} under {TOP}")
    return hits[0]


def load_cells(entry: str) -> list[dict]:
    return json.loads(nb_path(entry).read_text())["cells"]


def src(cell: dict) -> str:
    s = cell["source"]
    return s if isinstance(s, str) else "".join(s)


def set_src(cell: dict, text: str) -> None:
    lines = text.split("\n")
    cell["source"] = [ln + "\n" for ln in lines[:-1]] + ([lines[-1]] if lines[-1] else [])


def indent(ln: str) -> int:
    return len(ln) - len(ln.lstrip())


def units_of(text: str) -> dict[tuple[str | None, str], list[str]]:
    """Split a cell into definition units keyed by (class name or None, name)."""
    lines = text.split("\n")
    units: dict[tuple[str | None, str], list[str]] = {}
    i, n = 0, len(lines)
    while i < n:
        ln = lines[i]
        m_cls = re.match(r"^class (\w+)", ln)
        m_def = re.match(r"^def (\w+)\s*\(", ln)
        m_asg = re.match(r"^(_?[A-Za-z]\w*)\s*=", ln)
        if m_cls:
            cls = m_cls.group(1)
            cend = next((k for k in range(i + 1, n)
                         if lines[k].strip() and indent(lines[k]) == 0), n)
            j = i + 1
            while j < cend:
                lm = re.match(r"^    def (\w+)\s*\(", lines[j])
                if lm:
                    name = lm.group(1)
                    k = j + 1
                    while k < cend:
                        lk = lines[k]
                        if lk.strip() and indent(lk) <= 4:
                            break
                        k += 1
                    block = lines[j:k]
                    while block and not block[-1].strip():
                        block.pop()
                    units[(cls, name)] = block
                    j = k
                else:
                    j += 1
            units[(cls, "__class__")] = lines[i:cend]
            i = cend
        elif m_def:
            name = m_def.group(1)
            j = i + 1
            while j < n:
                lj = lines[j]
                if lj.strip() and indent(lj) == 0:
                    break
                j += 1
            units[(None, name)] = lines[i:j]
            i = j
        elif m_asg:
            name = m_asg.group(1)
            j = i + 1
            while j < n:
                lj = lines[j]
                if lj.strip() and indent(lj) == 0:
                    break
                j += 1
            units[(None, name)] = lines[i:j]
            i = j
        else:
            i += 1
    return units


def calls_in(block: list[str]) -> tuple[set[str], set[str]]:
    text = "\n".join(block)
    self_calls = set(re.findall(r"self\.(\w+)\s*\(", text))
    bare = set(re.findall(r"(?<![\w.])([A-Za-z_]\w*)\s*\(", text))
    keywords = {"if", "for", "while", "return", "and", "or", "not", "in", "lambda", "elif", "else",
                "with", "assert", "del", "import", "from", "raise", "yield", "try", "except"}
    return self_calls, bare - keywords


def resolve(wanted: set[tuple[str | None, str]], base: dict, donor: dict,
            module_sink: list[list[str]], class_sink: dict[str, list[list[str]]],
            taken: set[tuple[str | None, str]] | None = None) -> set[tuple[str | None, str]]:
    """Pull each wanted donor unit plus its dependency closure into the sinks.

    `taken` is shared across calls so a helper pulled in by two dependants is
    only added once."""
    # Sort set-based roots before traversing them; otherwise process-randomized
    # hash order can change donor block insertion order between builds.
    queue = sorted(wanted, key=lambda item: (item[0] or "", item[1]), reverse=True)
    taken = taken if taken is not None else set()
    unresolved: set[str] = set()
    while queue:
        key = queue.pop()
        if key in taken:
            continue
        if key not in donor:
            unresolved.add(f"{key[0]}.{key[1]}" if key[0] else key[1])
            continue
        if key in base:                      # base already defines it: never touch
            continue
        cls, name = key
        block = donor[key]
        taken.add(key)
        if cls is None:
            module_sink.append(block)
        else:
            class_sink.setdefault(cls, []).append(block)
        self_calls, bare = calls_in(block)
        for sc in sorted(self_calls):
            if sc in {k[1] for k in base if k[0] == cls} or sc in {k[1] for k in donor if k[0] == cls}:
                if (cls, sc) not in base:
                    queue.append((cls, sc))
        for b in sorted(bare):
            if b in BUILTINS or b in {"_np", "_math", "_re", "_time", "_collections", "_ast", "_random"}:
                continue
            if (None, b) in base:
                continue
            # module-level definition wins; else a method of the same class
            if (None, b) in donor:
                queue.append((None, b))
            elif (cls, b) in donor:
                queue.append((cls, b))
            else:
                alt = next((k for k in donor if k[1] == b), None)
                if alt is not None:
                    queue.append(alt)
    if unresolved:
        print(f"  ! donor units not found: {sorted(unresolved)}")
    return taken


def takes_no_self(block: list[str]) -> bool:
    """A method whose first parameter is not `self` needs @staticmethod once moved
    onto a class (the donor has `def _kset(keys)`)."""
    m = re.match(r"^    def (\w+)\(([^)]*)", block[0])
    if not m:
        return False
    params = [p.strip() for p in m.group(2).split(",") if p.strip()]
    return not params or params[0] not in ("self", "cls")


def build_agent(base_text: str, donor_text: str) -> tuple[str, list[str]]:
    base = units_of(base_text)
    donor = units_of(donor_text)
    module_sink: list[list[str]] = []
    class_sink: dict[str, list[list[str]]] = {}
    taken: set = set()
    for cls, names in WANTED_CLASS.items():
        taken = resolve({(cls, n) for n in names}, base, donor, module_sink, class_sink, taken)
    taken = resolve({(None, n) for n in WANTED_MODULE + EXTRA_CONSTS}, base, donor, module_sink, class_sink, taken)
    print("  merged donor units: " + ", ".join(sorted(
        (f"{c}.{n}" if c else n) for c, n in taken)))

    lines = base_text.split("\n")
    notes = []

    def insert_at(idx: int, block: list[str], label: str) -> None:
        nonlocal lines
        lines[idx:idx] = block + [""]
        notes.append(f"{label}: +{len(block)} lines at {idx}")

    # class methods: append at the very end of each class body
    for cls, blocks in class_sink.items():
        try:
            start = next(k for k, ln in enumerate(lines) if ln.startswith(f"class {cls}"))
        except StopIteration:
            sys.exit(f"base has no class {cls}")
        end = next((k for k in range(start + 1, len(lines))
                    if lines[k].strip() and indent(lines[k]) == 0), len(lines))
        payload: list[str] = []
        for b in blocks:
            if any(b[0] == ln for ln in lines):
                continue
            if takes_no_self(b):
                payload += ["", "    @staticmethod"] + b
            else:
                payload += [""] + b
        if payload:
            insert_at(end, payload, f"{cls}: " + ", ".join(b[0].strip()[:40] for b in blocks))

    # module-level helpers: before `def ctl_still(` (helpers) and before `def _clamp(`
    helper_anchor = next(k for k, ln in enumerate(lines) if ln.startswith("def ctl_still(cur, prev):"))
    score_anchor = next(k for k, ln in enumerate(lines) if ln.startswith("def _clamp(v, lo, hi):"))
    def unit_name(block: list[str]) -> str:
        m = re.match(r"^(?:def |class )?(_?\w+)", block[0])
        return m.group(1) if m else ""

    score_names = {"_SCORE_KW_RE", "_SCORE_DOLLAR_RE", "_SCORE_LEAD_RE", "_SCORE_NOISE_RE", "_parse_score_num"}
    helpers = [b for b in module_sink if unit_name(b) not in score_names]
    scores = [b for b in module_sink if unit_name(b) in score_names]
    if helpers:
        payload = []
        for b in helpers:
            payload += ([] if any(b[0] == ln for ln in lines) else b + [""])
        if payload:
            insert_at(helper_anchor, payload, "module helpers: " + ", ".join(b[0].split("(")[0][4:] for b in helpers))
    if scores:
        # _parse_score_num depends on the _SCORE_* regexes, which are separate units
        extra: list[list[str]] = []
        for name in ("_SCORE_KW_RE", "_SCORE_DOLLAR_RE", "_SCORE_LEAD_RE", "_SCORE_NOISE_RE"):
            if name in donor and name not in base:
                extra.append(donor[(None, name)])
        payload = []
        for b in extra + scores:
            if not any(b[0] == ln for ln in lines):
                payload += b + [""]
        if payload:
            insert_at(score_anchor, payload, "score parser (_SCORE_* + _parse_score_num)")
    for n in notes:
        print("  " + n)
    return "\n".join(lines), notes


def build(out: Path, name: str) -> Path:
    base = load_cells(BASE_DIR)
    donor = load_cells(DONOR_DIR)
    cells = [dict(c) for c in base]
    base_text = src(base[CELL_AGENT])
    merged, _ = build_agent(base_text, src(donor[CELL_AGENT]))
    print(f"  agent cell: {len(base_text.split(chr(10)))} -> {len(merged.split(chr(10)))} lines "
          f"(+{len(merged.split(chr(10))) - len(base_text.split(chr(10)))})")
    set_src(cells[CELL_AGENT], merged)

    cells.insert(0, {"cell_type": "markdown", "metadata": {}, "source": [
        f"# GGA synth · {name}\n",
        "\n",
        "**Base:** `ozertuu/gga-agent-0-429` — public **0.429**, highest-scoring public notebook\n",
        "in the tracked Code-tab snapshot.\n",
        "\n",
        "**Donor:** `dosjannazirbayev/notebook47bfca4f36` (v34) — public **0.401**, most\n",
        "feature-complete fork in the top ten.\n",
        "\n",
        "The base's controller prompt already tells the coach to aim with `s.lead` and find\n",
        "objects by colour, but the base's `CtlState` has no colour finder and its tracker has no\n",
        "velocity estimate, so on an unseen game those instructions raise AttributeError and the\n",
        "controller never starts. This build adds the donor's `s.color`, `s.vel`, `s.lead`,\n",
        "`s.steer`, `s.dodge`, `s.rot_steer`, `s.box`, `s.row_x`, `s.grid`, `s.bfs`, the\n",
        "vectorised `ctl_color_mask`, the tracker's `vel_of` and the strict `_parse_score_num`.\n",
        "\n",
        "Nothing else changes: prompts, SGLang configuration, the menu/start path, the turn\n",
        "cadence and the four practice-game solvers are byte-identical to the 0.429 base, and no\n",
        "base line is deleted or rewritten.\n",
    ]})
    cells.insert(1, {"cell_type": "code", "execution_count": None, "metadata": {}, "outputs": [], "source": [
        f"# synth build: {name}\n",
        f"SYNTH = {{'name': {name!r}, 'base': {BASE_DIR!r}, 'donor': {DONOR_DIR!r}}}\n",
        "print('SYNTH', SYNTH)\n"]})

    nb = {"cells": cells, "metadata": json.loads(nb_path(BASE_DIR).read_text())["metadata"],
          "nbformat": 4, "nbformat_minor": 5}
    out.mkdir(parents=True, exist_ok=True)
    slug = out.name.replace("_", "-")
    nb_file = out / f"{slug}.ipynb"
    nb_file.write_text(json.dumps(nb, indent=1))
    bm = json.loads((TOP / BASE_DIR / "kernel-metadata.json").read_text())
    meta = {
        "id": f"sonnguyen10/{slug}",
        "title": f"GGA {name.replace('-', ' ')}",
        "code_file": nb_file.name,
        "language": "python",
        "kernel_type": "notebook",
        "is_private": True,
        "enable_gpu": True,
        "enable_tpu": False,
        "enable_internet": False,
        "dataset_sources": bm["dataset_sources"],
        "kernel_sources": bm["kernel_sources"],
        "competition_sources": ["generalist-gaming-agent"],
        "model_sources": bm["model_sources"],
        "machine_shape": "NvidiaRtxPro6000",
    }
    (out / "kernel-metadata.json").write_text(json.dumps(meta, indent=2) + "\n")
    print(f"  wrote {nb_file} ({nb_file.stat().st_size // 1024} KiB) + kernel-metadata.json")
    return nb_file


def main() -> None:
    ap = argparse.ArgumentParser()
    ap.add_argument("--out", type=Path, required=True)
    ap.add_argument("--name", default="")
    args = ap.parse_args()
    out = args.out if args.out.is_absolute() else ROOT / args.out
    build(out, args.name or out.name)


if __name__ == "__main__":
    main()
