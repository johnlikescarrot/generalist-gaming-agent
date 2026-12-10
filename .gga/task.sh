#!/usr/bin/env bash
# Op: full state probe — submissions/scores, leaderboard, quota, kernels.
set -uo pipefail
mkdir -p .gga/out
C=generalist-gaming-agent

echo "=== 1. submissions (scores!) ==="
kaggle competitions submissions -c "$C" --csv 2>&1 | tee .gga/out/submissions_f314110f.csv

echo "=== 2. leaderboard ==="
kaggle competitions leaderboard -c "$C" --csv --show 2>&1 | head -40 | tee .gga/out/leaderboard_f314110f.csv

echo "=== 3. my kernels ==="
kaggle kernels list --mine -p 1 --page-size 100 --csv 2>&1 | tee .gga/out/kernels_mine_f314110f.csv

echo "=== 4. kernel statuses ==="
for k in sonnguyen10/gga-generalist-agent sonnguyen10/generalist-agent-solution sonnguyen10/gga-agent sonnguyen10/gga-v1-top10-synthesis sonnguyen10/gga-agent-v1-64k-replay-coach-faster-turns sonnguyen10/gga-v1-baseline-0429 sonnguyen10/gga-arena-submission; do
  s=$(kaggle kernels status "$k" 2>&1 | tail -1)
  echo "$k :: $s"
  sleep 3
done | tee .gga/out/kernel_status_f314110f.txt

echo "=== 5. limits ==="
kaggle competitions limits -c "$C" 2>&1 | head -30 | tee .gga/out/limits_f314110f.txt || true

date -u +%FT%TZ | tee .gga/out/finished_f314110f.txt
echo "=== done ==="
