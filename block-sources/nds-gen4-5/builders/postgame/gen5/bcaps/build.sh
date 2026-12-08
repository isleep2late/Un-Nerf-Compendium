#!/usr/bin/env bash
set -u
W=/home/gyarados/AI/is2l-cloud/unc-gbjp/work/postgame/gen5
S=$W/bcaps
C="/home/gyarados/AI/Games/Pokemon/Pokemon ROMs/Clean"
B=${BUILD:-caps}
O=$W/out-$B
P=$O/patches
L=$W/logs-$B
T=$W/tmp-$B
Q=$W/out-q5
export PYTHONDONTWRITEBYTECODE=1

BLOCKS=()
BLOCKS+=(level255)
BLOCKS+=(evtotal)

mkdir -p "$O" "$P" "$L" "$T"
for f in "$O"/*.nds; do [ -e "$f" ] && { echo "refused: $O already holds a build" >&2; exit 3; }; done
rm -f "$L/DONE"
exec >"$L/build.log" 2>&1
echo "build $B start $(date '+%F %T') blocks=${BLOCKS[*]:-none}"
[ -x "$S/blz" ] || gcc -O2 -w -o "$S/blz" "$S/blz.c" || { echo "refused: blz did not build"; exit 4; }
fail=0

joined() { local IFS=,; echo "$*"; }
label() {
  case $1 in
    level255,evtotal) echo "Lv255 EV" ;;
    level255) echo "Lv255" ;;
    evtotal) echo "EV" ;;
    *) echo "" ;;
  esac
}
fname() {
  local l; l=$(label "$2")
  if [ -n "$l" ]; then echo "$1 [Un-Nerf Postgame $l UNTESTED].nds"; else echo "$1 [Un-Nerf Postgame UNTESTED].nds"; fi
}
ptag() { echo "$1" | sed 's/level255/Lv255/; s/evtotal/EV/; s/,/_/g'; }

topatch() {
  local s=$1 o=$2 pt=$3 f=${4:-} m=${5:-}
  if [ -n "$f" ]; then
    python3 -I "$S/gen5_bps.py" compose --check "$f" "$s" "$m" "$o" "$pt"
  else
    python3 -I "$S/gen5_bps.py" create --check "$s" "$o" "$pt"
  fi
}

caps() {
  local name=$1 tag=$2 game=$3 src=$4 first=$5 un=$6 base=$7 blocks=$8 out t
  out="$O/$(fname "$name" "$blocks")"
  t=$(ptag "$blocks")
  python3 -I "$S/caps.py" "$base" --blocks "$blocks" --out "$out" --report "$L/$tag-caps-$t.json" \
    --signatures "$L/$tag-signatures-$t.json" || return 1
  topatch "$src" "$out" "$P/${game}_UnNerf_Postgame_${t}_from_clean.bps" "$first" "$un" || return 1
  python3 -I "$S/gen5_bps.py" create --check "$base" "$out" "$P/${game}_${t}_over_UnNerf_Postgame.bps" || return 1
  echo "caps $t sha1 $(sha1sum "$out" | cut -d' ' -f1)"
}

finish() {
  name=$1; tag=$2; game=$3; src=$4; first=${5:-}
  un="$T/$tag-unnerf.nds"
  out="$O/$name [Un-Nerf Postgame UNTESTED].nds"
  python3 -I "$S/gen5_postgame.py" "$un" --out "$out" --report "$L/$tag-report.json" || return 1
  topatch "$src" "$out" "$P/${game}_UnNerf_Postgame_from_clean.bps" "$first" "$un" || return 1
  want=$(sha1sum "$Q/$name [Un-Nerf Postgame UNTESTED].nds" | cut -d' ' -f1)
  got=$(sha1sum "$out" | cut -d' ' -f1)
  echo "neither sha1 $got (q5 $want)"
  [ "$got" = "$want" ] || { echo "refused: the no-block output differs from q5"; return 1; }
  if [ ${#BLOCKS[@]} -gt 0 ]; then
    caps "$name" "$tag" "$game" "$src" "$first" "$un" "$out" "$(joined "${BLOCKS[@]}")" || return 1
  fi
  for one in level255 evtotal; do
    [ "$(joined "${BLOCKS[@]}")" = "$one" ] && continue
    caps "$name" "$tag" "$game" "$src" "$first" "$un" "$out" "$one" || return 1
  done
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
  python3 -I "$S/gen5_bps.py" apply "$first" "$src" "$T/$tag-unnerf.nds" || return 1
  got=$(sha1sum "$T/$tag-unnerf.nds" | cut -d' ' -f1)
  echo "unnerf sha1 $got (expected $want)"
  [ "$got" = "$want" ] || { echo "refused: Un-Nerf base differs from the published target"; return 1; }
  finish "$name" "$tag" "$game" "$src" "$first"
}

applycheck() {
  local name=$1 game=$2 src=$3 t f a b p
  cp "$src" "$T/clean-copy.nds"
  cp "$O/$name [Un-Nerf Postgame UNTESTED].nds" "$T/base-copy.nds"
  for t in "" level255,evtotal level255 evtotal; do
    f="$O/$(fname "$name" "$t")"
    [ -e "$f" ] || continue
    b=$(sha1sum "$f" | cut -d' ' -f1)
    if [ -z "$t" ]; then p="$P/${game}_UnNerf_Postgame_from_clean.bps"; else p="$P/${game}_UnNerf_Postgame_$(ptag "$t")_from_clean.bps"; fi
    python3 -I "$S/gen5_bps.py" apply "$p" "$T/clean-copy.nds" "$T/check.nds" || return 1
    a=$(sha1sum "$T/check.nds" | cut -d' ' -f1); rm -f "$T/check.nds"
    echo "apply-to-clean $game ${t:-neither} $a $([ "$a" = "$b" ] && echo match || echo MISMATCH)"
    [ "$a" = "$b" ] || return 1
    [ -z "$t" ] && continue
    python3 -I "$S/gen5_bps.py" apply "$P/${game}_$(ptag "$t")_over_UnNerf_Postgame.bps" "$T/base-copy.nds" "$T/check.nds" || return 1
    a=$(sha1sum "$T/check.nds" | cut -d' ' -f1); rm -f "$T/check.nds"
    echo "apply-over-q5 $game $t $a $([ "$a" = "$b" ] && echo match || echo MISMATCH)"
    [ "$a" = "$b" ] || return 1
  done
  rm -f "$T/clean-copy.nds" "$T/base-copy.nds"
}

bw1 Black Black cac3a0da78f78b0fe659ea54d39b014b36605f0d b || fail=1
bw1 White White f85c9a359f6b46db48e7d4ea42723cac0be3081f w || fail=1
bw2 "Black Version 2" Black2 ed5b3acc4cd78339d904a0ad8d6d313faa7e6ba7 b2 || fail=1
bw2 "White Version 2" White2 628b02e04ca4979fcf0889d8f66a47f6184df1ba w2 || fail=1

applycheck Black Black "$C/Pokemon - Black Version (USA, Europe) (NDSi Enhanced).nds" || fail=1
applycheck White White "$C/Pokemon - White Version (USA, Europe) (NDSi Enhanced).nds" || fail=1
applycheck "Black Version 2" Black2 "$C/Pokemon - Black Version 2 (USA, Europe) (NDSi Enhanced).nds" || fail=1
applycheck "White Version 2" White2 "$C/Pokemon - White Version 2 (USA, Europe) (NDSi Enhanced).nds" || fail=1

python3 -I - "$L" "$O/caps-signatures.json" <<'EOF' || fail=1
import json, sys
rows = []
for tag in ("b", "w", "b2", "w2"):
    for t in ("Lv255", "EV"):
        rows += json.load(open("%s/%s-signatures-%s.json" % (sys.argv[1], tag, t)))
json.dump(rows, open(sys.argv[2], "w"), indent=1)
print("signatures", len(rows))
EOF
cp "$O/caps-signatures.json" "$W/caps-signatures.json"
(cd "$O" && sha1sum *.nds patches/*.bps caps-signatures.json) > "$O/SHA1SUMS"
cp "$O/SHA1SUMS" "$L/SHA1SUMS"
cat "$L/SHA1SUMS"
echo "build $B end $(date '+%F %T') fail=$fail"
echo "fail=$fail" > "$L/DONE"
