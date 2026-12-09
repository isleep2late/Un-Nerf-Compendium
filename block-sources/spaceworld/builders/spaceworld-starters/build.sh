#!/usr/bin/env bash
set -u
S=/home/gyarados/AI/is2l-cloud/results-logs/v106/gb/sw2
CJ=$S/jp/constants/battle_constants.asm
CE=$S/en/constants/battle_constants.asm
jp() {
  cd $S/jp && make clean >/dev/null 2>&1; find . -name '*.o' -delete
  nice -n 10 make -j8 gold silver gold_debug silver_debug > $S/build-jp-$1.log 2>&1; echo "make jp $1 rc=$?"
  mkdir -p $S/out/jp-$1 && cp $S/jp/poke*-correctheader.gb $S/out/jp-$1/
}
en() {
  cd $S/en && rm -rf build pokegold-spaceworld*.gb
  nice -n 10 make -j8 RGBDS=/home/gyarados/.local/opt/rgbds-0.6.1/bin/ MAKE_SHIM="python3 tools/make_shim.py" pokegold-spaceworld.gb pokegold-spaceworld-correctheader.gb > $S/build-en-$1.log 2>&1; echo "make en $1 rc=$?"
  mkdir -p $S/out/en-$1 && cp $S/en/pokegold-spaceworld-correctheader.gb $S/out/en-$1/
}
rm -rf $S/out
sed -i 's/^DEF UNC_LEVEL255 EQU 1/;DEF UNC_LEVEL255 EQU 1/' $CJ; sed -i 's/^UNC_LEVEL255 EQU 1/;UNC_LEVEL255 EQU 1/' $CE
jp st; en st
sed -i 's/^DEF UNC_STARTERS EQU 1/;DEF UNC_STARTERS EQU 1/' $CJ; sed -i 's/^UNC_STARTERS EQU 1/;UNC_STARTERS EQU 1/' $CE
jp off; en off
sed -i 's/^;DEF UNC_STARTERS EQU 1/DEF UNC_STARTERS EQU 1/' $CJ; sed -i 's/^;UNC_STARTERS EQU 1/UNC_STARTERS EQU 1/' $CE
sed -i 's/^;DEF UNC_LEVEL255 EQU 1/DEF UNC_LEVEL255 EQU 1/' $CJ; sed -i 's/^;UNC_LEVEL255 EQU 1/UNC_LEVEL255 EQU 1/' $CE
jp all; en all
sha1sum $S/out/*/*.gb
