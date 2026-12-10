#!/usr/bin/env bash
# Task: full state probe — who am I, quota, submissions+scores, kernels, leaderboard.
set -uo pipefail
C=generalist-gaming-agent
mkdir -p .gga/ops/out
echo "run=$GITHUB_RUN_ID sha=$(git rev-parse --short HEAD) at=$(date -u +%FT%TZ)"

echo "=== 0. token present ==="
python3 -c "import os;print('KAGGLE_API_TOKEN len:',len(os.environ.get('KAGGLE_API_TOKEN') or ''))"

echo "=== 1. whoami ==="
kaggle competitions list --csv 2>&1 | head -3

echo "=== 2. submissions ==="
for i in 1 2 3; do
  out=$(kaggle competitions submissions -c "$C" --csv 2>&1)
  if echo "$out" | grep -qi "fileName"; then echo "$out" > .gga/ops/out/submissions.csv; break; fi
  echo "attempt $i: $(echo "$out" | head -2)"; sleep 8
done
cat .gga/ops/out/submissions.csv 2>/dev/null | head -20

echo "=== 3. leaderboard ==="
kaggle competitions leaderboard -c "$C" --csv --show 2>&1 | head -30

echo "=== 4. my kernels ==="
kaggle kernels list --mine --page-size 100 --csv 2>&1 | head -40

echo "=== 5. top code entries (score desc) ==="
kaggle kernels list -c "$C" -s scoreDescending --page-size 30 --csv 2>&1 | head -40

echo "=== 6. competition files ==="
kaggle competitions files -c "$C" --csv 2>&1 | head -20

echo "=== done ==="
