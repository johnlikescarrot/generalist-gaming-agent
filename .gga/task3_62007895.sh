#!/usr/bin/env bash
set -uo pipefail
mkdir -p .gga/out3_62007895
O=.gga/out3_62007895
C=generalist-gaming-agent
{
  echo "=== submissions ==="
  kaggle competitions submissions -c "$C" --format csv 2>&1 | head -12
  echo "=== limits ==="
  kaggle competitions submission-limits -c "$C" 2>&1
  echo "=== v6-startladder ==="
  kaggle kernels status sonnguyen10/gga-v6-startladder 2>&1 | tail -2
  echo "=== v5-genbase ==="
  kaggle kernels status sonnguyen10/gga-v5-genbase 2>&1 | tail -2
  echo "=== done $(date -u +%FT%TZ) ==="
} | tee "$O/status.txt"
