#!/usr/bin/env bash
set -uo pipefail
mkdir -p .gga/out3_62007895
O=.gga/out3_62007895
C=generalist-gaming-agent
REF=sonnguyen10/gga-v6-startladder
{
  echo "=== kernel output files ==="
  kaggle kernels output "$REF" -p /tmp/ko 2>&1 | tail -8
  ls -la /tmp/ko 2>/dev/null | head -10
  echo "=== my kernel json (version fields) ==="
  kaggle kernels list --mine --page-size 30 --format json 2>/dev/null | python3 -c "
import json,sys
d=json.load(sys.stdin); ks=d if isinstance(d,list) else d.get('kernels',[])
for k in ks:
    if 'v6-startladder' in str(k.get('ref')) or 'v5-genbase' in str(k.get('ref')):
        print({x:k.get(x) for x in k if 'ersion' in x.lower() or 'core' in x.lower() or x in ('ref','title','lastRunTime')})
"
  echo "=== submit attempt v1 (full output) ==="
  kaggle competitions submit -c "$C" -f submission.parquet -k "$REF" -v 1 \
    -m "v6-startladder: entry04 v34 + blind start ladder" 2>&1
  echo "=== submit attempt v2 ==="
  kaggle competitions submit -c "$C" -f submission.parquet -k "$REF" -v 2 \
    -m "v6-startladder: entry04 v34 + blind start ladder (v2)" 2>&1
  echo "=== submissions ==="
  kaggle competitions submissions -c "$C" --format csv 2>&1 | head -8
  kaggle competitions submission-limits -c "$C" 2>&1
  echo "=== done $(date -u +%FT%TZ) ==="
} | tee "$O/diag.txt"
