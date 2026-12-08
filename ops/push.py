#!/usr/bin/env python3
"""GGA ops: build / push / run / submit / monitor notebooks on Kaggle, from GitHub Actions.

Commands
  me                     whoami + submission limits
  subs                   list my submissions for the competition
  push   <notebook>      push+run a notebook (content/vX.ipynb with content/vX.json metadata)
  submit <owner/slug> <version> [msg]
  notebook <source_nb> <id> <title>   build content/<id>.ipynb + .json from a source notebook
  waitfor <owner/slug> <version> [max_min]   poll kernel status until it finishes
"""
from __future__ import annotations

import json
import os
import re
import sys
import time
from pathlib import Path

import requests

ROOT = Path(__file__).resolve().parent.parent
COMP = "generalist-gaming-agent"
BASE = "https://www.kaggle.com/api/v1"
TOKEN = (os.environ.get("KAGGLE_API_TOKEN") or "").strip()


def sess() -> requests.Session:
    global TOKEN
    if not TOKEN:
        import base64
        p = ROOT / "ops" / "kaggle_token.b64"
        TOKEN = base64.b64decode(p.read_text().strip()).decode().strip()
    s = requests.Session()
    s.headers.update({"Authorization": f"Bearer {TOKEN}", "User-Agent": "gga-ops/1.0"})
    return s


S = None


def api(method, path, **kw):
    """Request with backoff on network errors and HTTP 429 (shared token, several clients)."""
    global S
    S = S or sess()
    url = path if path.startswith("http") else BASE + path
    kw.setdefault("timeout", 120)
    wait = 20
    for i in range(10):
        try:
            r = S.request(method, url, **kw)
        except Exception as e:
            print(f"[net retry {i}] {type(e).__name__}: {str(e)[:120]}", flush=True)
            time.sleep(wait); wait = min(wait * 1.6, 90)
            continue
        if r.status_code == 429:
            print(f"[429 retry {i}] waiting {wait:.0f}s", flush=True)
            time.sleep(wait); wait = min(wait * 1.6, 90)
            continue
        try:
            return r, r.json()
        except Exception:
            return r, {"_text": r.text[:3000], "_status": r.status_code}
    return None, "exhausted"


def show(tag, r, j, n=1500):
    print(f"--- {tag}: HTTP {getattr(r, 'status_code', '?')}")
    print((json.dumps(j, indent=1, default=str) if not isinstance(j, str) else j)[:n])


# ------------------------------------------------------------------ metadata
def build_meta(nb_id: str, title: str, source_nb: dict, gpu: bool = True) -> dict:
    k = source_nb.get("metadata", {}).get("kaggle", {})
    ds, comps, models = [], [], []
    for d in k.get("dataSources", []):
        t = d.get("sourceType")
        if t == "competition":
            comps.append(COMP)
        elif t == "datasetVersion":
            ds.append(str(d.get("sourceId")))
        elif t == "modelInstanceVersion":
            models.append(str(d.get("sourceId")))
    meta = {
        "id": os.environ.get("KAGGLE_OWNER", "johnlikescarrot") + "/" + nb_id,
        "title": title,
        "code_file": nb_id + ".ipynb",
        "language": "python",
        "kernel_type": "notebook",
        "is_private": True,
        "enable_gpu": gpu,
        "enable_internet": False,
        "machine_shape": "nvidiaRtxPro6000",
        "competition_sources": comps or [COMP],
        "keywords": ["agentic", "games"],
        "docker_image_pinning_type": "original",
    }
    if ds:
        meta["dataset_sources"] = ds
    if models:
        meta["model_sources"] = models
    return meta


def slugify(t: str) -> str:
    t = t.lower()
    t = re.sub(r"[^a-z0-9]+", "-", t).strip("-")
    return t


