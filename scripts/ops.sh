#!/usr/bin/env bash
# Commit+push a change and wait for the ops workflow, then pull its logs.
# Usage: scripts/ops.sh "commit message" [max_wait_seconds]
set -euo pipefail
msg="${1:-ops update}"
max="${2:-240}"
date -u +"%Y-%m-%dT%H:%M:%SZ" > .gga/trigger
git add -A
git commit -q -m "$msg" || echo "nothing to commit"
for i in 1 2 3; do
  git pull --rebase -q origin arena/e00e0092-generalist-gaming-agent 2>/dev/null || true
  if git push -q origin HEAD:arena/e00e0092-generalist-gaming-agent 2>&1; then break; fi
  sleep 3
done
sha=$(git rev-parse --short HEAD)
echo "pushed $sha"
start=$(date +%s)
while :; do
  line=$(gh run list --workflow=kaggle.yml --limit 5 --json databaseId,status,conclusion,headSha \
         | python3 -c "
import json,sys
runs=json.load(sys.stdin)
for r in runs:
    if r['headSha'].startswith('$sha'):
        print(r['databaseId'], r['status'], r['conclusion']); break
")
  status=$(echo "$line" | awk '{print $2}')
  if [ "$status" = "completed" ] || [ -z "$line" ]; then
    if [ -z "$line" ] && [ $(( $(date +%s) - start )) -lt 60 ]; then sleep 10; continue; fi
    break
  fi
  [ $(( $(date +%s) - start )) -gt "$max" ] && { echo "timeout waiting"; break; }
  sleep 15
done
echo "run: $line"
git pull --rebase -q origin arena/e00e0092-generalist-gaming-agent 2>/dev/null || true
echo "=== .gga/logs ==="
for f in .gga/logs/*; do echo "--- $f ---"; tail -25 "$f"; done
