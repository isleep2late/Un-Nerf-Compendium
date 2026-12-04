#!/bin/bash
# UNTESTED DRAFT builder (lanes D5-gen6-7, E1-gen7-rematch; copy by W4-gen6-7: POOL default + Gen 7 trainer-id clamp rows): source builds for every block mix, add-ons and proofs.
set -u
W=/home/gyarados/AI/is2l-cloud/unc-gbjp/work/postgame/gen67/live-w4
O="$W/out-post"
LOG="$W/build-post.log"
rm -f "$W/DONE-post"
{
  echo "start $(date -Is)"
  rm -rf "$O"; mkdir -p "$O/builds"
  run() { python3 "$W/tools/post67.py" --out "$O/builds/$1" --blocks "$2" ${3:-}; echo "build $1 exit $?"; }
  run base ""
  run L LEVEL255
  run E EVTOTAL
  run R REMATCH
  run H FACILITYHACKMONS
  run LF LEVEL255,FACILITY255
  run LR LEVEL255,REMATCH
  run LE LEVEL255,EVTOTAL
  run EH EVTOTAL,FACILITYHACKMONS
  run RH REMATCH,FACILITYHACKMONS
  run LERFH LEVEL255,EVTOTAL,REMATCH,FACILITY255,FACILITYHACKMONS "--signatures $O/post-signatures-rows.json"
  python3 "$W/tools/addons67.py"; echo "addons exit $?"
  python3 "$W/tools/finish67.py"; echo "finish exit $?"
  (cd "$O" && find . -type f ! -name SHA1SUMS -print0 | sort -z | xargs -0 sha1sum > SHA1SUMS); echo "sha1sums $(wc -l < "$O/SHA1SUMS")"
  echo "end $(date -Is)"
} > "$LOG" 2>&1
touch "$W/DONE-post"
