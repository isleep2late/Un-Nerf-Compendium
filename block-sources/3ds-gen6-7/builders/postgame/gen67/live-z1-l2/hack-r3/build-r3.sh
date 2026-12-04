#!/bin/bash
# UNTESTED DRAFT builder (lane R3-rom-g67hacks quant14; copy of hack-z1/build-hack.sh): all ten Gens 6-7 hacks with LEVEL255, EVTOTAL,
# FACILITY255, FACILITYHACKMONS (+POOL) and REMATCH (+POOL, +LEVEL255 instead layers), LIVE default, POOL and mixed builds,
# v1.0 builds for Supernova Sun / Penumbra Moon, add-ons with proofs, signatures, unicorn harness checks. Run through slot2.
set -u
W=/home/gyarados/AI/is2l-cloud/unc-gbjp/work/postgame/gen67/live-z1-l2/hack-r3
O="$W/out-hack"
rm -f "$W/DONE-r3"
{
  echo "start $(date -Is)"
  rm -rf "$O"; mkdir -p "$O/builds" "$O/builds-pool" "$O/builds-mix" "$O/builds-v10"
  run() { python3 "$W/tools/hacks67.py" --out "$O/$1" --blocks "$2" ${3:-}; echo "build $1 exit $?"; }
  run builds/base ""
  run builds/L LEVEL255
  run builds/E EVTOTAL
  run builds/R REMATCH "--signatures $O/hack-rows-live-R.json"
  run builds/H FACILITYHACKMONS
  run builds/LF LEVEL255,FACILITY255
  run builds/LR LEVEL255,REMATCH
  run builds/LE LEVEL255,EVTOTAL
  run builds/EH EVTOTAL,FACILITYHACKMONS
  run builds/RH REMATCH,FACILITYHACKMONS
  run builds/LEFH LEVEL255,EVTOTAL,FACILITY255,FACILITYHACKMONS
  run builds/LERFH LEVEL255,EVTOTAL,REMATCH,FACILITY255,FACILITYHACKMONS "--signatures $O/hack-rows-live-LERFH.json"
  export Z1_TEAMS_MODE=POOL Z1_SETS_MODE=POOL
  run builds-pool/R REMATCH "--signatures $O/hack-rows-pool-R.json"
  run builds-pool/H FACILITYHACKMONS
  run builds-pool/LR LEVEL255,REMATCH
  run builds-pool/RH REMATCH,FACILITYHACKMONS
  run builds-pool/EH EVTOTAL,FACILITYHACKMONS
  run builds-pool/LEFH LEVEL255,EVTOTAL,FACILITY255,FACILITYHACKMONS
  run builds-pool/LERFH LEVEL255,EVTOTAL,REMATCH,FACILITY255,FACILITYHACKMONS "--signatures $O/hack-rows-pool-LERFH.json"
  export Z1_TEAMS_MODE=LIVE Z1_SETS_MODE=POOL
  run builds-mix/RHp REMATCH,FACILITYHACKMONS
  export Z1_TEAMS_MODE=POOL Z1_SETS_MODE=LIVE
  run builds-mix/RpH REMATCH,FACILITYHACKMONS
  unset Z1_TEAMS_MODE Z1_SETS_MODE
  export R3_HACK_V10=1
  V="--keys SupernovaSun,PenumbraMoon"
  run builds-v10/base "" "$V"
  run builds-v10/L LEVEL255 "$V"
  run builds-v10/R REMATCH "$V"
  run builds-v10/LR LEVEL255,REMATCH "$V"
  Z1_TEAMS_MODE=POOL Z1_SETS_MODE=POOL run builds-v10/pool-R REMATCH "$V"
  Z1_TEAMS_MODE=POOL Z1_SETS_MODE=POOL run builds-v10/pool-LR LEVEL255,REMATCH "$V"
  unset R3_HACK_V10
  python3 "$W/tools/addons_hack.py"; echo "addons exit $?"
  python3 "$W/tools/finish_hack.py"; echo "finish exit $?"
  for c in "builds LERFH 3" "builds R 2" "builds LR 1" "builds H 1" "builds RH 1" "builds LEFH 1" "builds-mix RHp 1" "builds-mix RpH 1" "builds-v10 R 1" "builds-v10 LR 1"; do
    set -- $c; python3 "$W/tools/check_builds_r3.py" "$O/$1" "$2" "$3" | grep -E "TOTAL|FAIL|failures [1-9]"; echo "check $1/$2 exit ${PIPESTATUS[0]}"
  done
  (cd "$O" && find . -type f ! -name SHA1SUMS -print0 | sort -z | xargs -0 sha1sum > SHA1SUMS); echo "sha1sums $(wc -l < "$O/SHA1SUMS")"
  echo "end $(date -Is)"
} > "$W/build-r3.log" 2>&1
touch "$W/DONE-r3"
