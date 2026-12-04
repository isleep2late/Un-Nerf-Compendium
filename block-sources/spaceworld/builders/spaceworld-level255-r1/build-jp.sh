#!/usr/bin/env bash
# UNTESTED DRAFT (lane R1). Builds the four Japanese ROMs with the UNC LEVEL255 switch as it is in jp/constants/battle_constants.asm
# (out/jp-<tag>), then with the line commented out (out/jp-off), and restores the source. Run through results-logs/slot2.sh.
set -u
W=/home/gyarados/AI/is2l-cloud/unc-gbjp/work/spaceworld-level255-r1
C=$W/jp/constants/battle_constants.asm
one() {
  tag=$1
  cd $W/jp && make clean >/dev/null 2>&1; find . -name '*.o' -delete
  nice -n 10 make -j4 gold silver gold_debug silver_debug > $W/build-jp-$tag.log 2>&1; echo "make $tag rc=$?" >> $W/build-jp-$tag.log
  mkdir -p $W/out/jp-$tag && cp $W/jp/poke*-correctheader.gb $W/jp/poke*.map $W/out/jp-$tag/ 2>/dev/null
  tail -1 $W/build-jp-$tag.log
}
grep -q '^DEF UNC_LEVEL255 EQU 1' $C || { echo "switch line not on"; exit 2; }
one on
sed -i 's/^DEF UNC_LEVEL255 EQU 1/;DEF UNC_LEVEL255 EQU 1/' $C
one off
sed -i 's/^;DEF UNC_LEVEL255 EQU 1/DEF UNC_LEVEL255 EQU 1/' $C
grep -q '^DEF UNC_LEVEL255 EQU 1' $C && echo "switch restored on"
