#!/bin/bash
R=${1:?work folder}
LEG=${2:?legality tool dll}
P=$(dirname "$(readlink -f "$0")")
U=/home/gyarados/AI/is2l-cloud/results-logs/v104/bless/unc6/cgb/tools/test_gen2.py
export PATH=$HOME/.dotnet:$PATH
bash "$P/run_all.sh" "$R"
T=$R/t/every
mkdir -p "$T"
for g in pokecrystal pokecrystal11 pokegold pokesilver; do
  case $g in pokecrystal*) tr=$R/pokecrystal;; *) tr=$R/pokegold;; esac
  (python3 "$P/prove.py" every "$R/roms/LR/$g.gbc" "$R/roms/LR/$g.sym" "$tr" "$T/$g" "every-$g" > "$T/$g.log" 2>&1; echo "== every-$g rc=$?") &
done
wait
for g in pokecrystal pokecrystal11 pokegold pokesilver; do
  dotnet "$LEG" "$T/$g"/all-*.sav > "$T/legality-$g.log" 2>&1
  echo "== legality-$g rc=$? $(grep -c '^LEGAL.*PCNYa' "$T/legality-$g.log") legal $(grep -c '^ILLEGAL.*PCNY' "$T/legality-$g.log") illegal"
done
D=$R/t/planted
mkdir -p "$D"
for g in pokecrystal pokegold; do
  python3 "$P/planted.py" "$R/roms/LR/$g.gbc" "$R/roms/planted" > /dev/null
  case $g in pokecrystal) tr=$R/pokecrystal; c=1;; *) tr=$R/pokegold; c=0;; esac
  for n in norecord wrongot nofullcheck novisitlimit; do
    rm -rf "${D:?}/$g-$n"
    (python3 "$P/prove.py" main "$R/roms/planted/$g-$n.gbc" "$R/roms/LR/$g.sym" "$tr" "$D/$g-$n" $c "planted-$g-$n" > "$D/$g-$n.log" 2>&1; echo "== planted-$g-$n rc=$? (want 1) $(grep -c '^FAIL' "$D/$g-$n.log") fail") &
  done
done
wait
for g in pokecrystal pokegold; do
  dotnet "$LEG" "$D/$g-wrongot/five-gifts.sav" > "$D/legality-$g-wrongot.log" 2>&1
  echo "== planted legality-$g-wrongot rc=$? (want 1) $(grep -c '^ILLEGAL.*PCNYz' "$D/legality-$g-wrongot.log") illegal"
done
N=$R/t/unnerf
mkdir -p "$N"
for g in pokecrystal pokecrystal11 pokegold pokesilver; do
  case $g in pokecrystal*) k=crystal;; *) k=gold;; esac
  for cfg in LR LRFH; do
    [ -f "$R/roms/$cfg/$g.gbc" ] || continue
    (python3 "$U" $k "$R/roms/$cfg/$g.gbc" "$N/$g-$cfg-far254" 83 254 16387064 ccs > "$N/$g-$cfg-far254.log" 2>&1; echo "== unnerf-$g-$cfg rc=$? $(grep -c 'level 255' "$N/$g-$cfg-far254.log") lines at level 255; $(grep -o 'exp printed [0-9]*' "$N/$g-$cfg-far254.log" | tail -1)") &
  done
done
wait
