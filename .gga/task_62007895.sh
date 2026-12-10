#!/usr/bin/env bash
# Op (this session): submit v6-startladder when its run completes, then push+submit v5-genbase.
# Idempotent: skips a submission that already exists by description.
set -uo pipefail
mkdir -p .gga/out_62007895
C=generalist-gaming-agent
O=.gga/out_62007895

subs () { kaggle competitions submissions -c "$C" --format csv 2>&1; }
has () { subs | grep -qi -- "$1" && return 0 || return 1; }

wait_done () {   # $1 = kernel ref, $2 = max minutes
  for i in $(seq 1 "$2"); do
    s=$(kaggle kernels status "$1" 2>&1 | tail -1)
    echo "$(date -u +%T) $1 :: $s"
    case "$s" in
      *COMPLETE*) echo "$s" > "$O/status_$(echo "$1" | tr '/' '_').txt"; return 0 ;;
      *ERROR*|*CANCEL*) echo "$s" > "$O/status_$(echo "$1" | tr '/' '_').txt"; return 1 ;;
    esac
    sleep 60
  done
  return 2
}

echo "=== start ==="
subs | head -10 | tee "$O/subs_before.csv"
kaggle competitions submission-limits -c "$C" 2>&1 | tee "$O/limits_before.txt"

# ---- 1. v6-startladder ------------------------------------------------------------
V6=sonnguyen10/gga-v6-startladder
if has "v6-startladder"; then
  echo "v6-startladder already submitted"
else
  if wait_done "$V6" 45; then
    OLDVER=$(python3 - <<'PY'
import re, os
for p in ('.gga/out/push.txt', '.gga/out_62007895/push_v6.txt'):
    try: t=open(p).read()
    except Exception: continue
    m=re.findall(r'version (\d+)', t)
    if m: print(m[-1]); break
PY
)
    VER=${OLDVER:-1}
    echo "submitting $V6 v$VER"
    kaggle competitions submit -c "$C" -k "$V6" -v "$VER" \
      -m "v6-startladder: entry04 v34 + blind start ladder" 2>&1 | tail -4 | tee "$O/submit_v6.txt"
  fi
fi

# ---- 2. v5-genbase (control) ------------------------------------------------------
V5=sonnguyen10/gga-v5-genbase
if has "v5-genbase"; then
  echo "v5-genbase already submitted"
else
  PUSHED=0
  for i in $(seq 1 8); do
    out=$(kaggle kernels push -p submissions/v5-genbase 2>&1); rc=$?
    echo "v5 push attempt $i rc=$rc: $(echo "$out" | tail -2)"
    if echo "$out" | grep -qi "Maximum batch GPU session"; then sleep 120; continue; fi
    if [ $rc -eq 0 ] && ! echo "$out" | grep -qi "error"; then
      echo "$out" > "$O/push_v5.txt"; PUSHED=1; break
    fi
    echo "$out" > "$O/push_v5_fail.txt"; sleep 60
  done
  if [ "$PUSHED" = "1" ]; then
    V5VER=$(grep -o "version [0-9]*" "$O/push_v5.txt" | tail -1 | grep -o "[0-9]*")
    echo "v5 version=$V5VER"
    if wait_done "$V5" 45; then
      kaggle competitions submit -c "$C" -k "$V5" -v "${V5VER:-1}" \
        -m "v5-genbase: entry04 v34 control (A/B for v6)" 2>&1 | tail -4 | tee "$O/submit_v5.txt"
    fi
  fi
fi

echo "=== after ==="
subs | head -10 | tee "$O/subs_after.csv"
kaggle competitions submission-limits -c "$C" 2>&1 | tee "$O/limits_after.txt"
echo "=== done $(date -u +%FT%TZ) ==="
