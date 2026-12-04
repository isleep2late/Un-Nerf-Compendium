#!/usr/bin/env bash
# UNTESTED DRAFT. Lane K3 (2026-12-02): REMATCH and FACILITYHACKMONS have a LIVE/POOL sub-switch (below).
# Earlier text: The UNC source switch for the lane H2 blocks plus X1 CHOICES (Gen 3 FireRed-family hacks; X1 rebuild).
# Each block is one line and on by default; comment a line out to leave that block out of the build.
# LEVEL255 / EVTOTAL for these hacks are lane R8b's (gen3-hacks-r8b/build.sh) and stack with these.
# Heavy: run as /home/gyarados/AI/is2l-cloud/results-logs/slot2.sh bash build.sh
set -u
W=/home/gyarados/AI/is2l-cloud/unc-gbjp/work/postgame/gen3-hacks-live-q13/fr

BLOCKS=()
BLOCKS+=(PIECES)
BLOCKS+=(REMATCH)
BLOCKS+=(FACILITY255)
BLOCKS+=(FACILITYHACKMONS)
BLOCKS+=(CHOICES)          # X1: hack-specific starters and either/or gifts, optional and quiet

# Sub-switch of REMATCH and FACILITYHACKMONS (lane K3): LIVE (default) generates every team/set in the game at battle
# start (rematch/livegen's Thumb blob + this hack's own table from gen3-hacks-live/tables, seeded from the game's
# Random); POOL is the earlier lane's build with the baked teams/pool, byte for byte. Change LIVE to POOL on a line.
REMATCH_MODE=LIVE
FACILITYHACKMONS_MODE=LIVE
export K3_REMATCH_MODE=${K3_REMATCH_MODE:-$REMATCH_MODE} K3_FH_MODE=${K3_FH_MODE:-$FACILITYHACKMONS_MODE}

if [ -n "${X1_BLOCKS+x}" ]; then read -ra BLOCKS <<< "$X1_BLOCKS"; fi
HACKS=${X1_HACKS:-"unbound unbound-za radical-red gaia odyssey vega ghost-grey"}
combo=$(IFS=+; echo "${BLOCKS[*]-none}")@REMATCH-$K3_REMATCH_MODE,FACILITYHACKMONS-$K3_FH_MODE
O=${X1_OUT:-$W/out/source}/${combo:-none}
mkdir -p "$O"
{
  echo "start $(date '+%F %T') blocks=${BLOCKS[*]-} hacks=$HACKS"
  python3 "$W/tools/h2.py" --out "$O" --blocks "${BLOCKS[*]-}" $HACKS
  echo "rc=$? end $(date '+%F %T')"
} > "$O/build.log" 2>&1
tail -12 "$O/build.log"
