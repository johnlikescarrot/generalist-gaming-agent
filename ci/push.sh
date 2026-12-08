#!/usr/bin/env bash
# retry-safe push for this branch (CI may push logs concurrently)
set -u
B=arena/bb024b4e-generalist-gaming-agent
for i in 1 2 3 4 5; do
  git fetch -q origin "$B" || true
  if git push -q origin "HEAD:$B"; then echo PUSH_OK; exit 0; fi
  git pull -q --rebase --autostash origin "$B" || { git rebase --abort 2>/dev/null; sleep 2; }
  sleep 2
done
echo PUSH_FAILED; exit 1
