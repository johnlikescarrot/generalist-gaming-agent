#!/usr/bin/env python3
"""Build, push, monitor and submit GGA variant notebooks on Kaggle — from GitHub Actions.

Subcommands::

    prepare  --variant v0            build kernels/<variant>/{notebook.ipynb,kernel-metadata.json}
    push     --variant v0            kaggle kernels push (creates a new version)
    status   --variant v0            kaggle kernels status  + fetch the run log
    submit   --variant v0 --version 3 --message "..."   submit that version to the competition
    submissions                     list the account's submissions with scores

Everything is driven from a *base* notebook that lives in the repo
(``entries/01_ozertuu__gga-agent-0-429/source/gga-agent-0-429.ipynb``) and the
patch files in ``patches/<variant>.py``. A patch file is plain Python that
defines ``apply(cells: dict[int, str], nb: dict) -> dict[int, str]``; it may read
and rewrite any cell. Every patch has to survive ``SELFTEST`` strings so a
silently-broken patch fails the build instead of the leaderboard run.
"""
from __future__ import annotations

import argparse
import json
import os
import re
import shutil
import subprocess
import sys
import time
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
OWNER = os.environ.get("KAGGLE_OWNER", "sonnguyen10")
COMP = "generalist-gaming-agent"
BASE = ROOT / "entries/01_ozertuu__gga-agent-0-429/source/gga-agent-0-429.ipynb"
KERNELS = ROOT / "kernels"
REPORTS = ROOT / "reports"

DOCKER_IMAGE = (
    "gcr.io/kaggle-images/python@sha256:"
    "17b2fc7f27c25c6c2fd4230ec8e66097ab2b89fc88e1e4d6f338b72e1ee0bc3e"
)
DATASETS = ["dfranzen/pennyroyal-v253"]
MODELS = [
    "dfranzen/albucino-qwen3-8-flash-next-drafter/Transformers/default/1",
    "dfranzen/intel-qwen3.8-flash-next-w4a16-autoround/Transformers/default/1",
]
KERNEL_SOURCES = ["ozertuu/gga-sglang-cache-builder"]


# --------------------------------------------------------------------------- helpers
def sh(cmd, cwd=None, check=False):
    cp = subprocess.run(cmd, cwd=cwd, capture_output=True, text=True)
    if check and cp.returncode:
        raise SystemExit(f"command failed ({cp.returncode}): {' '.join(map(str, cmd))}\n{cp.stdout}\n{cp.stderr}")
    return cp


def slug(variant: str) -> str:
    return re.sub(r"[^a-z0-9-]", "-", variant.lower())


def kernel_id(variant: str) -> str:
    return f"{OWNER}/gga-hpa-{slug(variant)}"


# --------------------------------------------------------------------------- notebook model
def load_cells(path: Path) -> tuple[dict[int, str], dict[int, str], dict]:
    nb = json.loads(path.read_text())
    code, kinds = {}, {}
    for i, c in enumerate(nb["cells"]):
        code[i] = "".join(c.get("source") or [])
        kinds[i] = c.get("cell_type", "code")
    return code, kinds, nb


def save_notebook(cells: dict[int, str], kinds: dict[int, str], path: Path) -> None:
    out = []
    for i in sorted(cells):
        out.append({
            "cell_type": kinds[i],
            "metadata": {},
            "source": cells[i].splitlines(keepends=True),
            **({"outputs": [], "execution_count": None} if kinds[i] == "code" else {}),
        })
    nb = {
        "cells": out,
        "metadata": {
            "kernelspec": {"display_name": "Python 3", "language": "python", "name": "python3"},
            "language_info": {"name": "python", "version": "3.11.2"},
        },
        "nbformat": 4,
        "nbformat_minor": 5,
    }
    path.parent.mkdir(parents=True, exist_ok=True)
    path.write_text(json.dumps(nb, indent=1))


