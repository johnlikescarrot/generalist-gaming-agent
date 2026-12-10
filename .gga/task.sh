#!/usr/bin/env bash
# Op: probe — who am I, what are my submissions, what are my kernels, leaderboard.
set -uo pipefail
mkdir -p .gga/out
C=generalist-gaming-agent

echo "=== 1. submissions ==="
kaggle competitions submissions -c "$C" --csv | tee .gga/out/submissions.csv

echo "=== 2. leaderboard ==="
kaggle competitions leaderboard -c "$C" --csv --show 2>&1 | head -40 | tee .gga/out/leaderboard.csv

echo "=== 3. my kernels ==="
kaggle kernels list --mine -p 1 --page-size 100 --csv 2>&1 | tee .gga/out/kernels_mine.csv

echo "=== 4. kernels status (recent) ==="
for k in $(kaggle kernels list --mine -p 1 --page-size 20 --csv 2>/dev/null | tail -n +2 | cut -d, -f1,2 | tr ',' '/' | head -20); do
  s=$(kaggle kernels status "$k" 2>&1 | tail -1)
  echo "$k :: $s"
done | tee .gga/out/kernel_status.txt

echo "=== 5. competition files ==="
kaggle competitions files -c "$C" --csv 2>&1 | head -20 | tee .gga/out/comp_files.csv

echo "=== done ==="
echo "=== 6. quota / limits ==="
kaggle competitions limits -c "$C" 2>&1 | head -20 | tee .gga/out/limits.txt || true
date -u +%FT%TZ | tee .gga/out/finished_at.txt
