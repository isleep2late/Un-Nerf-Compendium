#!/bin/bash
set -euo pipefail
E="$(cd "$(dirname "$0")" && pwd)"
W="${PLA_WORK:-/home/gyarados/AI/is2l-cloud/unc-gbjp/work/postgame/switch-gen89}"
O="${1:?usage: build.sh <new out folder> <B3 changed resident dir>}"
B3R="${2:?B3 changed resident dir}"
[ -e "$O" ] && { echo "$O exists"; exit 1; }
N=$W/tools/nxtool.sh
X=$W/extract/pla/romfs
R=$W/pla-data/resident
PH=0x8E77D62D1E38721E
GE=0x34F605C97C571896
[ -f $R/manifest.tsv ] || $N gfpak-unpack $X/bin/archive/field/resident_release.gfpak $R > /dev/null
mkdir -p "$O/resident" "$O/tmp"
cp "$B3R"/*.bin "$O/resident/"
pick() { if [ -f "$O/resident/$1.bin" ]; then echo "$O/resident/$1.bin"; else echo "$R/$1.bin"; fi; }
while read spf src enf tab name; do
  $N la-encounter-clone "$(pick $enf)" "$O/tmp/$enf.bin" $tab fnv:is2l_respawn_table_$name
  mv "$O/tmp/$enf.bin" "$O/resident/$enf.bin"
  $N la-spawner-clone "$(pick $spf)" "$O/tmp/$spf.bin" $src fnv:is2l_respawn_spawner_$name fnv:is2l_respawn_f01_$name fnv:is2l_respawn_table_$name $PH $GE WPHA_STORY 107000
  mv "$O/tmp/$spf.bin" "$O/resident/$spf.bin"
done < "$E/respawn.tsv"
$N gfpak-repack $X/bin/archive/field/resident_release.gfpak "$O/resident" "$O/resident_release.gfpak"
rmdir "$O/tmp"
sha1sum "$O/resident_release.gfpak"
