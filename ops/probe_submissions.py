#!/usr/bin/env python3
"""Probe submission + leaderboard endpoints and capture the authenticated user."""
from __future__ import annotations
import json, sys
from pathlib import Path
sys.path.insert(0, str(Path(__file__).resolve().parent))
import kaggle_common as K

ROOT = Path(__file__).resolve().parents[1]
INTEL = ROOT / "intel"
INTEL.mkdir(exist_ok=True)


def main() -> int:
    tried = [
        (f"/competitions/submissions/list/{K.COMPETITION}", None),
        (f"/competitions/submissions/list/{K.COMP_ID}", None),
        (f"/competitions/leaderboard/view/{K.COMPETITION}", None),
        (f"/competitions/leaderboard/view/{K.COMP_ID}", None),
        ("/competitions/submissions/list", {"competitionRef": K.COMPETITION}),
    ]
    for path, params in tried:
        try:
            d = K.api_json(path, params, timeout=180)
        except Exception as e:
            print(f"FAIL {path} {params}: {e}")
            continue
        txt = json.dumps(d, indent=1)
        print(f"\n==== OK {path} {params} ({len(txt)} chars) ====")
        print(txt[:2500])
        name = path.strip("/").replace("/", "_")
        (INTEL / f"{name}.json").write_text(txt)
        for key in ("userName", "username", "submittedBy", "teamName"):
            if f'"{key}"' in txt:
                import re
                m = re.search(rf'"{key}"\s*:\s*"([^"]+)"', txt)
                if m:
                    print(f"  -> {key} = {m.group(1)}")
                    (INTEL / "me.json").write_text(json.dumps({"userName": m.group(1),
                                                               "source": path}, indent=1))
                    break
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
