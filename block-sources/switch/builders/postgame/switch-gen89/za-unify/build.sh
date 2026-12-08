#!/bin/bash
set -euo pipefail
cd "$(dirname "$0")"
OUT="${1:?usage: build.sh <new out folder>}"
WORK="${ZA_WORK:-/home/gyarados/AI/is2l-cloud/unc-gbjp/work/postgame/switch-gen89}"
BLOCKS=()
BLOCKS+=(LEVEL255)
BLOCKS+=(EVTOTAL)
PYTHONPATH="$WORK/tools/scripts" python3 unify.py --extract "$WORK/extract/za" --out "$OUT" "${BLOCKS[@]}"
