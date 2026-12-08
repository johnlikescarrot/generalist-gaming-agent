#!/usr/bin/env python3
"""Push a notebook to Kaggle and submit it to the competition (Actions-only).

  python scripts/gga_publish.py whoami
  python scripts/gga_publish.py push   <notebook_dir> [--title T] [--slug S]
  python scripts/gga_publish.py wait   <ref> <version> [--max-min N]
  python scripts/gga_publish.py submit <ref> <version> [--message M]
  python scripts/gga_publish.py status
"""
from __future__ import annotations

import json
import os
import re
import shutil
import subprocess
import sys
import time
import urllib.request
from pathlib import Path

COMP = "generalist-gaming-agent"
API = "https://www.kaggle.com/api/v1"
ROOT = Path(__file__).resolve().parents[1]
TOKEN = os.environ.get("KAGGLE_API_TOKEN", "").strip()


def log(m):
    print(m, flush=True)


def api(path, params=None, timeout=60):
    url = API + path
    if params:
        from urllib.parse import urlencode
        url += "?" + urlencode(params)
    req = urllib.request.Request(url, headers={"Accept": "application/json"})
    if TOKEN:
        req.add_header("Authorization", f"Bearer {TOKEN}")
    with urllib.request.urlopen(req, timeout=timeout) as r:
        return r.read().decode("utf-8", "replace")


def cli(args, timeout=1800, retries=5, quiet=False):
    last = ""
    for attempt in range(1, retries + 1):
        p = subprocess.run(args, capture_output=True, text=True, timeout=timeout)
        last = (p.stdout or "") + (p.stderr or "")
        if p.returncode == 0:
            if not quiet:
                log(last[-2500:])
            return 0, last
        if "429" in last or "rate limited" in last.lower():
            wait = 30 * attempt
            log(f"  rate limited (attempt {attempt}/{retries}), sleeping {wait}s")
            time.sleep(wait)
            continue
        return p.returncode, last
    return p.returncode, last


def cached_owner():
    env = os.environ.get("KAGGLE_OWNER", "").strip()
    if env:
        return env
    f = ROOT / ".gga-owner"
    if f.exists():
        v = f.read_text().strip()
        if v:
            return v
    return None


def whoami():
    found = {}
    try:
        data = json.loads(api("/kernels/list", {"mine": "true", "page": 1, "page_size": 5}))
        items = data if isinstance(data, list) else data.get("kernels") or []
        for it in items:
            ref = it.get("ref") or ""
            if "/" in ref and "[" not in ref:
                found["username"] = ref.split("/")[0]
                break
    except Exception as exc:
        found["kernels_error"] = f"{type(exc).__name__}: {exc}"
    if not found.get("username"):
        c, out = cli(["kaggle", "kernels", "list", "--mine", "--page-size", "5", "--csv"], timeout=240, quiet=True)
        found["cli_rc"] = c
        m = re.search(r"^([A-Za-z0-9_.-]+)/[A-Za-z0-9_.-]+,", out, re.M)
        if m:
            found["username"] = m.group(1)
        found["cli_tail"] = out[-600:]
    log(json.dumps(found, indent=2))
    (ROOT / "out").mkdir(exist_ok=True)
    if found.get("username"):
        (ROOT / ".gga-owner").write_text(found["username"] + "\n", encoding="utf-8")
    (ROOT / "out" / "whoami.json").write_text(json.dumps(found, indent=2), encoding="utf-8")
    return found.get("username")


def slug_of(title):
    s = re.sub(r"[^a-z0-9]+", "-", title.lower()).strip("-")
    return s[:60] or "gga-agent"


