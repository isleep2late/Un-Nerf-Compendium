#!/usr/bin/env bash
set -u
W=/home/gyarados/AI/is2l-cloud/unc-gbjp/work/postgame/gen3-caps

BLOCKS=()
BLOCKS+=(LEVEL255)
BLOCKS+=(EVTOTAL)

if [ -n "${CAPS_BLOCKS+x}" ]; then read -ra BLOCKS <<< "$CAPS_BLOCKS"; fi
lv=0; ev=0
for b in "${BLOCKS[@]}"; do
  [ "$b" = LEVEL255 ] && lv=1
  [ "$b" = EVTOTAL ] && ev=1
done
case "$lv$ev" in
  11) combo=both ;;
  10) combo=level255 ;;
  01) combo=evtotal ;;
  *) combo=neither ;;
esac
GAMES=${CAPS_GAMES:-"fr lg ruby sapphire emerald"}
O=${CAPS_OUT:-$W/out-c1}/$combo
mkdir -p "$O" "$W/build"
rm -f "$O/DONE"
{
  echo "start $(date '+%F %T') blocks=${BLOCKS[*]-} combo=$combo"
  python3 -I "$W/caps.py" $GAMES --blocks "${BLOCKS[*]-}" --out "$O" --build "$W/build"
  echo "rc=$? end $(date '+%F %T')"
} > "$O/build.log" 2>&1
touch "$O/DONE"
tail -8 "$O/build.log"
