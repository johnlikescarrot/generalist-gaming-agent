#!/usr/bin/env bash
# Op: kernels via internal API (versions + scores), then submit calib A/B with explicit -v.
set -uo pipefail
mkdir -p .gga/out
C=generalist-gaming-agent
AUTH="-u ${KAGGLE_USERNAME}:${KAGGLE_KEY}"

echo "=== helps ==="
kaggle competitions submit --help 2>&1 | head -30 | tee .gga/out/help_submit.txt
kaggle kernels list --help 2>&1 | head -40 | tee .gga/out/help_list.txt

echo "=== api: kernels list ==="
curl -s -m 60 $AUTH "https://www.kaggle.com/api/v1/kernels/list?competition=${C}&sortBy=scoreDescending&pageSize=50" \
  -o .gga/out/kernels_api.json
head -c 400 .gga/out/kernels_api.json; echo
python3 - <<'PY' | tee .gga/out/kernels_table.txt
import json
try:
    d=json.load(open('.gga/out/kernels_api.json'))
except Exception as e:
    print('parse error',e); raise SystemExit
ks = d if isinstance(d,list) else d.get('kernels',[])
print('n=',len(ks))
for k in ks:
    keys=[x for x in k.keys() if 'core' in x.lower() or 'version' in x.lower()]
    print(k.get('ref'), '| v', k.get('currentVersionNumber'), '| votes', k.get('totalVotes'),
          '| score fields:', {x:k.get(x) for x in keys if k.get(x) not in (None,'',0)})
PY

echo "=== submit ==="
submit_one () {
  ref="$1"; ver="$2"; msg="$3"
  echo "--- $ref v$ver"
  kaggle competitions submit -c "$C" -k "$ref" -v "$ver" -m "$msg" 2>&1 | tail -3
  sleep 6
}
getv () {
  python3 -c "
import json,sys
d=json.load(open('.gga/out/kernels_api.json'))
ks=d if isinstance(d,list) else d.get('kernels',[])
print(next((k.get('currentVersionNumber') for k in ks if k.get('ref')==sys.argv[1]),''))" "$1"
}
V04=$(getv dosjannazirbayev/notebook47bfca4f36); echo "V04=$V04"
V02=$(getv kindasomethin/gga-0-415-thinking-coach-fast-actor-turn-mode); echo "V02=$V02"
[ -n "$V04" ] && submit_one dosjannazirbayev/notebook47bfca4f36 "$V04" "calib-A: entry04 v34 generality (public 0.401)"
[ -n "$V02" ] && submit_one kindasomethin/gga-0-415-thinking-coach-fast-actor-turn-mode "$V02" "calib-B: entry02 turn mode (public 0.415)"

echo "=== after ==="
kaggle competitions submissions -c "$C" --format csv 2>&1 | head -8 | tee .gga/out/submissions_after.txt
kaggle competitions submission-limits -c "$C" 2>&1 | tee .gga/out/limits_after.txt
echo "=== done $(date -u +%FT%TZ) ==="
