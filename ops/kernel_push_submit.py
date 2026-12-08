#!/usr/bin/env python3
"""Publish the materialised notebook as a Kaggle kernel, then submit that
version to the competition and poll until a score appears.

Robust to the observed API quirks:
 * ``/kernels/list?mine=true`` is rejected → we use the authenticated username
   discovered from the submissions list (``intel/me.json``).
 * Pushes are multipart; we use urllib directly instead of the broken CLI.
 * 429s are retried with exponential backoff (kaggle_common).
"""
from __future__ import annotations

import json
import mimetypes
import sys
import time
import uuid
import urllib.request
import urllib.error
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent))
import kaggle_common as K  # noqa: E402

ROOT = Path(__file__).resolve().parents[1]
INTEL = ROOT / "intel"
SUB_DIR = ROOT / "submissions"


def username() -> str:
    try:
        me = json.loads((INTEL / "me.json").read_text())
        for k in ("userName", "username"):
            if me.get(k):
                return me[k]
    except Exception:  # noqa: BLE001
        pass
    raise SystemExit("no username in intel/me.json")


def multipart(fields: dict, file_field: str, file_path: Path) -> tuple[bytes, str]:
    boundary = f"----gga{uuid.uuid4().hex}"
    parts: list[bytes] = []
    for name, value in fields.items():
        parts.append(
            f"--{boundary}\r\nContent-Disposition: form-data; name=\"{name}\"\r\n\r\n{value}\r\n".encode()
        )
    ctype = mimetypes.guess_type(file_path.name)[0] or "application/octet-stream"
    parts.append(
        (f"--{boundary}\r\nContent-Disposition: form-data; name=\"{file_field}\"; "
         f"filename=\"{file_path.name}\"\r\nContent-Type: {ctype}\r\n\r\n").encode()
    )
    parts.append(file_path.read_bytes())
    parts.append(f"\r\n--{boundary}--\r\n".encode())
    return b"".join(parts), f"multipart/form-data; boundary={boundary}"


def post_multipart(path: str, fields: dict, file_field: str, file_path: Path,
                   retries: int = 6) -> tuple[int, str]:
    body, ctype = multipart(fields, file_field, file_path)
    delay = 10.0
    last = ""
    for attempt in range(retries + 1):
        req = urllib.request.Request(
            K.API + path, data=body, method="POST",
            headers={"Content-Type": ctype, "Accept": "application/json", **K.auth_header()},
        )
        try:
            with urllib.request.urlopen(req, timeout=600) as r:
                return r.status, r.read().decode("utf-8", "replace")
        except urllib.error.HTTPError as e:
            txt = e.read().decode("utf-8", "replace")[:1200]
            last = f"{e.code}: {txt}"
            print(f"  push HTTP {e.code} {txt}", flush=True)
            if e.code in (429, 500, 502, 503, 504) and attempt < retries:
                time.sleep(delay)
                delay = min(delay * 2, 180)
                continue
            return e.code, txt
        except Exception as e:  # noqa: BLE001
            last = str(e)
            print(f"  push error {e}", flush=True)
            if attempt < retries:
                time.sleep(delay)
                delay = min(delay * 2, 180)
                continue
            return -1, last
    return -1, last


def push(nb_dir: Path) -> dict:
    """POST /kernels/push with a JSON body carrying the notebook base64-encoded."""
    import base64
    meta = json.loads((nb_dir / "kernel-metadata.json").read_text())
    code = nb_dir / meta["code_file"]
    payload = {
        "slug": meta["id"].split("/")[-1],
        "title": meta.get("title") or meta["id"].split("/")[-1].replace("-", " ").title(),
        "codeFile": code.name,
        "language": meta.get("language", "python"),
        "kernelType": meta.get("kernel_type", "notebook"),
        "isPrivate": bool(meta.get("is_private", False)),
        "enableGpu": bool(meta.get("enable_gpu", True)),
        "enableTpu": False,
        "enableInternet": False,
        "machineShape": meta.get("machine_shape", "nvidiaRtxPro6000"),
        "competitionId": K.COMP_ID,
        "categoryIds": [],
        "dockerImageVersionId": None,
        "text": base64.b64encode(code.read_bytes()).decode(),
        "datasetDataSources": meta.get("dataset_sources") or [],
        "kernelDataSources": meta.get("kernel_sources") or [],
        "modelDataSources": meta.get("model_sources") or [],
        "competitionDataSources": meta.get("competition_sources") or [K.COMPETITION],
    }
    status, body = post_json("/kernels/push", payload)
    print(f"push status {status} {body[:600]}")
    try:
        parsed = json.loads(body)
    except Exception:  # noqa: BLE001
        parsed = {"raw": body[:2000]}
    return {"status": status, "body": parsed}


