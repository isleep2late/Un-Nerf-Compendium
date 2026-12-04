#!/bin/bash
# UNC Switch Gen 8 build, round 8 (Sword / Shield). One line per block: comment a line out to leave that block out.
# LEVEL255 / EVTOTAL come from ../caps/recipes (round 6); REMATCH from ../q7blocks/src/swsh_blocks.py (round 7);
# RETURNS = src/swsh_returns.py (legendaries back after the Champion, ROM side);
# FACILITY255 / FACILITYHACKMONS = round 7 parts + src/swsh_q8_blocks.py (Restricted Sparring, the Tower player team).
set -euo pipefail
cd "$(dirname "$0")"
OUT="${1:?usage: build_q8.sh <new output folder>}"
BLOCKS=()
BLOCKS+=(LEVEL255)
BLOCKS+=(EVTOTAL)
BLOCKS+=(REMATCH)
BLOCKS+=(FACILITY255)
BLOCKS+=(FACILITYHACKMONS)
BLOCKS+=(RETURNS)
python3 tools/q8build.py recipe "$OUT" "${BLOCKS[@]}"