def load_patch(variant: str):
    path = ROOT / "patches" / f"{variant}.py"
    if not path.exists():
        return None
    ns: dict = {}
    code = compile(path.read_text(), str(path), "exec")
    exec(code, ns)  # noqa: S102 - patch files are ours, in-repo
    return ns


def prepare(variant: str) -> Path:
    cells, kinds, _ = load_cells(BASE)
    ns = load_patch(variant)
    meta_extra: dict = {}
    if ns:
        if "patch_cells" in ns:
            cells = ns["patch_cells"](cells)
        elif "apply" in ns:
            cells = ns["apply"](cells, kinds)
        meta_extra = ns.get("META", {}) or {}
        # selftests: every string in SELFTEST must appear in the built notebook
        joined = "\n".join(cells[i] for i in sorted(cells))
        missing = [s for s in ns.get("SELFTEST", []) if s not in joined]
        if missing:
            raise SystemExit(f"patch {variant}: selftest strings missing: {missing[:3]}")
        # and FORBID strings must not appear
        present = [s for s in ns.get("FORBID", []) if s in joined]
        if present:
            raise SystemExit(f"patch {variant}: forbidden strings still present: {present[:3]}")

    dest = KERNELS / variant
    dest.mkdir(parents=True, exist_ok=True)
    save_notebook(cells, kinds, dest / "notebook.ipynb")

    meta = {
        "id": kernel_id(variant),
        "title": f"GGA HPA {variant}",
        "code_file": "notebook.ipynb",
        "language": "python",
        "kernel_type": "notebook",
        "is_private": True,
        "enable_gpu": True,
        "enable_tpu": False,
        "enable_internet": False,
        "keywords": ["gpu"],
        "dataset_sources": DATASETS + meta_extra.get("dataset_sources", []),
        "kernel_sources": meta_extra.get("kernel_sources", KERNEL_SOURCES),
        "competition_sources": [COMP],
        "model_sources": MODELS + meta_extra.get("model_sources", []),
        "docker_image": DOCKER_IMAGE,
        "machine_shape": "NvidiaRtxPro6000",
    }
    (dest / "kernel-metadata.json").write_text(json.dumps(meta, indent=2))
    print(f"prepared {dest} ({sum(len(c) for c in cells.values())} chars, {len(cells)} cells)")
    return dest


# --------------------------------------------------------------------------- kaggle ops
BUSY_MARKERS = ("maximum batch gpu session", "maximum batch", "session count", "too many running",
                "quota", "429 too many", "internal server error", "504", "service unavailable")


def push(variant: str, attempts: int | None = None, wait_s: int | None = None) -> int:
    """Push the kernel; retry while the account's GPU session quota is full.

    Kaggle allows 2 concurrent GPU sessions per account (and the same account is
    used by other work), so a push can be refused until a session frees up.
    """
    attempts = attempts or int(os.environ.get("GGA_PUSH_ATTEMPTS", "10"))
    wait_s = wait_s or int(os.environ.get("GGA_PUSH_WAIT_S", "600"))
    dest = prepare(variant)
    for attempt in range(1, attempts + 1):
        cp = sh(["kaggle", "kernels", "push", "-p", str(dest)], check=False)
        blob = ((cp.stdout or "") + (cp.stderr or ""))
        print(blob.strip()[-3000:])
        busy = any(m in blob.lower() for m in BUSY_MARKERS)
        if cp.returncode == 0 and not busy:
            break
        if attempt == attempts:
            REPORTS.mkdir(exist_ok=True)
            (REPORTS / f"{variant}_push_failed.txt").write_text(blob[-4000:])
            raise SystemExit(f"kernels push failed after {attempts} attempts (busy={busy})")
        print(f"[push] attempt {attempt} busy={busy}; sleeping {wait_s}s", flush=True)
        time.sleep(wait_s)
    m = re.search(r"[Vv]ersion\s+(\d+)", cp.stdout) or re.search(r"version\s*[:=]\s*(\d+)", cp.stdout)
    version = int(m.group(1)) if m else 0
    REPORTS.mkdir(exist_ok=True)
    (REPORTS / f"{variant}_push.json").write_text(json.dumps({
        "variant": variant, "kernel": kernel_id(variant), "version": version,
        "pushed_at": time.strftime("%Y-%m-%dT%H:%M:%SZ", time.gmtime()),
    }, indent=2))
    print(f"pushed {kernel_id(variant)} version {version}")
    return version


