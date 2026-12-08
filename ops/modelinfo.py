"""Inspect candidate model instances via the Kaggle SDK (v2 endpoints).

For each candidate VLM: list instances (framework, variation slug, size) and
the latest version, so kernel-metadata model_sources can be written exactly as
`owner/model/framework/variation/version`.
"""
from __future__ import annotations
import json, sys
from pathlib import Path
sys.path.insert(0, str(Path(__file__).resolve().parent))
import kgcfg as K

CANDIDATES = [
    "qwen-lm/qwen-3-vl", "qwen-lm/qwen2.5-vl", "google/gemma-3", "google/gemma-4",
    "keras/qwen3-vl", "cohereforai/aya-vision",
    "aishikai/qwen3-vl-4b-instruct-unsloth-bnb-4bit",
    "dangkhoa2016/qwen-qwen3-vl-4b-instruct",
    "professorice/qwen3-vl-4b-instruct",
    "emilylisa/qwen3-vl-4b-instruct",
]


def main() -> int:
    import os
    os.environ.setdefault("KAGGLE_API_TOKEN", K.TOKEN)
    from kaggle.api.kaggle_api_extended import KaggleApi
    api = KaggleApi(); api.authenticate()
    out = {}
    with api.build_kaggle_client() as kaggle:
        svc = kaggle.models.model_api_client
        from kagglesdk.models.types.model_api_service import (
            ApiListModelInstancesRequest, ApiListModelInstanceVersionsRequest)
        for ref in CANDIDATES:
            owner, slug = ref.split("/", 1)
            rec = {}
            try:
                req = ApiListModelInstancesRequest()
                req.owner_slug, req.model_slug, req.page_size = owner, slug, 50
                resp = svc.list_model_instances(req)
                insts = []
                for i in (resp.instances or []):
                    insts.append({"slug": i.slug, "framework": str(i.framework),
                                  "bytes": i.total_uncompressed_bytes,
                                  "version": i.version_number, "id": i.id,
                                  "type": str(i.model_instance_type)})
                rec["count"] = len(insts)
                rec["instances"] = insts
            except Exception as e:
                rec["instances_error"] = f"{type(e).__name__}: {e}"
            out[ref] = rec
            print("==", ref, json.dumps(rec)[:600], flush=True)
    Path(K.ROOT / "reports").mkdir(exist_ok=True)
    (K.ROOT / "reports" / "modelinfo.json").write_text(json.dumps(out, indent=1, default=str))
    return 0


if __name__ == "__main__":
    sys.exit(main())
