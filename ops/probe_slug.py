#!/usr/bin/env python3
"""Find an accepted kernel slug + title (200 with empty error)."""
from __future__ import annotations
import base64, json, sys, time
from pathlib import Path
sys.path.insert(0, str(Path(__file__).resolve().parent))
import kernel_push_submit as P
import kaggle_common as K

ROOT = Path(__file__).resolve().parents[1]
nb = json.loads((ROOT / "notebook" / "kernel-metadata.json").read_text())
b64 = base64.b64encode((ROOT / "notebook" / nb["code_file"]).read_bytes()).decode()
user = json.loads((ROOT / "intel" / "me.json").read_text())["userName"]

base = {
    "codeFile": nb["code_file"], "language": "python", "kernelType": "notebook",
    "isPrivate": False, "enableGpu": True, "enableTpu": False, "enableInternet": False,
    "machineShape": "nvidiaRtxPro6000", "competitionId": K.COMP_ID, "text": b64,
    "datasetDataSources": nb.get("dataset_sources") or [],
    "kernelDataSources": nb.get("kernel_sources") or [],
    "modelDataSources": nb.get("model_sources") or [],
    "competitionDataSources": [K.COMPETITION],
}

cands = [
    ("gga-agent-v1", "gga agent v1"),
    ("sonnguyen10-gga-agent", "sonnguyen10 gga agent"),
    ("generalist-agent-solution", "generalist agent solution"),
    ("gga-agent-2", "gga agent 2"),
]
for slug, title in cands:
    status, body = P.post_json("/kernels/push", {**base, "slug": slug, "title": title}, retries=2)
    try:
        err = json.loads(body).get("error") or ""
        ref = json.loads(body).get("ref") or ""
        ver = json.loads(body).get("versionNumber")
    except Exception:  # noqa: BLE001
        err, ref, ver, body = "parse-fail", "", None, body[:200]
    print(f"slug={slug!r} title={title!r} -> {status} err={err!r} ref={ref!r} v={ver}", flush=True)
    if status == 200 and not err:
        print("ACCEPTED", slug, title, ref, ver)
        (ROOT / "intel" / "kernel_slug.json").write_text(json.dumps(
            {"slug": slug, "title": title, "ref": ref, "version": ver}, indent=1))
        break
    time.sleep(4)
