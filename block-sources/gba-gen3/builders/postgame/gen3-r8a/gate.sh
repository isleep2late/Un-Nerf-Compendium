#!/usr/bin/env bash
# UNTESTED DRAFT. Run as: results-logs/slot2.sh bash gate.sh
set -u
W=/home/gyarados/AI/is2l-cloud/unc-gbjp/work/postgame/gen3-r8a
bash "$W/build.sh"
Q7_BLOCKS="REMATCH FACILITY255 FACILITYHACKMONS" bash "$W/build.sh"
Q7_BLOCKS="" bash "$W/build.sh"
python3 -I "$W/gate.py" > "$W/gate.out" 2>&1; rc=$?
tail -3 "$W/gate.out"; exit $rc
