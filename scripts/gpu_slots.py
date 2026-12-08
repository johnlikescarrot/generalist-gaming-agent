#!/usr/bin/env python3
"""Report whether a GPU batch session can be started right now, and retry the push."""
import json, os, pathlib, re, subprocess, sys, time

home = pathlib.Path.home()
(home / ".kaggle").mkdir(parents=True, exist_ok=True)
kf = home / ".kaggle" / "kaggle.json"
kf.write_text(json.dumps({"username": "sonnguyen10", "key": os.environ.get("KAGGLE_API_TOKEN", "")}))
kf.chmod(0o600)
os.environ.setdefault("KAGGLE_USERNAME", "sonnguyen10")

kdir = pathlib.Path(sys.argv[1] if len(sys.argv) > 1 else "submissions/a65-cognita")
deadline = time.time() + int(os.environ.get("A65_PUSH_WAIT_S", "1500"))
delay = 90
attempt = 0
while time.time() < deadline:
    attempt += 1
    r = subprocess.run([sys.executable, "-m", "kaggle", "kernels", "push", "-p", str(kdir)],
                       capture_output=True, text=True)
    blob = (r.stdout or "") + (r.stderr or "")
    m = re.search(r"version (\d+)", blob)
    if m:
        print(f"PUSH OK attempt={attempt} version={m.group(1)}")
        print(blob[-800:])
        pathlib.Path("/tmp/a65_pushed.txt").write_text(blob[-1500:])
        break
    if "Maximum batch GPU session" in blob:
        print(f"attempt {attempt}: GPU slots busy; sleeping {delay}s", flush=True)
        time.sleep(delay)
        delay = min(240, int(delay * 1.3))
        continue
    print("push failed:", blob[-1200:])
    break
else:
    print("timed out waiting for a GPU slot")
