"""Rebuild the audited GGA candidate from the best public notebook plus two guarded patches.

This operation is local and deterministic; it never contacts Kaggle. Use --check in CI to
fail if the checked-in submission notebook no longer matches its documented provenance.
"""
from __future__ import annotations

import argparse
import shutil
import subprocess
import sys
import tempfile
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
BASE = ROOT / "entries/top_01__ozertuu__gga-agent-0-429/notebook.ipynb"
DEFAULT_OUT = ROOT / "notebook/gga_submission.ipynb"


def run(*args: str) -> None:
    subprocess.run([sys.executable, *args], cwd=ROOT, check=True)


def build(out: Path) -> None:
    if not BASE.is_file():
        raise FileNotFoundError(f"baseline notebook is missing: {BASE.relative_to(ROOT)}")
    out.parent.mkdir(parents=True, exist_ok=True)
    with tempfile.TemporaryDirectory(prefix="gga-candidate-") as temp:
        base_build = Path(temp) / "base.ipynb"
        patched = Path(temp) / "candidate.ipynb"
        run("ci/build_notebook.py", "--base", str(BASE), "--out", str(base_build))
        run("ci/apply_patches.py", str(base_build), str(patched), "v43", "v34")
        run("ci/verify_notebook.py", str(patched))
        shutil.copyfile(patched, out)


def main() -> int:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--out", type=Path, default=DEFAULT_OUT)
    parser.add_argument("--check", action="store_true", help="verify output is up-to-date; do not write")
    args = parser.parse_args()

    if args.check:
        if not args.out.is_file():
            print(f"missing candidate notebook: {args.out}", file=sys.stderr)
            return 1
        with tempfile.TemporaryDirectory(prefix="gga-candidate-check-") as temp:
            generated = Path(temp) / "candidate.ipynb"
            build(generated)
            if generated.read_bytes() != args.out.read_bytes():
                print(f"candidate is out of date: {args.out}", file=sys.stderr)
                return 1
        print(f"candidate is reproducible and in sync: {args.out}")
        return 0

    build(args.out)
    print(f"built {args.out}")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
