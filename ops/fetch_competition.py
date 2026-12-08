#!/usr/bin/env python3
"""Fetch the competition's data file list and the text-only parts of the data
bundle (gga/ harness, kaggle_evaluation/ server, sample-game assets) so the
agent build can be written against the real protocol."""
from __future__ import annotations

import io
import json
import sys
import zipfile
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent))
import kaggle_common as K  # noqa: E402

OUT = Path("competition_data")
TEXT = {".py", ".md", ".txt", ".json", ".yaml", ".yml", ".toml", ".cfg", ".ini",
        ".html", ".js", ".css", ".csv", ".tsv", ".sh"}


def list_files() -> list[dict]:
    for path in (f"/competitions/data/list/{K.COMPETITION}",
                 f"/competitions/data/list/{K.COMP_ID}"):
        try:
            d = K.api_json(path, timeout=180)
            files = d if isinstance(d, list) else (d.get("files") or [])
            if files:
                print(f"list ok via {path}: {len(files)}")
                return files
        except Exception as e:  # noqa: BLE001
            print(f"list fail {path}: {e}")
    return []


def main() -> int:
    OUT.mkdir(parents=True, exist_ok=True)
    files = list_files()
    (OUT / "files.json").write_text(json.dumps(files, indent=1))
    print(json.dumps(files, indent=1)[:4000])
    for f in files:
        name = f.get("name") or ""
        mb = K.num(f.get("totalBytes") or f.get("size") or 0) / 1e6
        print(f"  {name} {mb:.1f} MB")
        if mb > 300:
            continue
        try:
            raw = K.api_get(f"/competitions/data/download/{K.COMPETITION}/{name}", timeout=1200)
        except Exception as e:  # noqa: BLE001
            print(f"  download fail {name}: {e}")
            continue
        print(f"  got {name}: {len(raw) / 1e6:.1f} MB")
        if name.endswith(".zip"):
            try:
                with zipfile.ZipFile(io.BytesIO(raw)) as z:
                    for n in z.namelist():
                        if n.endswith("/"):
                            continue
                        if Path(n).suffix.lower() not in TEXT:
                            continue
                        try:
                            if z.getinfo(n).file_size > 8_000_000:
                                continue
                            q = OUT / "src" / n
                            q.parent.mkdir(parents=True, exist_ok=True)
                            q.write_bytes(z.read(n))
                        except Exception:  # noqa: BLE001
                            continue
            except Exception as e:  # noqa: BLE001
                print(f"  unzip fail: {e}")
    n = sum(1 for _ in (OUT / "src").rglob("*") if _.is_file()) if (OUT / "src").exists() else 0
    print(f"extracted {n} text files")
    for p in sorted((OUT / "src").rglob("*.py"))[:60]:
        print("   ", p, p.stat().st_size)
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
