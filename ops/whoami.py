"""Identify the Kaggle account behind the token."""
from __future__ import annotations
import json, sys
from pathlib import Path
sys.path.insert(0, str(Path(__file__).resolve().parent))
import kgcfg as K

rep = {}
for params in ({"mine": "true", "pageSize": 5}, {"user": "me", "pageSize": 5}):
    r = K.call("GET", "/kernels/list", params=params)
    rep[str(params)] = {"status": r.status_code, "text": r.text[:1500]}
try:
    rep["account"] = K.jget("GET", "/users/account")
except Exception as e:
    rep["account"] = str(e)
Path(K.ROOT / "reports").mkdir(exist_ok=True)
(Path(K.ROOT) / "reports" / "whoami.json").write_text(json.dumps(rep, indent=1, default=str))
print(json.dumps(rep, indent=1, default=str)[:3000])
