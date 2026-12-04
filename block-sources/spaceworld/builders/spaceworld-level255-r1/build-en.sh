#!/usr/bin/env bash
# UNTESTED DRAFT (lane R1). English tree: regenerate engine/unnerf/level255_en.asm from the Japanese builds (gen_en.py), build with
# the switch on (out/en-on) and off (out/en-off), restore the switch. Run through results-logs/slot2.sh after build-jp.sh.
set -u
W=/home/gyarados/AI/is2l-cloud/unc-gbjp/work/spaceworld-level255-r1
C=$W/en/constants/battle_constants.asm
python3 $W/gen_en.py || exit 1
one() {
  tag=$1
  cd $W/en && rm -rf build pokegold-spaceworld*.gb
  nice -n 10 make -j4 RGBDS=/home/gyarados/.local/opt/rgbds-0.6.1/bin/ MAKE_SHIM="python3 tools/make_shim.py" pokegold-spaceworld.gb pokegold-spaceworld-correctheader.gb > $W/build-en-$tag.log 2>&1; echo "make $tag rc=$?" >> $W/build-en-$tag.log
  mkdir -p $W/out/en-$tag && cp $W/en/pokegold-spaceworld*.gb $W/en/pokegold-spaceworld.map $W/out/en-$tag/ 2>/dev/null
  tail -1 $W/build-en-$tag.log
}
grep -q '^UNC_LEVEL255 EQU 1' $C || { echo "switch line not on"; exit 2; }
one on
sed -i 's/^UNC_LEVEL255 EQU 1/;UNC_LEVEL255 EQU 1/' $C
one off
sed -i 's/^;UNC_LEVEL255 EQU 1/UNC_LEVEL255 EQU 1/' $C
grep -q '^UNC_LEVEL255 EQU 1' $C && echo "switch restored on"
