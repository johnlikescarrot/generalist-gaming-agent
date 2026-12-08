#!/usr/bin/env bash
# Run a long command while publishing progress to the branch every few minutes.
#   bash scripts/long_run.sh "<command>"
set -u
CMD="${1:?command required}"
INTERVAL="${INTERVAL:-180}"
mkdir -p artifacts
LOG="artifacts/${REQ_ID:-long}.log"
echo "== long_run start $(date -u +%H:%M:%S): $CMD ==" | tee -a "$LOG"
( bash -c "$CMD" 2>&1 | tee -a "$LOG"; echo "EXIT=$?" >> "$LOG" ) &
CHILD=$!
while kill -0 "$CHILD" 2>/dev/null; do
  sleep "$INTERVAL"
  kill -0 "$CHILD" 2>/dev/null || break
  echo "== heartbeat $(date -u +%H:%M:%S) ==" >> "$LOG"
  bash scripts/gga_publish.sh >/dev/null 2>&1 || true
done
wait "$CHILD"
bash scripts/gga_publish.sh || true
