#!/usr/bin/env bash
# Executes each line of .ci/cmds sequentially, appending all output to artifacts/run.log.
set -u
mkdir -p artifacts reports
LOG=artifacts/run.log
: > "$LOG"
if [ ! -f .ci/cmds ]; then echo "no .ci/cmds" >> "$LOG"; exit 0; fi
while IFS= read -r line; do
  [ -z "$line" ] && continue
  case "$line" in \#*) echo "SKIP $line" >> "$LOG"; continue;; esac
  echo "=== RUN $line" >> "$LOG"
  set +e
  case "$line" in
    python*|ops/*.py*) CMD="python3 -u $line";;
    *) CMD="$line";;
  esac
  eval "$CMD" >> "$LOG" 2>&1
  echo "=== EXIT=$? for: $line" >> "$LOG"
  set -e
done < .ci/cmds
tail -c 24000 "$LOG"
