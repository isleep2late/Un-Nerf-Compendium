#!/usr/bin/env bash
# UNTESTED DRAFT. Lane P2 (2026-12-02): lane K3's switch, built from gen3-hacks-live-p2/x3; Heart & Soul's
# FACILITYHACKMONS LIVE also generates the Battle Dome and Battle Factory sets on the fly (tools/p2df.py).
# UNTESTED DRAFT. Lane K3 (2026-12-02): REMATCH and FACILITYHACKMONS have a LIVE/POOL sub-switch (below).
# Earlier text: The UNC source switch for lane K1's blocks (lane X3's four, now complete, plus CHOICES) on
# Heart & Soul, SoulGold GBA and Elite Redux. Each block is one line and on by default; comment a line out to leave
# that block out of the build. LEVEL255/EVTOTAL stay separate add-ons (lane H1; SoulGold: h1fix/, rebuilt here).
# Heavy: run as /home/gyarados/AI/is2l-cloud/results-logs/slot2.sh bash build.sh
set -u
W=/home/gyarados/AI/is2l-cloud/unc-gbjp/work/postgame/gen3-hacks-live-p2-l2/x3
K3=/home/gyarados/AI/is2l-cloud/unc-gbjp/work/postgame/gen3-hacks-live-l2/x3

BLOCKS=()
BLOCKS+=(REMATCH)
BLOCKS+=(FACILITY255)
BLOCKS+=(FACILITYHACKMONS)
BLOCKS+=(PIECES)
BLOCKS+=(CHOICES)

# Sub-switch of REMATCH and FACILITYHACKMONS (lane K3): LIVE (default) generates every team/set in the game at battle
# start (rematch/livegen's Thumb blob + this hack's own table from gen3-hacks-live/tables, seeded from the game's
# Random); POOL is the earlier lane's build with the baked teams/pool, byte for byte. Change LIVE to POOL on a line.
REMATCH_MODE=LIVE
FACILITYHACKMONS_MODE=LIVE
export K3_REMATCH_MODE=${K3_REMATCH_MODE:-$REMATCH_MODE} K3_FH_MODE=${K3_FH_MODE:-$FACILITYHACKMONS_MODE}

if [ -n "${K1_BLOCKS+x}" ]; then read -ra BLOCKS <<< "$K1_BLOCKS"; fi
HACKS=${K1_HACKS:-"heart-and-soul"}
combo=$(IFS=+; echo "${BLOCKS[*]-none}")@REMATCH-$K3_REMATCH_MODE,FACILITYHACKMONS-$K3_FH_MODE
O=${K1_OUT:-$W/out/source}/${combo:-none}
mkdir -p "$O"
export TMPDIR=${TMPDIR:-/tmp}
{
  echo "start $(date '+%F %T') blocks=${BLOCKS[*]-} hacks=$HACKS"
  python3 -I "$W/tools/k1.py" --gen "$K3/out/gen" --build "$W/build" --out "$O" --blocks "${BLOCKS[*]-}" $HACKS
  echo "rc=$? end $(date '+%F %T')"
} > "$O/build.log" 2>&1
tail -10 "$O/build.log"
