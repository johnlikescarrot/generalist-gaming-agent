#!/usr/bin/env bash
# Op: push our candidate kernel, wait for the run, then submit that exact version.
set -uo pipefail
mkdir -p .gga/out
C=generalist-gaming-agent
REF=sonnguyen10/gga-v6-startladder
DIR=submissions/v6-startladder

echo "=== push --help ==="
kaggle kernels push --help 2>&1 | head -20 | tee .gga/out/help_push.txt

echo "=== push ==="
PUSHED=0
for i in $(seq 1 12); do
  out=$(kaggle kernels push -p "$DIR" 2>&1); rc=$?
  echo "attempt $i rc=$rc: $(echo "$out" | tail -3)"
  if echo "$out" | grep -qi "Maximum batch GPU session"; then
    echo "no GPU slot; sleeping 120s"; sleep 120; continue
  fi
  if [ $rc -eq 0 ] && ! echo "$out" | grep -qi "error"; then PUSHED=1; echo "$out" > .gga/out/push.txt; break; fi
  echo "$out" > .gga/out/push_fail.txt; sleep 60
done
echo "PUSHED=$PUSHED"
[ "$PUSHED" = "1" ] || { echo "push failed"; exit 0; }
grep -o "version [0-9]*" .gga/out/push.txt | tail -1 || true

echo "=== wait for the run ==="
STATUS=""
for i in $(seq 1 60); do
  STATUS=$(kaggle kernels status "$REF" 2>&1 | tail -1)
  echo "$(date -u +%T) $STATUS"
  case "$STATUS" in
    *COMPLETE*) break ;;
    *ERROR*|*CANCEL*) echo "run did not complete"; break ;;
  esac
  sleep 60
done
echo "$STATUS" > .gga/out/status.txt

echo "=== submit ==="
VER=$(python3 - <<'PY'
import re
try: t=open('.gga/out/push.txt').read()
except Exception: t=''
m=re.findall(r'version (\d+)', t)
print(m[-1] if m else '')
PY
)
echo "VER=$VER"
if [ -n "${VER:-}" ]; then
  kaggle competitions submit -c "$C" -k "$REF" -v "$VER" \
    -m "v6-startladder: entry04 v34 + blind start ladder (aim > 0.588)" 2>&1 | tail -4 | tee .gga/out/submit.txt
fi

echo "=== state ==="
kaggle competitions submissions -c "$C" --format csv 2>&1 | head -8 | tee .gga/out/submissions_after.txt
kaggle competitions submission-limits -c "$C" 2>&1 | tee .gga/out/limits_after.txt
echo "=== done $(date -u +%FT%TZ) ==="