def status(variant: str) -> str:
    ref = kernel_id(variant)
    cp = sh(["kaggle", "kernels", "status", ref])
    text = (cp.stdout or "") + (cp.stderr or "")
    print(text.strip())
    low = text.lower()
    state = ("complete" if "complete" in low else
             "error" if "error" in low or "failed" in low else
             "running" if "running" in low else
             "queued" if "queued" in low else "unknown")
    REPORTS.mkdir(exist_ok=True)
    log_path = REPORTS / f"{variant}_run.log"
    out = sh(["kaggle", "kernels", "output", ref, "-p", str(REPORTS / f"{variant}_out")])
    blob = (out.stdout or "") + (out.stderr or "")
    log_path.write_text(blob[-400000:])
    # the kernel log itself, if the bundle contained one
    bundle = REPORTS / f"{variant}_out"
    if bundle.exists():
        for p in bundle.glob("*.log"):
            shutil.copy(p, REPORTS / f"{variant}_{p.name}")
    (REPORTS / f"{variant}_status.json").write_text(json.dumps({
        "variant": variant, "kernel": ref, "state": state,
        "raw": text.strip()[-2000:],
        "checked_at": time.strftime("%Y-%m-%dT%H:%M:%SZ", time.gmtime()),
    }, indent=2))
    return state


def submit(variant: str, version: int, message: str) -> None:
    ref = kernel_id(variant)
    cmd = ["kaggle", "competitions", "submit", "-c", COMP, "-k", ref, "-f", "submission.parquet"]
    if version:
        cmd += ["-v", str(version)]
    cmd += ["-m", message]
    cp = sh(cmd)
    print(cp.stdout)
    print(cp.stderr, file=sys.stderr)
    REPORTS.mkdir(exist_ok=True)
    with (REPORTS / "submissions.jsonl").open("a") as fh:
        fh.write(json.dumps({
            "variant": variant, "kernel": ref, "version": version, "message": message,
            "rc": cp.returncode, "out": ((cp.stdout or "") + (cp.stderr or ""))[-2000:],
            "at": time.strftime("%Y-%m-%dT%H:%M:%SZ", time.gmtime()),
        }) + "\n")
    if cp.returncode != 0:
        raise SystemExit("competition submit failed")


def submissions() -> None:
    cp = sh(["kaggle", "competitions", "submissions", COMP, "--csv"])
    print(cp.stdout)
    REPORTS.mkdir(exist_ok=True)
    (REPORTS / "kaggle_submissions.csv").write_text(cp.stdout or "")
    lb = sh(["kaggle", "competitions", "leaderboard", COMP, "--show", "--csv"])
    (REPORTS / "kaggle_leaderboard.csv").write_text(lb.stdout or "")


def main() -> int:
    ap = argparse.ArgumentParser()
    ap.add_argument("cmd", choices=["prepare", "push", "status", "submit", "submissions"])
    ap.add_argument("--variant", default="v0")
    ap.add_argument("--version", type=int, default=0)
    ap.add_argument("--message", default="")
    a = ap.parse_args()
    if a.cmd == "prepare":
        prepare(a.variant)
    elif a.cmd == "push":
        push(a.variant)
    elif a.cmd == "status":
        print("state:", status(a.variant))
    elif a.cmd == "submit":
        submit(a.variant, a.version, a.message or f"hpa {a.variant} v{a.version}")
    else:
        submissions()
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
