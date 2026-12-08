#!/usr/bin/env bash
set -euo pipefail
game=$1; base=$2; clean=$3; out=$4; work=$5
H=$(cd "$(dirname "$0")" && pwd)
B=$H/..
C=$H/../../../..
mkdir -p "$work"
case $game in
  emerald) pce=build.py; gifts=emerald; pg=gen3_emerald/postgame-untested/q4/4_Emerald_Postgame_no-newplacement.ips ;;
  firered) pce=build.py; gifts=firered; pg=gen3_frlg/postgame-untested/FireRed_Postgame_over_UnNerf.ips ;;
  leafgreen) pce=build.py; gifts=leafgreen; pg=gen3_frlg/postgame-untested/LeafGreen_Postgame_over_UnNerf.ips ;;
  ruby) pce=rs_build.py; gifts=ruby; pg=gen3_rs/postgame-untested/Ruby_Postgame_over_UnNerf.ips ;;
  sapphire) pce=rs_build.py; gifts=sapphire; pg=gen3_rs/postgame-untested/Sapphire_Postgame_over_UnNerf.ips ;;
esac
cp "$base" "$work/step0.gba"
cur=$work/step0.gba
(cd "$B/pcevents" && python3 -I $pce $game --base "$cur" --gifts data/$gifts-ENG-gifts.json --out "$work/step1.gba" --build "$work/pce" --info "$work/info-pce.json" > "$work/pce.log") && cur=$work/step1.gba
python3 -I "$H/postgame_layer.py" $game --base "$cur" --postgame "$C/$pg" --pre "$clean" --out "$work/step2.gba" && cur=$work/step2.gba
cp "$cur" "$out"
sha1sum "$out"
