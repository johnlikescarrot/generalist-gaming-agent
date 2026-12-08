#!/usr/bin/env python3
import json, sys
from pathlib import Path
sys.path.insert(0, str(Path(__file__).resolve().parent))
import kaggle_common as K
ROOT = Path(__file__).resolve().parents[1]
user = json.loads((ROOT / "intel" / "me.json").read_text())["userName"]
d = K.api_json("/kernels/list", {"user": user, "page": 1, "pageSize": 40}, timeout=120)
items = d if isinstance(d, list) else (d.get("kernels") or [])
keep = [i for i in items if i.get("ref")]
print(f"{len(items)} items, {len(keep)} with ref")
for i in keep:
    print(f"  {i.get('ref'):55s} title={i.get('title')!r} v={i.get('currentVersionNumber')} run={i.get('lastRunTime')}")
(ROOT / "intel" / "my_kernels.json").write_text(json.dumps(keep, indent=1))
