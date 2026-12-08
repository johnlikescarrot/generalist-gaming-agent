#!/usr/bin/env python3
"""Push a notebook to Kaggle as a kernel and (optionally) submit it to the competition.

Runs inside GitHub Actions because the Arena sandbox cannot reach kaggle.com.

Usage:
  python scripts/push_submit.py --notebook path/to/nb.ipynb --slug gga-v1 \
      --title "GGA v1" --submit --wait-min 120 --message "v1 baseline"

Behaviour:
  * builds kernel-metadata.json from --metadata-from (or the defaults below),
    always forcing the competition source and the account's own slug;
  * pushes with the Kaggle CLI;
  * polls kernel status until it completes (FAILED/ERROR aware);
  * submits the produced version and appends everything to SUBMISSIONS.md.
"""
import argparse
import json
import os
import re
import shutil
import subprocess
import sys
import time
from pathlib import Path

COMPETITION = "generalist-gaming-agent"
DEFAULT_DATASETS = ["dfranzen/pennyroyal-v253"]
DEFAULT_MODELS = [
    "dfranzen/intel-qwen3.8-flash-next-w4a16-autoround/Transformers/default/1",
    "dfranzen/albucino-qwen3-8-flash-next-drafter/Transformers/default/1",
]
DEFAULT_KERNELS = ["ozertuu/gga-sglang-cache-builder"]


def log(*a):
    print(*a, flush=True)


def run(cmd, timeout=900, env=None):
    log("+", " ".join(str(c) for c in cmd))
    p = subprocess.run([str(c) for c in cmd], capture_output=True, text=True,
                       timeout=timeout, env=env, errors="replace")
    out = (p.stdout or "") + (p.stderr or "")
    log(out[-4000:])
    return p.returncode, out


def ensure_six():
    """kaggle 2.2.x imports `six` without declaring it."""
    try:
        import six  # noqa: F401
    except ImportError:
        run([sys.executable, "-m", "pip", "install", "-q", "six"])


def whoami():
    rc, out = run(["kaggle", "config", "view"], timeout=120)
    m = re.search(r"username:\s*(\S+)", out)
    return m.group(1) if m else os.environ.get("KAGGLE_USERNAME", "")


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--notebook", required=True)
    ap.add_argument("--slug", required=True)
    ap.add_argument("--title", required=True)
    ap.add_argument("--username", default="")
    ap.add_argument("--metadata-from", default="")
    ap.add_argument("--message", default="GGA submission")
    ap.add_argument("--submit", action="store_true")
    ap.add_argument("--wait-min", type=int, default=120)
    ap.add_argument("--dry-run", action="store_true")
    ap.add_argument("--outputs-dir", default="results")
    args = ap.parse_args()

    ensure_six()
    username = args.username or os.environ.get("KAGGLE_USERNAME") or whoami()
    if not username:
        raise SystemExit("cannot determine Kaggle username")
    outdir = Path(args.outputs_dir)
    outdir.mkdir(parents=True, exist_ok=True)

    work = Path("push") / args.slug
    if work.exists():
        shutil.rmtree(work)
    work.mkdir(parents=True)
    nb_src = Path(args.notebook)
    shutil.copy(nb_src, work / "notebook.ipynb")

    meta = {
        "id": f"{username}/{args.slug}",
        "title": args.title,
        "code_file": "notebook.ipynb",
        "language": "python",
        "kernel_type": "notebook",
        "is_private": True,
        "enable_gpu": True,
        "enable_tpu": False,
        "enable_internet": False,
        "dataset_sources": DEFAULT_DATASETS,
        "kernel_sources": DEFAULT_KERNELS,
        "competition_sources": [COMPETITION],
        "model_sources": DEFAULT_MODELS,
    }
    if args.metadata_from and Path(args.metadata_from).exists():
        src = json.loads(Path(args.metadata_from).read_text())
        meta["dataset_sources"] = src.get("datasetDataSources") or src.get("dataset_sources") or DEFAULT_DATASETS
        meta["model_sources"] = src.get("modelDataSources") or src.get("model_sources") or DEFAULT_MODELS
        meta["kernel_sources"] = src.get("kernelDataSources") or src.get("kernel_sources") or DEFAULT_KERNELS
        if src.get("dockerImage"):
            meta["docker_image"] = src["dockerImage"]
    (work / "kernel-metadata.json").write_text(json.dumps(meta, indent=2))
    log("kernel-metadata.json:\n" + json.dumps(meta, indent=2))
    result = {"slug": args.slug, "id": meta["id"], "metadata": meta,
              "notebook": str(nb_src), "started": time.strftime("%Y-%m-%dT%H:%M:%SZ", time.gmtime())}
    if args.dry_run:
        log("dry run: not pushing")
        (outdir / f"{args.slug}.json").write_text(json.dumps(result, indent=2))
        return 0

    rc, out = run(["kaggle", "kernels", "push", "-p", str(work)], timeout=1200)
    result["push_rc"] = rc
    result["push_tail"] = out[-2500:]
    if rc != 0:
        (outdir / f"{args.slug}.json").write_text(json.dumps(result, indent=2))
        raise SystemExit(f"push failed ({rc})")

    # 2. wait for completion
    ref = meta["id"]
    deadline = time.time() + args.wait_min * 60
    status_hist = []
    ok = False
    while time.time() < deadline:
        rc, out = run(["kaggle", "kernels", "status", ref], timeout=180)
        status_hist.append({"t": time.strftime("%H:%M:%S"), "out": out.strip()[-400:]})
        low = out.lower()
        if "error" in low or "fail" in low or "cancel" in low:
            break
        if re.search(r"kernelworkerstatus\.\w*complete", low) or '"status": "complete"' in low:
            ok = True
            break
        time.sleep(60)
    result["status_history"] = status_hist[-40:]
    result["complete"] = ok
    log(f"kernel complete={ok}")

    # 3. submit the latest version
    if ok and args.submit:
        version = meta.get("_version")
        if not version:
            rc, out = run(["kaggle", "kernels", "list", "--mine", "--page-size", "50"], timeout=300)
            version = None
        cmd = ["kaggle", "competitions", "submit", COMPETITION, "-k", ref, "-f", "submission.parquet",
               "-m", args.message]
        if version:
            cmd[4:4] = ["-v", str(version)]
        rc, out = run(cmd, timeout=900)
        result["submit_rc"] = rc
        result["submit_tail"] = out[-2500:]
        result["submitted"] = rc == 0
    (outdir / f"{args.slug}.json").write_text(json.dumps(result, indent=2))
    log(json.dumps({k: result[k] for k in result if k not in ("metadata", "status_history")}, indent=2)[:4000])
    return 0 if result.get("complete") else 1


if __name__ == "__main__":
    sys.exit(main())
