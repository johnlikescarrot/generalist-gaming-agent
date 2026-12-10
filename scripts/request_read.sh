#!/usr/bin/env bash
# Queue a read-only ops task with a plain git push.
#   scripts/request_read.sh <state|versions|status|score|probe> [slug] [wait_min]
set -euo pipefail
task="${1:?task required}"; slug="${2:-gga-agent}"; wait="${3:-10}"
branch=$(git rev-parse --abbrev-ref HEAD)
python3 - "$task" "$slug" "$wait" <<'PY'
import json, sys, time, pathlib
task, slug, wait = sys.argv[1:4]
pathlib.Path('ops').mkdir(exist_ok=True)
pathlib.Path('ops/request_read.json').write_text(json.dumps({
    "task": task, "slug": slug, "wait_min": int(wait),
    "queued_at": time.strftime('%Y-%m-%dT%H:%M:%SZ', time.gmtime())}, indent=2) + "\n")
pathlib.Path('ops/trigger_read').write_text(time.strftime('%Y-%m-%dT%H:%M:%SZ', time.gmtime()) + "\n")
PY
git add ops/request_read.json ops/trigger_read
git -c user.name=agent -c user.email=agent@users.noreply.github.com commit -q -m "ops(read): request $task ($slug)" || { echo "nothing to queue"; exit 0; }
for i in 1 2 3; do
  if git push -q origin "HEAD:$branch"; then break; fi
  sleep 4; git pull -q --rebase origin "$branch" || true
done
echo "queued read:$task on $branch"
