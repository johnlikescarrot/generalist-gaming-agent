#!/usr/bin/env python3
"""Build submissions/v7-synthesis/ = synth-v1 (0.429 entry-08 + donor CtlState
surface) + the guarded v5-synthesis change set (reflection, stall recovery,
ctl-resume/quiet, turn settle, stagnation, endgame, unstick, cycle, strict
score parse), applied to the synth agent cell with exact-match anchors.

Why this shape
--------------
* synth-v1 fixes the advertised-but-missing controller API (`s.lead`,
  `s.color`, `s.dodge`, `s.steer`, `s.bfs`, ...) so coach-written 5 Hz
  controllers stop dying with AttributeError on the 16 unseen games.
* v5-synthesis carries the measured top-10 guard set (goodpjw2008 0.340->0.388,
  flexonafft turn-live 0.343->0.392, stagnation/endgame/unstick).
* entry-08 (synth's base) already contains the turn-live handoff, so v5's
  turn-live hunk is skipped with an assertion instead of being double-applied.

Every hunk is an exact-match anchored edit: a hunk that does not match exactly
once (and is not on the explicit redundant-skip list) aborts the build.
Nothing is applied blindly. After the merge all code cells must parse.

Usage:  python scripts/build_v7.py [--check]
"""
from __future__ import annotations

import argparse
import ast
import difflib
import json
import pathlib
import sys

ROOT = pathlib.Path(__file__).resolve().parents[1]
BASE = ROOT / "submissions" / "baseline-v1" / "gga-agent-0-429.ipynb"
SYNTH = ROOT / "submissions" / "synth-v1" / "synth-v1.ipynb"
V5 = ROOT / "submissions" / "v5-synthesis" / "gga-agent-v5-synthesis.ipynb"
OUT_DIR = ROOT / "submissions" / "v7-synthesis"
OUT = OUT_DIR / "gga-v7-synthesis.ipynb"

PROVENANCE = """# GGA v7 synthesis — controller surface + guarded top-10 guards (target > 0.588)

Built by `scripts/build_v7.py` as the composition of the two strongest verified
candidates on the 0.429 public backbone:

1. **`submissions/synth-v1`** — `ozertuu/gga-sglang-cache-builder` (public 0.429)
   plus the dependency-closed `CtlState` surface from
   `dosjannazirbayev/notebook47bfca4f36` (v34, 0.401): `s.lead`, `s.color`,
   `s.vel`, `s.steer`, `s.dodge`, `s.rot_steer`, `s.box`, `s.row_x`, `s.grid`,
   `s.bfs`, `ctl_color_mask`, the strict score parser. The 0.429 base's coach
   prompt *advertises* these calls but the base does not define them, so every
   use raised AttributeError, the controller was rejected, and the game fell
   back to the blind actor loop — the dominant failure mode on unseen games.
   The entry-08 base also already ships the turn-live handoff (four live frames
   release a turns hold, flexonafft 0.343 -> 0.392).
2. **`submissions/v5-synthesis`** — the guarded top-10 change set on the same
   backbone: `REFLECT` failure lessons, robust coach-field parsing, stall
   recovery with freshness guards, stall frame pair, controller quiet timeout
   15 s, controller auto-resume after transient scene changes, conservative
   turn settle, v3-unstick frozen-screen throttle, score-stagnation advice,
   endgame urgency, period-2 cycle warning, strict numeric SCORE parsing.

Merge rules (enforced by the builder):

* every v5 hunk is an exact-match anchor against the synth agent cell and must
  match exactly once, or the build aborts;
* v5's turn-live hunk is skipped **only** because entry-08 already contains the
  handoff (asserted: `turn_live_frames` present);
* no synth insertion is removed or rewritten — the donor surface stays intact;
* every code cell must `ast.parse` after the merge.

Credits: ozertuu, kindasomethin, shoryakumarmishra, dosjannazirbayev,
flexonafft, goodpjw2008, areebbb, dennis6886, lopure, zhitaozou, dfranzen,
pennyroyal, and the other top-10 authors.
"""


def src_of(cell: dict) -> str:
    s = cell["source"]
    return s if isinstance(s, str) else "".join(s)


def set_src(cell: dict, text: str) -> None:
    lines = text.split("\n")
    cell["source"] = [ln + "\n" for ln in lines[:-1]] + ([lines[-1]] if lines[-1] else [])


def agent_index(cells: list[dict]) -> int:
    return max(range(len(cells)), key=lambda i: len(src_of(cells[i])))


