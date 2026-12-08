#!/usr/bin/env python3
"""Push a notebook to Kaggle and submit it to the competition.

Designed to run inside GitHub Actions with only KAGGLE_API_TOKEN in the env.

Usage:
  python scripts/gga_publish.py whoami
  python scripts/gga_publish.py push   <notebook_dir> [--title T] [--slug S]
  python scripts/gga_publish.py wait   <ref> <version> [--max-min 150]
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
import urllib.error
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


def cli(args, timeout=1800, retries=5):
    last = ""
    for attempt in range(1, retries + 1):
        p = subprocess.run(args, capture_output=True, text=True, timeout=timeout)
        last = (p.stdout or "") + (p.stderr or "")
        if p.returncode == 0:
            return 0, last
        if "429" in last or "rate limited" in last.lower():
            wait = 30 * attempt
            log(f"  rate limited (attempt {attempt}/{retries}), sleeping {wait}s")
            time.sleep(wait)
            continue
        return p.returncode, last
    return p.returncode, last


def cached_owner() -> str | None:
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
        raw = api("/kernels/list", {"mine": "true", "page": 1, "page_size": 5})
        found["kernels_mine_raw"] = raw[:800]
        data = json.loads(raw)
        items = data if isinstance(data, list) else data.get("kernels") or []
        if items:
            found["ref_sample"] = items[0].get("ref")
            found["username"] = (items[0].get("ref") or "").split("/")[0]
    except Exception as exc:
        found["kernels_mine_error"] = f"{type(exc).__name__}: {exc}"
    if not found.get("username"):
        try:
            raw = api("/competitions/list", {"page": 1, "page_size": 1})
            found["competitions_raw_head"] = raw[:200]
        except Exception as exc:
            found["competitions_error"] = str(exc)
    if not found.get("username"):
        c, out = cli(["kaggle", "kernels", "list", "--mine", "--page-size", "2", "--csv"], timeout=180)
        found["cli_mine_rc"] = c
        found["cli_mine"] = out[-800:]
        m = re.search(r"^([A-Za-z0-9_.-]+)/[A-Za-z0-9_.-]+,", out, re.M)
        if m:
            found["username"] = m.group(1)
    if not found.get("username"):
        c, out = cli(["kaggle", "competitions", "submissions", "-c", COMP, "--csv"], timeout=180)
        found["cli_submissions_rc"] = c
        found["cli_submissions"] = out[-800:]
    log(json.dumps(found, indent=2))
    (ROOT / "out").mkdir(exist_ok=True)
    (ROOT / "out" / "whoami.json").write_text(json.dumps(found, indent=2), encoding="utf-8")
    return found.get("username")


def push(nb_dir: Path, title: str, slug: str, username: str | None):
    nb_dir = ROOT / nb_dir if not nb_dir.is_absolute() else nb_dir
    ipynbs = sorted(nb_dir.glob("*.ipynb"))
    if not ipynbs:
        raise SystemExit(f"no .ipynb in {nb_dir}")
    nb = ipynbs[0]
    meta_src = nb_dir / "kernel-metadata.json"
    meta = json.loads(meta_src.read_text()) if meta_src.exists() else {}
    ref = f"{username}/{slug}"
    meta.update({"id": ref, "title": title, "code_file": nb.name, "language": "python",
                 "kernel_type": "notebook", "is_private": True, "enable_gpu": True,
                 "enable_tpu": False, "enable_internet": False,
                 "competition_sources": [COMP]})
    meta.setdefault("dataset_sources", [])
    meta.setdefault("model_sources", [])
    meta.setdefault("kernel_sources", [])
    work = ROOT / "build" / f"push_{slug}"
    if work.exists():
        shutil.rmtree(work)
    work.mkdir(parents=True)
    shutil.copy2(nb, work / nb.name)
    (work / "kernel-metadata.json").write_text(json.dumps(meta, indent=2), encoding="utf-8")
    log("metadata:\n" + json.dumps(meta, indent=2))
    c, out = cli(["kaggle", "kernels", "push", "-p", str(work)], timeout=3600)
    log(out[-4000:])
    m = re.search(r"Kernel version (\d+) successfully pushed", out)
    version = int(m.group(1)) if m else None
    result = {"ref": ref, "slug": slug, "title": title, "push_rc": c, "version": version,
              "metadata": meta, "output_tail": out[-4000:], "at": time.strftime("%Y-%m-%dT%H:%M:%SZ", time.gmtime())}
    (ROOT / "out" / "publish").mkdir(parents=True, exist_ok=True)
    (ROOT / "out" / "publish" / f"push_{slug}.json").write_text(json.dumps(result, indent=2), encoding="utf-8")
    return result


def wait(ref, version, max_min):
    deadline = time.time() + max_min * 60
    state = "unknown"
    while time.time() < deadline:
        c, out = cli(["kaggle", "kernels", "status", f"{ref}/{version}"], timeout=180)
        low = out.lower()
        state = next((s for s in ("complete", "error", "cancelled", "running", "queued") if s in low), "unknown")
        log(f"status={state} :: {out.strip()[:200]}")
        if state in ("complete", "error", "cancelled"):
            break
        time.sleep(45)
    return state


def submit(ref, version, message):
    c, out = cli(["kaggle", "competitions", "submit", "-c", COMP, "-k", ref, "-v", str(version), "-m", message],
                 timeout=900)
    log(out[-3000:])
    rec = {"ref": ref, "version": version, "rc": c, "out": out[-3000:],
           "at": time.strftime("%Y-%m-%dT%H:%M:%SZ", time.gmtime())}
    (ROOT / "out" / "publish").mkdir(parents=True, exist_ok=True)
    (ROOT / "out" / "publish" / "submitted.json").write_text(json.dumps(rec, indent=2), encoding="utf-8")
    return rec


def status():
    c, out = cli(["kaggle", "competitions", "submissions", "-c", COMP, "--csv"], timeout=300)
    log(out[-3000:])
    scores = [float(x) for x in re.findall(r"(?<![\d.])(0\.\d{3,6})(?![\d])", out)]
    rec = {"rc": c, "csv": out[-6000:], "scores": scores, "best": max(scores) if scores else None,
           "at": time.strftime("%Y-%m-%dT%H:%M:%SZ", time.gmtime())}
    (ROOT / "out" / "publish").mkdir(parents=True, exist_ok=True)
    (ROOT / "out" / "publish" / "status.json").write_text(json.dumps(rec, indent=2), encoding="utf-8")
    try:
        raw = api("/competitions/leaderboard/view", {"competition": COMP})
        (ROOT / "out" / "publish" / "leaderboard.json").write_text(raw[:200000], encoding="utf-8")
    except Exception as exc:
        log(f"leaderboard api failed: {exc}")
    return rec


def opt(args, name, default=None):
    if name in args:
        i = args.index(name)
        return args[i + 1]
    return default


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
        push(Path(args[0]), opt(args, "--title", "GGA agent"), opt(args, "--slug", "gga-agent"), user)
    elif cmd == "wait":
        state = wait(args[0], args[1], float(opt(args, "--max-min", "150")))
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
