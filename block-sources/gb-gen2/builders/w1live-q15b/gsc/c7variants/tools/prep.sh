#!/bin/bash
# Lane W1: copy one E3 post-game variant (postgame/gsc/c7variants/<V>) and add the LIVE / POOL sub-switches:
# w1-live.diff (made from w1live/gsc/c7blocks against postgame/gsc/c7blocks), the POOL-only wrap of the baked
# teams in data/unc/rematch_*.asm, the generator instances and tables.
set -e
V=$1
E3=/home/gyarados/AI/is2l-cloud/unc-gbjp/work/postgame/gsc/c7variants/$V
D=/home/gyarados/AI/is2l-cloud/unc-gbjp/work/w1live-q15b/gsc/c7variants/$V
B=/home/gyarados/AI/is2l-cloud/unc-gbjp/work/w1live-q15b/gsc/c7blocks
mkdir -p $D
cp -a $E3/pokecrystal $E3/pokegold $D/
cd $D
patch -p1 --no-backup-if-mismatch < $B/../c7variants/tools/w1-live.diff
for f in pokecrystal/data/unc/rematch_crystal.asm pokegold/data/unc/rematch_gold.asm pokegold/data/unc/rematch_silver.asm; do
python3 - $f <<'PY'
import sys
p=sys.argv[1]; s=open(p).read()
if 'UNC_REMATCH_LIVE' not in s:
    assert s.count('UNCRematchTeams:')==1
    s=s.replace('UNCRematchTeams:','IF !DEF(UNC_REMATCH_LIVE) ; POOL only (lane W1): LIVE generates the teams in the game\nUNCRematchTeams:')
    s=s.rstrip('\n')+'\nENDC\n'
    open(p,'w').write(s)
PY
done
for t in pokecrystal pokegold; do
  cp $B/$t/engine/unc/livegen_lgr.inc $t/engine/unc/
  cp $B/$t/data/unc/livegen_*.lgt $t/data/unc/
done
cp $B/pokecrystal/engine/unc/livegen_lgf.inc pokecrystal/engine/unc/
