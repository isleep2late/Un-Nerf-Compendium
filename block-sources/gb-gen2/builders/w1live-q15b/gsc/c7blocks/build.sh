#!/bin/bash
# build.sh CFG...   CFG = blocks letters: n (none) or any of L R F H (LEVEL255, REMATCH, FACILITY255, FACILITYHACKMONS)
# Lane W1: letter P = POOL (UNC_REMATCH_LIVE / UNC_FACILITYHACKMONS_LIVE off); without P both are LIVE (default).
# Builds Crystal 1.0/1.1 and Gold/Silver for each config into roms/<cfg>/ (F/H are Crystal only).
C=/home/gyarados/AI/is2l-cloud/unc-gbjp/work/w1live-q15b/gsc/c7blocks
export PATH=/home/gyarados/.local/bin:$PATH
L=$C/build.log
set_sw() { # file name on
  if [ "$3" = 1 ]; then sed -i "s/^;DEF $2 EQU 1/DEF $2 EQU 1/" $1; else sed -i "s/^DEF $2 EQU 1/;DEF $2 EQU 1/" $1; fi
}
for cfg in "$@"; do
  for t in pokecrystal pokegold; do
    S=$C/$t/includes.asm
    for p in L:UNC_LEVEL255 R:UNC_REMATCH F:UNC_FACILITY255 H:UNC_FACILITYHACKMONS; do
      k=${p%%:*}; n=${p#*:}
      case $cfg in *$k*) set_sw $S $n 1;; *) set_sw $S $n 0;; esac
    done
    for n in UNC_REMATCH_LIVE UNC_FACILITYHACKMONS_LIVE; do
      case $cfg in *P*) set_sw $S $n 0;; *) set_sw $S $n 1;; esac
    done
    case $cfg in *C*) set_sw $S UNC_RM_D2_COMPAT 1;; *) set_sw $S UNC_RM_D2_COMPAT 0;; esac
  done
  mkdir -p $C/roms/$cfg
  (cd $C/pokecrystal && make -j16 crystal crystal11 >> $L 2>&1; echo "crystal $cfg exit $?" >> $L)
  cp $C/pokecrystal/pokecrystal.gbc $C/pokecrystal/pokecrystal11.gbc $C/pokecrystal/pokecrystal.sym $C/pokecrystal/pokecrystal11.sym $C/pokecrystal/pokecrystal.map $C/pokecrystal/pokecrystal11.map $C/roms/$cfg/
  case $cfg in *F*|*H*) ;; *)
    (cd $C/pokegold && make -j16 gold silver >> $L 2>&1; echo "gold $cfg exit $?" >> $L)
    cp $C/pokegold/pokegold.gbc $C/pokegold/pokesilver.gbc $C/pokegold/pokegold.sym $C/pokegold/pokesilver.sym $C/pokegold/pokegold.map $C/pokegold/pokesilver.map $C/roms/$cfg/;;
  esac
done
# leave the trees with every block on (the default)
for t in pokecrystal pokegold; do set_sw $C/$t/includes.asm UNC_RM_D2_COMPAT 0; for n in UNC_LEVEL255 UNC_REMATCH UNC_FACILITY255 UNC_FACILITYHACKMONS UNC_REMATCH_LIVE UNC_FACILITYHACKMONS_LIVE; do set_sw $C/$t/includes.asm $n 1; done; done
date >> $C/build.DONE
