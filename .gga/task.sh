#!/usr/bin/env bash
# Op: discover kernel versions, then submit the two strongest public lineages.
set -uo pipefail
mkdir -p .gga/out
C=generalist-gaming-agent

echo "=== kernels list json (score order) ==="
kaggle kernels list -c "$C" --sort-by scoreDescending --page-size 50 --format json 2>&1 \
  | tee .gga/out/kernels_sorted.json | head -c 1500
echo

echo "=== parsed versions ==="
python3 - <<'PY' | tee .gga/out/versions.txt
import json
try:
    d = json.load(open('.gga/out/kernels_sorted.json'))
except Exception as e:
    print('parse error', e); raise SystemExit
ks = d if isinstance(d, list) else d.get('kernels', [])
for k in ks[:50]:
    print(k.get('ref'), '|', k.get('title'), '| v', k.get('currentVersionNumber'),
          '| votes', k.get('totalVotes'), '| last', str(k.get('lastRunTime'))[:19])
PY

echo "=== kernels help ==="
kaggle kernels --help 2>&1 | head -30 | tee .gga/out/kernels_help.txt

echo "=== submit attempts ==="
submit_one () {
  ref="$1"; ver="$2"; msg="$3"
  echo "--- $ref v$ver"
  kaggle competitions submit -c "$C" -k "$ref" -v "$ver" -m "$msg" 2>&1 | tail -3
  sleep 4
}
V04=$(python3 -c "
import json;d=json.load(open('.gga/out/kernels_sorted.json'));ks=d if isinstance(d,list) else d.get('kernels',[])
print(next((k.get('currentVersionNumber') for k in ks if k.get('ref')=='dosjannazirbayev/notebook47bfca4f36'),''))")
V02=$(python3 -c "
import json;d=json.load(open('.gga/out/kernels_sorted.json'));ks=d if isinstance(d,list) else d.get('kernels',[])
print(next((k.get('currentVersionNumber') for k in ks if k.get('ref')=='kindasomethin/gga-0-415-thinking-coach-fast-actor-turn-mode'),''))")
echo "V04=$V04 V02=$V02"
[ -n "${V04:-}" ] && submit_one dosjannazirbayev/notebook47bfca4f36 "$V04" "calib-A: entry04 v34 generality (public 0.401)"
[ -n "${V02:-}" ] && submit_one kindasomethin/gga-0-415-thinking-coach-fast-actor-turn-mode "$V02" "calib-B: entry02 turn mode (public 0.415)"

echo "=== after ==="
kaggle competitions submissions -c "$C" --format csv 2>&1 | head -8 | tee .gga/out/submissions_after.txt
kaggle competitions submission-limits -c "$C" 2>&1 | tee .gga/out/limits_after.txt
echo "=== done $(date -u +%FT%TZ) ==="
