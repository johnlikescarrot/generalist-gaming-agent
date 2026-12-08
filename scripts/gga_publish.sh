#!/usr/bin/env bash
# Publish GGA job outputs back to the run's branch. Never fatal. Logged.
set -u
LOG="artifacts/${REQ_ID:-unknown}.publish.log"
mkdir -p artifacts
exec > >(tee -a "$LOG") 2>&1
echo "== publish start $(date -u +%H:%M:%S) =="
git config user.name "gga-bot"
git config user.email "gga-bot@users.noreply.github.com"
mkdir -p jobs/results
printf '{"id":"%s","mode":"%s","args":"%s","script":"%s","run_id":"%s","status":"%s"}\n' \
  "${REQ_ID:-}" "${MODE:-}" "${ARGS:-}" "${SCRIPT:-}" "${GITHUB_RUN_ID:-}" "${JOB_FAILED:-ok}" \
  > "jobs/results/${REQ_ID:-unknown}.json"

# Stage output dirs one at a time (git add aborts if any pathspec is missing).
for p in out entries entries_top research reports top10 submissions competition artifacts notebooks build; do
  [ -e "$p" ] || continue
  # skip files larger than 20 MB (GitHub rejects >100 MB, and previews get slow)
  find "$p" -type f -size +20M -print -delete 2>/dev/null | sed 's/^/pruned big file: /'
  git add -fA "$p" 2>&1 | tail -3
done
git add -A jobs 2>&1 | tail -2
[ -n "${REQ_FILE:-}" ] && [ -f "${REQ_FILE:-}" ] && git rm -q -f "$REQ_FILE" 2>/dev/null
echo "staged files: $(git diff --cached --name-only | wc -l)"
git diff --cached --stat | tail -3
if git diff --cached --quiet; then echo "nothing to publish"; exit 0; fi
git commit -q -m "chore(gga): ${MODE:-job} results [${REQ_ID:-unknown}] [skip ci]" || true
for i in 1 2 3 4; do
  git pull --rebase --autostash -q origin "${GITHUB_REF_NAME}" 2>&1 | tail -2 || true
  if git push -q origin "HEAD:${GITHUB_REF_NAME}" 2>&1 | tail -5; then echo "pushed on attempt $i"; exit 0; fi
  sleep 8
done
echo "::warning::could not push results"
