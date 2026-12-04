#!/bin/bash
set -euo pipefail
HERE=$(cd "$(dirname "$0")" && pwd)
MOD=$(dirname "$HERE")
WORK=$(dirname "$MOD")
OUT=${1:?usage: build_data.sh <out folder name>}
NX=$WORK/tools/nxtool.sh
SRC_ID=$(python3 -I -c "import json,sys;print(json.load(open(sys.argv[1]))['source_id'])" "$MOD/spec/eternatus_encounter.json")
NEW_ID=$(python3 -I -c "import json,sys;print(json.load(open(sys.argv[1]))['new_id'])" "$MOD/spec/eternatus_encounter.json")
SCN=$(python3 -I -c "import json,sys;print(json.load(open(sys.argv[1]))['scenario'])" "$MOD/spec/eternatus_encounter.json")
for pair in sword:0100ABF008968000 shield:01008DB008C2C000; do
  ver=${pair%%:*}; tid=${pair##*:}
  bin=$WORK/extract/$ver/romfs/bin
  dst=$MOD/$OUT/$ver/$tid/romfs/bin
  [ -d "$dst/script/amx" ] || { echo "run build.py with SWSH_OUT=$OUT first"; exit 1; }
  mkdir -p "$dst/script_event_data" "$dst/archive/field/resident"
  "$NX" swsh-encount-clone "$bin/script_event_data/event_encount_data.bin" "$dst/script_event_data/event_encount_data.bin" "$SRC_ID" "$NEW_ID" "$SCN"
  tmp=$(mktemp -d)
  "$NX" swsh-placement-apply "$bin/archive/field/resident/placement.gfpak" "$tmp/area.bin" "$MOD/spec/summit_tip.json" | tee "$tmp/apply.txt"
  entry=$(sed -n 's/^entry //p' "$tmp/apply.txt")
  mkdir "$tmp/dir"
  mv "$tmp/area.bin" "$tmp/dir/$entry"
  "$NX" gfpak-repack "$bin/archive/field/resident/placement.gfpak" "$tmp/dir" "$dst/archive/field/resident/placement.gfpak"
  "$NX" swsh-placement-dump "$dst/archive/field/resident/placement.gfpak" fnv:z_d0602 > "$tmp/after.json"
  "$NX" swsh-placement-dump "$bin/archive/field/resident/placement.gfpak" fnv:z_d0602 > "$tmp/before.json"
  python3 -I "$HERE/check_placement.py" "$tmp/before.json" "$tmp/after.json" "$MOD/spec/summit_tip.json"
  "$NX" swsh-placement-roundtrip "$dst/archive/field/resident/placement.gfpak"
  rm -rf "$tmp"
done
