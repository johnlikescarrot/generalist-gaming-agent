#!/usr/bin/env bash
# Retry-safe push of HEAD to this session's branch. Works from a detached HEAD (Actions checkout).
set -u
B=arena/bb024b4e-generalist-gaming-agent
git config user.name >/dev/null 2>&1 || git config user.name "ci-bot"
git config user.email >/dev/null 2>&1 || git config user.email "ci-bot@users.noreply.github.com"
for i in 1 2 3 4 5 6; do
  if git push -q origin "HEAD:$B"; then echo PUSH_OK; exit 0; fi
  git fetch -q origin "$B" 2>/dev/null || true
  if git rev-parse -q --verify FETCH_HEAD >/dev/null; then
    if ! git merge-base --is-ancestor FETCH_HEAD HEAD 2>/dev/null; then
      git rebase --autostash FETCH_HEAD >/dev/null 2>&1 || { git rebase --abort >/dev/null 2>&1; }
    fi
  fi
  sleep 3
done
echo PUSH_FAILED; exit 1
