#!/usr/bin/env python3
"""Find a payload shape /kernels/push accepts."""
from __future__ import annotations
import base64, json, sys, time
from pathlib import Path
sys.path.insert(0, str(Path(__file__).resolve().parent))
import kernel_push_submit as P  # reuse post_json
import kaggle_common as K

ROOT = Path(__file__).resolve().parents[1]
nb = json.loads((ROOT / "notebook" / "kernel-metadata.json").read_text())
code = (ROOT / "notebook" / nb["code_file"]).read_bytes()
b64 = base64.b64encode(code).decode()
user = json.loads((ROOT / "intel" / "me.json").read_text())["userName"]

base = {
    "title": "Gga Hpa Top Agent",
    "codeFile": nb["code_file"],
    "language": "python",
    "kernelType": "notebook",
    "isPrivate": False,
    "enableGpu": True,
    "enableTpu": False,
    "enableInternet": False,
    "machineShape": "nvidiaRtxPro6000",
    "competitionId": K.COMP_ID,
    "text": b64,
    "datasetDataSources": nb.get("dataset_sources") or [],
    "kernelDataSources": nb.get("kernel_sources") or [],
    "modelDataSources": nb.get("model_sources") or [],
    "competitionDataSources": [K.COMPETITION],
}

variants = [
    {"id": f"{user}/gga-agent"},
    {"id": f"{user}/gga-agent", "slug": "gga-agent"},
    {"id": f"{user}/gga-agent", "kernelSlug": "gga-agent"},
    {"slug": "gga-agent", "title": "Gga Hpa Top Agent"},
    {"id": f"{user}/gga agent"},
    {"id": f"{user}/gga-agent", "categoryIds": [], "dockerImageVersionId": None},
]
for i, extra in enumerate(variants):
    payload = {**base, **extra}
    status, body = P.post_json("/kernels/push", payload, retries=2)
    print(f"[{i}] {json.dumps({k: v for k, v in extra.items()})} -> {status} {body[:300]}", flush=True)
    if status == 200:
        print("SUCCESS payload keys:", sorted(payload))
        break
    time.sleep(5)
