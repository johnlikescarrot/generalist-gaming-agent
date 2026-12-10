#!/usr/bin/env bash
# Op2b: push + run + submit gga-agent-v5-guards (V43/V34 + stuck ladder +
# stagnation/endgame guards on the 0.429 backbone).
set -uo pipefail
mkdir -p .gga/out
C=generalist-gaming-agent
MSG="v5 guards: V43 turn-live + V34 replay cap + stuck ladder + stagnation/endgame on 0.429 base (target >0.588)"

echo "=== quota / existing rows ==="
kaggle competitions submissions -c "$C" --csv | tee .gga/out/guards_submissions_before.csv
N_TODAY=$(kaggle competitions submissions -c "$C" --csv | grep -c "2026-12-10" || true)
echo "rows dated 2026-12-10: $N_TODAY"
if [ "$N_TODAY" -ge 5 ]; then
  echo "QUOTA FULL today ($N_TODAY/5) — not submitting"
  exit 0
fi
if grep -q "v5 guards" .gga/out/guards_submissions_before.csv; then
  echo "v5-guards already submitted — skipping"
  exit 0
fi

echo "=== push_and_submit (force-run; auto-retry on transient CUDA errors) ==="
python3 scripts/push_and_submit.py \
  --dir submissions/v5-guards \
  --title "GGA Agent v5 Guards" \
  --slug gga-agent-v5-guards \
  --message "$MSG" \
  --submit \
  --force-run \
  --wait-min 200 2>&1 | tee .gga/out/guards_push_submit.log
rc=${PIPESTATUS[0]}
echo "push_and_submit exit=$rc"

if [ -f submissions/v5-guards/push_submit_result.json ]; then
  cp submissions/v5-guards/push_submit_result.json .gga/out/guards_result.json
  cat .gga/out/guards_result.json
fi

echo "=== after ==="
kaggle competitions submissions -c "$C" --csv | head -8 | tee .gga/out/guards_submissions_after.csv
date -u +%FT%TZ
echo "=== done ==="
exit $rc
