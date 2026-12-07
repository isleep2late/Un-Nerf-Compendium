set -e
P=/home/gyarados/AI/is2l-cloud/results-logs/v105/ue1a3/wt/block-sources/gba-gen3/builders/pcevents
W=/home/gyarados/AI/is2l-cloud/results-logs/v105/ue1a3/work/rs
export DOTNET_ROOT=/home/gyarados/.dotnet PATH=/home/gyarados/.dotnet:$PATH DOTNET_CLI_TELEMETRY_OPTOUT=1
mkdir -p $W/proof-npc $W/build/npc
cp $P/tools/proof_npc_rs.py $W/emu/
cd $P
for g in ${GAMES_RS:-ruby sapphire}; do
  export RS_GAME=$g
  D=$P/data/$g-ENG-gifts.json
  B=$([ $g = ruby ] && echo "clean 245e c502 245e-live" || echo "clean d989 f196 d989-live")
  for b in $B; do python3 -I rs_build.py $g --base $W/roms/$g-$b.gba --gifts $D --out $W/roms/$g-$b+npc.gba --ips $W/roms/$g-$b+npc.ips --build $W/build/npc/$g-$b --info $W/build/npc/info-$g-$b.json > $W/build/npc/build-$g-$b.log; done
  for p in NOMARK NOFULL FIXEDPICK; do python3 -I rs_build.py $g --base $W/roms/$g-clean.gba --gifts $D --out $W/roms/$g-npcplant-$p.gba --build $W/build/npc/$g-plant-$p --define PCE_PLANT_$p > $W/build/npc/build-$g-plant-$p.log; done
  python3 -I - $W/roms/$g-clean+npc.gba $W/build/npc/info-$g-clean.json $W/roms/$g-npcplant-CORRUPT.gba $W/roms/$g-npcplant-BLOCKPATH.gba <<'PY'
import sys, json, struct
b = bytearray(open(sys.argv[1], 'rb').read())
info = json.load(open(sys.argv[2]))
c = bytearray(b)
t = int(info['table'], 16) - 0x08000000 + 0x34
for k in range(info['gifts']):
    c[t + k * 104 + 0x20] ^= 0x01
open(sys.argv[3], 'wb').write(c)
m = [x for x in info['npc']['maps'] if x['map'] == '2.2'][0]
ev = int(m['events'], 16) - 0x08000000
n = b[ev]
objs = struct.unpack_from('<I', b, ev + 4)[0] - 0x08000000 + 24 * (n - 1)
struct.pack_into('<hh', b, objs + 4, 7, 6)
open(sys.argv[4], 'wb').write(b)
PY
  cd $W/emu
  X="python3 -I $W/emu/proof_npc_rs.py"
  C=$W/roms/$g-clean.gba
  I=$W/build/npc/info-$g-clean.json
  if [ -n "${ONLY:-}" ]; then $X $W/roms/$g-clean+npc.gba $D $I $W/proof-npc/$g-quick.json $C $ONLY > $W/proof-npc/$g-quick.log 2>&1 || true; cd $P; continue; fi
  for b in $B; do $X $W/roms/$g-$b+npc.gba $D $W/build/npc/info-$g-$b.json $W/proof-npc/$g-$b+npc.json $C > $W/proof-npc/$g-$b+npc.log 2>&1 || true; done
  $X $W/roms/$g-npcplant-NOMARK.gba $D $I $W/proof-npc/$g-plant-NOMARK.json $C P1,P7 > $W/proof-npc/$g-plant-NOMARK.log 2>&1 || true
  $X $W/roms/$g-npcplant-NOFULL.gba $D $I $W/proof-npc/$g-plant-NOFULL.json $C P6 > $W/proof-npc/$g-plant-NOFULL.log 2>&1 || true
  $X $W/roms/$g-npcplant-FIXEDPICK.gba $D $I $W/proof-npc/$g-plant-FIXEDPICK.json $C P5 > $W/proof-npc/$g-plant-FIXEDPICK.log 2>&1 || true
  $X $W/roms/$g-npcplant-CORRUPT.gba $D $I $W/proof-npc/$g-plant-CORRUPT.json $C P1 > $W/proof-npc/$g-plant-CORRUPT.log 2>&1 || true
  $X $W/roms/$g-npcplant-BLOCKPATH.gba $D $I $W/proof-npc/$g-plant-BLOCKPATH.json $C P12 > $W/proof-npc/$g-plant-BLOCKPATH.log 2>&1 || true
  $X $C $D $I $W/proof-npc/$g-plant-UNPATCHED.json $C P0,P1 > $W/proof-npc/$g-plant-UNPATCHED.log 2>&1 || true
  cd $P
done
grep -H SUMMARY $W/proof-npc/*.log
