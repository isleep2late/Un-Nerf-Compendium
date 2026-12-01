#!/usr/bin/env bash
set -u
W=/path/to/AI/is2l-cloud/unc-gbjp/work/postgame/gen5
C="/path/to/AI/Games/Pokemon/Pokemon ROMs/Clean"
VPY=/path/to/AI/Games/is2l/bundle-2026-10-12/scratch/unnerf-easy/venv/bin/python
LOG=$W/logs/build.log
T=$W/tmp
mkdir -p "$W/out" "$W/logs" "$T"
rm -f "$W/logs/DONE"
exec >"$LOG" 2>&1
echo "build start $(date '+%F %T')"
fail=0
sha() { sha1sum "$1" | cut -c1-12; }

bw1() {
  name=$1; src="$C/Pokemon - $name Version (USA, Europe) (NDSi Enhanced).nds"; want=$2; tag=$3
  echo "== $name"
  python3 -I "$W/base/gen5_bw/bw_nobanlist.py" "$src" --out "$T/$tag-1.nds" || return 1
  python3 -I "$W/base/gen5_bw/bw_arceus_typefix.py" "$T/$tag-1.nds" --out "$T/$tag-unnerf.nds" || return 1
  got=$(sha1sum "$T/$tag-unnerf.nds" | cut -d' ' -f1)
  echo "unnerf sha1 $got (expected $want)"
  [ "$got" = "$want" ] || echo "WARNING: Un-Nerf base differs from the published target"
  python3 -I "$W/gen5_postgame.py" "$T/$tag-unnerf.nds" --out "$W/out/$name [Un-Nerf Postgame UNTESTED].nds" \
    --report "$W/logs/$tag-report.json" || return 1
  python3 -I "$W/gen5_postgame_dump.py" "$T/$tag-unnerf.nds" > "$W/logs/$tag-dump.txt" || return 1
  echo "postgame sha1 $(sha "$W/out/$name [Un-Nerf Postgame UNTESTED].nds")"
  rm -f "$T/$tag-1.nds" "$T/$tag-unnerf.nds"
}

bw2() {
  name=$1; src="$C/Pokemon - $name (USA, Europe) (NDSi Enhanced).nds"; want=$2; tag=$3
  echo "== $name"
  "$VPY" -I "$W/base/gen5_bw2/tools/bw2_pokestar_build.py" "$src" --out "$T/$tag-unnerf.nds" || return 1
  got=$(sha1sum "$T/$tag-unnerf.nds" | cut -d' ' -f1)
  echo "unnerf sha1 $got (expected $want)"
  [ "$got" = "$want" ] || echo "WARNING: Un-Nerf base differs from the published target"
  python3 -I "$W/gen5_postgame.py" "$T/$tag-unnerf.nds" --out "$W/out/$name [Un-Nerf Postgame UNTESTED].nds" \
    --report "$W/logs/$tag-report.json" || return 1
  python3 -I "$W/gen5_postgame_dump.py" "$T/$tag-unnerf.nds" > "$W/logs/$tag-dump.txt" || return 1
  echo "postgame sha1 $(sha "$W/out/$name [Un-Nerf Postgame UNTESTED].nds")"
  rm -f "$T/$tag-unnerf.nds"
}

bw1 Black cac3a0da78f78b0fe659ea54d39b014b36605f0d b || fail=1
bw1 White f85c9a359f6b46db48e7d4ea42723cac0be3081f w || fail=1
bw2 "Black Version 2" ed5b3acc4cd78339d904a0ad8d6d313faa7e6ba7 b2 || fail=1
bw2 "White Version 2" 628b02e04ca4979fcf0889d8f66a47f6184df1ba w2 || fail=1

echo "build end $(date '+%F %T') fail=$fail"
echo "fail=$fail" > "$W/logs/DONE"
