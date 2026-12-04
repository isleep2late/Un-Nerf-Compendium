#!/usr/bin/env bash
# UNTESTED DRAFT. The UNC source switch for lane K2 blocks on Emerald-based hacks (supersedes lanes X2 and H3; K2 changes PIECES and FACILITY255).
# Each block is one line and on by default; comment a line out to leave that block out of the build.
# Heavy: run as /home/gyarados/AI/is2l-cloud/results-logs/slot2.sh bash build.sh
set -u
W=/home/gyarados/AI/is2l-cloud/unc-gbjp/work/postgame/gen3-hacks-k2

BLOCKS=()
BLOCKS+=(PIECES)
BLOCKS+=(REMATCH)
BLOCKS+=(FACILITY255)
BLOCKS+=(FACILITYHACKMONS)

if [ -n "${X2_BLOCKS+x}" ]; then read -ra BLOCKS <<< "$X2_BLOCKS"; fi
HACKS=${X2_HACKS:-"inclement lazarus seaglass scorched-silver tre-johto super-mariomon"}
combo=$(IFS=+; echo "${BLOCKS[*]-none}")
O=${X2_OUT:-$W/out/source}/${combo:-none}
mkdir -p "$O"
export TMPDIR=${TMPDIR:-/tmp}
{
  echo "start $(date '+%F %T') blocks=${BLOCKS[*]-} hacks=$HACKS"
  python3 -I "$W/tools/x2.py" --gen "$W/out/gen" --build "$W/build" --out "$O" --blocks "${BLOCKS[*]-}" $HACKS
  echo "rc=$? end $(date '+%F %T')"
} > "$O/build.log" 2>&1
tail -10 "$O/build.log"
