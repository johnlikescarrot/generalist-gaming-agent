#!/usr/bin/env bash
# Op2: submit c2-hybrid (kernel already COMPLETE) with a robust fallback:
# direct submit of the completed version first (no GPU), then a force-run
# re-push + wait + submit if the direct submit is rejected.
set -uo pipefail
mkdir -p .gga/out
C=generalist-gaming-agent
REF=sonnguyen10/gga-c2-hybrid-antihijack
MSG="c2 hybrid: 0.429 core + anti-hijack start step + static menu gate"

echo "=== quota / existing rows ==="
kaggle competitions submissions -c "$C" --csv | tee .gga/out/c2_submissions_before.csv
N_TODAY=$(kaggle competitions submissions -c "$C" --csv | grep -c "2026-12-10" || true)
echo "rows dated 2026-12-10: $N_TODAY"
if [ "$N_TODAY" -ge 5 ]; then
  echo "QUOTA FULL today ($N_TODAY/5) — not submitting"
  exit 0
fi
if grep -q "anti-hijack start step" .gga/out/c2_submissions_before.csv; then
  echo "c2 already submitted today — skipping"
  exit 0
fi

echo "=== kernel status ==="
kaggle kernels status "$REF" 2>&1 | tee .gga/out/c2_status.txt

echo "=== attempt 1: direct submit of version 2 (no GPU) ==="
kaggle competitions submit -c "$C" -k "$REF" -v 2 -f submission.parquet -m "$MSG" 2>&1 | tee .gga/out/c2_submit_try1.txt
rc1=${PIPESTATUS[0]}
echo "try1 rc=$rc1"

if [ "$rc1" -eq 0 ]; then
  echo "DIRECT SUBMIT OK"
else
  echo "=== attempt 2: force-run re-push via push_and_submit ==="
  python3 scripts/push_and_submit.py \
    --dir submissions/c2-hybrid-antihijack \
    --title "GGA C2 Hybrid Antihijack" \
    --slug gga-c2-hybrid-antihijack \
    --message "$MSG" \
    --submit \
    --force-run \
    --wait-min 150 2>&1 | tee .gga/out/c2_push_submit.txt
  echo "try2 rc=${PIPESTATUS[0]}"
  if [ -f submissions/c2-hybrid-antihijack/push_submit_result.json ]; then
    cp submissions/c2-hybrid-antihijack/push_submit_result.json .gga/out/c2_result.json
  fi
fi

echo "=== after ==="
kaggle competitions submissions -c "$C" --csv | head -8 | tee .gga/out/c2_submissions_after.csv
date -u +%FT%TZ
echo "=== done ==="
