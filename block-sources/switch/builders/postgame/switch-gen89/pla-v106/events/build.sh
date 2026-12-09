#!/bin/bash
set -euo pipefail
E="$(cd "$(dirname "$0")" && pwd)"
W="${PLA_WORK:-/home/gyarados/AI/is2l-cloud/unc-gbjp/work/postgame/switch-gen89}"
O="${1:?usage: build.sh <new out folder>}"
[ -e "$O" ] && { echo "$O exists"; exit 1; }
mkdir -p "$O/work"
X=$W/extract/pla/romfs
N=$W/tools/nxtool.sh
L=$W/tools/lua-5.3.6/lua
J=$W/tools/src/unluac/build/unluac.jar
LATR="${LATR:-/home/gyarados/AI/is2l-cloud/results-logs/v106/la-work/latr-build/latr.dll}"
export DOTNET_ROOT=$HOME/.dotnet DOTNET_CLI_TELEMETRY_OPTOUT=1
D="$HOME/.dotnet/dotnet"
"$D" "$LATR" dump la-pokeadd $X/bin/pokemon/data/poke_add.bin "$O/work/poke_add.retail.json"
python3 -I "$E/pcevents.py" --pokeadd-json "$O/work/poke_add.retail.json" --b3-body "$E/body199-b3.lua" --out "$O/work"
"$D" "$LATR" build la-pokeadd "$O/work/poke_add.json" "$O/poke_add.bin"
cp $X/bin/haxe/release/event/ev_sub199_0000.blua "$O/work/orig.blua"
java -jar $J --disassemble -o "$O/work/orig.dis" "$O/work/orig.blua"
$L "$E/luacompile.lua" "$O/work/body199.lua" "$O/work/body.strip.blua"
java -jar $J --disassemble -o "$O/work/body.strip.dis" "$O/work/body.strip.blua"
python3 -I "$E/transplant.py" "$O/work/orig.dis" "$O/work/body.strip.dis" "$O/work/patched.dis" main/f248 "0=null	19	true" "1=null	0	false" "2=null	22	true"
java -jar $J --assemble -o "$O/ev_sub199_0000.blua" "$O/work/patched.dis"
$L "$E/luacheck.lua" "$O/ev_sub199_0000.blua"
B3T="${B3_SUB199:?set B3_SUB199 to the B3 trigger_quest_sub199.bin}"
$N la-trigger-apply "$B3T" "$O/trigger_quest_sub199.bin" "$O/work/sub199-pcevents.json"
python3 -I $W/tools/scripts/latrigger.py dump "$O/trigger_quest_sub199.bin" > "$O/work/sub199.dump.txt"
sha1sum "$O"/*.bin "$O"/*.blua
