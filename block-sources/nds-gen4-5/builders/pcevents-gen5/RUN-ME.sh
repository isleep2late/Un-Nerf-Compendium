#!/bin/sh
set -e
H=$(cd "$(dirname "$0")" && pwd)
L=/home/gyarados/AI/is2l-cloud/results-logs
OUT=${OUT:-${TMPDIR:-/tmp}/pcevents-gen5}
ROM=${ROM:-"/home/gyarados/AI/Games/Pokemon/Pokemon Untouched ROMs/Black 2.nds"}
SAV=${SAV:-"/home/gyarados/AI/Games/Pokemon/Pokemon Untouched ROMs/Black 2.sav"}
mkdir -p "$OUT"
cp "$ROM" "$OUT/base.nds"
cp "$SAV" "$OUT/base.sav"
GAME=${GAME:-b2us} "$H/build.sh" "$OUT" "$OUT/base.nds" "$L/v105/events/events-black2-white2.tsv"
GAME=${GAME:-b2us} $L/slot2.sh "$H/prove-all.sh" "$OUT" "$OUT/base.sav"
cp "$OUT/base.sav" "$OUT/sv.sav"
SAVEOUT="$OUT/after.sav" GAME=${GAME:-b2us} TABLE="$OUT/${GAME:-b2us}.bin" EXPECT=receive $L/slot2.sh python3 -I "$H/prove.py" "$OUT/${GAME:-b2us}-release.nds" "$OUT/sv.sav" "$OUT/sv" release
export DOTNET_ROOT=/home/gyarados/.dotnet PATH=/home/gyarados/.dotnet:$PATH
$L/v105/ue1c/live/tools/si-bin/SaveInspect "$OUT/after.sav" | grep -E "party5|card[0-9]" | sed -E 's/ ot=[^ ]*//; s/ tid=[0-9]*//'
rm -f "$OUT"/*.sav "$OUT"/*.nds
