#!/usr/bin/env bash
# UNTESTED DRAFT (2026-12-02). Gen 3 Un-Nerf blocks (LIVE/POOL sub-switch: lane W2-gen3) (Ruby, Sapphire, Emerald, FireRed, LeafGreen).
# Each block is one line. Comment a line out to leave that block out of the build; all are on by default.
# The REMATCH ladder (100, 100, 150, 200, 250, 255, then 255) and the team count are at the top of q7.py.
set -u
W=/home/gyarados/AI/is2l-cloud/unc-gbjp/work/postgame/gen3-live-k4-l2

BLOCKS=()
BLOCKS+=(LEVEL255)
BLOCKS+=(EVTOTAL)
BLOCKS+=(REMATCH)
BLOCKS+=(FACILITY255)
BLOCKS+=(FACILITYHACKMONS)

# Sub-switch of REMATCH and FACILITYHACKMONS (lane W2-gen3): LIVE (default) generates every team/set in the game at
# battle start (rematch/livegen generator + the game's table, seeded from the game's Random()); POOL is the round 7-8
# build with the baked teams/pool, byte for byte. Change LIVE to POOL on a line to use the baked tables for that block.
REMATCH_MODE=LIVE
FACILITYHACKMONS_MODE=LIVE

if [ -n "${Q7_BLOCKS+x}" ]; then read -ra BLOCKS <<< "$Q7_BLOCKS"; fi
REMATCH_MODE=${Q7_REMATCH_MODE:-$REMATCH_MODE}
FACILITYHACKMONS_MODE=${Q7_FH_MODE:-$FACILITYHACKMONS_MODE}
GAMES=${Q7_GAMES:-"fr lg ruby sapphire emerald"}
combo=$(IFS=+; echo "${BLOCKS[*]-}"); [ -z "$combo" ] && combo=none
combo="$combo@REMATCH-$REMATCH_MODE,FACILITYHACKMONS-$FACILITYHACKMONS_MODE"
O=${Q7_OUT:-$W/out-live/source}/$combo
mkdir -p "$O" "$W/build"
{
  echo "start $(date '+%F %T') blocks=${BLOCKS[*]-}"
  python3 -I "$W/q7.py" $GAMES --blocks "${BLOCKS[*]-}" --out "$O" --build "$W/build" --rematch-mode "$REMATCH_MODE" --fh-mode "$FACILITYHACKMONS_MODE"
  echo "rc=$? end $(date '+%F %T')"
} > "$O/build.log" 2>&1
tail -7 "$O/build.log"
