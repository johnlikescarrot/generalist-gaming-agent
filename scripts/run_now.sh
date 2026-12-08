#!/usr/bin/env bash
# Commit changes, push, then explicitly dispatch the a65 workflow.
set -u
MSG="${1:-update}"
git add -A
git commit -q -m "$MSG" || echo "no changes"
git fetch -q origin
for i in 1 2 3; do
  git push -q origin HEAD 2>/tmp/p.err && { echo "PUSH OK"; break; }
  git fetch -q origin
  git rebase -q "origin/$(git rev-parse --abbrev-ref HEAD)" 2>/dev/null || git rebase --abort
  sleep 2
done
BR=$(git rev-parse --abbrev-ref HEAD)
for i in 1 2 3 4 5; do
  if gh api -X POST "repos/johnlikescarrot/generalist-gaming-agent/actions/workflows/a65-research.yml/dispatches" \
      -f ref="$BR" 2>/tmp/d.err; then echo "DISPATCH OK"; exit 0; fi
  echo "dispatch attempt $i failed: $(head -c 200 /tmp/d.err)"; sleep 6
done
echo "DISPATCH FAILED"
