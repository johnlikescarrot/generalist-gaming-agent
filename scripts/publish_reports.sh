#!/usr/bin/env bash
# Publish reports/harvest/runs to a dedicated report branch so the working
# branch is never polluted by CI commits (avoids rebase conflicts).
set -u
BRANCH="reports/a65"
REPO="${GITHUB_REPOSITORY:-johnlikescarrot/generalist-gaming-agent}"
TOKEN="${GH_TOKEN:-${GITHUB_TOKEN:-}}"
WORK=/tmp/repopush
rm -rf "$WORK"; mkdir -p "$WORK"
cd "$WORK"
git init -q .
git checkout -qb "$BRANCH"
for d in reports harvest runs out artifacts; do
  if [ -d "/home/runner/work/${REPO##*/}/${REPO##*/}/$d" ]; then :; fi
done
SRC="$(dirname "$0")/.."
SRC="$(cd "$SRC" && pwd)"
for d in reports harvest runs out artifacts submissions; do
  if [ -d "$SRC/$d" ]; then cp -r "$SRC/$d" "$WORK/" 2>/dev/null; fi
done
cp "$SRC/pipeline/task.txt" "$WORK/TASK_LAST.txt" 2>/dev/null
git config user.name "gga-bot"
git config user.email "gga-bot@users.noreply.github.com"
git add -A
git commit -q -m "reports: run ${GGA_RUN_ID:-local} task $(cat "$SRC/pipeline/task.txt" 2>/dev/null)" || echo "nothing to commit"
if [ -n "$TOKEN" ]; then
  git push -f "https://x-access-token:${TOKEN}@github.com/${REPO}.git" "HEAD:${BRANCH}" 2>&1 | sed 's/ghs_[A-Za-z0-9_]*/REDACTED/g' | tail -5
else
  echo "no token; skip push"
fi
