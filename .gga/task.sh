#!/usr/bin/env bash
# Op: per-game episodes for my submissions + competition data listing.
set -uo pipefail
mkdir -p .gga/out
C=generalist-gaming-agent

echo "=== 0. submissions (json) ==="
kaggle competitions submissions -c "$C" --format json 2>&1 | tee .gga/out/submissions.json | head -60

echo "=== 1. competition files ==="
kaggle competitions files -c "$C" --csv 2>&1 | head -30 | tee .gga/out/comp_files.csv

echo "=== 2. episodes per submission ==="
IDS=$(python3 - <<'PY'
import json,re
try:
    d=json.load(open('.gga/out/submissions.json'))
except Exception:
    d=[]
if isinstance(d,dict): d=[d]
for r in d:
    print(r.get('ref') or r.get('id') or '')
PY
)
if [ -z "$IDS" ]; then
  echo "(no refs parsed; retrying with csv)"; IDS=""
fi
for id in $IDS; do
  echo "--- submission $id"
  kaggle competitions episodes "$id" --csv 2>&1 | head -40
  sleep 2
done | tee .gga/out/episodes.txt

echo "=== 3. submission limits ==="
kaggle competitions submission-limits -c "$C" 2>&1 | head -20 | tee .gga/out/limits.txt

echo "=== done $(date -u +%FT%TZ) ==="
