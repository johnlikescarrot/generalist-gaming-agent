#!/usr/bin/env bash
set -uo pipefail
mkdir -p .gga/out3_62007895
O=.gga/out3_62007895
C=generalist-gaming-agent
{
  echo "=== submit v6 v1 with -f submission.parquet ==="
  kaggle competitions submit -c "$C" -f submission.parquet -k sonnguyen10/gga-v6-startladder -v 1 \
    -m "v6-startladder: entry04 v34 + blind start ladder" 2>&1 | tail -6
  echo "=== submissions after ==="
  kaggle competitions submissions -c "$C" --format csv 2>&1 | head -8
  echo "=== limits ==="
  kaggle competitions submission-limits -c "$C" 2>&1
  echo "=== done $(date -u +%FT%TZ) ==="
} | tee "$O/submit2.txt"
