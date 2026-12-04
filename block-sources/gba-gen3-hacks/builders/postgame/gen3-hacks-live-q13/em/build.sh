#!/usr/bin/env bash
# UNTESTED DRAFT. Lane K3 (2026-12-02): REMATCH and FACILITYHACKMONS have a LIVE/POOL sub-switch (below).
# Earlier text: The UNC source switch for lane K2 blocks on Emerald-based hacks (supersedes lanes X2 and H3; K2 changes PIECES and FACILITY255).
# Each block is one line and on by default; comment a line out to leave that block out of the build.
# Heavy: run as /home/gyarados/AI/is2l-cloud/results-logs/slot2.sh bash build.sh
set -u
W=/home/gyarados/AI/is2l-cloud/unc-gbjp/work/postgame/gen3-hacks-live-q13/em

BLOCKS=()
BLOCKS+=(PIECES)
BLOCKS+=(REMATCH)
BLOCKS+=(FACILITY255)
BLOCKS+=(FACILITYHACKMONS)

# Sub-switch of REMATCH and FACILITYHACKMONS (lane K3): LIVE (default) generates every team/set in the game at battle
# start (rematch/livegen's Thumb blob + this hack's own table from gen3-hacks-live/tables, seeded from the game's
# Random); POOL is the earlier lane's build with the baked teams/pool, byte for byte. Change LIVE to POOL on a line.
REMATCH_MODE=LIVE
FACILITYHACKMONS_MODE=LIVE
export K3_REMATCH_MODE=${K3_REMATCH_MODE:-$REMATCH_MODE} K3_FH_MODE=${K3_FH_MODE:-$FACILITYHACKMONS_MODE}

if [ -n "${X2_BLOCKS+x}" ]; then read -ra BLOCKS <<< "$X2_BLOCKS"; fi
HACKS=${X2_HACKS:-"inclement lazarus seaglass scorched-silver tre-johto super-mariomon"}
combo=$(IFS=+; echo "${BLOCKS[*]-none}")@REMATCH-$K3_REMATCH_MODE,FACILITYHACKMONS-$K3_FH_MODE
O=${X2_OUT:-$W/out/source}/${combo:-none}
mkdir -p "$O"
export TMPDIR=${TMPDIR:-/tmp}
{
  echo "start $(date '+%F %T') blocks=${BLOCKS[*]-} hacks=$HACKS"
  python3 -I "$W/tools/x2.py" --gen "$W/out/gen" --build "$W/build" --out "$O" --blocks "${BLOCKS[*]-}" $HACKS
  echo "rc=$? end $(date '+%F %T')"
} > "$O/build.log" 2>&1
tail -10 "$O/build.log"
