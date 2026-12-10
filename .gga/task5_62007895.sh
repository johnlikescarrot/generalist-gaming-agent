#!/usr/bin/env bash
set -uo pipefail
O=.gga/out5_62007895; mkdir -p "$O"
C=generalist-gaming-agent; REF=sonnguyen10/gga-v6-startladder
{
  echo "=== v6 status/output ==="
  kaggle kernels status "$REF" 2>&1 | tail -1
  mkdir -p /tmp/ko; kaggle kernels output "$REF" -p /tmp/ko 2>&1 | tail -6; ls /tmp/ko | head
  for v in 1 2 3; do
    echo "--- submit v$v"
    kaggle competitions submit -c "$C" -f submission.parquet -k "$REF" -v $v -m "v6-startladder: entry04 v34 + blind start ladder (v$v)" 2>&1 | tail -4
  done
  echo "=== submissions ==="
  kaggle competitions submissions -c "$C" --format csv 2>&1 | head -8
  kaggle competitions submission-limits -c "$C" 2>&1
  echo "=== done $(date -u +%FT%TZ) ==="
} | tee "$O/result.txt"
