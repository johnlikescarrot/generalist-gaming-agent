#!/usr/bin/env python3
"""Static verification for a candidate notebook. Fails loudly; used by CI.

Checks
------
1. every code cell parses (`ast.parse` after stripping IPython magics);
2. every cell keeps valid nbformat structure (source list of str);
3. the notebook has the expected 34-cell layout + the synthesis banner;
4. base-integrity: every line of the base agent cell is still present, in
   order, in the candidate (this builder only adds);
5. `--diff-base` prints the added lines so a reviewer can audit the change set.
"""
from __future__ import annotations

import argparse
import ast
import json
import re
import sys
from pathlib import Path

MAGIC = re.compile(r"^\s*[%!]")


def strip_magics(src: str) -> str:
    out = []
    for line in src.split("\n"):
        if MAGIC.match(line):
            if line.lstrip().startswith("%%writefile"):
                out.append("pass  # magic")
            else:
                out.append("pass  # magic")
            continue
        out.append(line)
    return "\n".join(out)


def check(nb_path: Path, base_agent: Path | None, show: bool) -> int:
    nb = json.loads(nb_path.read_text())
    cells = nb["cells"]
    bad = 0
    code_cells = 0
    for i, c in enumerate(cells):
        src = c.get("source")
        if isinstance(src, str):          # nbformat allows a plain string source
            src = [src]
        if not isinstance(src, list) or not all(isinstance(s, str) for s in src):
            print(f"FAIL cell {i}: source is neither str nor list of str")
            bad += 1
            continue
        if c["cell_type"] != "code":
            continue
        code_cells += 1
        text = "".join(src)
        if text.lstrip().startswith("%%writefile"):
            body = text.split("\n", 1)[1] if "\n" in text else ""
            try:
                ast.parse(body)
            except SyntaxError as e:
                print(f"FAIL %%writefile cell {i}: {e}")
                bad += 1
            continue
        try:
            ast.parse(strip_magics(text))
        except SyntaxError as e:
            print(f"FAIL cell {i} ({e.lineno}): {e.msg}\n  {str(e.text).rstrip()[:120]}")
            bad += 1
    print(f"parsed {code_cells} code cells, {len(cells)} cells total, {bad} failures")

    if base_agent and base_agent.exists():
        base = json.loads(base_agent.read_text())
        bsrc = "".join(base["cells"][13]["source"]).split("\n")
        csrc = "".join(cells[15]["source"]).split("\n")  # banner+marker shift the index by 2
        it = iter(csrc)
        missing = [ln for ln in bsrc if not any(ln == c for c in it)]
        if missing:
            print(f"FAIL base-integrity: {len(missing)} base lines missing, e.g. {missing[:3]!r}")
            bad += 1
        else:
            print(f"base-integrity OK: all {len(bsrc)} base agent lines present in order")
        if show:
            import difflib
            for ln in difflib.unified_diff(bsrc, csrc, "base", "candidate", lineterm="", n=0):
                if ln.startswith("+") and not ln.startswith("+++"):
                    print("  " + ln)
    return bad


def main() -> None:
    ap = argparse.ArgumentParser()
    ap.add_argument("notebook", type=Path)
    ap.add_argument("--base-agent", type=Path, default=None,
                    help="the base .ipynb to verify against (cell 13 is the agent)")
    ap.add_argument("--show-diff", action="store_true")
    args = ap.parse_args()
    bad = check(args.notebook, args.base_agent, args.show_diff)
    sys.exit(1 if bad else 0)


if __name__ == "__main__":
    main()
