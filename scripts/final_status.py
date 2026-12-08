#!/usr/bin/env python3
"""Consolidated status: submissions+scores, our kernels, and the leaderboard."""
import json, os, pathlib, subprocess, sys

home = pathlib.Path.home(); (home/".kaggle").mkdir(parents=True, exist_ok=True)
kf = home/".kaggle"/"kaggle.json"
kf.write_text(json.dumps({"username": "sonnguyen10", "key": os.environ.get("KAGGLE_API_TOKEN","")}))
kf.chmod(0o600)
os.environ.setdefault("KAGGLE_USERNAME", "sonnguyen10")

def run(args, n=2000):
    r = subprocess.run([sys.executable, "-m", "kaggle", *args], capture_output=True, text=True)
    print(f"\n$ kaggle {' '.join(args)}  rc={r.returncode}")
    print((r.stdout or "")[-n:])
    return r

print("=" * 70, "\nSUBMISSIONS + SCORES\n", "=" * 70)
run(["competitions", "submissions", "-c", "generalist-gaming-agent"])
print("=" * 70, "\nOUR KERNELS\n", "=" * 70)
run(["kernels", "list", "-m", "--page-size", "80"], 3000)
print("=" * 70, "\nA65 KERNEL STATUS\n", "=" * 70)
for ref in ("sonnguyen10/gga-a65-cognita-cpu/1",):
    run(["kernels", "status", ref], 400)
