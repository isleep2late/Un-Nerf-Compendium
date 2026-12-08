W=/home/gyarados/AI/is2l-cloud/results-logs/v105/ue1a3/work/emerald
P=/home/gyarados/AI/is2l-cloud/results-logs/v105/ue1a3/wt/block-sources/gba-gen3/builders/pcevents/data/emerald-ENG-gifts.json
cd $W/emu
for r in clean+pce allchoices+pce live_all+pce; do python3 -I $W/emu/proof.py $W/roms/$r.gba $P $W/proof/$r.json > $W/proof/$r.log 2>&1; done
python3 -I $W/emu/proof.py $W/roms/plant-NOMARK.gba $P $W/proof/plant-NOMARK.json P1,P7 > $W/proof/plant-NOMARK.log 2>&1
python3 -I $W/emu/proof.py $W/roms/plant-NOFULL.gba $P $W/proof/plant-NOFULL.json P6 > $W/proof/plant-NOFULL.log 2>&1
python3 -I $W/emu/proof.py $W/roms/plant-FIXEDPICK.gba $P $W/proof/plant-FIXEDPICK.json P5 > $W/proof/plant-FIXEDPICK.log 2>&1
python3 -I $W/emu/proof.py $W/roms/plant-CORRUPT.gba $P $W/proof/plant-CORRUPT.json P1 > $W/proof/plant-CORRUPT.log 2>&1
python3 -I $W/emu/proof.py $W/roms/clean.gba $P $W/proof/plant-UNPATCHED.json P1 > $W/proof/plant-UNPATCHED.log 2>&1
grep -H SUMMARY $W/proof/*.log
