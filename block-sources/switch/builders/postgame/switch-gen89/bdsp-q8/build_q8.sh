#!/bin/bash
# UNTESTED DRAFT (2026-12-02). is2l UNC blocks for Brilliant Diamond / Shining Pearl 1.3.0.
# One line per block, all on by default. Comment a line out (#) to leave that block out, then run:
#   build_q8.sh <new output folder>
# The script refuses an existing folder. Heavy: run it through results-logs/slot2.sh.
set -euo pipefail
OUT=${1:?usage: build_q8.sh <new output folder>}
BLOCKS=()
BLOCKS+=(STARTERS)          # Lake Verity: the two starters you did not pick stay in the briefcase (A to take, optional)
BLOCKS+=(BOTHOPTIONS)       # Grand Underground: Skull and Armor Fossil both diggable in both versions
BLOCKS+=(LEGENDS)           # legendaries / statics battled or caught before come back at every Hall of Fame entry
BLOCKS+=(REMATCH)           # Gym Leaders, Elite Four, Champion: generated teams, level ladder, TM again on a win
BLOCKS+=(LEVEL255)          # level cap 255 (growth curves continue past 100)
BLOCKS+=(EVTOTAL)           # EV total 510 -> 1512 (252 in every stat)
BLOCKS+=(FACILITY255)       # Battle Tower opponents level 255; your own team keeps its level (needs LEVEL255)
BLOCKS+=(FACILITYHACKMONS)  # Battle Tower opponents use the generated hackmons set pool
HERE=$(cd "$(dirname "$0")" && pwd)
export Q8TMP=$HERE/tmp
exec "$HERE/tools/venv/bin/python" -I "$HERE/tools/q8build.py" build "$OUT" "${BLOCKS[@]}"
