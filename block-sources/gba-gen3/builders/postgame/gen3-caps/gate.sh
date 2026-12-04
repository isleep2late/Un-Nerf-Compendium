#!/usr/bin/env bash
set -u
W=/home/gyarados/AI/is2l-cloud/unc-gbjp/work/postgame/gen3-caps
bash "$W/build.sh"
CAPS_BLOCKS="LEVEL255" bash "$W/build.sh"
CAPS_BLOCKS="EVTOTAL" bash "$W/build.sh"
CAPS_BLOCKS="" bash "$W/build.sh"
python3 -I "$W/gate.py"
