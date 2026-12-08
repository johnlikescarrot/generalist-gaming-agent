#!/usr/bin/env python3
"""Harvest the competition harness so the sandbox can study the exact protocol.

Needed: gga/protocol.py, gga/game.py, kaggle_evaluation/gga/gga_inference_server.py,
games.json, and the two pinned starter notebooks (which show the exact submission
contract). Everything is text-only and size-capped.
"""
from __future__ import annotations

import argparse
import io
import json
import sys
import time
import zipfile
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent))
from kaggle_client import api_json, api_raw, log, run, write_json  # noqa: E402

COMPETITION = "generalist-gaming-agent"
STARTERS = [
    "martynaplomecka/gga-starter-gemma-4-31b-on-transformers",
    "martynaplomecka/gga-starter-drex-max-decision-model",
]
MAX_BYTES = 2_500_000


def retry(fn, tries: int = 4, base: float = 4.0, label: str = "call"):
    last = None
    for i in range(tries):
        try:
            return fn()
        except Exception as exc:  # noqa: BLE001
            last = exc
            wait = base * (2 ** i)
            log(f"  retry {label} ({i + 1}/{tries}) {wait:.0f}s: {str(exc)[:140]}")
            time.sleep(wait)
    raise RuntimeError(str(last))


def list_files(out: Path) -> list[dict]:
    """kaggle competitions files --csv, with page-token following."""
    rows: list[dict] = []
    rc, txt = run(["kaggle", "competitions", "files", COMPETITION, "--csv"], timeout=300)
    (out / "files_page1.txt").write_text(txt, encoding="utf-8")
    import csv as _csv
    lines = [ln for ln in txt.splitlines() if ln.strip()]
    # First line may be a "Next Page Token = ..." notice
    token = None
    for i, ln in enumerate(lines):
        if ln.startswith("Next Page Token"):
            token = ln.split("=", 1)[1].strip()
            lines = lines[i + 1:]
            break
    if lines:
        rows.extend(_csv.DictReader(lines))
    page = 1
    while token and page < 25:
        page += 1
        rc, txt = run(["kaggle", "competitions", "files", COMPETITION, "--page-token", token,
                       "--csv"], timeout=300)
        (out / f"files_page{page}.txt").write_text(txt, encoding="utf-8")
        lines = [ln for ln in txt.splitlines() if ln.strip()]
        token = None
        for i, ln in enumerate(lines):
            if ln.startswith("Next Page Token"):
                token = ln.split("=", 1)[1].strip()
                lines = lines[i + 1:]
                break
        if lines and lines[0].startswith("name,"):
            rows.extend(_csv.DictReader(lines))
    log(f"competition file rows: {len(rows)}")
    return rows


WANT_PREFIX = ("gga/", "kaggle_evaluation/", "submission/", "kit/")
WANT_SUFFIX = (".py", ".json", ".md", ".yaml", ".yml", ".sha256", ".txt", ".toml")


def fetch_harness(files: list[dict], out: Path) -> dict:
    info: dict = {"kept": [], "errors": [], "count": len(files)}
    for row in files:
        name = (row.get("name") or "").strip()
        if not name:
            continue
        try:
            size = int(float(row.get("size") or 0))
        except ValueError:
            size = 0
        is_root = "/" not in name
        if not (is_root or name.startswith(WANT_PREFIX)) or not name.endswith(WANT_SUFFIX):
            continue
        if size > MAX_BYTES:
            continue
        try:
            raw = retry(lambda: api_raw(f"/competitions/files/{COMPETITION}/{name}", timeout=180),
                        tries=3, label=name)
        except Exception as exc:  # noqa: BLE001
            info["errors"].append(f"{name}: {str(exc)[:140]}")
            continue
        if len(raw) > MAX_BYTES:
            continue
        target = out / "harness" / name
        target.parent.mkdir(parents=True, exist_ok=True)
        target.write_bytes(raw)
        info["kept"].append(name)
        time.sleep(0.4)
    return info


def fetch_starter(ref: str, out: Path) -> dict:
    dest = out / "starters" / ref.replace("/", "__")
    dest.mkdir(parents=True, exist_ok=True)
    info = {"ref": ref, "ok": False}
    try:
        raw = retry(lambda: api_raw(f"/kernels/pull/{ref}", timeout=240), label=ref)
        with zipfile.ZipFile(io.BytesIO(raw)) as zf:
            for zi in zf.infolist():
                if zi.file_size <= MAX_BYTES:
                    zf.extract(zi, dest)
        info["ok"] = True
        info["files"] = sorted(p.name for p in dest.rglob("*") if p.is_file())
    except Exception as exc:  # noqa: BLE001
        info["error"] = str(exc)[:300]
    return info


def disks(out: Path) -> dict:
    """Disk usage of the data explorer, which tells us what the kit/ contains."""
    info = {}
    for path, params in (
        ("/competitions/list", {"search": COMPETITION}),
        ("/competitions/view", {"competitionName": COMPETITION}),
    ):
        try:
            info[path] = "ok"
            write_json(out / (path.strip("/").replace("/", "_") + ".json"),
                       api_json(path, params, timeout=120))
        except Exception as exc:  # noqa: BLE001
            info[path] = str(exc)[:160]
    return info


def main() -> int:
    ap = argparse.ArgumentParser()
    ap.add_argument("--out", default="research/harness")
    args = ap.parse_args()
    out = Path(args.out)
    out.mkdir(parents=True, exist_ok=True)
    result = {"competition": COMPETITION}
    files = list_files(out)
    write_json(out / "files_all.json", files[:5000])
    result["harness"] = fetch_harness(files, out)
    result["starters"] = [fetch_starter(r, out) for r in STARTERS]
    result["api"] = disks(out)
    write_json(out / "result.json", result)
    log(json.dumps({k: (v if k != "harness" else {kk: (vv[:60] if isinstance(vv, list) else vv)
                                                   for kk, vv in v.items()})
                    for k, v in result.items()}, indent=2)[:3000])
    return 0


if __name__ == "__main__":
    sys.exit(main())
