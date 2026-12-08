"""Run a CI task described by ci/trigger/task.json (push-triggered; no workflow_dispatch needed)."""
import json, os, pathlib, subprocess, sys, time, traceback

trig = pathlib.Path("ci/trigger/task.json")
spec = json.loads(trig.read_text()) if trig.exists() else {}
task = os.environ.get("TASK_INPUT") or spec.get("task") or "status"
args = spec.get("args") or {}
for k, v in args.items():
    os.environ[str(k).upper()] = str(v)
print("== arena task:", task, args, flush=True)

SCRIPTS = {"publish": "ci/publish.py", "submit": "ci/submit.py", "fetch": "ci/fetch_entries.py",
           "campaign": "ci/campaign.py", "harvest": "ci/harvest.py", "probe10": "ci/probe10.py", "probe11": "ci/probe11.py", "analyze": "ci/nb_extract.py", "build": "ci/build_notebook.py"}
if task == "status":
    cmd = [sys.executable, "ci/status.py", os.environ.get("WHAT", "all")]
elif task == "build":
    cmd = [sys.executable, "ci/build_notebook.py", "--base", "entries/top_01__ozertuu__gga-agent-0-429/notebook.ipynb",
           "--out", "notebook/gga_submission.ipynb"]
elif task in SCRIPTS:
    cmd = [sys.executable, SCRIPTS[task]]
else:
    cmd = [sys.executable, "-c", "print('unknown task', %r)" % task]

out = ""
try:
    p = subprocess.run(cmd, capture_output=True, text=True, timeout=int(os.environ.get("TASK_TIMEOUT", "9000")))
    out = p.stdout + ("\n--- stderr ---\n" + p.stderr if p.stderr else "")
    rc = p.returncode
except Exception as e:
    out = "ERROR " + repr(e) + "\n" + traceback.format_exc()
    rc = 99
pathlib.Path("ci_logs").mkdir(exist_ok=True)
pathlib.Path(f"ci_logs/task_{task}.txt").write_text(f"== arena task: {task} {args}\nrc={rc}\n\n" + out)
print(out[-10000:])
hist = pathlib.Path("ci_state/task_history.jsonl"); hist.parent.mkdir(exist_ok=True)
with hist.open("a") as f:
    f.write(json.dumps({"utc": time.strftime("%Y-%m-%dT%H:%M:%SZ", time.gmtime()), "task": task,
                        "args": args, "rc": rc}) + "\n")
sys.exit(0)