def insert_anchored(s: str, base_before: list[str], base_after: list[str],
                    new: str, where: str) -> str:
    """Insert `new` at the position delimited by base context, uniquely."""
    for bk in (5, 4, 3, 2, 1):
        for ak in (3, 2, 1, 0):
            if bk > len(base_before) or ak > len(base_after):
                continue
            bp = base_before[-bk:]
            ap = base_after[:ak]
            window = "".join(bp) + "".join(ap)
            if not window.strip():
                continue
            n = s.count(window)
            if n == 1:
                idx = s.index(window) + len("".join(bp))
                return s[:idx] + new + s[idx:]
    raise SystemExit(
        f"ABORT {where}: no unique insert anchor found\n"
        f"---BEFORE---\n{''.join(base_before[-4:])[:300]}\n"
        f"---AFTER---\n{''.join(base_after[:4])[:300]}"
    )


# Re-anchor overrides: hunks whose base-01 context does not exist in the
# entry-08-derived synth cell (entry-08 already ships a robust case/markdown
# tolerant field parser). Keyed by (tag, i1, i2); value = (before_lines,
# after_lines) snippets taken from the SYNTH cell that delimit the insertion.
def _synth_read_advice_split(s: str) -> tuple[list[str], list[str]]:
    """Locate the unique split point inside synth's _read_advice:
    end of the field-parsing loop -> start of `notes = [...]`."""
    marker_new = "                fields[m.group(1)] = m.group(2).strip()\n"
    marker_old = "                fields[key] = val\n"
    marker = marker_new if marker_new in s else marker_old
    tail = "        notes = [f'{k}: {fields[k][:JOURNAL_NOTE_MAX]}"
    i = s.find(marker)
    j = s.find(tail)
    if i < 0 or j < 0 or s.find(marker, i + 1) >= 0 or s.find(tail, j + 1) >= 0:
        raise SystemExit("ABORT: cannot locate synth _read_advice split point")
    before = s[: j].splitlines(keepends=True)[-6:]
    after = s[j:].splitlines(keepends=True)[:3]
    return before, after


# Hunk re-anchors keyed by (tag, i1, i2) — see module docstring.
OVERRIDES = {
    ("insert", 1996, 1996): _synth_read_advice_split,
}


