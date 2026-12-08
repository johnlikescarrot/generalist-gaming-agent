#!/usr/bin/env bash
# Runs a pipeline task with full output captured into .ci/run.log so the
# sandbox (which cannot read Actions logs) can diagnose failures from git.
set -uo pipefail
BRANCH="${RESULT_BRANCH:-submit}"
LOG=".ci/run.log"
mkdir -p .ci reports
: > "$LOG"
exec > >(tee -a "$LOG") 2>&1
echo "== task at $(date -u +%FT%TZ) =="
python3 - <<'PY'
import json, os, pathlib
spec = {}
p = pathlib.Path(".ci/task.json")
if p.exists():
    spec = json.loads(p.read_text() or "{}")
if os.environ.get("INPUT_TASK"):
    spec["task"] = os.environ["INPUT_TASK"]
spec.setdefault("task", "doctor")
pathlib.Path(".ci/task.sh").write_text(spec["task"])
print("SPEC", json.dumps(spec))
PY
TASK=$(cat .ci/task.sh)
# pass simple scalar fields of the task spec through as env vars (SUBMIT, etc.)
python3 - <<'PY2'
import json, os, pathlib, re
spec = json.loads(pathlib.Path(".ci/task.json").read_text() or "{}")
with open(".ci/env.sh", "w") as f:
    for k, v in spec.items():
        if re.fullmatch(r"[A-Z][A-Z0-9_]{1,30}", k) and isinstance(v, (str, int, float, bool)):
            f.write(f'export {k}="{v}"\n')
PY2
[ -f .ci/env.sh ] && . .ci/env.sh
echo "running task: $TASK"
case "$TASK" in
  download) python3 ops/download.py ;;
  probe)    python3 ops/probe.py ;;
  submit)   python3 ops/kaggle_publish.py push && python3 ops/kaggle_publish.py submit ;;
  push)     python3 ops/kaggle_publish.py push ;;
  kstatus)  python3 ops/kaggle_publish.py status ;;
  build)    python3 ops/build.py ;;
  doctor)   python3 ops/doctor.py ;;
  whoami)   python3 ops/whoami.py ;;
  analyze)  python3 ops/analyze.py ;;
  models)   python3 ops/models.py ;;
  modelinfo) python3 ops/modelinfo.py ;;
  smoke)    python3 ops/smokecheck.py ;;
  *) echo "unknown task $TASK"; exit 1 ;;
esac
rc=$?
echo "== task finished rc=$rc at $(date -u +%FT%TZ) =="
echo "$rc" > .ci/rc
du -sh entries reports competition_data submissions analysis 2>/dev/null || true
exit 0
