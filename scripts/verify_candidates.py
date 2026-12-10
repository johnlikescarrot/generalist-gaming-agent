#!/usr/bin/env python3
"""Static gate for the candidate notebooks: every code cell must parse.

`%%writefile` cells are checked as the module they write, cell magics are
skipped, line magics/shell escapes are blanked. Also reports the cell count and
the diff surface between two candidates.

    python scripts/verify_candidates.py                 # all submissions/*/
    python scripts/verify_candidates.py c2-hybrid-antihijack --diff c4-entry1-control
"""
from __future__ import annotations

import ast
import difflib
import json
import re
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
SUBS = ROOT / "submissions"


def clean(src: str) -> str:
    lines = []
    for line in src.splitlines():
        stripped = line.lstrip()
        if stripped.startswith("%%"):
            continue
        if stripped.startswith("!") or stripped.startswith("%"):
            lines.append("pass")
            continue
        lines.append(line)
    return "\n".join(lines)


def check(path: Path) -> list[str]:
    problems: list[str] = []
    nb = json.loads(path.read_text())
    for i, cell in enumerate(nb["cells"]):
        if cell["cell_type"] != "code":
            continue
        src = "".join(cell["source"])
        head = src.splitlines()[0] if src.splitlines() else ""
        if head.startswith("%%"):
            body = clean("\n".join(src.splitlines()[1:]))
            label = f"cell{i} ({head.split()[0]})"
        else:
            body = clean(src)
            label = f"cell{i}"
        try:
            ast.parse(body)
        except SyntaxError as exc:
            problems.append(f"{path.name} {label}: {exc}")
    return problems


def bodies(path: Path) -> list[str]:
    nb = json.loads(path.read_text())
    return ["".join(c["source"]) for c in nb["cells"] if c["cell_type"] == "code"]


def main(argv: list[str]) -> int:
    args = argv[1:]
    diff_with = None
    if "--diff" in args:
        idx = args.index("--diff")
        diff_with = args[idx + 1]
        args = args[:idx] + args[idx + 2:]
    names = args or sorted(p.name for p in SUBS.iterdir()
                           if p.is_dir() and list(p.glob("*.ipynb")))
    bad: list[str] = []
    for name in names:
        d = SUBS / name
        books = sorted(d.glob("*.ipynb"))
        if not books:
            print(f"{name}: no notebook")
            continue
        book = books[0]
        problems = check(book)
        bad += problems
        print(f"{name}: {len(bodies(book))} code cells, "
              f"{'OK' if not problems else f'{len(problems)} SYNTAX PROBLEM(S)'}")
        for problem in problems:
            print("   ", problem)
        if diff_with:
            other = sorted((SUBS / diff_with).glob("*.ipynb"))[0]
            a, b = bodies(other), bodies(book)
            changed = [(i, x, y) for i, (x, y) in enumerate(zip(a, b))
                       if not difflib.SequenceMatcher(None, x, y).ratio() == 1.0]
            print(f"   diff vs {diff_with}: {len(changed)} code cell(s) differ: "
                  f"{[i for i, _, _ in changed]}")
            for i, x, y in changed:
                d_lines = [l for l in difflib.unified_diff(x.splitlines(), y.splitlines(), lineterm="")
                           if l[:1] in "+-" and not l.startswith(("+++", "---"))]
                print(f"   cell{i}: {len(d_lines)} changed line(s)")
    return 1 if bad else 0


if __name__ == "__main__":
    sys.exit(main(sys.argv))
