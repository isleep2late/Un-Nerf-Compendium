#!/usr/bin/env bash
set -e
B=$(cd "$(dirname "$0")/.." && pwd)
WK=/home/gyarados/AI/is2l-cloud/unc-gbjp/work/w1live-q15b
P=/home/gyarados/AI/pret
OUT=${1:?out dir}
RGB061=/home/gyarados/AI/is2l-cloud/scratch/v103-w11-builds/src/rgbds-0.6.1
mkdir -p "$OUT"
tree() {
  local d=$OUT/$1 repo=$2 commit=$3 ov=$4
  rm -rf "$d"; mkdir -p "$d"
  git -C "$repo" archive "$commit" | tar -x -C "$d"
  cp -r "$ov/." "$d/"
}
lgt() { mkdir -p "$(dirname "$2")"; cp "$1" "$2"; }
tree rb $P/pokered ba9c0568f64ae602fadda577a08c66639f93082a $B/gb-gen1/red-blue/pokered/overlay
for g in red blue; do lgt $WK/gen1/en-rby/pokered/data/unc_livegen_$g.lgt $OUT/rb/data/unc_livegen_$g.lgt; done
tree y $P/pokeyellow b452f2ab07185075140061c5084ab866d5e4a794 $B/gb-gen1/yellow/pokeyellow/overlay
lgt $WK/gen1/en-rby/pokeyellow/data/unc_livegen_yellow.lgt $OUT/y/data/unc_livegen_yellow.lgt
tree en $P/pocketrgb-en 5ca726479830da61dc03b86513f7b4411756d848 $B/gb-gen1/aka-midori-ao-english/pocketrgb-en/overlay
for g in red blue; do lgt $WK/gen1/rgb-en/en/data/unc_livegen_$g.lgt $OUT/en/data/unc_livegen_$g.lgt; done
tree pj $P/pokeyellow-jp f282e72ae26232790fdb780aa5a5db7ec8ebf572 $B/gb-gen1/pikachu-japanese/pokeyellow-jp/overlay
lgt $WK/gen1/yellow-jp/mod/data/unc_livegen_yellow.lgt $OUT/pj/data/unc_livegen_yellow.lgt
tree c $P/pokecrystal 9ce4c4e5068ffdf56e23ca3d8dc9178b2465d482 $B/gb-gen2/crystal/pokecrystal/overlay
(cd $OUT/c && patch -p1 -s < $B/gb-gen2/crystal/pokecrystal/overlay-patches/mobile/mobile_46.asm.patch)
for g in crystal gold silver; do lgt $WK/gsc/c7blocks/pokecrystal/data/unc/livegen_$g.lgt $OUT/c/data/unc/livegen_$g.lgt; done
tree g $P/pokegold 2bbfba60051acfbed96d68fb5e40173a06df67d8 $B/gb-gen2/gold-silver/pokegold/overlay
for g in crystal gold silver; do lgt $WK/gsc/c7blocks/pokegold/data/unc/livegen_$g.lgt $OUT/g/data/unc/livegen_$g.lgt; done
(cd $OUT/rb && make -j8 red blue)
(cd $OUT/y && make -j8)
(cd $OUT/en && PATH=$RGB061:$PATH make -j8)
(cd $OUT/pj && make -j8)
(cd $OUT/c && make -j16 crystal crystal11)
(cd $OUT/g && make -j16 gold silver)
sha1sum $OUT/*/*.gb $OUT/*/*.gbc
