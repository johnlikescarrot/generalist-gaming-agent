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

    title = os.environ.get("NB_TITLE_OVERRIDE") or title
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
        "keywords": ["agentic"],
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


def _resp_dict(resp):
    if hasattr(resp, "to_dict"):
        return resp.to_dict()
    return {"r": str(resp)}


NO_RUN = os.environ.get("PUSH_NO_RUN", "").strip().lower() in {"1", "true", "yes"}



def push(src: str, title: str, max_wait_min: float = 100.0) -> int:
    """Push a version.

    PUSH_NO_RUN=1 -> Quick Save: the version is created without starting a GPU session, so it is
    not limited by the account's two concurrent batch-GPU-session cap. Kaggle then reruns the
    notebook itself when the version is submitted to the competition.
    """
    folder, meta = build(src, title)
    a = api()
    try:
        print("username:", a.config_values.get("username"), "auth:", a.config_values.get("auth_method"))
    except Exception:
        pass
    deadline = time.time() + max_wait_min * 60
    attempt = 0
    while True:
        attempt += 1
        try:
            resp = a.kernels_push(str(folder), no_run=NO_RUN)
            d = _resp_dict(resp)
        except Exception as e:
            d = {"exception": f"{type(e).__name__}: {e}"}
        err = str(d.get("error") or d.get("exception") or "")
        ver = d.get("versionNumber") or d.get("version_number") or 0
        print(f"PUSH_RESPONSE[{attempt}]:", json.dumps(d, default=str)[:1200], flush=True)
        if ver:
            break
        if NO_RUN and attempt == 1 and err:
            print("quick save rejected -> retrying as Save & Run All", flush=True)
            os.environ["PUSH_NO_RUN"] = "0"
            globals()["NO_RUN"] = False  # noqa: F821
            continue
        if ("session count" in err or "concurrent" in err or "limit" in err.lower()) and time.time() < deadline:
            print(f"waiting for a free GPU session slot (up to {max_wait_min:.0f} min)...", flush=True)
            time.sleep(90)
            continue
        break
    print("VERSION:", ver)
    (ROOT / "artifacts").mkdir(exist_ok=True)
    if ver:
        (ROOT / "artifacts" / "version.txt").write_text(str(ver))
        (ROOT / "artifacts" / "kernel.txt").write_text(meta["id"])
    return int(ver or 0)


def submit(kernel: str, version: str, msg: str) -> None:
    import requests as _rq
    a = api()
    try:
        r = a.competition_submit_code(
            file_name="submission.parquet", message=msg, competition=COMP,
            kernel=kernel, kernel_version=int(version))
        print("SUBMIT:", json.dumps(r.to_dict() if hasattr(r, "to_dict") else {"r": str(r)},
                                    default=str)[:1500])
    except Exception as e:
        body = ""
        resp = getattr(e, "response", None)
        if resp is not None:
            body = resp.text[:800]
        print(f"SUBMIT-FAILED: {type(e).__name__}: {str(e)[:300]}")
        print(f"SUBMIT-BODY: {body}")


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


def cmd_submit_ref(kernel: str, version: str, msg: str) -> None:
    """Submit an existing kernel version to the competition (no GPU session required)."""
    submit(kernel, version, msg)
    a = api()
    try:
        subs = a.competition_submissions(COMP)
        print("MY_SUBMISSIONS:")
        for x in subs[:10]:
            print(" ", getattr(x, "date", ""), getattr(x, "ref", ""), "public=",
                  getattr(x, "publicScore", ""), "status=", getattr(x, "status", ""),
                  getattr(x, "url", ""))
    except Exception as e:
        print("subs error:", type(e).__name__, str(e)[:200])


def cmd_versions(user: str, slug: str) -> None:
    """Show the versions of a kernel (to submit the newest / best one)."""
    a = api()
    try:
        ks = a.kernels_list(user=user, page_size=100, sort_by="dateRun")
    except Exception as e:
        print("list error:", type(e).__name__, str(e)[:200]); ks = []
    for k in ks:
        ref = getattr(k, "ref", "")
        if slug in ref:
            d = k.to_dict() if hasattr(k, "to_dict") else {}
            print("KERNEL:", ref)
            for key in ("lastRunTime", "scriptVersionId", "totalVotes", "language", "kernelType"):
                print("   ", key, "=", d.get(key))
    # newest version number for this kernel (the API returns it on /kernels/view)
    import requests as _rq
    tok = os.environ.get("KAGGLE_API_TOKEN", "").strip()
    if not tok:
        import base64 as _b64
        tok = _b64.b64decode((ROOT / "ops" / "kaggle_token.b64").read_text().strip()).decode().strip()
    rr = _rq.get(f"https://www.kaggle.com/api/v1/kernels/view",
                 params={"userName": user, "kernelSlug": slug},
                 headers={"Authorization": f"Bearer {tok}"}, timeout=60)
    print("VIEW:", rr.status_code, rr.text[:600])

