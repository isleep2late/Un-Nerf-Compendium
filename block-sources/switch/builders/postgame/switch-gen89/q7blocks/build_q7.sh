#!/bin/bash
# UNC Switch Gens 8-9 build (round 7). One line per block: comment a line out to leave that block out.
# LEVEL255 / EVTOTAL come from ../caps/recipes (round 6); REMATCH / FACILITY255 / FACILITYHACKMONS from src/*_blocks.py.
set -euo pipefail
cd "$(dirname "$0")"
OUT="${1:?usage: build_q7.sh <new output folder>}"
BLOCKS=()
BLOCKS+=(LEVEL255)
BLOCKS+=(EVTOTAL)
BLOCKS+=(REMATCH)
BLOCKS+=(FACILITY255)
BLOCKS+=(FACILITYHACKMONS)
python3 tools/q7build.py "$OUT" "${BLOCKS[@]}"
