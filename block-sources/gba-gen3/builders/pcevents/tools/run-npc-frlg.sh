set -e
P=/home/gyarados/AI/is2l-cloud/results-logs/v105/ue1a3/wt/block-sources/gba-gen3/builders/pcevents
W=/home/gyarados/AI/is2l-cloud/results-logs/v105/ue1a3/work/frlg
export DOTNET_ROOT=/home/gyarados/.dotnet PATH=/home/gyarados/.dotnet:$PATH DOTNET_CLI_TELEMETRY_OPTOUT=1
mkdir -p $W/proof-npc
cp $P/tools/proof_npc_frlg.py $W/emu/
cd $P
for g in fr lg; do
  G=$([ $g = fr ] && echo firered || echo leafgreen)
  D=$P/data/$G-ENG-gifts.json
  for b in clean base postgame; do python3 -I build.py $G --base $W/roms/$g-$b.gba --gifts $D --out $W/roms/$g-$b+pce.gba --ips $W/roms/$g-$b+pce.ips --build $W/build/$g-$b --info $W/build/info-$g-$b.json > $W/build/build-$g-$b.log; done
  for p in NOMARK NOFULL FIXEDPICK; do python3 -I build.py $G --base $W/roms/$g-clean.gba --gifts $D --out $W/roms/$g-plant-$p.gba --build $W/build/$g-plant-$p --define PCE_PLANT_$p > $W/build/build-$g-plant-$p.log; done
  python3 -I - $W/roms/$g-clean+pce.gba $W/build/info-$g-clean.json $W/roms/$g-plant-CORRUPT.gba $W/roms/$g-plant-BLOCKPATH.gba <<'PY'
import sys, json, struct
b = bytearray(open(sys.argv[1], 'rb').read())
info = json.load(open(sys.argv[2]))
c = bytearray(b)
t = int(info['table'], 16) - 0x08000000 + 0x34
for k in range(info['gifts']):
    c[t + k * 104 + 0x20] ^= 0x01
open(sys.argv[3], 'wb').write(c)
m = [x for x in info['npc']['maps'] if x['map'] == '5.4'][0]
ev = int(m['events'], 16) - 0x08000000
n = b[ev]
objs = struct.unpack_from('<I', b, ev + 4)[0] - 0x08000000 + 24 * (n - 1)
struct.pack_into('<hh', b, objs + 4, 7, 6)
open(sys.argv[4], 'wb').write(b)
PY
  cd $W/emu
  X="python3 -I $W/emu/proof_npc_frlg.py"
  C=$W/roms/$g-clean.gba
  for b in clean base postgame; do $X $W/roms/$g-$b+pce.gba $D $W/build/info-$g-$b.json $W/proof-npc/$g-$b+pce.json $C > $W/proof-npc/$g-$b+pce.log 2>&1 || true; done
  I=$W/build/info-$g-clean.json
  $X $W/roms/$g-plant-NOMARK.gba $D $I $W/proof-npc/$g-plant-NOMARK.json $C P1,P7 > $W/proof-npc/$g-plant-NOMARK.log 2>&1 || true
  $X $W/roms/$g-plant-NOFULL.gba $D $I $W/proof-npc/$g-plant-NOFULL.json $C P6 > $W/proof-npc/$g-plant-NOFULL.log 2>&1 || true
  $X $W/roms/$g-plant-FIXEDPICK.gba $D $I $W/proof-npc/$g-plant-FIXEDPICK.json $C P5 > $W/proof-npc/$g-plant-FIXEDPICK.log 2>&1 || true
  $X $W/roms/$g-plant-CORRUPT.gba $D $I $W/proof-npc/$g-plant-CORRUPT.json $C P1 > $W/proof-npc/$g-plant-CORRUPT.log 2>&1 || true
  $X $W/roms/$g-plant-BLOCKPATH.gba $D $I $W/proof-npc/$g-plant-BLOCKPATH.json $C P12 > $W/proof-npc/$g-plant-BLOCKPATH.log 2>&1 || true
  $X $C $D $I $W/proof-npc/$g-plant-UNPATCHED.json $C P0,P1 > $W/proof-npc/$g-plant-UNPATCHED.log 2>&1 || true
  cd $P
done
grep -H SUMMARY $W/proof-npc/*.log
