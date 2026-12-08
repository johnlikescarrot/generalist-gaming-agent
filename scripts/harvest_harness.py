#!/usr/bin/env python3
"""Harvest the competition harness (gga/, kaggle_evaluation/, games.json, starter
notebooks, models listing) so the sandbox can study the exact protocol.

Runs in GitHub Actions. Writes text-only extracts under --out.
"""
from __future__ import annotations

import argparse
import csv
import io
import json
import re
import sys
import zipfile
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent))
from kaggle_client import api_json, api_raw, log, run, write_json  # noqa: E402

COMPETITION = "generalist-gaming-agent"
TEXT_EXTS = {".py", ".md", ".txt", ".json", ".yaml", ".yml", ".toml", ".cfg",
             ".ini", ".html", ".htm", ".js", ".css", ".csv", ".sha256", ".sh"}
MAX_TEXT_BYTES = 3_000_000


def competition_files(out: Path) -> dict:
    """kaggle competitions download -> keep the text parts only."""
    info: dict = {}
    tmp = out / "_tmp"
    tmp.mkdir(parents=True, exist_ok=True)
    rc, cli = run(["kaggle", "competitions", "files", COMPETITION, "--csv"], timeout=300)
    (out / "files_listing.csv").write_text(cli, encoding="utf-8")
    info["listing_rc"] = rc

    # Targeted per-file download of small harness files via the API.
    wanted_by_api = []
    try:
        listing = api_json(f"/competitions/files", {"competitionName": COMPETITION}, timeout=180)
        write_json(out / "files_listing.json", listing)
        for key in ("files", "datasetFiles"):
            for f in listing.get(key, []) if isinstance(listing, dict) else []:
                name = f.get("name") or f.get("fileName")
                size = f.get("totalBytes") or f.get("size") or 0
                if name:
                    wanted_by_api.append((name, size))
    except Exception as exc:  # noqa: BLE001
        info["api_listing_error"] = str(exc)

    info["file_count"] = len(wanted_by_api)
    kept = []
    for name, size in wanted_by_api:
        suffix = Path(name).suffix.lower()
        if suffix not in TEXT_EXTS:
            continue
        if size and size > MAX_TEXT_BYTES:
            continue
        if not (name.startswith(("gga/", "kaggle_evaluation/", "submission/"))
                or "/" not in name):
            continue
        try:
            raw = api_raw(f"/competitions/files/{COMPETITION}/{name}", timeout=180)
        except Exception as exc:  # noqa: BLE001
            info.setdefault("errors", []).append(f"{name}: {exc}")
            continue
        if len(raw) > MAX_TEXT_BYTES:
            continue
        target = out / "harness" / name
        target.parent.mkdir(parents=True, exist_ok=True)
        target.write_bytes(raw)
        kept.append(name)
    info["kept"] = kept
    log(f"harness files kept: {len(kept)} -> {kept[:40]}")
    return info


def starter_notebooks(out: Path) -> dict:
    info: dict = {}
    rc, txt = run(["kaggle", "kernels", "list", "--competition", COMPETITION,
                   "--page-size", "200", "--csv"], timeout=300)
    (out / "all_kernels.csv").write_text(txt, encoding="utf-8")
    rows = list(csv.DictReader(io.StringIO(txt)))
    info["rows"] = len(rows)
    info["columns"] = list(rows[0].keys()) if rows else []
    write_json(out / "all_kernels.json", rows[:300])
    return info


def models(out: Path) -> dict:
    info: dict = {}
    for path, params in (("/models/listCompetitionModels", {"competitionName": COMPETITION}),
                         ("/models/list", {"search": COMPETITION})):
        try:
            data = api_json(path, params, timeout=120)
            write_json(out / "models.json", data)
            info[path] = "ok"
            break
        except Exception as exc:  # noqa: BLE001
            info[path] = str(exc)
    return info


def main() -> int:
    ap = argparse.ArgumentParser()
    ap.add_argument("--out", default="research/harness")
    args = ap.parse_args()
    out = Path(args.out)
    out.mkdir(parents=True, exist_ok=True)
    result = {
        "competition": COMPETITION,
        "harness": competition_files(out),
        "kernels": starter_notebooks(out),
        "models": models(out),
    }
    write_json(out / "result.json", result)
    print(json.dumps(result, indent=2)[:4000])
    return 0


if __name__ == "__main__":
    sys.exit(main())
