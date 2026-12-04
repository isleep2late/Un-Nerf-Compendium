#!/bin/bash
# UNC Switch Gens 8-9 build (round 7 + lane W6 team-source switch). One line per block: comment a line out to leave that block out.
# LEVEL255 / EVTOTAL come from ../caps/recipes (round 6); REMATCH / FACILITY255 / FACILITYHACKMONS from src/*_blocks.py.
set -euo pipefail
cd "$(dirname "$0")"
OUT="${1:?usage: build_q7.sh <new output folder>}"
# Team source of REMATCH / FACILITYHACKMONS (Scarlet/Violet club room + Academy Ace Tournament, Legends: Arceus Reverie):
#   POOL = baked teams (default: see README, the game's scripts cannot write an opponent party);
#   LIVE = livegen.lua generates each team at battle start and hands it to IS2L_LIVE_WRITE.
export IS2L_GEN_MODE=${IS2L_GEN_MODE:-POOL}
BLOCKS=()
BLOCKS+=(LEVEL255)
BLOCKS+=(EVTOTAL)
BLOCKS+=(REMATCH)
BLOCKS+=(FACILITY255)
BLOCKS+=(FACILITYHACKMONS)
python3 tools/q7build.py "$OUT" "${BLOCKS[@]}"
