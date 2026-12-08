#!/usr/bin/env bash
# Usage: ops/trigger.sh "<cmd line 1>" "<cmd line 2>" ...
# Writes .ci/cmds (with a unique stamp so the push event always fires) and pushes.
set -eu
cd "$(dirname "$0")/.."
BR=$(git rev-parse --abbrev-ref HEAD)
{
  echo "# run $(date -u +%Y%m%dT%H%M%S%N)"
  for c in "$@"; do echo "$c"; done
} > .ci/cmds
git add -A
git -c user.name=gga -c user.email=gga@users.noreply.github.com commit -q -m "ci: run $(date -u +%H:%M:%S) ${1:0:60}" || true
git push -q origin "HEAD:$BR"
echo "triggered on $BR"
