#!/bin/bash
# UNTESTED DRAFT builder (lanes D5-gen6-7, E1-gen7-rematch, W4-gen6-7; copy by Z1-gen6-7-live: LIVE placed and default,
# POOL variant builds, mixed LIVE/POOL builds, harness checks): source builds for every block mix, add-ons and proofs.
set -u
W=/home/gyarados/AI/is2l-cloud/unc-gbjp/work/postgame/gen67/live-z1-l2
O="$W/out-post"
LOG="$W/build-post.log"
rm -f "$W/DONE-post"
{
  echo "start $(date -Is)"
  rm -rf "$O"; mkdir -p "$O/builds" "$O/builds-pool" "$O/builds-mix"
  run() { python3 "$W/tools/post67.py" --out "$O/$1" --blocks "$2" ${3:-}; echo "build $1 exit $?"; }
  run builds/base ""
  run builds/L LEVEL255
  run builds/E EVTOTAL
  run builds/R REMATCH "--signatures $O/rows-live-R.json"
  run builds/H FACILITYHACKMONS
  run builds/LF LEVEL255,FACILITY255
  run builds/LR LEVEL255,REMATCH
  run builds/LE LEVEL255,EVTOTAL
  run builds/EH EVTOTAL,FACILITYHACKMONS
  run builds/RH REMATCH,FACILITYHACKMONS
  run builds/LERFH LEVEL255,EVTOTAL,REMATCH,FACILITY255,FACILITYHACKMONS "--signatures $O/rows-live-LERFH.json"
  export Z1_TEAMS_MODE=POOL Z1_SETS_MODE=POOL
  run builds-pool/R REMATCH "--signatures $O/rows-pool-R.json"
  run builds-pool/H FACILITYHACKMONS
  run builds-pool/LR LEVEL255,REMATCH
  run builds-pool/RH REMATCH,FACILITYHACKMONS
  run builds-pool/EH EVTOTAL,FACILITYHACKMONS
  run builds-pool/LERFH LEVEL255,EVTOTAL,REMATCH,FACILITY255,FACILITYHACKMONS "--signatures $O/rows-pool-LERFH.json"
  export Z1_TEAMS_MODE=LIVE Z1_SETS_MODE=POOL
  run builds-mix/RHp REMATCH,FACILITYHACKMONS
  export Z1_TEAMS_MODE=POOL Z1_SETS_MODE=LIVE
  run builds-mix/RpH REMATCH,FACILITYHACKMONS
  unset Z1_TEAMS_MODE Z1_SETS_MODE
  python3 "$W/tools/addons67.py"; echo "addons exit $?"
  python3 "$W/tools/finish_z1.py"; echo "finish exit $?"
  for c in "builds LERFH 4" "builds R 2" "builds H 1" "builds LR 1" "builds RH 1" "builds-mix RHp 1" "builds-mix RpH 1"; do
    set -- $c; python3 "$W/z1/check_builds.py" "$O/$1" "$2" "$3" | grep -E "TOTAL|FAIL|failures [1-9]"; echo "check $1/$2 exit ${PIPESTATUS[0]}"
  done
  (cd "$O" && find . -type f ! -name SHA1SUMS -print0 | sort -z | xargs -0 sha1sum > SHA1SUMS); echo "sha1sums $(wc -l < "$O/SHA1SUMS")"
  echo "end $(date -Is)"
} > "$LOG" 2>&1
touch "$W/DONE-post"
