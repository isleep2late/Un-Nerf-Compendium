set -e
P=/home/gyarados/AI/is2l-cloud/results-logs/v105/ue1a3/wt/block-sources/gba-gen3/builders/pcevents
W=/home/gyarados/AI/is2l-cloud/results-logs/v105/ue1a3/work/emerald
G=$P/data/emerald-ENG-gifts.json
cd $P
for b in clean allchoices live_all; do python3 -I build.py emerald --base $W/roms/$b.gba --gifts $G --out $W/roms/$b+pce.gba --ips $W/roms/$b+pce.ips --build $W/build/$b --info $W/build/info-$b.json > $W/build/build-$b.log; done
for p in NOMARK NOFULL FIXEDPICK; do python3 -I build.py emerald --base $W/roms/clean.gba --gifts $G --out $W/roms/plant-$p.gba --build $W/build/plant-$p --info $W/build/info-plant-$p.json --define PCE_PLANT_$p > $W/build/build-plant-$p.log; done
python3 -I - <<'P'
import json, struct
W='/home/gyarados/AI/is2l-cloud/results-logs/v105/ue1a3/work/emerald'
b=bytearray(open(W+'/roms/clean+pce.gba','rb').read())
info=json.load(open(W+'/build/info-clean.json'))
t=int(info['table'],16)-0x08000000
c=bytearray(b)
for k in range(info['gifts']):
    c[t+0x34+k*104+0x20]^=0x01
open(W+'/roms/plant-CORRUPT.gba','wb').write(c)
m=[x for x in info['npc']['maps'] if x['map']=='2.2'][0]
ev=int(m['events'],16)-0x08000000
n=b[ev]
objs=struct.unpack_from('<I',b,ev+4)[0]-0x08000000+24*(n-1)
struct.pack_into('<hh',b,objs+4,7,6)
open(W+'/roms/plant-BLOCKPATH.gba','wb').write(b)
P
cd $W/emu
X="python3 -I $W/emu/proof_npc.py"
for r in clean allchoices live_all; do $X $W/roms/$r+pce.gba $G $W/build/info-$r.json $W/proof-npc/$r+pce.json > $W/proof-npc/$r+pce.log 2>&1 || true; done
I=$W/build/info-clean.json
$X $W/roms/plant-NOMARK.gba $G $I $W/proof-npc/plant-NOMARK.json P1,P7 > $W/proof-npc/plant-NOMARK.log 2>&1 || true
$X $W/roms/plant-NOFULL.gba $G $I $W/proof-npc/plant-NOFULL.json P6 > $W/proof-npc/plant-NOFULL.log 2>&1 || true
$X $W/roms/plant-FIXEDPICK.gba $G $I $W/proof-npc/plant-FIXEDPICK.json P5 > $W/proof-npc/plant-FIXEDPICK.log 2>&1 || true
$X $W/roms/plant-CORRUPT.gba $G $I $W/proof-npc/plant-CORRUPT.json P1 > $W/proof-npc/plant-CORRUPT.log 2>&1 || true
$X $W/roms/plant-BLOCKPATH.gba $G $I $W/proof-npc/plant-BLOCKPATH.json P12 > $W/proof-npc/plant-BLOCKPATH.log 2>&1 || true
$X $W/roms/clean.gba $G $I $W/proof-npc/plant-UNPATCHED.json P0,P1 > $W/proof-npc/plant-UNPATCHED.log 2>&1 || true
grep -H SUMMARY $W/proof-npc/*.log
