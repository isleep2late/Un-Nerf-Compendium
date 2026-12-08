#!/bin/bash
set -euo pipefail
cd "$(dirname "$0")"
OUT="${1:?usage: build.sh <new out folder> [recipe folder]}"
REC="${2:-$OUT/recipes}"
WORK="${PLA_WORK:-/home/gyarados/AI/is2l-cloud/unc-gbjp/work/postgame/switch-gen89}"
BLOCKS=()
BLOCKS+=(B3)
BLOCKS+=(LEVEL255)
BLOCKS+=(FACILITY255)
BLOCKS+=(FACILITYHACKMONS)
BLOCKS+=(RANKFILTER)
PYTHONPATH="$WORK/tools/scripts" python3 unify.py --extract "$WORK/extract/pla" --out "$OUT" --recipes "$REC" "${BLOCKS[@]}"
