#!/usr/bin/env bash
# Op: list top kernels with versions (v2 CLI), then submit calib A (entry04) and B (entry02).
set -uo pipefail
mkdir -p .gga/out
C=generalist-gaming-agent

echo "=== kernels (score desc) ==="
kaggle kernels list --competition "$C" --sort-by scoreDescending --page-size 50 --format json \
  > .gga/out/kernels_sorted.json 2>.gga/out/kernels_err.txt
head -c 300 .gga/out/kernels_sorted.json; echo
cat .gga/out/kernels_err.txt | head -5

python3 - <<'PY' | tee .gga/out/kernels_table.txt
import json
try:
    d=json.load(open('.gga/out/kernels_sorted.json'))
except Exception as e:
    print('parse error',e); raise SystemExit
ks = d if isinstance(d,list) else d.get('kernels',[])
print('n=',len(ks))
for k in ks[:30]:
    print(k.get('ref'), '| v', k.get('currentVersionNumber'), '| votes', k.get('totalVotes'),
          '|', str(k.get('title'))[:60], '|', str(k.get('lastRunTime'))[:19])
PY

echo "=== submit calib A/B ==="
python3 - <<'PY'
import json, subprocess, time
C='generalist-gaming-agent'
d=json.load(open('.gga/out/kernels_sorted.json'))
ks = d if isinstance(d,list) else d.get('kernels',[])
byref={k.get('ref'):k for k in ks}
targets=[('dosjannazirbayev/notebook47bfca4f36','calib-A: entry04 v34 generality (public 0.401)'),
         ('kindasomethin/gga-0-415-thinking-coach-fast-actor-turn-mode','calib-B: entry02 turn mode (public 0.415)')]
for ref,msg in targets:
    k=byref.get(ref)
    if not k:
        print('MISSING', ref); continue
    v=k.get('currentVersionNumber')
    if not v:
        print('NO VERSION for', ref); continue
    print('--- submitting', ref, 'v', v)
    p=subprocess.run(['kaggle','competitions','submit','-c',C,'-k',ref,'-v',str(int(v)),'-m',msg],
                     capture_output=True,text=True,timeout=300)
    print('rc',p.returncode); print((p.stdout or '')[-500:]); print((p.stderr or '')[-800:])
    time.sleep(6)
PY

echo "=== after ==="
kaggle competitions submissions -c "$C" --format csv 2>&1 | head -8 | tee .gga/out/submissions_after.txt
kaggle competitions submission-limits -c "$C" 2>&1 | tee .gga/out/limits_after.txt
echo "=== done $(date -u +%FT%TZ) ==="
