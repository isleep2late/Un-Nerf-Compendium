#!/usr/bin/env bash
R=/home/gyarados/AI/is2l-cloud/results-logs/v105/ue1a3/work/rs
cd $R/emu
for g in ruby sapphire; do
  export RS_GAME=$g
  D=$R/data/$g-ENG-gifts.json
  for r in $(ls $R/roms | grep "^$g-.*+pce.gba$" | sed 's/.gba$//'); do python3 -I proof.py $R/roms/$r.gba $D $R/proof/$r.json > $R/proof/$r.log 2>&1; done
  python3 -I proof.py $R/roms/$g-plant-NOMARK.gba $D $R/proof/$g-plant-NOMARK.json P1,P7 > $R/proof/$g-plant-NOMARK.log 2>&1
  python3 -I proof.py $R/roms/$g-plant-NOFULL.gba $D $R/proof/$g-plant-NOFULL.json P6 > $R/proof/$g-plant-NOFULL.log 2>&1
  python3 -I proof.py $R/roms/$g-plant-FIXEDPICK.gba $D $R/proof/$g-plant-FIXEDPICK.json P5 > $R/proof/$g-plant-FIXEDPICK.log 2>&1
  python3 -I proof.py $R/roms/$g-plant-CORRUPT.gba $D $R/proof/$g-plant-CORRUPT.json P1 > $R/proof/$g-plant-CORRUPT.log 2>&1
  python3 -I proof.py $R/roms/$g-clean.gba $D $R/proof/$g-plant-UNPATCHED.json P1 > $R/proof/$g-plant-UNPATCHED.log 2>&1
done
echo done > $R/proof/ALL.DONE
