#!/usr/bin/env bash
# Op2c: push + run + submit gga-agent-v5-synthesis (insurance A/B against the
# in-flight v7: same guarded top-10 set WITHOUT the CtlState surface).
# Runs on the settle-fixed (0.8) base merged from main.
set -uo pipefail
mkdir -p .gga/out
C=generalist-gaming-agent
MSG="GGA Agent v5 Synthesis: guarded top-10 set on 0.429 base, no controller surface (A/B vs v7)"

echo "=== quota / existing rows ==="
kaggle competitions submissions -c "$C" --csv | tee .gga/out/v5s_submissions_before.csv
N_TODAY=$(kaggle competitions submissions -c "$C" --csv | grep -c "2026-12-10" || true)
echo "rows dated 2026-12-10: $N_TODAY"
if [ "$N_TODAY" -ge 5 ]; then
  echo "QUOTA FULL today ($N_TODAY/5) — not submitting"
  exit 0
fi
if grep -q "v5 Synthesis" .gga/out/v5s_submissions_before.csv; then
  echo "v5-synthesis already submitted — skipping"
  exit 0
fi

echo "=== push_and_submit ==="
python3 scripts/push_and_submit.py \
  --dir submissions/v5-synthesis \
  --title "GGA Agent v5 Synthesis" \
  --slug gga-agent-v5-synthesis \
  --message "$MSG" \
  --submit \
  --wait-min 200 2>&1 | tee .gga/out/v5s_push_submit.log
rc=${PIPESTATUS[0]}
echo "push_and_submit exit=$rc"

if [ -f submissions/v5-synthesis/push_submit_result.json ]; then
  cp submissions/v5-synthesis/push_submit_result.json .gga/out/v5s_result.json
  cat .gga/out/v5s_result.json
fi

echo "=== after ==="
kaggle competitions submissions -c "$C" --csv | head -8 | tee .gga/out/v5s_submissions_after.csv
date -u +%FT%TZ
echo "=== done ==="
exit $rc
