#!/usr/bin/env bash
# Publish GGA job outputs back to the run's branch. Never fatal.
set -u
git config user.name "gga-bot"
git config user.email "gga-bot@users.noreply.github.com"
mkdir -p jobs/results
printf '{"id":"%s","mode":"%s","args":"%s","script":"%s","run_id":"%s","status":"%s"}\n' \
  "${REQ_ID:-}" "${MODE:-}" "${ARGS:-}" "${SCRIPT:-}" "${GITHUB_RUN_ID:-}" "${JOB_FAILED:-ok}" \
  > "jobs/results/${REQ_ID:-unknown}.json"
for p in out entries research reports top10 submissions artifacts notebooks; do
  [ -e "$p" ] && git add -fA "$p" 2>/dev/null
done
git add -A jobs 2>/dev/null || true
if [ -n "${REQ_FILE:-}" ] && [ -f "${REQ_FILE:-}" ]; then git rm -q -f "$REQ_FILE" || true; fi
if git diff --cached --quiet; then echo "nothing to publish"; exit 0; fi
git commit -q -m "chore(gga): ${MODE:-job} results [${REQ_ID:-unknown}] [skip ci]" || true
for _ in 1 2 3 4; do
  git pull --rebase --autostash -q origin "${GITHUB_REF_NAME}" || true
  if git push -q origin "HEAD:${GITHUB_REF_NAME}"; then echo pushed; exit 0; fi
  sleep 5
done
echo "::warning::could not push results"
