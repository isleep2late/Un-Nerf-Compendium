#!/bin/bash
# UNTESTED DRAFT (is2l quant8 R8d): UNC blocks for Let's Go Pikachu / Eevee 1.0.2 (and the Polished Pikachu +
# Enhanced Eevee hack). One BLOCKS+= line per block, all on by default; comment a line out to leave that block out.
# Usage: build_q8.sh <new output folder> [retail|hack]
set -euo pipefail
cd "$(dirname "$(readlink -f "$0")")"
BLOCKS=()
BLOCKS+=(LEVEL255)     # max level 255 (ExeFS code patch); experience past 100 follows each growth curve
BLOCKS+=(REMATCH)      # post-Champion Gym Leader / Elite Four / Champion rematches with generated teams, ladder 100..255
BLOCKS+=(GYMTEAMS)
BLOCKS+=(EVTOTAL)
BLOCKS+=(FACILITY255)
BLOCKS+=(PCEVENTS)
BLOCKS+=(GIFTSBOTH)    # both Mt. Moon fossils and both Fighting Dojo Pokemon (the other stays, optional and quiet)
python3 -B tools/l255build.py
python3 -B tools/evbuild.py
python3 -B tools/q8build.py "$1" "${2:-retail}" "${BLOCKS[@]}"