def cmd_quicktest(title: str = "GGA quick save probe") -> None:
    """One Quick Save push, no retries: proves whether versions can be created without a GPU slot."""
    global NO_RUN
    folder, meta = build(str(ROOT / "notebooks" / "v2.ipynb"), title)
    a = api()
    try:
        resp = a.kernels_push(str(folder), no_run=True)
        print("QUICKSAVE:", json.dumps(_resp_dict(resp), default=str)[:1500])
    except Exception as e:
        print("QUICKSAVE-EXC:", type(e).__name__, str(e)[:500])


def cmd_sessions() -> None:
    """List my recent kernels and their run status (to see what occupies GPU sessions)."""
    a = api()
    try:
        rows = a.kernels_list(user=os.environ.get("KAGGLE_OWNER", "sonnguyen10"), page_size=40,
                              sort_by="dateRun")
        for k in rows:
            print(f"{getattr(k,'lastRunTime','')} {getattr(k,'ref','')} {getattr(k,'lastRunTime','')} :: {str(getattr(k,'status',''))[:40]}")
    except Exception as e:
        print("sessions error:", type(e).__name__, e)


def main() -> None:
    c, a = sys.argv[1], sys.argv[2:]
    if c == "build":
        build(a[0], a[1])
    elif c == "push":
        push(a[0], a[1])
    elif c == "submit":
        submit(a[0], a[1], a[2] if len(a) > 2 else "gga auto")
    elif c == "versions":
        cmd_versions(a[0], a[1])
    elif c == "submit-ref":
        cmd_submit_ref(a[0], a[1], a[2] if len(a) > 2 else "gga auto")
    elif c == "sessions":
        cmd_sessions()
    elif c == "quicktest":
        cmd_quicktest(a[0] if a else "GGA quick save probe")
    elif c == "quick":
        # build -> quick-save version -> submit that version (no GPU session required)
        msg = a[2] if len(a) > 2 else "gga auto"
        os.environ["PUSH_NO_RUN"] = "1"
        ver = push(a[0], a[1])
        if not ver:
            print("QUICK: no version, abort"); return
        kernel = (ROOT / "artifacts" / "kernel.txt").read_text().strip()
        print("QUICK: submitting", kernel, "version", ver)
        submit(kernel, str(ver), msg)
        try:
            for x in api().competition_submissions(COMP)[:10]:
                print("SUB:", getattr(x, "date", ""), "ref=", getattr(x, "ref", ""),
                      "public=", getattr(x, "publicScore", ""), "status=", getattr(x, "status", ""),
                      getattr(x, "url", ""))
        except Exception as e:
            print("subs error:", type(e).__name__, str(e)[:200])
    elif c == "pipeline":
        msg = a[2] if len(a) > 2 else "gga auto"
        max_min = float(a[3]) if len(a) > 3 else 120.0
        ver = push(a[0], a[1])
        if not ver:
            print("PIPELINE: no version, abort"); return
        kernel = (ROOT / "artifacts" / "kernel.txt").read_text().strip()
        if NO_RUN:
            print("PIPELINE: quick-save version", ver, "-> submitting directly")
            submit(kernel, str(ver), msg)
            return
        final = wait(kernel, max_min)
        print("PIPELINE: run final =", final)
        (ROOT / "artifacts" / "run_status.txt").write_text(final)
        if final == "complete":
            submit(kernel, str(ver), msg)
            try:
                a = api()
                subs = a.competition_submissions(COMP)
                for s_ in subs[:10]:
                    print("SUB:", getattr(s_, "date", ""), getattr(s_, "fileName", ""),
                          getattr(s_, "publicScore", ""), getattr(s_, "status", ""))
            except Exception as e:
                print("subs error:", type(e).__name__, str(e)[:200])
        else:
            print("PIPELINE: skipping submit")
    else:
        raise SystemExit(__doc__)


if __name__ == "__main__":
    main()
