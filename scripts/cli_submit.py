#!/usr/bin/env python3
"""Try competition submission through the official CLI (all variants)."""
import json, os, pathlib, subprocess, sys

home = pathlib.Path.home(); (home/".kaggle").mkdir(parents=True, exist_ok=True)
kf = home/".kaggle"/"kaggle.json"
kf.write_text(json.dumps({"username": "sonnguyen10", "key": os.environ.get("KAGGLE_API_TOKEN","")}))
kf.chmod(0o600)
os.environ.setdefault("KAGGLE_USERNAME", "sonnguyen10")

def run(args):
    r = subprocess.run([sys.executable, "-m", "kaggle", *args], capture_output=True, text=True)
    print(f"\n$ kaggle {' '.join(args)}\nrc={r.returncode}\n{(r.stdout or '')[-1200:]}")
    if r.stderr: print("ERR:", r.stderr[-600:])
    return r

run(["competitions", "submit", "-c", "generalist-gaming-agent",
     "-k", "sonnguyen10/gga-a65-cognita-cpu/1", "-m", "a65 cognita cpu v1"])
run(["competitions", "submissions", "-c", "generalist-gaming-agent"])
