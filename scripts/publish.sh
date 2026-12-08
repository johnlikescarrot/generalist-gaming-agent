#!/usr/bin/env bash
# Append-only publish: only ADDS new files under reports_rt/<run_id>/, then pushes
# to the same branch with reset+recommit retries (no rebase, no conflicts).
set -u
REPO="${GITHUB_REPOSITORY:-johnlikescarrot/generalist-gaming-agent}"
BRANCH="${GITHUB_REF_NAME:-main}"
TOKEN="${GH_TOKEN:-${GITHUB_TOKEN:-}}"
SRC="$(cd "$(dirname "$0")/.." && pwd)"
cd "$SRC" || exit 1

NEW="reports_rt/${GGA_RUN_ID:-local}"
mkdir -p "$NEW/harvest"
cp -r reports/. "$NEW"/ 2>/dev/null
cp -r harvest/. "$NEW"/harvest/ 2>/dev/null
MSG="rt:${GGA_RUN_ID:-local} $(cat pipeline/task.txt 2>/dev/null) [skip ci]"

git config user.name "gga-bot"
git config user.email "gga-bot@users.noreply.github.com"
git add -A "$NEW" 2>/dev/null
if git diff --cached --quiet; then echo "nothing to publish"; exit 0; fi
git commit -q -m "$MSG"

[ -z "$TOKEN" ] && { echo "no token"; exit 0; }
URL="https://x-access-token:${TOKEN}@github.com/${REPO}.git"
for i in 1 2 3 4 5; do
  if git push "$URL" "HEAD:${BRANCH}" 2>/tmp/p.err; then echo "PUSH OK ($i)"; exit 0; fi
  tail -3 /tmp/p.err | sed 's/ghs_[A-Za-z0-9_]*/REDACTED/g'
  git fetch -q "$URL" "$BRANCH" 2>/dev/null || { sleep 4; continue; }
  git checkout -q -B pub FETCH_HEAD 2>/dev/null
  cp -r "$NEW" . 2>/dev/null
  git add -A "$NEW"
  git commit -q -m "$MSG" 2>/dev/null
  sleep 4
done
echo "PUSH FAILED"
