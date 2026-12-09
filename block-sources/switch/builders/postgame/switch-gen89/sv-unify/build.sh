#!/bin/bash
set -euo pipefail
cd "$(dirname "$0")"
OUT="${1:?usage: build.sh <new out folder> <clean inner files folder> [recipe folder]}"
CLEAN="${2:?clean inner files folder (clean-<game>/ from nxtool trpfs-extract)}"
REC="${3:-$OUT/recipes}"
WORK="${SV_WORK:-/home/gyarados/AI/is2l-cloud/unc-gbjp/work/postgame/switch-gen89}"
BLOCKS=()
BLOCKS+=(DENERF)
BLOCKS+=(CATCHEVERY)
BLOCKS+=(B3)
BLOCKS+=(LEVEL255)
BLOCKS+=(EVTOTAL)
BLOCKS+=(REMATCH)
BLOCKS+=(FACILITY255)
BLOCKS+=(FACILITYHACKMONS)
BLOCKS+=(GYMTEAMS)
BLOCKS+=(PCEVENTS)
export PATH=$HOME/.dotnet:$PATH TMPDIR="${TMPDIR:-/tmp}"
PYTHONPATH="$WORK/tools/scripts:$WORK/caps/tools" python3 unify.py --extract "$WORK/extract" --clean "$CLEAN" --out "$OUT" --recipes "$REC" "${BLOCKS[@]}"
