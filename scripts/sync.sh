#!/usr/bin/env bash
# Rebase the local branch onto the remote (GitHub Actions commits reports back)
# and push. Safe to re-run; never switches branches.
set -u
branch="$(git rev-parse --abbrev-ref HEAD)"
msg="${1:-sync}"
git add -A
git -c user.email=arena@users.noreply.github.com -c user.name=arena commit -q -m "$msg" || true
for i in 1 2 3 4 5; do
  git pull -q --rebase --autostash origin "$branch" || { sleep 4; continue; }
  if git push -q origin HEAD:"$branch"; then echo "pushed $(git rev-parse --short HEAD)"; exit 0; fi
  sleep 4
done
echo "push failed"; exit 1
