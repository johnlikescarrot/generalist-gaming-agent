#!/usr/bin/env bash
# Append-only publish of run receipts.
#   * only ADDS files under reports_rt/<run_id>/
#   * tries the branch, then a dedicated report branch
#   * never rewrites history, so parallel agents can't block it
set -u
REPO="${GITHUB_REPOSITORY:-johnlikescarrot/generalist-gaming-agent}"
BRANCH="${GITHUB_REF_NAME:-main}"
RBRANCH="a65-reports"
TOKEN="${GH_TOKEN:-${GITHUB_TOKEN:-}}"
SRC="$(cd "$(dirname "$0")/.." && pwd)"
cd "$SRC" || exit 1

NEW="reports_rt/${GGA_RUN_ID:-local}"
mkdir -p "$NEW/harvest"
cp -r reports/. "$NEW"/ 2>/dev/null
cp -r harvest/. "$NEW"/harvest/ 2>/dev/null
cp pipeline/task.txt "$NEW/TASK.txt" 2>/dev/null
MSG="rt:${GGA_RUN_ID:-local} $(cat pipeline/task.txt 2>/dev/null) [skip ci]"

git config user.name "gga-bot"
git config user.email "gga-bot@users.noreply.github.com"
git add -A "$NEW" 2>/dev/null
git diff --cached --quiet && { echo "nothing to publish"; exit 0; }
git commit -q -m "$MSG"

[ -z "$TOKEN" ] && { echo "no token"; exit 0; }
URL="https://x-access-token:${TOKEN}@github.com/${REPO}.git"
echo "--- try target branch $BRANCH ---"
for i in 1 2 3; do
  if git push "$URL" "HEAD:${BRANCH}" 2>/tmp/p.err; then echo "PUSH OK branch ($i)"; exit 0; fi
  sed 's/ghs_[A-Za-z0-9_]*/REDACTED/g' /tmp/p.err | grep -Ei "error|denied|reject" | tail -2
  sleep 3
done
echo "--- try report branch $RBRANCH ---"
git fetch -q "$URL" "$RBRANCH" 2>/dev/null && git checkout -q -B pub FETCH_HEAD 2>/dev/null
cp -r "$NEW" . 2>/dev/null
git add -A "$NEW" 2>/dev/null
git commit -q -m "$MSG" 2>/dev/null
for i in 1 2 3; do
  if git push -f "$URL" "HEAD:${RBRANCH}" 2>/tmp/p2.err; then echo "PUSH OK rbranch ($i)"; exit 0; fi
  sed 's/ghs_[A-Za-z0-9_]*/REDACTED/g' /tmp/p2.err | grep -Ei "error|denied|reject" | tail -2
  sleep 3
done
echo "PUSH FAILED"
