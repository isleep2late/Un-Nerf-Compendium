#!/usr/bin/env bash
# UNTESTED DRAFT (2026-12-02). Gen 3 Un-Nerf blocks (Ruby, Sapphire, Emerald, FireRed, LeafGreen).
# Each block is one line. Comment a line out to leave that block out of the build; all are on by default.
# The REMATCH ladder (100, 100, 150, 200, 250, 255, then 255) and the team count are at the top of q7.py.
set -u
W=/home/gyarados/AI/is2l-cloud/unc-gbjp/work/postgame/gen3-r8a

BLOCKS=()
BLOCKS+=(LEVEL255)
BLOCKS+=(EVTOTAL)
BLOCKS+=(REMATCH)
BLOCKS+=(FACILITY255)
BLOCKS+=(FACILITYHACKMONS)

if [ -n "${Q7_BLOCKS+x}" ]; then read -ra BLOCKS <<< "$Q7_BLOCKS"; fi
GAMES=${Q7_GAMES:-"fr lg ruby sapphire emerald"}
combo=$(IFS=+; echo "${BLOCKS[*]-}"); [ -z "$combo" ] && combo=none
O=${Q7_OUT:-$W/out-r8a/source}/$combo
mkdir -p "$O" "$W/build"
{
  echo "start $(date '+%F %T') blocks=${BLOCKS[*]-}"
  python3 -I "$W/q7.py" $GAMES --blocks "${BLOCKS[*]-}" --out "$O" --build "$W/build"
  echo "rc=$? end $(date '+%F %T')"
} > "$O/build.log" 2>&1
tail -7 "$O/build.log"
