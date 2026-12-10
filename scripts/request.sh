#!/usr/bin/env bash
# Queue an ops task with a plain git push (no GitHub API needed).
#   scripts/request.sh <task> [notebook] [slug] [message] [wait_min]
set -euo pipefail
task="${1:?task required}"; nb="${2:-}"; slug="${3:-gga-agent}"; msg="${4:-gga agent}"; wait="${5:-90}"
branch=$(git rev-parse --abbrev-ref HEAD)
python3 - "$task" "$nb" "$slug" "$msg" "$wait" <<'PY'
import json, sys, time, pathlib
task, nb, slug, msg, wait = sys.argv[1:6]
pathlib.Path('ops').mkdir(exist_ok=True)
pathlib.Path('ops/request.json').write_text(json.dumps({
    "task": task, "notebook": nb, "slug": slug, "message": msg,
    "wait_min": int(wait), "queued_at": time.strftime('%Y-%m-%dT%H:%M:%SZ', time.gmtime()),
}, indent=2) + "\n")
pathlib.Path('ops/trigger').write_text(time.strftime('%Y-%m-%dT%H:%M:%SZ', time.gmtime()) + "\n")
PY
git add ops/request.json ops/trigger
git -c user.name=agent -c user.email=agent@users.noreply.github.com commit -q -m "ops: request $task ($slug)" || { echo "nothing to queue"; exit 0; }
for i in 1 2 3; do
  if git push -q origin "HEAD:$branch"; then break; fi
  sleep 4; git pull -q --rebase origin "$branch" || true
done
echo "queued $task on $branch"
