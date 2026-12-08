#!/usr/bin/env bash
# Re-enable this branch's workflow and dispatch it in one shot.
set -eu
cd "$(dirname "$0")/.."
REPO=$(git remote get-url origin | sed -E 's#.*github.com[:/]##; s#\.git$##')
ID=$(gh api "repos/$REPO/actions/workflows?per_page=100" --jq '.workflows[] | select(.path|test("s10-gga-pipeline")) | .id')
BR=$(git rev-parse --abbrev-ref HEAD)
echo "workflow $ID on $REPO / $BR"
gh api -X PUT "repos/$REPO/actions/workflows/$ID/enable" >/dev/null
gh api -X POST "repos/$REPO/actions/workflows/$ID/dispatches" -f ref="$BR" >/dev/null
echo "dispatched"
