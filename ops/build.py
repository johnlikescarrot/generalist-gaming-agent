"""Build the notebook (cells -> script + ipynb) and record the build."""
from __future__ import annotations
import json, subprocess, sys, time
from pathlib import Path
sys.path.insert(0, str(Path(__file__).resolve().parent))
import kgcfg as K

rc = subprocess.run([sys.executable, str(K.ROOT / "ops" / "runner.py")]).returncode
rec = {"at": time.strftime("%Y-%m-%dT%H:%M:%SZ", time.gmtime()), "rc": rc}
meta = K.ROOT / "notebook" / "kernel-metadata.json"
if meta.exists():
    rec["kernel"] = json.loads(meta.read_text())
Path(K.ROOT / "reports").mkdir(exist_ok=True)
hist = K.ROOT / "reports" / "builds.jsonl"
with hist.open("a") as f:
    f.write(json.dumps(rec) + "\n")
src = K.ROOT / "notebook" / "gga-generalist-v1.py"
print("build rc", rc, "chars", len(src.read_text()) if src.exists() else 0)
sys.exit(rc)
