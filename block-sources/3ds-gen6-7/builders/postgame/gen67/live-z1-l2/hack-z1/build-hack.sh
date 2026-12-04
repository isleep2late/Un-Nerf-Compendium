#!/bin/bash
# UNTESTED DRAFT builder (lane E3 quant7; copy by Z1-gen6-7-live: FACILITYHACKMONS LIVE default + POOL variant, harness checks):
# Gens 6-7 hack add-ons for LEVEL255, EVTOTAL, FACILITY255, FACILITYHACKMONS. Needs live-z1/out-post (retail) first.
set -u
W=/home/gyarados/AI/is2l-cloud/unc-gbjp/work/postgame/gen67/live-z1-l2/hack-z1
Z=/home/gyarados/AI/is2l-cloud/unc-gbjp/work/postgame/gen67/live-z1-l2
O="$W/out-hack"
rm -f "$W/DONE-hack"
{
  echo "start $(date -Is)"
  rm -rf "$O"; mkdir -p "$O/builds" "$O/builds-pool"
  run() { python3 "$W/tools/hacks67.py" --out "$O/$1" --blocks "$2" ${3:-}; echo "build $1 exit $?"; }
  run builds/base ""
  run builds/L LEVEL255
  run builds/E EVTOTAL
  run builds/H FACILITYHACKMONS
  run builds/LF LEVEL255,FACILITY255
  run builds/LE LEVEL255,EVTOTAL
  run builds/EH EVTOTAL,FACILITYHACKMONS
  run builds/LEFH LEVEL255,EVTOTAL,FACILITY255,FACILITYHACKMONS "--signatures $O/hack-signatures-rows.json"
  export Z1_TEAMS_MODE=POOL Z1_SETS_MODE=POOL
  run builds-pool/H FACILITYHACKMONS
  run builds-pool/EH EVTOTAL,FACILITYHACKMONS
  run builds-pool/LEFH LEVEL255,EVTOTAL,FACILITY255,FACILITYHACKMONS "--signatures $O/hack-signatures-rows-pool.json"
  unset Z1_TEAMS_MODE Z1_SETS_MODE
  python3 "$W/tools/addons_hack.py"; echo "addons exit $?"
  python3 "$W/tools/finish_hack.py"; echo "finish exit $?"
  for c in "LEFH 3" "H 1" "EH 1"; do
    set -- $c; python3 "$Z/z1/check_builds.py" "$O/builds" "$1" "$2" | grep -E "TOTAL|FAIL|failures [1-9]"; echo "check builds/$1 exit ${PIPESTATUS[0]}"
  done
  (cd "$O" && find . -type f ! -name SHA1SUMS -print0 | sort -z | xargs -0 sha1sum > SHA1SUMS); echo "sha1sums $(wc -l < "$O/SHA1SUMS")"
  echo "end $(date -Is)"
} > "$W/build-hack.log" 2>&1
touch "$W/DONE-hack"
