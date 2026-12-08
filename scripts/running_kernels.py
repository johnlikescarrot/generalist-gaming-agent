#!/usr/bin/env python3
"""List our account's kernels with version/status so GPU-slot contention is visible."""
import json, os, pathlib, subprocess, sys

home = pathlib.Path.home()
(home / ".kaggle").mkdir(parents=True, exist_ok=True)
kf = home / ".kaggle" / "kaggle.json"
kf.write_text(json.dumps({"username": "sonnguyen10", "key": os.environ.get("KAGGLE_API_TOKEN", "")}))
kf.chmod(0o600)
os.environ.setdefault("KAGGLE_USERNAME", "sonnguyen10")

for args in (["kernels", "list", "-m", "--page-size", "60"],
             ["kernels", "list", "--page-size", "60"]):
    r = subprocess.run([sys.executable, "-m", "kaggle", *args], capture_output=True, text=True)
    print(f"\n$ kaggle {' '.join(args)}  rc={r.returncode}")
    print((r.stdout or "")[-4000:])
    if r.returncode == 0 and (r.stdout or "").strip():
        break
