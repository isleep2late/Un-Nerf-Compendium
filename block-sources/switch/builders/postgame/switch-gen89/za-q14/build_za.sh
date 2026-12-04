#!/bin/bash
# UNTESTED DRAFT (2026-12-03). is2l UNC blocks for Pokemon Legends: Z-A 1.0.0 / 1.0.1 (same main).
# One line per block, all on by default. Comment a line out (#) to leave that block out, then run:
#   build_za.sh <new output folder>
# Refuses an existing folder. Run through results-logs/slot2.sh.
set -euo pipefail
OUT=${1:?usage: build_za.sh <new output folder>}
BLOCKS=()
BLOCKS+=(LEVEL255)   # level cap 255; past 100 the experience follows each growth curve's formula
BLOCKS+=(EVTOTAL)    # EV total 510 -> 1512 (252 in every stat); per-stat 252 stays
HERE=$(cd "$(dirname "$0")" && pwd)
exec "$HERE/../bdsp-q8/tools/venv/bin/python" -I "$HERE/tools/zabuild.py" build "$OUT" "${BLOCKS[@]}"
