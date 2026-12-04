#!/bin/bash
# UNTESTED DRAFT (lane R3): finish + harness checks again after the check_builds_r3 fix (Gen 7 hacks use their retail code reference); SHA1SUMS again.
set -u
W=/home/gyarados/AI/is2l-cloud/unc-gbjp/work/postgame/gen67/live-z1-l2/hack-r3
O="$W/out-hack"
{
  echo "start $(date -Is)"
  python3 "$W/tools/finish_hack.py"; echo "finish exit $?"
  for c in "builds LERFH 3" "builds R 2" "builds LR 1" "builds H 1" "builds RH 1" "builds LEFH 1" "builds-mix RHp 1" "builds-mix RpH 1" "builds-v10 R 1" "builds-v10 LR 1" "builds-pool LERFH 1"; do
    set -- $c; python3 "$W/tools/check_builds_r3.py" "$O/$1" "$2" "$3" 2>&1 | grep -E "TOTAL|FAIL|failures [1-9]|Error"; echo "check $1/$2 exit ${PIPESTATUS[0]}"
  done
  (cd "$O" && find . -type f ! -name SHA1SUMS -print0 | sort -z | xargs -0 sha1sum > SHA1SUMS); echo "sha1sums $(wc -l < "$O/SHA1SUMS")"
  echo "end $(date -Is)"
} > "$W/recheck-r3.log" 2>&1
touch "$W/DONE-recheck"
