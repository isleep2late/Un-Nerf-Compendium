#!/bin/bash
# UNTESTED DRAFT (lane Z1-gen6-7-live): retail LEFH builds (LIVE and POOL, no REMATCH) for the Gen 7 hack proofs and
# signature rows, then SHA1SUMS of out-post again. Run after build-post.sh.
set -u
W=/home/gyarados/AI/is2l-cloud/unc-gbjp/work/postgame/gen67/live-z1-l2
O="$W/out-post"
{
  echo "start $(date -Is)"
  python3 "$W/tools/post67.py" --out "$O/builds/LEFH" --blocks LEVEL255,EVTOTAL,FACILITY255,FACILITYHACKMONS --signatures "$O/rows-live-LEFH.json"; echo "build LEFH exit $?"
  Z1_TEAMS_MODE=POOL Z1_SETS_MODE=POOL python3 "$W/tools/post67.py" --out "$O/builds-pool/LEFH" --blocks LEVEL255,EVTOTAL,FACILITY255,FACILITYHACKMONS --signatures "$O/rows-pool-LEFH.json"; echo "build pool LEFH exit $?"
  (cd "$O" && find . -type f ! -name SHA1SUMS -print0 | sort -z | xargs -0 sha1sum > SHA1SUMS); echo "sha1sums $(wc -l < "$O/SHA1SUMS")"
  echo "end $(date -Is)"
} > "$W/build-extra.log" 2>&1
touch "$W/DONE-extra"
