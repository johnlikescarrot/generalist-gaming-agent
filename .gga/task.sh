#!/usr/bin/env bash
# Op: calibration submissions of the two strongest public lineages (best-of counts on the LB).
set -uo pipefail
mkdir -p .gga/out
C=generalist-gaming-agent

echo "=== before ==="
kaggle competitions submission-limits -c "$C" 2>&1 | tee .gga/out/limits_before.txt

echo "=== submit entry04 (v34 generality, public 0.401) ==="
kaggle competitions submit -c "$C" -k dosjannazirbayev/notebook47bfca4f36 \
  -m "calib-A: entry04 v34 generality fixes (public 0.401)" 2>&1 | tail -5 | tee .gga/out/submit_a.txt
sleep 5

echo "=== after A ==="
kaggle competitions submissions -c "$C" --format csv 2>&1 | head -5 | tee .gga/out/submissions_after_a.txt
kaggle competitions submission-limits -c "$C" 2>&1 | tee .gga/out/limits_after_a.txt

echo "=== done $(date -u +%FT%TZ) ==="
