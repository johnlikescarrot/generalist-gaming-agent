#!/usr/bin/env bash
# Op: fresh probe — submissions/quota, kernel statuses, leaderboard.
set -uo pipefail
mkdir -p .gga/out
C=generalist-gaming-agent

echo "=== 1. submissions (scores + quota) ==="
kaggle competitions submissions -c "$C" --csv 2>&1 | tee .gga/out/submissions_f314110f.csv

echo "=== 2. leaderboard top-15 ==="
kaggle competitions leaderboard -c "$C" --csv --show 2>&1 | head -20 | tee .gga/out/leaderboard_f314110f.csv

echo "=== 3. candidate kernel statuses ==="
for k in sonnguyen10/gga-agent-v5-synthesis sonnguyen10/gga-agent-v5-guards sonnguyen10/gga-synth-v1 sonnguyen10/gga-v6-startladder sonnguyen10/gga-c2-hybrid-antihijack sonnguyen10/gga-improved-v1 sonnguyen10/gga-agent-v1-64k-replay-coach-faster-turns sonnguyen10/generalist-agent-solution; do
  s=$(kaggle kernels status "$k" 2>&1 | tail -1)
  echo "$k :: $s"
  sleep 3
done | tee .gga/out/kernel_status_f314110f.txt

echo "=== 4. my kernels (recent) ==="
kaggle kernels list --mine -p 1 --page-size 30 --csv 2>&1 | head -35 | tee .gga/out/kernels_mine_f314110f.csv

date -u +%FT%TZ | tee .gga/out/finished_f314110f.txt
echo "=== done ==="
