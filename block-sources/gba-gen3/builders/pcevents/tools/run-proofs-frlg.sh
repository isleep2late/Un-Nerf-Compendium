W=/home/gyarados/AI/is2l-cloud/results-logs/v105/ue1a3/work/frlg
D=/home/gyarados/AI/is2l-cloud/results-logs/v105/ue1a3/wt/block-sources/gba-gen3/builders/pcevents/data
export DOTNET_ROOT=/home/gyarados/.dotnet PATH=/home/gyarados/.dotnet:$PATH DOTNET_CLI_TELEMETRY_OPTOUT=1
cd $W/emu
for g in fr lg; do
  G=$([ $g = fr ] && echo firered || echo leafgreen)
  P=$D/$G-ENG-gifts.json
  for b in clean base postgame; do python3 -I proof_frlg.py $W/roms/$g-$b+pce.gba $P $W/proof/$g-$b+pce.json $W/roms/$g-clean.gba > $W/proof/$g-$b+pce.log 2>&1; done
  python3 -I proof_frlg.py $W/roms/$g-plant-NOMARK.gba $P $W/proof/$g-plant-NOMARK.json $W/roms/$g-clean.gba P1,P7 > $W/proof/$g-plant-NOMARK.log 2>&1
  python3 -I proof_frlg.py $W/roms/$g-plant-NOFULL.gba $P $W/proof/$g-plant-NOFULL.json $W/roms/$g-clean.gba P6 > $W/proof/$g-plant-NOFULL.log 2>&1
  python3 -I proof_frlg.py $W/roms/$g-plant-FIXEDPICK.gba $P $W/proof/$g-plant-FIXEDPICK.json $W/roms/$g-clean.gba P5 > $W/proof/$g-plant-FIXEDPICK.log 2>&1
  python3 -I proof_frlg.py $W/roms/$g-plant-CORRUPT.gba $P $W/proof/$g-plant-CORRUPT.json $W/roms/$g-clean.gba P1 > $W/proof/$g-plant-CORRUPT.log 2>&1
  python3 -I proof_frlg.py $W/roms/$g-clean.gba $P $W/proof/$g-plant-UNPATCHED.json $W/roms/$g-clean.gba P1 > $W/proof/$g-plant-UNPATCHED.log 2>&1
done
grep -H SUMMARY $W/proof/*.log
