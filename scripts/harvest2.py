#!/usr/bin/env python3
"""Fetch only the harness files we actually need, using the Kaggle CLI's
per-file download (the /competitions/files/<name> HTTP path 404s).

Targets: gga/protocol.py, gga/game.py, gga/spec.py, gga/scoring.py,
kaggle_evaluation/gga/gga_inference_server.py, games.json, dataset_provenance.json
plus a size inventory of kit/.
"""
from __future__ import annotations

import argparse
import io
import json
import shutil
import sys
import zipfile
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent))
from kaggle_client import api_raw, log, run, write_json  # noqa: E402

COMPETITION = "generalist-gaming-agent"
TARGETS = [
    "gga/protocol.py",
    "gga/game.py",
    "gga/spec.py",
    "gga/scoring.py",
    "gga/runner.py",
    "gga/state.py",
    "gga/replay.py",
    "gga/__init__.py",
    "kaggle_evaluation/gga/gga_inference_server.py",
    "kaggle_evaluation/gga/__init__.py",
    "kaggle_evaluation/gga_gateway.py",
    "games.json",
    "dataset_provenance.json",
    "assets.sha256",
    "__init__.py",
]


def fetch_one(name: str, out: Path) -> dict:
    tmp = out / "_tmp"
    if tmp.exists():
        shutil.rmtree(tmp)
    tmp.mkdir(parents=True, exist_ok=True)
    rc, txt = run(["kaggle", "competitions", "download", COMPETITION, "-f", name, "-p", str(tmp)],
                  timeout=300)
    got = []
    for z in tmp.glob("*.zip"):
        try:
            with zipfile.ZipFile(z) as zf:
                for zi in zf.infolist():
                    if zi.file_size > 4_000_000:
                        continue
                    zf.extract(zi, out / "harness")
                    got.append(zi.filename)
        except Exception as exc:  # noqa: BLE001
            return {"file": name, "rc": rc, "error": f"zip: {exc}"[:200]}
    for f in tmp.rglob("*"):
        if f.is_file() and f.suffix != ".zip":
            dest = out / "harness" / f.name
            dest.parent.mkdir(parents=True, exist_ok=True)
            shutil.copy2(f, dest)
            got.append(f.name)
    shutil.rmtree(tmp, ignore_errors=True)
    return {"file": name, "rc": rc, "extracted": got, "log_tail": txt[-500:] if rc else ""}


def starters(out: Path) -> list[dict]:
    res = []
    for ref, slug in (
        ("martynaplomecka/gga-starter-gemma-4-31b-on-transformers", "starter_gemma"),
        ("martynaplomecka/gga-starter-drex-max-decision-model", "starter_drex"),
    ):
        dest = out / "starters" / slug
        dest.mkdir(parents=True, exist_ok=True)
        rc, txt = run(["kaggle", "kernels", "pull", ref, "-p", str(dest), "-m"], timeout=300)
        files = [p.name for p in dest.rglob("*") if p.is_file()]
        res.append({"ref": ref, "rc": rc, "files": files})
    return res


def kit_inventory(out: Path) -> dict:
    """List kit/ + wheel names so we know which offline installs ship."""
    rows = []
    for page in range(1, 26):
        f = out / f"files_page{page}.txt"
        if not f.exists():
            break
        for line in f.read_text(errors="replace").splitlines():
            parts = line.split(",")
            if len(parts) >= 2 and parts[0].startswith(("kit/", "gga/", "kaggle_evaluation/")):
                rows.append({"name": parts[0], "size": parts[1]})
    write_json(out / "required_files.json", rows)
    return {"rows": len(rows), "kit": [r["name"] for r in rows if r["name"].startswith("kit/")][:200]}


def main() -> int:
    ap = argparse.ArgumentParser()
    ap.add_argument("--out", default="research/harness")
    args = ap.parse_args()
    out = Path(args.out)
    (out / "harness").mkdir(parents=True, exist_ok=True)
    result = {"files": [], "starters": [], "kit": {}}
    for name in TARGETS:
        r = fetch_one(name, out)
        result["files"].append(r)
        log(json.dumps(r)[:400])
        write_json(out / "result2.json", result)
    result["starters"] = starters(out)
    result["kit"] = kit_inventory(out)
    write_json(out / "result2.json", result)
    print(json.dumps(result, indent=2)[:4000])
    return 0


if __name__ == "__main__":
    sys.exit(main())
