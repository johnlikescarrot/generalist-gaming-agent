#!/usr/bin/env bash
# Op (this session): report kernel state; push/submit if needed.
set -uo pipefail
mkdir -p .gga/out_62007895
C=generalist-gaming-agent
REF=sonnguyen10/gga-v6-startladder

echo "=== my submissions ==="
kaggle competitions submissions -c "$C" --format csv 2>&1 | head -10 | tee .gga/out_62007895/submissions.csv
kaggle competitions submission-limits -c "$C" 2>&1 | tee .gga/out_62007895/limits.txt

echo "=== v6 kernel status ==="
kaggle kernels status "$REF" 2>&1 | tail -2 | tee .gga/out_62007895/v6_status.txt

echo "=== my kernels (recent) ==="
kaggle kernels list --mine --page-size 20 --format csv 2>&1 | head -25 | tee .gga/out_62007895/my_kernels.csv

echo "=== done $(date -u +%FT%TZ) ==="
