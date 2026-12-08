#!/usr/bin/env python3
import json, sys, urllib.parse
from pathlib import Path
sys.path.insert(0, str(Path(__file__).resolve().parent))
import kaggle_common as K

for path, params in [
    ("/competitions/files/list", {"competitionRef": K.COMPETITION, "pageSize": 100}),
    (f"/competitions/data/list/{K.COMPETITION}/", None),
    (f"/competitions/data/list/{K.COMPETITION}/gga", None),
    (f"/competitions/data/list/{K.COMPETITION}/kaggle_evaluation", None),
    (f"/competitions/data/list/{K.COMPETITION}/kit", None),
]:
    try:
        d = K.api_json(path, params, timeout=120)
        items = d if isinstance(d, list) else d.get("files") or d
        print(f"OK {path} {params} -> {len(items) if hasattr(items,'__len__') else '?'}")
        print(json.dumps(items, indent=1)[:1500])
    except Exception as e:
        print(f"FAIL {path} {params}: {e}")
