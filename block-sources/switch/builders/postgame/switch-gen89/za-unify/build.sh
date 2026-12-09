#!/bin/bash
set -euo pipefail
cd "$(dirname "$0")"
OUT="${1:?usage: build.sh <new out folder> [clean inner files folder] [recipe folder]}"
WORK="${ZA_WORK:-/home/gyarados/AI/is2l-cloud/unc-gbjp/work/postgame/switch-gen89}"
CLEAN="${2:-}"
REC="${3:-$OUT/recipes}"
BLOCKS=()
BLOCKS+=(LEVEL255)
BLOCKS+=(EVTOTAL)
BLOCKS+=(REMATCH)
BLOCKS+=(FACILITY255)
BLOCKS+=(FACILITYHACKMONS)
BLOCKS+=(PCEVENTS)
if [ -n "${ZA_BLOCKS:-}" ]; then read -r -a BLOCKS <<< "$ZA_BLOCKS"; fi
if [ -z "$CLEAN" ]; then
  CLEAN="$OUT.clean"
  "$WORK/tools/nxtool.sh" trpfs-extract "$WORK/extract/za/romfs-base" "$WORK/tools/src/PokeDocs/ZA/Hashlists/FileSystem/hashes_inside_fd.txt" "$CLEAN" '^(world/ik_data/trainer/trdata/|world/ik_data/field/pokemon/pokemon_data/|ik_event/bin/trigger/map/trigger_map_t2\.bin$|ik_event/bin/flag/event_flag\.bin$)' > /dev/null
fi
PYTHONPATH="$WORK/tools/scripts:$WORK/caps/tools" python3 -B unify.py --extract "$WORK/extract/za" --clean "$CLEAN" --out "$OUT" --recipes "$REC" --tag "${ZA_TAG:-unify-20261209}" "${BLOCKS[@]}"
