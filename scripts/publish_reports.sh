#!/usr/bin/env bash
# Commit the outputs of a pipeline run back to the working branch.
# Only bot-owned directories (reports/, harvest/, out/, submissions/) are written,
# so rebasing against human commits never conflicts.
set -u
REPO="${GITHUB_REPOSITORY:-johnlikescarrot/generalist-gaming-agent}"
BRANCH="${GITHUB_REF_NAME:-main}"
TOKEN="${GH_TOKEN:-${GITHUB_TOKEN:-}}"
SRC="$(cd "$(dirname "$0")/.." && pwd)"
cd "$SRC" || exit 1

git config user.name "gga-bot"
git config user.email "gga-bot@users.noreply.github.com"

git add -A reports harvest out submissions 2>/dev/null
if git diff --cached --quiet; then
  echo "nothing staged"
  exit 0
fi
git commit -q -m "run ${GGA_RUN_ID:-local}: $(cat pipeline/task.txt 2>/dev/null) [skip ci]"

if [ -z "$TOKEN" ]; then echo "no token"; exit 0; fi
URL="https://x-access-token:${TOKEN}@github.com/${REPO}.git"
for i in 1 2 3; do
  if git push "$URL" "HEAD:${BRANCH}" 2>/tmp/push.err; then
    echo "PUSH OK (attempt $i)"
    exit 0
  fi
  echo "push attempt $i failed:"; sed 's/ghs_[A-Za-z0-9_]*/REDACTED/g' /tmp/push.err | tail -4
  git fetch -q "$URL" "$BRANCH" 2>/dev/null
  git rebase -q "FETCH_HEAD" 2>/tmp/rebase.err || { echo "rebase failed"; tail -4 /tmp/rebase.err; git rebase --abort; sleep 3; continue; }
  sleep 3
done
echo "PUSH FAILED after retries"
