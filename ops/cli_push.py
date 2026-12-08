#!/usr/bin/env python3
"""Push + submit a notebook using the official Kaggle client (kaggle pip package).

Falls back gracefully and prints everything; used because the raw REST /kernels/push
endpoint rejects new slugs as "Invalid slug".

Usage:
  python3 ops/cli_push.py build <source_nb> <title>          -> content/<slug>/kernel-metadata.json
  python3 ops/cli_push.py push  <source_nb> <title>          -> push (Save & Run All), prints version
  python3 ops/cli_push.py submit <slug> <version> <msg>
  python3 ops/cli_push.py pipeline <source_nb> <title> <msg> [max_min]
"""
from __future__ import annotations

import json
import os
import re
import sys
import time
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
COMP = "generalist-gaming-agent"
KERNELS = ROOT / "kernels"
OWNER = os.environ.get("KAGGLE_OWNER", "sonnguyen10")


def slugify(t: str) -> str:
    return re.sub(r"[^a-z0-9]+", "-", t.lower()).strip("-")


def api():
    from kaggle.api.kaggle_api_extended import KaggleApi
    a = KaggleApi()
    a.authenticate()
    return a


def build(src: str, title: str) -> tuple[Path, dict]:
    src_path = Path(src)
    if not src_path.is_absolute():
        src_path = ROOT / src_path
    raw = json.loads(src_path.read_text())
    k = raw.get("metadata", {}).get("kaggle", {})

    ds, comps, models, kernels_src = [], [], [], []
    # slug-format strings, overridable from kernel metadata we already know
    DS = {"20134793": "dfranzen/pennyroyal-v253"}
    MODEL = {
        "1007009": "dfranzen/intel-qwen3.8-flash-next-w4a16-autoround/transformers/default/1",
        "1007514": "dfranzen/albucino-qwen3-8-flash-next-drafter/transformers/default/1",
    }
    KSRC = {"374134198": "ozertuu/gga-sglang-cache-builder/1"}
    for d in k.get("dataSources", []):
        t, sid = d.get("sourceType"), str(d.get("sourceId"))
        if t == "competition":
            comps.append(COMP)
        elif t == "datasetVersion":
            ds.append(DS.get(sid, sid))
        elif t == "modelInstanceVersion":
            models.append(MODEL.get(sid, sid))
        elif t == "kernelVersion":
            kernels_src.append(KSRC.get(sid, sid))

    slug = slugify(title)
    folder = KERNELS / slug
    folder.mkdir(parents=True, exist_ok=True)

    nb = json.loads(src_path.read_text())
    for c in nb.get("cells", []):
        if c.get("cell_type") == "code":
            c["outputs"] = []
            c["execution_count"] = None
        if isinstance(c.get("source"), list):
            c["source"] = "".join(c["source"])
    nb.setdefault("metadata", {})["kaggle"] = {
        "accelerator": "nvidiaRtxPro6000", "isGpuEnabled": True,
        "isInternetEnabled": False, "language": "python", "sourceType": "notebook",
    }
    (folder / f"{slug}.ipynb").write_text(json.dumps(nb, indent=1))

    meta = {
        "id": f"{OWNER}/{slug}",
        "title": title,
        "code_file": f"{slug}.ipynb",
        "language": "python",
        "kernel_type": "notebook",
        "is_private": "true",
        "enable_gpu": "true",
        "enable_internet": "false",
        "machine_shape": "nvidiaRtxPro6000",
        "competition_sources": comps or [COMP],
        "keywords": ["agentic", "games"],
        "docker_image_pinning_type": "original",
    }
    if ds:
        meta["dataset_sources"] = ds
    if models:
        meta["model_sources"] = models
    if kernels_src:
        meta["kernel_sources"] = kernels_src
    (folder / "kernel-metadata.json").write_text(json.dumps(meta, indent=2))
    print(f"built {folder} ({len(nb['cells'])} cells)")
    print(json.dumps(meta, indent=1))
    return folder, meta


def push(src: str, title: str) -> int:
    folder, meta = build(src, title)
    a = api()
    try:
        print("username:", a.config_values.get("username"), "auth:", a.config_values.get("auth_method"))
    except Exception:
        pass
    resp = a.kernels_push(str(folder))
    ver = getattr(resp, "version_number", None) or getattr(resp, "versionNumber", None)
    print("PUSH_RESPONSE:", json.dumps(resp.to_dict() if hasattr(resp, "to_dict") else {"r": str(resp)}, default=str)[:1500])
    print("VERSION:", ver)
    (ROOT / "artifacts").mkdir(exist_ok=True)
    if ver:
        (ROOT / "artifacts" / "version.txt").write_text(str(ver))
        (ROOT / "artifacts" / "kernel.txt").write_text(meta["id"])
    return int(ver or 0)


def submit(kernel: str, version: str, msg: str) -> None:
    a = api()
    r = a.competition_submit_code(
        file_name="submission.parquet", message=msg, competition=COMP,
        kernel=kernel, kernel_version=int(version))
    print("SUBMIT:", json.dumps(r.to_dict() if hasattr(r, "to_dict") else {"r": str(r)}, default=str)[:1500])


def wait(kernel: str, max_min: float) -> str:
    a = api()
    last, final = None, "timeout"
    deadline = time.time() + max_min * 60
    while time.time() < deadline:
        try:
            r = a.kernels_status(kernel)
            st = getattr(r, "status", None) or (r.get("status") if isinstance(r, dict) else None)
        except Exception as e:
            st = f"err:{type(e).__name__}"
        if st != last:
            print(f"[{time.strftime('%H:%M:%S')}] {st}", flush=True)
            last = st
        if str(st).lower() in ("complete", "error", "cancelacknowledged", "cancelled"):
            final = str(st).lower()
            break
        time.sleep(45)
    return final


def main() -> None:
    c, a = sys.argv[1], sys.argv[2:]
    if c == "build":
        build(a[0], a[1])
    elif c == "push":
        push(a[0], a[1])
    elif c == "submit":
        submit(a[0], a[1], a[2] if len(a) > 2 else "gga auto")
    elif c == "pipeline":
        msg = a[2] if len(a) > 2 else "gga auto"
        max_min = float(a[3]) if len(a) > 3 else 120.0
        ver = push(a[0], a[1])
        if not ver:
            print("PIPELINE: no version, abort"); return
        kernel = (ROOT / "artifacts" / "kernel.txt").read_text().strip()
        final = wait(kernel, max_min)
        print("PIPELINE: run final =", final)
        (ROOT / "artifacts" / "run_status.txt").write_text(final)
        if final == "complete":
            submit(kernel, str(ver), msg)
        else:
            print("PIPELINE: skipping submit")
    else:
        raise SystemExit(__doc__)


if __name__ == "__main__":
    main()
