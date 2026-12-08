"""Inspect candidate model instances through the Kaggle model-instances API.

For a curated list of small vision-language models, list their instances and
versions (framework, variation, size) so kernel-metadata model_sources can be
written exactly.
"""
from __future__ import annotations
import json, sys
from pathlib import Path
sys.path.insert(0, str(Path(__file__).resolve().parent))
import kgcfg as K

CANDIDATES = [
    "qwen-lm/qwen-3-vl",
    "qwen-lm/qwen2.5-vl",
    "google/gemma-3",
    "google/gemma-4",
    "keras/qwen3-vl",
    "cohereforai/aya-vision",
    "romanromenskyi/lfm2-5-vl-3b-ipsupport",
    "aishikai/qwen3-vl-4b-instruct-unsloth-bnb-4bit",
    "dangkhoa2016/qwen-qwen3-vl-4b-instruct",
    "professorice/qwen3-vl-4b-instruct",
]

def instances(ref: str) -> dict:
    owner, slug = ref.split("/", 1)
    r = K.call("GET", f"/models/instances/list", params={"ownerSlug": owner, "modelSlug": slug, "pageSize": 20})
    if r.status_code != 200:
        return {"error": f"{r.status_code} {r.text[:200]}"}
    try:
        return r.json()
    except Exception:
        return {"raw": r.text[:800]}

def versions(ref: str, instance: str) -> dict:
    owner, slug = ref.split("/", 1)
    r = K.call("GET", "/models/instances/versions/list",
               params={"ownerSlug": owner, "modelSlug": slug, "instanceSlug": instance, "pageSize": 20})
    if r.status_code != 200:
        return {"error": f"{r.status_code} {r.text[:200]}"}
    try:
        return r.json()
    except Exception:
        return {"raw": r.text[:800]}


def main() -> int:
    out = {}
    for ref in CANDIDATES:
        inst = instances(ref)
        out[ref] = {"instances": inst}
        print(f"== {ref}: {json.dumps(inst)[:300]}", flush=True)
        names = []
        if isinstance(inst, list):
            names = [i.get("slug") or i.get("instanceSlug") for i in inst]
        elif isinstance(inst, dict):
            names = [i.get("slug") or i.get("instanceSlug") for i in (inst.get("instances") or [])]
        for n in [x for x in names if x][:4]:
            v = versions(ref, n)
            out[ref].setdefault("versions", {})[n] = v
            print(f"   {n}: {json.dumps(v)[:400]}", flush=True)
    Path(K.ROOT / "reports").mkdir(exist_ok=True)
    (K.ROOT / "reports" / "modelinfo.json").write_text(json.dumps(out, indent=1, default=str))
    return 0


if __name__ == "__main__":
    sys.exit(main())
