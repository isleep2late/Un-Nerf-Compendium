set -e
P=/home/gyarados/AI/is2l-cloud/results-logs/v105/ue1a3/wt/block-sources/gba-gen3/builders/pcevents
W=/home/gyarados/AI/is2l-cloud/results-logs/v105/ue1a3/work/emerald
cd $P
for b in clean allchoices live_all; do python3 -I build.py emerald --base $W/roms/$b.gba --gifts data/emerald-ENG-gifts.json --out $W/roms/$b+pce.gba --ips $W/roms/$b+pce.ips --build $W/build/$b --info $W/build/info-$b.json > $W/build/build-$b.log; done
for p in NOMARK NOFULL FIXEDPICK; do python3 -I build.py emerald --base $W/roms/clean.gba --gifts data/emerald-ENG-gifts.json --out $W/roms/plant-$p.gba --build $W/build/plant-$p --define PCE_PLANT_$p > $W/build/build-plant-$p.log; done
python3 -I - <<'P'
b=bytearray(open('/home/gyarados/AI/is2l-cloud/results-logs/v105/ue1a3/work/emerald/roms/clean+pce.gba','rb').read())
import json
info=json.load(open('/home/gyarados/AI/is2l-cloud/results-logs/v105/ue1a3/work/emerald/build/info-clean.json'))
t=int(info['table'],16)-0x08000000
gifts=t+0x34
for k in range(info['gifts']):
    b[gifts+k*104+0x20]^=0x01
open('/home/gyarados/AI/is2l-cloud/results-logs/v105/ue1a3/work/emerald/roms/plant-CORRUPT.gba','wb').write(b)
P
sha1sum $W/roms/*.gba