def cmd_notebook(src: str, nb_id: str, title: str) -> None:
    src_path = Path(src)
    if not src_path.is_absolute():
        src_path = ROOT / src
    nb = json.loads(src_path.read_text())
    out_dir = ROOT / "content"
    out_dir.mkdir(exist_ok=True)
    for c in nb.get("cells", []):
        if c.get("cell_type") == "code":
            c["outputs"] = []
            c["execution_count"] = None
        if isinstance(c.get("source"), list):
            c["source"] = "".join(c["source"])
    nb.setdefault("metadata", {})["kaggle"] = {
        "accelerator": "nvidiaRtxPro6000", "isGpuEnabled": True, "isInternetEnabled": False,
        "language": "python", "sourceType": "notebook",
    }
    want = slugify(title)
    if nb_id != want:
        print(f"note: slug must equal slugify(title); using {want!r} instead of {nb_id!r}")
        nb_id = want
    (out_dir / f"{nb_id}.ipynb").write_text(json.dumps(nb, indent=1))
    meta = build_meta(nb_id, title, json.loads(src_path.read_text()))
    (out_dir / f"{nb_id}.json").write_text(json.dumps(meta, indent=2))
    (out_dir / "current_id.txt").write_text(nb_id)
    print(f"wrote content/{nb_id}.ipynb ({len(nb['cells'])} cells) and metadata")
    print(json.dumps(meta, indent=1))


def cmd_push(nb_id: str) -> None:
    nb_path = ROOT / "content" / f"{nb_id}.ipynb"
    meta_path = ROOT / "content" / f"{nb_id}.json"
    meta = json.loads(meta_path.read_text())
    nb = json.loads(nb_path.read_text())
    for c in nb.get("cells", []):
        if c.get("cell_type") == "code":
            c["outputs"] = []
        if isinstance(c.get("source"), list):
            c["source"] = "".join(c["source"])
    owner, slug = meta["id"].split("/")
    body = {
        "id": None,
        "slug": slug,
        "newTitle": meta["title"],
        "text": json.dumps(nb),
        "language": "python",
        "kernelType": "notebook",
        "isPrivate": bool(meta.get("is_private", True)),
        "enableGpu": bool(meta.get("enable_gpu", True)),
        "enableTpu": False,
        "enableInternet": bool(meta.get("enable_internet", False)),
        "datasetDataSources": meta.get("dataset_sources", []),
        "competitionDataSources": meta.get("competition_sources", []),
        "kernelDataSources": meta.get("kernel_sources", []),
        "modelDataSources": meta.get("model_sources", []),
        "categoryIds": meta.get("keywords", []),
        "dockerImagePinningType": meta.get("docker_image_pinning_type", "original"),
        "machineShape": meta.get("machine_shape"),
        "sessionTimeoutSeconds": 32400,
    }
    r, j = api("POST", "/kernels/push", json=body)
    show("push", r, j, 1200)
    ver = None
    if isinstance(j, dict):
        ver = j.get("versionNumber") or j.get("version")
    print(json.dumps({"version": ver}))
    Path(ROOT / "artifacts").mkdir(exist_ok=True)
    (ROOT / "artifacts" / f"push_{nb_id}.json").write_text(json.dumps({"r": getattr(r, "status_code", 0), "j": j}, indent=1, default=str))
    if ver:
        (ROOT / "artifacts" / f"version_{nb_id}.txt").write_text(str(ver))


def cmd_submit(kernel: str, version: str, msg: str) -> None:
    body = {
        "competitionName": COMP, "kernelOwner": kernel.split("/")[0],
        "kernelSlug": kernel.split("/")[1], "kernelVersion": int(version),
        "fileName": "submission.parquet", "submissionDescription": msg,
    }
    r, j = api("POST", f"/competitions/submissions/submit-notebook/{COMP}", json=body)
    show("submit", r, j, 1200)
    Path(ROOT / "artifacts").mkdir(exist_ok=True)
    (ROOT / "artifacts" / "submit.json").write_text(json.dumps({"r": getattr(r, "status_code", 0), "j": j}, indent=1, default=str))