def build() -> pathlib.Path:
    base_nb = json.loads(BASE.read_text())
    synth_nb = json.loads(SYNTH.read_text())
    v5_nb = json.loads(V5.read_text())

    base_cell = src_of(base_nb["cells"][agent_index(base_nb["cells"])])
    v5_cell = src_of(v5_nb["cells"][agent_index(v5_nb["cells"])])
    synth_cells = synth_nb["cells"]
    ai = agent_index(synth_cells)
    synth_cell = src_of(synth_cells[ai])

    base_lines = base_cell.splitlines(keepends=True)
    v5_lines = v5_cell.splitlines(keepends=True)

    sm = difflib.SequenceMatcher(None, base_lines, v5_lines, autojunk=False)
    hunks = [h for h in sm.get_opcodes() if h[0] != "equal"]
    print(f"v5 agent-cell hunks: {len(hunks)}")

    applied, skipped = [], []
    # Apply bottom-up so earlier indices stay valid (also fine for anchors).
    for tag, i1, i2, j1, j2 in sorted(hunks, key=lambda h: -h[1]):
        where = f"{tag} base[{i1}:{i2}]"
        new_text = "".join(v5_lines[j1:j2])
        if tag in ("replace", "delete"):
            old = "".join(base_lines[i1:i2])
            n = synth_cell.count(old)
            if n == 0 and "turn_live_frames" in new_text and "turn_live_frames" in synth_cell:
                skipped.append(where + " (redundant: entry-08 turn-live)")
                continue
            if n != 1:
                raise SystemExit(f"ABORT {where}: anchor count {n} != 1")
            synth_cell = synth_cell.replace(old, new_text, 1)
            applied.append(where)
        elif tag == "insert":
            ov = OVERRIDES.get((tag, i1, i2))
            if ov is not None:
                before, after = ov(synth_cell)
            else:
                before, after = base_lines[:i1], base_lines[i2:]
            synth_cell = insert_anchored(synth_cell, before, after, new_text, where)
            applied.append(where)
        else:
            raise SystemExit(f"ABORT {where}: unexpected tag")

    # Validate the merged agent cell parses.
    ast.parse(synth_cell)

    # Feature gates: both streams must be present after the merge.
    required = {
        "synth CtlState.lead": "def lead(",
        "synth CtlState.dodge": "def dodge(",
        "synth CtlState.bfs": "def bfs(",
        "synth color mask": "def ctl_color_mask(",
        "v5 reflection": "OURS_REFLECT" if "OURS_REFLECT" in v5_cell else "REFLECT",
        "v5 stagnation": "OURS_STAGNATION" if "OURS_STAGNATION" in v5_cell else "stagnation",
        "v5 endgame": "OURS_ENDGAME" if "OURS_ENDGAME" in v5_cell else "endgame",
        "turn-live (entry-08)": "turn_live_frames",
    }
    for name, needle in required.items():
        if needle not in synth_cell:
            raise SystemExit(f"ABORT: feature missing after merge: {name} ({needle!r})")
    # v5 features must all be present: compare which v5-only markers exist.
    for marker in _v5_markers(v5_cell, base_cell):
        if marker not in synth_cell:
            raise SystemExit(f"ABORT: v5 marker missing after merge: {marker!r}")

    set_src(synth_cells[ai], synth_cell)

    # Extend the first markdown cell with v7 provenance.
    if synth_cells[0]["cell_type"] == "markdown":
        head = src_of(synth_cells[0])
        if "v7 synthesis" not in head:
            set_src(synth_cells[0], head.rstrip() + "\n\n" + PROVENANCE)
    else:
        synth_cells.insert(0, {"cell_type": "markdown", "metadata": {},
                               "source": PROVENANCE.splitlines(keepends=True)})

    # Every code cell must parse.
    for i, c in enumerate(synth_cells):
        if c["cell_type"] != "code":
            continue
        body = "\n".join(
            "pass  # magic" if (ln.startswith("%%") or ln.startswith("!")) else ln
            for ln in src_of(c).splitlines()
        )
        try:
            ast.parse(body)
        except SyntaxError as e:
            raise SystemExit(f"ABORT: cell {i} SyntaxError: {e}")

    OUT_DIR.mkdir(parents=True, exist_ok=True)
    OUT.write_text(json.dumps(synth_nb, indent=1, ensure_ascii=False) + "\n")

    # kernel metadata: same sources as synth-v1, new identity.
    meta = json.loads((ROOT / "submissions" / "synth-v1" / "kernel-metadata.json").read_text())
    meta["id"] = "sonnguyen10/gga-v7-synthesis"
    meta["title"] = "GGA v7 synthesis"
    meta["code_file"] = OUT.name
    (OUT_DIR / "kernel-metadata.json").write_text(json.dumps(meta, indent=2) + "\n")

    (OUT_DIR / "CHANGES.md").write_text(
        PROVENANCE
        + "\n## Builder report\n\n"
        + f"* applied hunks: {len(applied)}\n"
        + f"* skipped hunks: {len(skipped)}\n"
        + "".join(f"  * {s}\n" for s in skipped)
        + f"* agent cell: {len(base_cell)} -> {len(synth_cell)} chars\n"
        + "* all code cells parse (`ast.parse`)\n",
        encoding="utf-8",
    )
    print(f"wrote {OUT} (agent {len(base_cell)} -> {len(synth_cell)} chars, "
          f"applied {len(applied)}, skipped {len(skipped)})")
    return OUT


def _v5_markers(v5_cell: str, base_cell: str) -> list[str]:
    """Sentinel strings that v5 introduces relative to the baseline."""
    markers = []
    for line in v5_cell.splitlines():
        s = line.strip()
        if not s or s.startswith("#"):
            continue
        # v5-added lines carry these distinctive tokens
        for tok in ("OURS_REFLECT", "OURS_STALL", "OURS_CTL_RESUME", "OURS_CTL_QUIET",
                    "OURS_STAGNATION", "OURS_ENDGAME", "OURS_CYCLE", "OURS_STATS",
                    "auto-resume", "stall_frame"):
            if tok in s and tok not in base_cell:
                if tok not in markers:
                    markers.append(tok)
    # enough: presence of each token somewhere after merge
    return markers


def main() -> int:
    ap = argparse.ArgumentParser()
    ap.add_argument("--check", action="store_true",
                    help="rebuild to a temp file and compare with the checked-in output")
    args = ap.parse_args()
    if args.check:
        import tempfile
        with tempfile.TemporaryDirectory() as t:
            global OUT, OUT_DIR
            real_out, real_dir = OUT, OUT_DIR
            OUT_DIR = pathlib.Path(t)
            OUT = OUT_DIR / OUT.name
            build()
            same = OUT.read_bytes() == real_out.read_bytes()
            OUT, OUT_DIR = real_out, real_dir
            if not same:
                print("v7 candidate is out of date", file=sys.stderr)
                return 1
        print("v7 candidate is reproducible and in sync")
        return 0
    build()
    return 0


if __name__ == "__main__":
    sys.exit(main())
