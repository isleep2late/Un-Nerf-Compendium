#!/usr/bin/env bash
set -u
W=/home/gyarados/AI/is2l-cloud/unc-gbjp/work/postgame/gen5
C="/home/gyarados/AI/Games/Pokemon/Pokemon ROMs/Clean"
B=${BUILD:-q5}
O=$W/out-$B
P=$O/patches
L=$W/logs-$B
T=$W/tmp-$B
export PYTHONDONTWRITEBYTECODE=1
mkdir -p "$O" "$P" "$L" "$T"
for f in "$O"/*.nds; do [ -e "$f" ] && { echo "refused: $O already holds a build" >&2; exit 3; }; done
rm -f "$L/DONE"
exec >"$L/build.log" 2>&1
echo "build $B start $(date '+%F %T')"
fail=0

topatch() {
  local s=$1 o=$2 pt=$3 f=${4:-} m=${5:-}
  if [ -n "$f" ]; then
    python3 -I "$W/gen5_bps.py" compose --check "$f" "$s" "$m" "$o" "$pt"
  else
    python3 -I "$W/gen5_bps.py" create --check "$s" "$o" "$pt"
  fi
}

finish() {
  name=$1; tag=$2; game=$3; src=$4; first=${5:-}
  un="$T/$tag-unnerf.nds"
  ch="$O/$name [Un-Nerf UNTESTED].nds"
  out="$O/$name [Un-Nerf Postgame UNTESTED].nds"
  python3 -I "$W/gen5_postgame.py" "$un" --choices-only --out "$ch" --report "$L/$tag-choices-report.json" || return 1
  topatch "$src" "$ch" "$P/${game}_UnNerf_from_clean.bps" "$first" "$un" || return 1
  python3 -I "$W/gen5_bps.py" create --check "$un" "$ch" "$P/${game}_Choices_over_UnNerf.bps" || return 1
  python3 -I "$W/gen5_postgame.py" "$un" --out "$out" --report "$L/$tag-report.json" || return 1
  python3 -I "$W/gen5_postgame_dump.py" "$un" > "$L/$tag-dump.txt" || return 1
  python3 -I "$W/gen5_postgame.py" "$un" --dry-run --scene-replays \
    --report "$L/$tag-scene-replays-report.json" || return 1
  python3 -I "$W/gen5_postgame.py" "$un" --dry-run --no-choices \
    --report "$L/$tag-no-choices-report.json" || return 1
  topatch "$src" "$out" "$P/${game}_UnNerf_Postgame_from_clean.bps" "$first" "$un" || return 1
  python3 -I "$W/gen5_bps.py" create --check "$un" "$out" "$P/${game}_Postgame_over_UnNerf.bps" || return 1
  python3 -I "$W/gen5_bps.py" create --check "$ch" "$out" "$P/${game}_Postgame_over_UnNerf_Choices.bps" || return 1
  echo "choices sha1 $(sha1sum "$ch" | cut -d' ' -f1)"
  echo "postgame sha1 $(sha1sum "$out" | cut -d' ' -f1)"
  rm -f "$un"
}

bw1() {
  name=$1; game=$2; want=$3; tag=$4
  src="$C/Pokemon - $name Version (USA, Europe) (NDSi Enhanced).nds"
  echo "== $name"
  python3 -I "$W/base/gen5_bw/bw_nobanlist.py" "$src" --out "$T/$tag-1.nds" || return 1
  python3 -I "$W/base/gen5_bw/bw_arceus_typefix.py" "$T/$tag-1.nds" --out "$T/$tag-unnerf.nds" || return 1
  rm -f "$T/$tag-1.nds"
  got=$(sha1sum "$T/$tag-unnerf.nds" | cut -d' ' -f1)
  echo "unnerf sha1 $got (expected $want)"
  [ "$got" = "$want" ] || { echo "refused: Un-Nerf base differs from the published target"; return 1; }
  finish "$name" "$tag" "$game" "$src"
}

bw2() {
  name=$1; game=$2; want=$3; tag=$4
  src="$C/Pokemon - $name (USA, Europe) (NDSi Enhanced).nds"
  echo "== $name"
  first="$W/base/gen5_bw2/bps/${game}_UnNerf_Pokestar.bps"
  python3 -I "$W/gen5_bps.py" apply "$first" "$src" "$T/$tag-unnerf.nds" || return 1
  got=$(sha1sum "$T/$tag-unnerf.nds" | cut -d' ' -f1)
  echo "unnerf sha1 $got (expected $want)"
  [ "$got" = "$want" ] || { echo "refused: Un-Nerf base differs from the published target"; return 1; }
  finish "$name" "$tag" "$game" "$src" "$first"
}

applycheck() {
  local name=$1 game=$2 src=$3 kind p label a b
  for kind in "UnNerf_from_clean:Un-Nerf" "UnNerf_Postgame_from_clean:Un-Nerf Postgame"; do
    p=${kind%%:*}; label=${kind#*:}
    python3 -I "$W/gen5_bps.py" apply "$P/${game}_$p.bps" "$src" "$T/check.nds" || return 1
    a=$(sha1sum "$T/check.nds" | cut -d' ' -f1); b=$(sha1sum "$O/$name [$label UNTESTED].nds" | cut -d' ' -f1)
    rm -f "$T/check.nds"
    echo "apply-to-clean $game $p $a $([ "$a" = "$b" ] && echo match || echo MISMATCH)"
    [ "$a" = "$b" ] || return 1
  done
}

bw1 Black Black cac3a0da78f78b0fe659ea54d39b014b36605f0d b || fail=1
bw1 White White f85c9a359f6b46db48e7d4ea42723cac0be3081f w || fail=1
bw2 "Black Version 2" Black2 ed5b3acc4cd78339d904a0ad8d6d313faa7e6ba7 b2 || fail=1
bw2 "White Version 2" White2 628b02e04ca4979fcf0889d8f66a47f6184df1ba w2 || fail=1

applycheck Black Black "$C/Pokemon - Black Version (USA, Europe) (NDSi Enhanced).nds" || fail=1
applycheck White White "$C/Pokemon - White Version (USA, Europe) (NDSi Enhanced).nds" || fail=1
applycheck "Black Version 2" Black2 "$C/Pokemon - Black Version 2 (USA, Europe) (NDSi Enhanced).nds" || fail=1
applycheck "White Version 2" White2 "$C/Pokemon - White Version 2 (USA, Europe) (NDSi Enhanced).nds" || fail=1

(cd "$O" && sha1sum *.nds patches/*.bps) > "$L/SHA1SUMS"
cat "$L/SHA1SUMS"
echo "build $B end $(date '+%F %T') fail=$fail"
echo "fail=$fail" > "$L/DONE"
