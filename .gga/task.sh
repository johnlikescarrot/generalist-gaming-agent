#!/usr/bin/env bash
# Op: full competition file inventory + per-episode scores with the v2 CLI.
set -uo pipefail
mkdir -p .gga/out
C=generalist-gaming-agent

echo "=== 1. full file list (all pages) ==="
kaggle competitions files -c "$C" --format csv 2>&1 > .gga/out/comp_files_all.csv
wc -l .gga/out/comp_files_all.csv
echo "--- game dirs found:"
awk -F, 'NR>1{print $1}' .gga/out/comp_files_all.csv | grep -o 'assets/[^/]*/[^/]*' | sort -u | tee .gga/out/game_dirs.txt | head -60
echo "--- top-level files:"
awk -F, 'NR>1 && $1 !~ /^assets\//{print $1, $2}' .gga/out/comp_files_all.csv | head -40 | tee .gga/out/top_files.txt

echo "=== 2. submissions json ==="
kaggle competitions submissions -c "$C" --format json 2>&1 | tee .gga/out/submissions.json | head -40

echo "=== 3. submission limits ==="
kaggle competitions submission-limits -c "$C" 2>&1 | head -20 | tee .gga/out/limits.txt

echo "=== 4. episodes ==="
IDS=$(python3 - <<'PY'
import json
try: d=json.load(open('.gga/out/submissions.json'))
except Exception as e: d=[]
if isinstance(d,dict): d=d.get('submissions',[d])
for r in d:
    print(r.get('ref') or r.get('id') or '')
PY
)
echo "ids: $IDS"
for id in $IDS; do
  echo "--- submission $id"
  kaggle competitions episodes "$id" --format csv 2>&1 | head -50
  sleep 2
done | tee .gga/out/episodes.txt

echo "=== 5. download small spec files ==="
mkdir -p .gga/out/data
for f in games.json assets.sha256 dataset_provenance.json; do
  kaggle competitions download -c "$C" -f "$f" -p .gga/out/data --force 2>&1 | tail -2
  sleep 2
done
ls -la .gga/out/data 2>/dev/null
for z in .gga/out/data/*.zip; do [ -e "$z" ] && unzip -o -q "$z" -d .gga/out/data; done
ls -la .gga/out/data 2>/dev/null
python3 - <<'PY'
import json,glob
for f in glob.glob('.gga/out/data/games.json'):
    d=json.load(open(f))
    print('GAMES:', len(d.get('games',{})))
    for k,v in d.get('games',{}).items():
        print(k, v.get('split'), v.get('genre'), '::', str(v.get('controls'))[:160].replace('\n',' '))
PY

echo "=== done $(date -u +%FT%TZ) ==="
