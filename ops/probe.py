"""Probe Kaggle API surfaces from GitHub Actions and write a JSON report."""
from __future__ import annotations
import json, sys
from pathlib import Path
sys.path.insert(0, str(Path(__file__).resolve().parent))
import kgcfg as K

OUT = K.ROOT / "reports"
OUT.mkdir(exist_ok=True)

def t(label, fn):
    try:
        v = fn()
        return {"ok": True, "value": v}
    except Exception as e:
        return {"ok": False, "error": f"{type(e).__name__}: {e}"}

rep = {}

def p_kernels_list():
    r = K.call("GET", "/kernels/list", params={"competition": K.COMP, "sortBy": "scoreDescending", "pageSize": 50, "page": 1})
    print("status", r.status_code)
    print(r.text[:3000])
    return {"status": r.status_code, "text": r.text[:40000]}

rep["kernels_list"] = t("kernels_list", p_kernels_list)

def p_pull():
    r = K.call("GET", "/kernels/pull", params={"userName": "ozertuu", "kernelSlug": "gga-agent-0-429"})
    print("pull status", r.status_code)
    d = r.json() if r.status_code == 200 else {}
    print(json.dumps({k: (v if not isinstance(v, (dict, list)) else "…") for k, v in d.items()}, indent=1)[:2000])
    blob = d.get("blob") or {}
    return {"status": r.status_code, "keys": list(d.keys()), "blob_keys": list(blob.keys()),
            "meta": d.get("metadata"), "src_len": len(blob.get("source") or ""),
            "src_head": (blob.get("source") or "")[:1500]}

rep["pull"] = t("pull", p_pull)

def p_subs():
    r = K.call("GET", f"/competitions/{K.COMP}/submissions")
    return {"status": r.status_code, "text": r.text[:6000]}

rep["submissions"] = t("submissions", p_subs)

def p_view():
    r = K.call("GET", f"/competitions/view/{K.COMP}")
    return {"status": r.status_code, "text": r.text[:4000]}

rep["view"] = t("view", p_view)

def p_files():
    r = K.call("GET", f"/competitions/files/{K.COMP}", params={"pageSize": 30})
    return {"status": r.status_code, "text": r.text[:8000]}

rep["files"] = t("files", p_files)

(OUT / "probe.json").write_text(json.dumps(rep, indent=1, default=str))
print("WROTE", OUT / "probe.json")
