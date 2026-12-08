#!/usr/bin/env bash
# Runs a pipeline task with full output captured into .ci/run.log so the
# sandbox (which cannot read Actions logs) can diagnose failures from git.
set -uo pipefail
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
echo "running task: $TASK"
case "$TASK" in
  download) python3 ops/download.py ;;
  probe)    python3 ops/probe.py ;;
  submit)   python3 ops/submit.py ;;
  build)    python3 ops/build.py ;;
  doctor)   python3 ops/doctor.py ;;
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
