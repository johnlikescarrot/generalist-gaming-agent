"""Environment/auth report for the GGA pipeline."""
from __future__ import annotations
import json, sys
from pathlib import Path
sys.path.insert(0, str(Path(__file__).resolve().parent))
import kgcfg as K

rep = {"token_prefix": K.TOKEN[:8] + "…", "token_len": len(K.TOKEN)}
r = K.call("GET", "/kernels/list", params={"competition": K.COMP, "sortBy": "scoreDescending", "pageSize": 3})
rep["kernels_list"] = r.status_code
if r.status_code == 200:
    rep["top"] = [x["ref"] for x in r.json()]

try:
    from kaggle.api.kaggle_api_extended import KaggleApi
    api = KaggleApi(); api.authenticate()
    rep["cli_auth"] = "ok"
    s = api.competition_submissions(K.COMP)
    rep["submissions"] = [
        {"ref": x.ref, "date": str(x.date), "status": str(x.status),
         "public": x.publicScore, "private": x.privateScore, "desc": x.description}
        for x in s[:20]]
except Exception as e:
    rep["cli_auth"] = f"{type(e).__name__}: {e}"

Path(K.ROOT / "reports").mkdir(exist_ok=True)
Path(K.ROOT / "reports" / "doctor.json").write_text(json.dumps(rep, indent=1, default=str))
print(json.dumps(rep, indent=1, default=str)[:4000])
