#!/usr/bin/env python3
"""Second round: learn what the push endpoint wants for a NEW kernel."""
from __future__ import annotations
import base64, json, sys
from pathlib import Path
sys.path.insert(0, str(Path(__file__).resolve().parent))
import kernel_push_submit as P
import kaggle_common as K

ROOT = Path(__file__).resolve().parents[1]
nb = json.loads((ROOT / "notebook" / "kernel-metadata.json").read_text())
b64 = base64.b64encode((ROOT / "notebook" / nb["code_file"]).read_bytes()).decode()
user = json.loads((ROOT / "intel" / "me.json").read_text())["userName"]
out = {}

base = {
    "codeFile": nb["code_file"], "language": "python", "kernelType": "notebook",
    "isPrivate": False, "enableGpu": True, "enableTpu": False, "enableInternet": False,
    "machineShape": "nvidiaRtxPro6000", "competitionId": K.COMP_ID, "text": b64,
    "datasetDataSources": nb.get("dataset_sources") or [],
    "kernelDataSources": nb.get("kernel_sources") or [],
    "modelDataSources": nb.get("model_sources") or [],
    "competitionDataSources": [K.COMPETITION],
}

print("=== NEW KERNEL ATTEMPTS ===")
for slug, title in [("ggaagent2026", "GGA Agent 2026"),
                    ("generalist-gaming-agent-hpa", "Generalist Gaming Agent HPA"),
                    ("gga-hpa-agent", "GGA HPA Agent")]:
    st, body = P.post_json("/kernels/push", {**base, "slug": slug, "title": title}, retries=2)
    try:
        d = json.loads(body)
        print(f"{slug!r:34s} -> {st} err={d.get('error')!r} ref={d.get('ref')!r} v={d.get('versionNumber')}")
        out[slug] = {"status": st, "err": d.get("error"), "ref": d.get("ref")}
    except Exception:  # noqa: BLE001
        print(f"{slug!r:34s} -> {st} {body[:200]}")
        out[slug] = {"status": st, "body": body[:300]}

print("\n=== OWN KERNELS ===")
for path, params in [("/kernels/list", {"user": user, "page": 1, "pageSize": 30}),
                     ("/kernels/list", {"author": user, "page": 1, "pageSize": 30})]:
    try:
        d = K.api_json(path, params, timeout=120)
        items = d if isinstance(d, list) else (d.get("kernels") or [])
        print(f"{path} {params} -> {len(items)} items")
        for it in items[:15]:
            print("   ", it.get("ref"), "v", it.get("currentVersionNumber"), it.get("lastRunTime"))
        out[f"list-{list(params)[0]}"] = [it.get("ref") for it in items[:15]]
    except Exception as e:  # noqa: BLE001
        print(f"{path} {params} FAILED {e}")
(ROOT / "intel" / "probe_slug2.json").write_text(json.dumps(out, indent=1))
