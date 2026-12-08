#!/bin/bash
R=${1:?work folder with roms/ and the two trees}
P=$(dirname "$(readlink -f "$0")")
T=$R/t/all
mkdir -p "$T"
cd "$T" || exit 1
run() { n=$1; shift; python3 "$P/prove.py" "$@" > "$T/$n.log" 2>&1; echo "== $n rc=$? $(grep -c '^PASS' "$T/$n.log") pass $(grep -c '^FAIL' "$T/$n.log") fail"; }
C=$R/pokecrystal; G=$R/pokegold
for cfg in LR LRFH L; do
  run main-crystal-$cfg main $R/roms/$cfg/pokecrystal.gbc $R/roms/$cfg/pokecrystal.sym $C $T/crystal-$cfg 1 crystal-$cfg &
  run main-crystal11-$cfg main $R/roms/$cfg/pokecrystal11.gbc $R/roms/$cfg/pokecrystal11.sym $C $T/crystal11-$cfg 1 crystal11-$cfg &
done
for cfg in LR L; do
  run main-gold-$cfg main $R/roms/$cfg/pokegold.gbc $R/roms/$cfg/pokegold.sym $G $T/gold-$cfg 0 gold-$cfg &
  run main-silver-$cfg main $R/roms/$cfg/pokesilver.gbc $R/roms/$cfg/pokesilver.sym $G $T/silver-$cfg 0 silver-$cfg &
done
wait
for g in pokecrystal pokecrystal11 pokegold pokesilver; do
  case $g in pokecrystal*) tree=$C;; *) tree=$G;; esac
  run aide-$g aide $R/roms/LR/$g.gbc $R/roms/LR/$g.sym $tree $T/aide-$g aide-$g &
  run bill-$g bill $R/roms/LR/$g.gbc $R/roms/LR/$g.sym $tree $T/bill-$g bill-$g &
  run old-$g old $R/roms/off/$g.gbc $R/roms/off/$g.sym $R/roms/LR/$g.gbc $R/roms/LR/$g.sym $T/old-$g old-$g &
done
wait
for g in pokecrystal pokegold pokesilver; do
  run vanilla-$g old $R/clean/$g.gbc $R/roms/off/$g.sym $R/roms/LR/$g.gbc $R/roms/LR/$g.sym $T/vanilla-$g vanilla-$g &
done
wait
