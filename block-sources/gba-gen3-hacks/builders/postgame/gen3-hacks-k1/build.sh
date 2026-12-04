#!/usr/bin/env bash
# UNTESTED DRAFT. The UNC source switch for lane K1's blocks (lane X3's four, now complete, plus CHOICES) on
# Heart & Soul, SoulGold GBA and Elite Redux. Each block is one line and on by default; comment a line out to leave
# that block out of the build. LEVEL255/EVTOTAL stay separate add-ons (lane H1; SoulGold: h1fix/, rebuilt here).
# Heavy: run as /home/gyarados/AI/is2l-cloud/results-logs/slot2.sh bash build.sh
set -u
W=/home/gyarados/AI/is2l-cloud/unc-gbjp/work/postgame/gen3-hacks-k1

BLOCKS=()
BLOCKS+=(REMATCH)
BLOCKS+=(FACILITY255)
BLOCKS+=(FACILITYHACKMONS)
BLOCKS+=(PIECES)
BLOCKS+=(CHOICES)

if [ -n "${K1_BLOCKS+x}" ]; then read -ra BLOCKS <<< "$K1_BLOCKS"; fi
HACKS=${K1_HACKS:-"heart-and-soul soulgold-gba elite-redux"}
combo=$(IFS=+; echo "${BLOCKS[*]-none}")
O=${K1_OUT:-$W/out/source}/${combo:-none}
mkdir -p "$O"
export TMPDIR=${TMPDIR:-/tmp}
{
  echo "start $(date '+%F %T') blocks=${BLOCKS[*]-} hacks=$HACKS"
  python3 -I "$W/tools/k1.py" --gen "$W/out/gen" --build "$W/build" --out "$O" --blocks "${BLOCKS[*]-}" $HACKS
  echo "rc=$? end $(date '+%F %T')"
} > "$O/build.log" 2>&1
tail -10 "$O/build.log"
