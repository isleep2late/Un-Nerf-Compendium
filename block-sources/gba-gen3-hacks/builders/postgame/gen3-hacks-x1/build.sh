#!/usr/bin/env bash
# UNTESTED DRAFT. The UNC source switch for the lane H2 blocks plus X1 CHOICES (Gen 3 FireRed-family hacks; X1 rebuild).
# Each block is one line and on by default; comment a line out to leave that block out of the build.
# LEVEL255 / EVTOTAL for these hacks are lane R8b's (gen3-hacks-r8b/build.sh) and stack with these.
# Heavy: run as /home/gyarados/AI/is2l-cloud/results-logs/slot2.sh bash build.sh
set -u
W=/home/gyarados/AI/is2l-cloud/unc-gbjp/work/postgame/gen3-hacks-x1

BLOCKS=()
BLOCKS+=(PIECES)
BLOCKS+=(REMATCH)
BLOCKS+=(FACILITY255)
BLOCKS+=(FACILITYHACKMONS)
BLOCKS+=(CHOICES)          # X1: hack-specific starters and either/or gifts, optional and quiet

if [ -n "${X1_BLOCKS+x}" ]; then read -ra BLOCKS <<< "$X1_BLOCKS"; fi
HACKS=${X1_HACKS:-"unbound unbound-za radical-red gaia odyssey vega ghost-grey"}
combo=$(IFS=+; echo "${BLOCKS[*]-none}")
O=${X1_OUT:-$W/out/source}/${combo:-none}
mkdir -p "$O"
{
  echo "start $(date '+%F %T') blocks=${BLOCKS[*]-} hacks=$HACKS"
  python3 "$W/tools/h2.py" --out "$O" --blocks "${BLOCKS[*]-}" $HACKS
  echo "rc=$? end $(date '+%F %T')"
} > "$O/build.log" 2>&1
tail -12 "$O/build.log"
