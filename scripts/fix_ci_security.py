#!/usr/bin/env python3
"""One-shot CI repair: strip leaked token literals and token dispatch inputs
from .github/workflows/*.yml, swap base64 token env for the Actions secret,
and fix the missing `import os` in scripts/download_top10.py.

Mirrors the policy enforced by tests/test_workflow_security.py:
  - no KGAT_... literals in workflows
  - no kaggle_token / kaggle_api_token workflow_dispatch inputs
  - credentials come only from secrets.KAGGLE_API_TOKEN
"""
from __future__ import annotations

import re
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
WF = ROOT / ".github" / "workflows"

KGAT_LITERAL = re.compile(r"\s*\|\|\s*'KGAT_[A-Za-z0-9_-]+'")
TOKEN_INPUT_DEF = re.compile(r"^      (?:kaggle_api_token|kaggle_token)\s*:")
INPUT_REF = re.compile(r"\$\{\{\s*inputs\.(?:kaggle_api_token|kaggle_token)\s*\|\|\s*secrets\.KAGGLE_API_TOKEN\s*\}\}")
INPUT_ONLY = re.compile(r"\$\{\{\s*inputs\.(?:kaggle_api_token|kaggle_token)\s*\}\}")
TOK_B64 = re.compile(r"^(      )KAGGLE_TOK_B64:\s*\S+\s*$", re.MULTILINE)


def fix_workflow(path: Path) -> bool:
    original = text = path.read_text(encoding="utf-8")

    # 1. raw token fallbacks -> secret only
    text = KGAT_LITERAL.sub("", text)

    # 2. input references -> secret (or empty string for INPUT_TOKEN env lines)
    text = INPUT_REF.sub("${{ secrets.KAGGLE_API_TOKEN }}", text)
    text = re.sub(
        r"^(      INPUT_TOKEN: )\$\{\{\s*inputs\.(?:kaggle_api_token|kaggle_token)\s*\}\}",
        r'\1""',
        text,
        flags=re.MULTILINE,
    )
    text = INPUT_ONLY.sub('""', text)

    # 3. drop the input definitions (key line + more-indented children)
    lines = text.splitlines(keepends=True)
    out: list[str] = []
    skipping = False
    for line in lines:
        if TOKEN_INPUT_DEF.match(line):
            skipping = True
            continue
        if skipping:
            if line.strip() and (len(line) - len(line.lstrip())) <= 6:
                skipping = False
            else:
                continue
        out.append(line)
    text = "".join(out)

    # 3b. drop now-empty `inputs:` keys (invalid for workflow_dispatch)
    lines = text.splitlines(keepends=True)
    out = []
    for i, line in enumerate(lines):
        if re.match(r"^    inputs:\s*$", line):
            nxt = None
            for j in range(i + 1, len(lines)):
                if lines[j].strip():
                    nxt = lines[j]
                    break
            if nxt is None or (len(nxt) - len(nxt.lstrip())) <= 4:
                continue
        out.append(line)
    text = "".join(out)

    # 4. base64 token env -> secret
    text = TOK_B64.sub(r"\1KAGGLE_API_TOKEN: ${{ secrets.KAGGLE_API_TOKEN }}", text)

    if text != original:
        path.write_text(text, encoding="utf-8")
        return True
    return False


def main() -> None:
    changed = []
    for path in sorted(WF.glob("*.yml")):
        if fix_workflow(path):
            changed.append(path.name)
    print(f"updated {len(changed)} workflows:")
    for name in changed:
        print(f"  {name}")

    dl = ROOT / "scripts" / "download_top10.py"
    src = dl.read_text(encoding="utf-8")
    if re.search(r"^import os$", src, flags=re.MULTILINE) is None:
        src = src.replace("import argparse\n", "import argparse\nimport os\n", 1)
        dl.write_text(src, encoding="utf-8")
        print("fixed scripts/download_top10.py (added import os)")


if __name__ == "__main__":
    main()
