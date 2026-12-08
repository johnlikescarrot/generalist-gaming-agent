#!/usr/bin/env python3
"""Probe pushes/submissions through the OFFICIAL kaggle CLI (multipart-correct)."""
import json, os, pathlib, subprocess, sys

HOME = pathlib.Path.home()
(HOME / ".kaggle").mkdir(exist_ok=True)
(HOME / ".kaggle" / "kaggle.json").write_text(json.dumps(
    {"username": "kaggleuser", "key": os.environ.get("KAGGLE_API_TOKEN", "")}))
os.environ.setdefault("KAGGLE_USERNAME", "kaggleuser")
os.environ.setdefault("KAGGLE_KEY", os.environ.get("KAGGLE_API_TOKEN", ""))

WORK = pathlib.Path("/tmp/a65probe")
WORK.mkdir(exist_ok=True)
(WORK / "probe.py").write_text("print('a65 probe ok')\n")
(WORK / "kernel-metadata.json").write_text(json.dumps({
    "id": "kaggleuser/a65-probe-script", "title": "a65 probe script",
    "code_file": "probe.py", "language": "python", "kernel_type": "script",
    "is_private": True, "enable_gpu": False, "enable_internet": False,
    "dataset_sources": [], "competition_sources": [], "kernel_sources": [],
    "model_sources": []}, indent=1))


def run(args, timeout=180):
    r = subprocess.run([sys.executable, "-m", "kaggle", *args], capture_output=True,
                       text=True, timeout=timeout)
    print(f"\n$ kaggle {' '.join(args)}\nrc={r.returncode}")
    print((r.stdout or "")[-1200:])
    if r.stderr:
        print("STDERR:", r.stderr[-800:])
    return r


print("kaggle version:")
run(["--version"])
print("\n=== whoami ===")
run(["config", "view"])
print("\n=== our kernel status ===")
run(["kernels", "status", "sonnguyen10/gga-a65-cognita-cpu/1"])
print("\n=== our kernel output ===")
run(["kernels", "output", "sonnguyen10/gga-a65-cognita-cpu", "-p", "/tmp/a65out"])
import pathlib as _p
for f in sorted(_p.Path("/tmp/a65out").rglob("*")):
    if f.is_file():
        print("FILE:", f, f.stat().st_size)
        try:
            print(f.read_text(errors="replace")[:2500])
        except Exception:
            pass
print("\n=== competitions list ===")
run(["competitions", "list", "-s", "generalist"])
print("\n=== submissions ===")
run(["competitions", "submissions", "-c", "generalist-gaming-agent"])
