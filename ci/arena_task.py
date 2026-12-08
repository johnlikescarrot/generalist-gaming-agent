"""Run a task described by ci/trigger/task.json (push-triggered runner; no workflow_dispatch needed)."""
import json, os, pathlib, subprocess, sys, time

trig = pathlib.Path("ci/trigger/task.json")
spec = json.loads(trig.read_text()) if trig.exists() else {}
task = os.environ.get("TASK_INPUT") or spec.get("task") or "status"
args = spec.get("args") or {}
for k, v in args.items():
    os.environ[k.upper()] = str(v)
print("== arena task:", task, args, flush=True)
scr = {"publish": "ci/publish.py", "status": "ci/status.py", "submit": "ci/submit.py",
       "fetch": "ci/fetch_entries.py", "harvest": "ci/harvest.py", "analyze": "ci/nb_extract.py",
       "build": "ci/build_notebook.py", "selftest": "ci/kg_selftest.py"}.get(task)
if task == "status":
    args_cmd = [sys.executable, "ci/status.py", os.environ.get("WHAT", "all")]
elif task == "build":
    args_cmd = [sys.executable, "ci/build_notebook.py"] + sys.argv[1:]
else:
    args_cmd = [sys.executable, scr or "ci/status.py"]
pathlib.Path("ci_logs").mkdir(exist_ok=True)
p = subprocess.run(args_cmd, capture_output=True, text=True)
out = p.stdout + ("\n--- stderr ---\n" + p.stderr if p.stderr else "")
pathlib.Path(f"ci_logs/task_{task}.txt").write_text(out)
print(out[-8000:])
hist = pathlib.Path("ci_state/task_history.jsonl")
hist.parent.mkdir(exist_ok=True)
with hist.open("a") as f:
    f.write(json.dumps({"utc": time.strftime("%Y-%m-%dT%H:%M:%SZ", time.gmtime()), "task": task,
                        "args": args, "rc": p.returncode}) + "\n")
sys.exit(0)
