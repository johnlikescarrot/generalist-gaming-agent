#!/usr/bin/env bash
# Sync local working branch with the bot-updated remote branch, then push.
set -u
git add -A
git commit -q -m "$1" || echo "no local changes"
git fetch -q origin
for i in 1 2 3; do
  if git push -q origin HEAD 2>/tmp/p.err; then echo "PUSH OK"; exit 0; fi
  git fetch -q origin
  git rebase -q "origin/$(git rev-parse --abbrev-ref HEAD)" 2>/tmp/r.err || { echo "rebase fail"; tail -3 /tmp/r.err; git rebase --abort; }
  sleep 2
done
echo "PUSH FAILED"; tail -5 /tmp/p.err; exit 1
