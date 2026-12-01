#!/bin/bash
set -e
R=/path/to/AI/is2l-cloud/unc-gbjp/work/oak/rgb-jp
B=$R/b9
BUILD=${1:-$B/build}
$B/build.sh $BUILD
python3 -B $B/out/tools/postgame_static.py /path/to/AI/pret/pokered $B/static/union_pokered.json $R/en-base > $B/static/union_pokered.txt
grep -q "^ok True" $B/static/union_pokered.txt
cp $B/static/union_pokered.json $B/out/tests/postgame_static.json
cp $B/static/union_pokered.txt $B/out/tests/postgame_static.txt
python3 -B $B/out/tools/package.py --clean $R/cleaninputs --jp-build $BUILD --en-base $R/en-base --en-unnerf $BUILD/en --out $B/out > $B/package.log
python3 -B $B/out/tools/make_en_diff.py $R/b8/build/en $BUILD/en $R/en-base > $B/out/source/pocketrgb-en-build8-to-build9.diff
D=$B/diffwork
rm -rf "${D:?}/a" "${D:?}/b"
mkdir -p $D/a $D/b
for s in a b; do
  if [ $s = a ]; then SRC=$R/b8/out; else SRC=$B/out; fi
  mkdir -p $D/$s/source $D/$s/tools
  for f in $SRC/source/*; do case $f in *.diff|*_addrs.inc|*_unnerf_new_code.sym) ;; *) cp $f $D/$s/source/ ;; esac; done
  for f in $SRC/tools/*.py $SRC/tools/*.json; do cp $f $D/$s/tools/; done
done
(cd $D && diff -ruN a b > $B/out/source/form-a-build8-to-build9.diff) || true
mkdir -p $B/final/roms
UNNERF_ROMS=$B/final/roms python3 -B $B/out/tests/prepare_roms.py $R/cleaninputs $R/en-base $BUILD/en $R/b4-out-2026-12-01-stage0 $R/b5/startcheck2/en-b4 $R/b5-out-2026-12-01-stage1 $R/b6/startcheck/en $R/b6-out-2026-12-01-stage2 $R/b7/startcheck/en $R/b7-out-2026-12-01-stage3 $R/b8/startcheck/en
sha1sum $B/out/roms/*
