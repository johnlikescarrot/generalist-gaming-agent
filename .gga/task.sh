#!/usr/bin/env bash
# Op: push gga-v7-synthesis, wait for a complete run, submit that version.
set -uo pipefail
mkdir -p .gga/out
MSG="v7 synthesis: synth-v1 CtlState surface (lead/color/dodge/bfs) + v5 guarded top-10 set on 0.429 base (target >0.588)"

echo "=== pre-state ==="
kaggle competitions submissions -c generalist-gaming-agent --csv 2>&1 | head -8 | tee .gga/out/v7_submissions_before.csv

echo "=== push_and_submit ==="
python3 scripts/push_and_submit.py \
  --dir submissions/v7-synthesis \
  --title "GGA v7 synthesis" \
  --slug gga-v7-synthesis \
  --message "$MSG" \
  --submit \
  --wait-min 240 \
  2>&1 | tee .gga/out/v7_push_submit.log
rc=${PIPESTATUS[0]}
echo "push_and_submit exit=$rc"

if [ -f submissions/v7-synthesis/push_submit_result.json ]; then
  cp submissions/v7-synthesis/push_submit_result.json .gga/out/v7_result.json
  cat .gga/out/v7_result.json
fi

echo "=== post-state ==="
kaggle competitions submissions -c generalist-gaming-agent --csv 2>&1 | head -8 | tee .gga/out/v7_submissions_after.csv
date -u +%FT%TZ
echo "=== done ==="
exit $rc
