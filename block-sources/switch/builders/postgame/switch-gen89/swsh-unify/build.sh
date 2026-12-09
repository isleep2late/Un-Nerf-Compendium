#!/bin/bash
set -euo pipefail
cd "$(dirname "$0")"
OUT="${1:?usage: build.sh <new out folder> [recipe folder]}"
REC="${2:-$OUT/recipes}"
WORK="${SWSH_WORK:-/home/gyarados/AI/is2l-cloud/unc-gbjp/work/postgame/switch-gen89}"
BLOCKS=()
BLOCKS+=(FORMEPERSIST)
BLOCKS+=(NOTOWERCLAUSE)
BLOCKS+=(DYNAMAXCANDY)
BLOCKS+=(CATCHEVERY)
BLOCKS+=(DIGLETT)
BLOCKS+=(B3)
BLOCKS+=(RETURNS)
BLOCKS+=(LEVEL255)
BLOCKS+=(EVTOTAL)
BLOCKS+=(FACILITY255)
BLOCKS+=(FACILITYHACKMONS)
BLOCKS+=(REMATCH)
BLOCKS+=(GYMTEAMS)
BLOCKS+=(PCEVENTS)
BLOCKS+=(RECURGIFTS)
python3 unify.py --extract "$WORK/extract" --work "$WORK" --out "$OUT" --recipes "$REC" --tag unify-20261209 "${BLOCKS[@]}"
