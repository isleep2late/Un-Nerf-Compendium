#!/usr/bin/env bash
# UNTESTED DRAFT. The UNC source switch for the Gen 3 hack blocks (lane R8b, extended by lane H1: the five modern hacks and the R8a width fix).
# Each block is one line and on by default; comment a line out to leave that block out of the build.
# Heavy: run as /home/gyarados/AI/is2l-cloud/results-logs/slot2.sh bash build.sh
set -u
W=/home/gyarados/AI/is2l-cloud/unc-gbjp/work/postgame/gen3-hacks-h1

BLOCKS=()
BLOCKS+=(LEVEL255)
BLOCKS+=(EVTOTAL)

if [ -n "${R8B_BLOCKS+x}" ]; then read -ra BLOCKS <<< "$R8B_BLOCKS"; fi
HACKS=${R8B_HACKS:-"unbound unbound-za radical-red gaia odyssey vega ghost-grey inclement scorched-silver super-mariomon tre-johto heart-and-soul lazarus seaglass soulgold-gba elite-redux"}
combo=$(IFS=+; echo "${BLOCKS[*]-none}")
O=${R8B_OUT:-$W/out/source}/${combo:-none}
mkdir -p "$O"
{
  echo "start $(date '+%F %T') blocks=${BLOCKS[*]-} hacks=$HACKS"
  python3 -I "$W/tools/pkg.py" --out "$O" --blocks "${BLOCKS[*]-}" $HACKS
  echo "rc=$? end $(date '+%F %T')"
} > "$O/build.log" 2>&1
tail -14 "$O/build.log"
