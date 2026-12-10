#!/usr/bin/env bash
# Ops dispatcher: reads .gga/ops/job.json and runs the named operation on this
# GitHub runner (the only place with kaggle.com access + KAGGLE_API_TOKEN).
#
#   op = probe        full Kaggle state (submissions, scores, kernels)
#   op = push_submit  verify -> kernels push -> wait for the run -> submit
#   op = shell        run .gga/ops/cmd.sh verbatim
set -uo pipefail
C=generalist-gaming-agent
mkdir -p .gga/ops/out
echo "run=$GITHUB_RUN_ID sha=$(git rev-parse --short HEAD) at=$(date -u +%FT%TZ)"
python3 -c "import json;d=json.load(open('.gga/ops/job.json'));print('job:',json.dumps(d))"

DIR=$(python3 -c "import json;print(json.load(open('.gga/ops/job.json')).get('dir',''))")
SUBMIT=$(python3 -c "import json;print('--submit' if json.load(open('.gga/ops/job.json')).get('submit') else '')")
WAIT=$(python3 -c "import json;print(json.load(open('.gga/ops/job.json')).get('wait_min',300))")
MSG=$(python3 -c "import json;print(json.load(open('.gga/ops/job.json')).get('message','gga synth candidate'))")
OP=$(python3 -c "import json;print(json.load(open('.gga/ops/job.json')).get('op','probe'))")

case "$OP" in
  probe)
    echo "=== submissions ==="
    kaggle competitions submissions -c "$C" --csv 2>&1 | tee .gga/ops/out/submissions.csv
    echo "=== kernels (mine) ==="
    kaggle kernels list --mine --page-size 100 --csv 2>&1 | tee .gga/ops/out/kernels_mine.csv
    ;;
  push_submit)
    echo "=== verify + push + wait + submit: $DIR ==="
    python3 scripts/push_candidate.py --dir "$DIR" --wait-min "$WAIT" --message "$MSG" $SUBMIT 2>&1
    echo "PUSH_SUBMIT_EXIT=$?"
    echo "=== submissions after ==="
    kaggle competitions submissions -c "$C" --csv 2>&1 | tee .gga/ops/out/submissions.csv
    ;;
  shell)
    bash .gga/ops/cmd.sh 2>&1
    ;;
  *)
    echo "unknown op: $OP"; exit 1 ;;
esac
echo "=== done ==="