def cmd_subs() -> None:
    r, j = api("GET", f"/competitions/submissions/list/{COMP}")
    show("subs", r, j, 6000)
    Path(ROOT / "artifacts").mkdir(exist_ok=True)
    (ROOT / "artifacts" / "subs.json").write_text(json.dumps(j, indent=1, default=str))


def cmd_me() -> None:
    for tag, path in [("limits", f"/competitions/{COMP}/submissions/limits"),
                      ("mykernels", "/kernels/list?user=johnlikescarrot&pageSize=25&sortBy=dateRun")]:
        r, j = api("GET", path)
        show(tag, r, j, 2500)


def cmd_waitfor(kernel: str, version: str, max_min: str = "60") -> None:
    deadline = time.time() + float(max_min) * 60
    owner, slug = kernel.split("/")
    last = None
    while time.time() < deadline:
        r, j = api("GET", "/kernels/status", params={"userName": owner, "kernelSlug": slug})
        st = (j or {}).get("status") if isinstance(j, dict) else None
        if st != last:
            print(f"[{time.strftime('%H:%M:%S')}] status={st} {json.dumps(j, default=str)[:300]}")
            last = st
        if st in ("complete", "error", "cancelAcknowledged", "cancelled"):
            print("FINAL:", st)
            return
        time.sleep(45)
    print("timeout waiting")


def kernel_status(owner: str, slug: str) -> dict:
    r, j = api("GET", "/kernels/status", params={"userName": owner, "kernelSlug": slug})
    return j if isinstance(j, dict) else {}


def cmd_pipeline(src: str, title: str, msg: str = "gga auto", max_min: str = "150") -> None:
    """build -> push+run -> wait -> submit, recording everything in artifacts/."""
    cmd_notebook(src, slugify(title), title)
    nb_id = (ROOT / "content" / "current_id.txt").read_text().strip()
    cmd_push(nb_id)
    vf = ROOT / "artifacts" / f"version_{nb_id}.txt"
    if not vf.exists():
        print("PIPELINE: push failed, stopping"); return
    ver = int(vf.read_text().strip())
    owner = os.environ.get("KAGGLE_OWNER", "johnlikescarrot")
    print(f"PIPELINE: version {ver} pushed; waiting for run")
    final = "timeout"
    deadline = time.time() + float(max_min) * 60
    last = None
    while time.time() < deadline:
        st = kernel_status(owner, nb_id)
        s_ = st.get("status")
        if s_ != last:
            print(f"[{time.strftime('%H:%M:%S')}] {s_} {str(st.get('failureMessage') or '')[:200]}", flush=True)
            last = s_
        if s_ in ("complete", "error", "cancelAcknowledged", "cancelled"):
            final = s_
            break
        time.sleep(40)
    (ROOT / "artifacts" / f"status_{nb_id}.json").write_text(json.dumps({"status": final, "last": last}, indent=1))
    print(f"PIPELINE: run finished with {final}")
    if final == "complete" and ver:
        cmd_submit(f"{owner}/{nb_id}", str(ver), msg)
    else:
        print("PIPELINE: not submitting (run did not complete cleanly)")


def main() -> None:
    if len(sys.argv) < 2:
        raise SystemExit(__doc__)
    c, a = sys.argv[1], sys.argv[2:]
    if c == "notebook":
        cmd_notebook(*a)
    elif c == "push":
        cmd_push(a[0])
    elif c == "submit":
        cmd_submit(a[0], a[1], a[2] if len(a) > 2 else "gga auto")
    elif c == "subs":
        cmd_subs()
    elif c == "me":
        cmd_me()
    elif c == "pipeline":
        cmd_pipeline(*a)
    elif c == "waitfor":
        cmd_waitfor(a[0], a[1], a[2] if len(a) > 2 else "60")
    else:
        raise SystemExit(__doc__)


if __name__ == "__main__":
    main()
