#!/bin/bash
set -u
W=/path/to/AI/is2l-cloud/unc-gbjp/work/postgame/dp
CLEAN="/path/to/AI/Games/Pokemon/Pokemon ROMs/Clean"
UNNERF=/path/to/AI/is2l-cloud/unc-gbjp/unc/gen4_dp/dp_unnerf.py
LOG=$W/build/build.log
mkdir -p "$W/base" "$W/build"
rm -f "$W/build/DONE" "$W/build/FAILED"
exec > "$LOG" 2>&1
echo "start $(date -Is)"
ok=1
for g in Diamond Pearl; do
  src="$CLEAN/Pokemon - $g Version (USA) (Rev 5).nds"
  base="$W/base/${g}_UnNerf.nds"
  out="$W/build/${g}_UnNerf_Postgame.nds"
  rm -f "$base" "$out"
  python3 "$UNNERF" "$src" --out "$base" || { ok=0; continue; }
  python3 "$W/tools/build_postgame.py" --rom "$base" --out "$out" --report "$W/build/${g}_report.json" || { ok=0; continue; }
  python3 "$W/tools/bps.py" create "$src" "$out" "$W/build/${g}_UnNerf_Postgame.bps" || { ok=0; continue; }
  python3 "$W/tools/bps.py" create "$base" "$out" "$W/build/${g}_Postgame_over_UnNerf.bps" || { ok=0; continue; }
  python3 "$W/tools/bps.py" apply "$src" "$W/build/${g}_UnNerf_Postgame.bps" "$W/build/${g}_roundtrip.tmp" && cmp "$W/build/${g}_roundtrip.tmp" "$out" && echo "$g bps roundtrip OK" || ok=0
  rm -f "$W/build/${g}_roundtrip.tmp"
  python3 "$W/tools/verify.py" "$out" "$W/build/${g}_report.json" || ok=0
  sha1sum "$base" "$out" "$W/build/${g}_UnNerf_Postgame.bps" "$W/build/${g}_Postgame_over_UnNerf.bps"
done
echo "end $(date -Is)"
if [ $ok = 1 ]; then touch "$W/build/DONE"; else touch "$W/build/FAILED"; touch "$W/build/DONE"; fi
