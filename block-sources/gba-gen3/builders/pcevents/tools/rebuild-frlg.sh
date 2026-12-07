set -e
P=/home/gyarados/AI/is2l-cloud/results-logs/v105/ue1a3/wt/block-sources/gba-gen3/builders/pcevents
W=/home/gyarados/AI/is2l-cloud/results-logs/v105/ue1a3/work/frlg
cd $P
for g in fr lg; do
  G=$([ $g = fr ] && echo firered || echo leafgreen)
  for b in clean base postgame; do python3 -I build.py $G --base $W/roms/$g-$b.gba --gifts data/$G-ENG-gifts.json --out $W/roms/$g-$b+pce.gba --ips $W/roms/$g-$b+pce.ips --build $W/build/$g-$b --info $W/build/info-$g-$b.json > $W/build/build-$g-$b.log; done
  for p in NOMARK NOFULL FIXEDPICK; do python3 -I build.py $G --base $W/roms/$g-clean.gba --gifts data/$G-ENG-gifts.json --out $W/roms/$g-plant-$p.gba --build $W/build/$g-plant-$p --define PCE_PLANT_$p > $W/build/build-$g-plant-$p.log; done
  python3 -I - $W/roms/$g-clean+pce.gba $W/build/info-$g-clean.json $W/roms/$g-plant-CORRUPT.gba <<'P'
import sys, json
b = bytearray(open(sys.argv[1], 'rb').read())
info = json.load(open(sys.argv[2]))
t = int(info['table'], 16) - 0x08000000 + 0x34
for k in range(info['gifts']):
    b[t + k * 104 + 0x20] ^= 0x01
open(sys.argv[3], 'wb').write(b)
P
done
sha1sum $W/roms/*.gba
