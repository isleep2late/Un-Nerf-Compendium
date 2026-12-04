#!/usr/bin/env bash
# UNTESTED DRAFT - is2l UNC LIVE sub-switch for the Switch native games (lane W5-switch-native, 2026-12-02).
# Usage: build_w5.sh <new out folder>   (run through results-logs/slot2.sh)
#
# The block switch: each of REMATCH and FACILITYHACKMONS has a sub-switch LIVE (default: the team/set is generated in
# the game at battle start from the game's own RNG by the is2l livegen subsdk9 module) or POOL (the baked
# teams/sets, exactly as built before). Change a line below to POOL to make that block's recipe use the baked tables.
# Both variants are always built as add-ons (REMATCH / REMATCH@POOL, FACILITYHACKMONS / FACILITYHACKMONS@POOL).
REMATCH_VARIANT=LIVE
FACILITYHACKMONS_VARIANT=LIVE
set -euo pipefail
H=$(cd "$(dirname "$0")" && pwd)
OUT=${1:?new out folder}
[ -e "$OUT" ] && { echo "refusing an existing folder" >&2; exit 2; }
python3 "$H/tools/build_core.py" "$H/build/core"
for g in sword shield; do
  python3 "$H/tools/fbtower.py" "$H/../swsh-q8/out-20261202-q8b/layers/addons/$g/FACILITYHACKMONS/atmosphere/contents/$( [ $g = sword ] && echo 0100ABF008968000 || echo 01008DB008C2C000)/romfs/bin/field/param/battle_tower/battle_tower_poke_table.bin" "$H/build/core/$g/battle_tower_poke_table.live.bin"
done
python3 "$H/tools/emu_live.py" "$H/build/core" "$OUT/logs"
python3 "$H/tools/build_layers.py" "$H/build/core" "$OUT/tmp-layers"
mv "$OUT/tmp-layers"/* "$OUT"/ && rmdir "$OUT/tmp-layers"
python3 "$H/tools/recipe.py" "$OUT" REMATCH=$REMATCH_VARIANT FACILITYHACKMONS=$FACILITYHACKMONS_VARIANT
