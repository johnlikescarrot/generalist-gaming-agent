#!/usr/bin/env bash
# Fire a CI task by committing a trigger file (works even when workflow_dispatch is broken).
# usage: ci/do.sh <task> [json-args] [wait_seconds]
set -u
T=$1; A=${2:-{\}}; W=${3:-0}
python3 - "$T" "$A" <<'PY'
import json,sys,pathlib
t,a=sys.argv[1],json.loads(sys.argv[2])
pathlib.Path("ci/trigger").mkdir(exist_ok=True)
json.dump({"task":t,"args":a,"utc":__import__("time").strftime("%Y-%m-%dT%H:%M:%SZ",__import__("time").gmtime())},
          open("ci/trigger/task.json","w"),indent=1)
print(open("ci/trigger/task.json").read())
PY
git add ci/trigger/task.json && git commit -q -m "ci: trigger $T" && ./ci/push.sh
if [ "$W" -gt 0 ]; then
  for i in $(seq 1 $((W/20))); do sleep 20
    if git fetch -q origin && git show origin/arena/bb024b4e-generalist-gaming-agent:ci_logs/task_$T.txt 2>/dev/null | grep -q "== arena task"; then break; fi
  done
fi
