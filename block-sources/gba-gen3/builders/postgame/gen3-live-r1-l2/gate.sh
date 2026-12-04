#!/usr/bin/env bash
# UNTESTED DRAFT. Run as: results-logs/slot2.sh bash gate.sh
set -u
export Q7_GAMES=emerald TL_GAMES=emerald
W=/home/gyarados/AI/is2l-cloud/unc-gbjp/work/postgame/gen3-live-r1-l2
bash "$W/build.sh"
Q7_BLOCKS="REMATCH FACILITY255 FACILITYHACKMONS" bash "$W/build.sh"
Q7_BLOCKS="" bash "$W/build.sh"
Q7_REMATCH_MODE=POOL Q7_FH_MODE=POOL bash "$W/build.sh"
python3 "$W/gate.py" > "$W/gate.out" 2>&1; rc=$?
python3 "$W/tools/test_live.py" 40 > "$W/test_live.out" 2>&1 || rc=1
tail -3 "$W/gate.out"; tail -3 "$W/test_live.out"; exit $rc
