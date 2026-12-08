#!/usr/bin/env python3
"""Find the authenticated Kaggle user + competition entry state."""
from __future__ import annotations
import json, sys
from pathlib import Path
sys.path.insert(0, str(Path(__file__).resolve().parent))
import kaggle_common as K

ROOT = Path(__file__).resolve().parents[1]
INTEL = ROOT / "intel"
INTEL.mkdir(exist_ok=True)

def main() -> int:
    print("token_len", len(K.TOKEN), "user", repr(K.USER), "key?", bool(K.KEY))
    out = {}
    for path, params in [
        ("/kernels/list", {"mine": "true", "page": 1, "pageSize": 10}),
        ("/kernels/list", {"page": 1, "pageSize": 5}),
        ("/competitions/list", {"search": "generalist-gaming-agent", "page": 1}),
        ("/competitions/data/list/generalist-gaming-agent", None),
    ]:
        try:
            d = K.api_json(path, params, timeout=120)
            print(f"\n== {path} {params} ==")
            print(json.dumps(d, indent=1)[:1200])
            out[path + str(params)] = "ok"
        except Exception as e:
            print(f"\n== {path} {params} FAILED: {e}")
    # username candidates: from any 'ref' we can see in own kernels
    try:
        mine = K.api_json("/kernels/list", {"mine": "true", "page": 1, "pageSize": 10}, timeout=120)
        items = mine if isinstance(mine, list) else mine.get("kernels", [])
        if items:
            ref = items[0].get("ref") or ""
            if "/" in ref:
                who = ref.split("/")[0]
                (INTEL / "me.json").write_text(json.dumps({"userName": who, "source": "own kernels"}, indent=1))
                print("\nidentified user:", who)
    except Exception as e:
        print("mine list failed:", e)
    return 0

if __name__ == "__main__":
    raise SystemExit(main())