def push(nb_dir: Path, title: str, slug: str, username: str | None):
    nb_dir = nb_dir if nb_dir.is_absolute() else ROOT / nb_dir
    ipynbs = sorted(nb_dir.glob("*.ipynb"))
    if not ipynbs:
        raise SystemExit(f"no .ipynb in {nb_dir}")
    nb = ipynbs[0]
    src_meta = nb_dir / "kernel-metadata.json"
    meta = json.loads(src_meta.read_text()) if src_meta.exists() else {}
    if not slug:
        slug = meta.get("id", "").split("/")[-1] or slug_of(title)
    title = title or slug.replace("-", " ").title()
    ref = f"{username}/{slug}"
    meta.update({"id": ref, "title": title, "code_file": nb.name, "language": "python",
                 "kernel_type": "notebook", "is_private": True, "enable_gpu": True,
                 "enable_tpu": False, "enable_internet": False,
                 "competition_sources": [COMP]})
    for k in ("dataset_sources", "model_sources", "kernel_sources"):
        meta.setdefault(k, [])
    work = ROOT / "build" / f"push_{slug}"
    if work.exists():
        shutil.rmtree(work)
    work.mkdir(parents=True)
    shutil.copy2(nb, work / nb.name)
    (work / "kernel-metadata.json").write_text(json.dumps(meta, indent=2), encoding="utf-8")
    log("metadata:\n" + json.dumps(meta, indent=2))
    c, out = cli(["kaggle", "kernels", "push", "-p", str(work)], timeout=5400)
    if c != 0 and ("409" in out or "Conflict" in out):
        log("409 conflict: retrying with title == slug")
        meta["title"] = slug.replace("-", " ").title()
        (work / "kernel-metadata.json").write_text(json.dumps(meta, indent=2), encoding="utf-8")
        c, out = cli(["kaggle", "kernels", "push", "-p", str(work)], timeout=5400)
    m = re.search(r"Kernel version (\d+) successfully pushed", out)
    version = int(m.group(1)) if m else None
    if version is None and ("GPU session" in out or "Maximum batch" in out):
        log("CLI push refused by the GPU-session cap; trying the SaveKernel REST fallback")
        code, resp = api_push(meta, nb.name, nb.read_bytes())
        log(f"SaveKernel fallback -> {code}: {resp[:400]}")
        m2 = re.search(r'"(?:versionNumber|currentVersionNumber|version)"\s*:\s*(\d+)', resp)
        if 200 <= code < 300 and m2:
            version = int(m2.group(1))
            out += f"\n[fallback] {resp[:1500]}"
    result = {"ref": ref, "slug": slug, "title": meta["title"], "push_rc": c, "version": version,
              "metadata": meta, "output_tail": out[-4000:],
              "at": time.strftime("%Y-%m-%dT%H:%M:%SZ", time.gmtime())}
    (ROOT / "out" / "publish").mkdir(parents=True, exist_ok=True)
    (ROOT / "out" / "publish" / f"push_{slug}.json").write_text(json.dumps(result, indent=2), encoding="utf-8")
    return result


def api_push(meta: dict, nb_name: str, blob: bytes):
    """Fallback push through the same REST endpoint the web UI uses.

    The CLI's /kernels/push path can be refused with a GPU-session error that the
    SaveKernel call does not apply; this posts the notebook directly.
    """
    import urllib.error
    body = json.dumps({"kernelId": None,
                       "newTitle": meta["title"],
                       "text": blob.decode("utf-8", "replace"),
                       "language": "python",
                       "kernelType": "notebook",
                       "isPrivate": bool(meta.get("is_private", True)),
                       "enableGpu": bool(meta.get("enable_gpu", True)),
                       "enableTpu": False,
                       "enableInternet": False,
                       "categoryIds": [],
                       "datasetDataSources": meta.get("dataset_sources", []),
                       "kernelDataSources": meta.get("kernel_sources", []),
                       "competitionDataSources": [COMP],
                       "modelDataSources": meta.get("model_sources", []),
                       "dockerImage": meta.get("docker_image", ""),
                       "machineShape": meta.get("machine_shape", "")}).encode()
    req = urllib.request.Request(f"{API.replace('/api/v1', '')}/api/i/kernels/KernelsApiService/SaveKernel",
                                data=body,
                                headers={"Content-Type": "application/json", "Accept": "application/json",
                                         "Authorization": f"Bearer {TOKEN}"})
    try:
        with urllib.request.urlopen(req, timeout=300) as r:
            return r.status, r.read().decode("utf-8", "replace")[:2000]
    except urllib.error.HTTPError as exc:
        return exc.code, exc.read().decode("utf-8", "replace")[:2000]
    except Exception as exc:
        return -1, f"{type(exc).__name__}: {exc}"


