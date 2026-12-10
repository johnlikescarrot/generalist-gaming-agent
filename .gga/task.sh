#!/usr/bin/env bash
# Op: harvest -- full kernel list, source pulls of promising entries, API version discovery.
set -uo pipefail
mkdir -p .gga/out/pull
C=generalist-gaming-agent

echo "=== 1. full kernel list (200) ==="
kaggle kernels list --competition "$C" --sort-by scoreDescending --page-size 200 --format json \
  > .gga/out/kernels_all.json 2>/dev/null || true
python3 - <<'PY' | tee .gga/out/kernels_table_all.txt
import json,re
d=json.load(open('.gga/out/kernels_all.json'))
ks = d if isinstance(d,list) else d.get('kernels',[])
print('n=',len(ks))
for k in ks:
    t=str(k.get('title'))
    print(f"{k.get('ref')} | votes {k.get('totalVotes')} | {t[:90]} | {str(k.get('lastRunTime'))[:10]}")
print()
print('=== titles mentioning numbers (score claims / per-game raws) ===')
for k in ks:
    t=str(k.get('title'))
    if re.search(r'0\.\d\d|→|->|\b\d{2,6}\b', t):
        print(k.get('ref'), '::', t[:110])
PY

echo "=== 2. bearer-auth internal API (versions) ==="
curl -s -m 60 -H "Authorization: Bearer ${KAGGLE_KEY}" \
  "https://www.kaggle.com/api/v1/kernels/list?competition=${C}&sortBy=scoreDescending&pageSize=5" \
  -o .gga/out/api_bearer.json; head -c 500 .gga/out/api_bearer.json; echo

 echo "=== 3. pull sources ==="
for ref in \
  zhitaozou/gga-bfix3-0-429-v22-path-5-coach-fixes \
  zhitaozou/gga-bfix5f \
  evgendvorkin/gga-cat-out-40-300-stay-off-the-line-11932 \
  alexchilton/gga-0-369-failure-notes-two-frames-measured \
  areebbb/gga-0-387-when-should-an-agent-ignore-its-coach \
  lopure/gga-agent-research ; do
  d=".gga/out/pull/$(echo "$ref" | tr '/' '_')"
  mkdir -p "$d"
  echo "--- $ref"
  kaggle kernels pull "$ref" -p "$d" -m 2>&1 | tail -2
  sleep 3
done
find .gga/out/pull -name "*.ipynb" -printf "%p %s\n" | head -20

echo "=== 4. metadata of pulls ==="
for f in $(find .gga/out/pull -name "kernel-metadata.json"); do echo "## $f"; head -30 "$f"; done

echo "=== done $(date -u +%FT%TZ) ==="