def version_of(ref: str) -> int | None:
    """Own kernels are not readable through /kernels/pull when private-ish, so
    fall back to the public listing and then the kernel status endpoint."""
    try:
        d = K.api_json(f"/kernels/pull/{ref}", timeout=180)
        m = (d or {}).get("metadata") or {}
        v = m.get("currentVersionNumber")
        if v:
            return int(v)
    except Exception as e:  # noqa: BLE001
        print("  pull probe failed:", str(e)[:80])
    slug = ref.split("/")[-1]
    for path, params in (("/kernels/list", {"search": slug, "page": 1, "pageSize": 20,
                                            "sortBy": "dateRun"}),):
        try:
            d = K.api_json(path, params, timeout=180)
            items = d if isinstance(d, list) else (d.get("kernels") or [])
            for it in items:
                if (it.get("ref") or "").lower() == ref.lower():
                    for key in ("currentVersionNumber", "versionNumber", "lastRunTime"):
                        if it.get(key) and key != "lastRunTime":
                            return int(it[key])
        except Exception as e:  # noqa: BLE001
            print("  list probe failed:", str(e)[:80])
    return None


def submit(ref: str, version: int, message: str) -> dict:
    payload = {
        "competitionRef": K.COMPETITION,
        "kernelRef": ref,
        "kernelVersionNumber": version,
        "submissionDescription": message[:500],
    }
    status, body = post_json("/competitions/submit", payload)
    print(f"submit status {status} {body[:800]}")
    try:
        return {"status": status, "body": json.loads(body)}
    except Exception:  # noqa: BLE001
        return {"status": status, "body": body[:2000]}


def post_json(path: str, payload: dict, retries: int = 6) -> tuple[int, str]:
    data = json.dumps(payload).encode()
    delay = 10.0
    for attempt in range(retries + 1):
        req = urllib.request.Request(
            K.API + path, data=data, method="POST",
            headers={"Content-Type": "application/json", "Accept": "application/json", **K.auth_header()},
        )
        try:
            with urllib.request.urlopen(req, timeout=300) as r:
                return r.status, r.read().decode("utf-8", "replace")
        except urllib.error.HTTPError as e:
            txt = e.read().decode("utf-8", "replace")[:1500]
            print(f"  post {path} HTTP {e.code} {txt}", flush=True)
            if e.code in (429, 500, 502, 503, 504) and attempt < retries:
                time.sleep(delay)
                delay = min(delay * 2, 180)
                continue
            return e.code, txt
        except Exception as e:  # noqa: BLE001
            print(f"  post {path} error {e}", flush=True)
            if attempt < retries:
                time.sleep(delay)
                delay = min(delay * 2, 180)
                continue
            return -1, str(e)
    return -1, "exhausted"


def my_submissions() -> list[dict]:
    try:
        d = K.api_json(f"/competitions/submissions/list/{K.COMPETITION}", timeout=180)
    except Exception as e:  # noqa: BLE001
        print("submissions list failed:", e)
        return []
    items = d if isinstance(d, list) else (d.get("submissions") or [])
    who = username()
    return [s for s in items if (s.get("submittedBy") or s.get("submittedByRef")) == who]


def main() -> int:
    mode = sys.argv[1] if len(sys.argv) > 1 else "push-submit"
    nb_dir = Path(sys.argv[2]) if len(sys.argv) > 2 else ROOT / "notebook"
    message = sys.argv[3] if len(sys.argv) > 3 else "gga agent"
    intel = INTEL / "push.json"
    intel.parent.mkdir(exist_ok=True)
    SUB_DIR.mkdir(exist_ok=True)

    meta = json.loads((nb_dir / "kernel-metadata.json").read_text())
    ref = meta["id"]
    who = username()
    if not ref.startswith(who + "/"):
        ref = f"{who}/{ref.split('/')[-1]}"
        meta["id"] = ref
        (nb_dir / "kernel-metadata.json").write_text(json.dumps(meta, indent=1))
    print(f"user={who} ref={ref} mode={mode}")

    result: dict = {"ref": ref, "mode": mode, "at": time.strftime("%Y-%m-%dT%H:%M:%SZ", time.gmtime())}
    if mode in ("push", "push-submit"):
        result["push"] = push(nb_dir)
        v = None
        for _ in range(20):
            time.sleep(15)
            v = version_of(ref)
            if v:
                break
        result["version"] = v
        result["after_push"] = my_submissions()
    if mode in ("submit", "push-submit"):
        v = result.get("version") or version_of(ref)
        if not v:
            print("no version to submit")
            result["error"] = "no version"
        else:
            result["submit"] = submit(ref, int(v), message)
    intel.write_text(json.dumps(result, indent=1))
    (SUB_DIR / f"{time.strftime('%Y%m%d-%H%M%S')}-{mode}.json").write_text(json.dumps(result, indent=1))
    print(json.dumps(result, indent=1)[:3000])
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