def wait(ref, version, max_min):
    deadline = time.time() + float(max_min) * 60
    state = "unknown"
    while time.time() < deadline:
        c, out = cli(["kaggle", "kernels", "status", f"{ref}/{version}"], timeout=240, quiet=True)
        low = out.lower()
        state = next((s for s in ("complete", "error", "cancelled", "running", "queued") if s in low), "unknown")
        log(f"[{time.strftime('%H:%M:%S')}] status={state} :: {out.strip().splitlines()[-1][:160] if out.strip() else ''}")
        if state in ("complete", "error", "cancelled"):
            break
        time.sleep(60)
    (ROOT / "out" / "publish").mkdir(parents=True, exist_ok=True)
    (ROOT / "out" / "publish" / "wait.json").write_text(
        json.dumps({"ref": ref, "version": version, "state": state,
                    "at": time.strftime("%Y-%m-%dT%H:%M:%SZ", time.gmtime())}, indent=2), encoding="utf-8")
    return state


def submit(ref, version, message):
    c, out = cli(["kaggle", "competitions", "submit", "-c", COMP, "-k", ref, "-v", str(version),
                  "-m", message], timeout=1200)
    rec = {"ref": ref, "version": version, "rc": c, "out": out[-3000:],
           "at": time.strftime("%Y-%m-%dT%H:%M:%SZ", time.gmtime())}
    (ROOT / "out" / "publish").mkdir(parents=True, exist_ok=True)
    (ROOT / "out" / "publish" / "submitted.json").write_text(json.dumps(rec, indent=2), encoding="utf-8")
    return rec


def status():
    c, out = cli(["kaggle", "competitions", "submissions", "-c", COMP, "--csv"], timeout=600, quiet=True)
    log(out[-2000:])
    rec = {"rc": c, "csv": out[-8000:], "at": time.strftime("%Y-%m-%dT%H:%M:%SZ", time.gmtime())}
    try:
        from kaggle.api.kaggle_api_extended import KaggleApi
        a = KaggleApi(); a.authenticate()
        try:
            rec["limits"] = str(a.competition_get_submission_limits(COMP))
        except Exception as e:
            rec["limits_err"] = str(e)
        try:
            rec["leaderboard_top"] = a.competition_leaderboard_view(COMP)[:5]
        except Exception as e:
            rec["lb_err"] = str(e)
    except Exception as e:
        rec["api_err"] = str(e)
    (ROOT / "out" / "publish").mkdir(parents=True, exist_ok=True)
    (ROOT / "out" / "publish" / "status.json").write_text(json.dumps(rec, indent=2, default=str), encoding="utf-8")
    return rec


def opt(args, name, default=None):
    return args[args.index(name) + 1] if name in args else default


def main():
    if not TOKEN:
        raise SystemExit("KAGGLE_API_TOKEN missing")
    cmd = sys.argv[1] if len(sys.argv) > 1 else "whoami"
    args = sys.argv[2:]
    if cmd == "whoami":
        whoami()
    elif cmd == "push":
        user = cached_owner() or whoami()
        if not user:
            raise SystemExit("could not resolve Kaggle username")
        r = push(Path(args[0]), opt(args, "--title"), opt(args, "--slug"), user)
        sys.exit(0 if r.get("version") else 5)
    elif cmd == "wait":
        state = wait(args[0], args[1], opt(args, "--max-min", "150"))
        log(f"final state: {state}")
        if state != "complete":
            sys.exit(9)
    elif cmd == "submit":
        rec = submit(args[0], args[1], opt(args, "--message", "gga agent"))
        sys.exit(0 if rec["rc"] == 0 else 8)
    elif cmd == "status":
        status()
    else:
        raise SystemExit(f"unknown command {cmd}")


if __name__ == "__main__":
    main()
