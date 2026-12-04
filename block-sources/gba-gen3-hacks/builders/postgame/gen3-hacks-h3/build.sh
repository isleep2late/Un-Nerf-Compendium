#!/usr/bin/env bash
# UNTESTED DRAFT. The UNC source switch for lane H3's blocks on Emerald-based hacks.
# Each block is one line and on by default; comment a line out to leave that block out of the build.
# Heavy: run as /home/gyarados/AI/is2l-cloud/results-logs/slot2.sh bash build.sh
set -u
W=/home/gyarados/AI/is2l-cloud/unc-gbjp/work/postgame/gen3-hacks-h3

BLOCKS=()
BLOCKS+=(REMATCH)
BLOCKS+=(FACILITY255)
BLOCKS+=(FACILITYHACKMONS)

if [ -n "${H3_BLOCKS+x}" ]; then read -ra BLOCKS <<< "$H3_BLOCKS"; fi
HACKS=${H3_HACKS:-"inclement lazarus seaglass scorched-silver tre-johto super-mariomon"}
combo=$(IFS=+; echo "${BLOCKS[*]-none}")
O=${H3_OUT:-$W/out/source}/${combo:-none}
mkdir -p "$O"
export TMPDIR=${TMPDIR:-/tmp}
{
  echo "start $(date '+%F %T') blocks=${BLOCKS[*]-} hacks=$HACKS"
  python3 -I "$W/tools/h3.py" --gen "$W/out/gen" --build "$W/build" --out "$O" --blocks "${BLOCKS[*]-}" $HACKS
  echo "rc=$? end $(date '+%F %T')"
} > "$O/build.log" 2>&1
tail -10 "$O/build.log"
