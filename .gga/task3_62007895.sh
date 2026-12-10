#!/usr/bin/env bash
# push v6 again to learn the version number, wait for that run, submit that exact version
set -uo pipefail
mkdir -p .gga/out3_62007895
O=.gga/out3_62007895
C=generalist-gaming-agent
REF=sonnguyen10/gga-v6-startladder
{
  echo "=== push ==="
  for i in $(seq 1 10); do
    out=$(kaggle kernels push -p submissions/v6-startladder 2>&1); rc=$?
    echo "attempt $i rc=$rc: $(echo "$out" | tail -2)"
    if echo "$out" | grep -qi "Maximum batch GPU session"; then sleep 120; continue; fi
    echo "$out" > "$O/push.txt"
    [ $rc -eq 0 ] && break
    sleep 60
  done
  cat "$O/push.txt" 2>/dev/null | tail -5
  VER=$(grep -o "version [0-9]*" "$O/push.txt" 2>/dev/null | tail -1 | grep -o "[0-9]*")
  echo "VER=${VER:-none}"

  echo "=== wait ==="
  for i in $(seq 1 40); do
    s=$(kaggle kernels status "$REF" 2>&1 | tail -1); echo "$(date -u +%T) $s"
    case "$s" in
      *COMPLETE*) break ;;
      *ERROR*|*CANCEL*) echo "run failed"; break ;;
    esac
    sleep 60
  done

  echo "=== submit ==="
  if [ -n "${VER:-}" ]; then
    kaggle competitions submit -c "$C" -f submission.parquet -k "$REF" -v "$VER" \
      -m "v6-startladder: entry04 v34 + blind start ladder" 2>&1 | tail -5
  fi
  echo "=== submissions ==="
  kaggle competitions submissions -c "$C" --format csv 2>&1 | head -8
  kaggle competitions submission-limits -c "$C" 2>&1
  echo "=== done $(date -u +%FT%TZ) ==="
} | tee "$O/push_submit.txt"
