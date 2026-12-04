#!/usr/bin/env bash
# UNTESTED DRAFT. Run as: /home/gyarados/AI/is2l-cloud/results-logs/slot2.sh bash gate.sh
set -u
W=/home/gyarados/AI/is2l-cloud/unc-gbjp/work/postgame/gen3-hacks-h1
H="unbound unbound-za radical-red gaia odyssey vega ghost-grey inclement scorched-silver super-mariomon tre-johto heart-and-soul lazarus seaglass soulgold-gba elite-redux"
python3 -I "$W/tools/pkg.py" --out "$W/out/hacks" --blocks "LEVEL255 EVTOTAL" $H > "$W/gate.out" 2>&1; rc=$?
R8B_BLOCKS="" R8B_HACKS="$H" R8B_OUT="$W/out/source" bash "$W/build.sh" >> "$W/gate.out" 2>&1
python3 -I "$W/tools/merge.py" "$W/out" >> "$W/gate.out" 2>&1
tail -20 "$W/gate.out"; exit $rc
