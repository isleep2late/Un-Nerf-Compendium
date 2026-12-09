#!/bin/bash
set -e
C=/home/gyarados/AI/is2l-cloud/results-logs/v106/comp-gb
B=$C/block-sources/gb-gen1/builders
E=/home/gyarados/AI/is2l-cloud/unc-gbjp/work/oak/rgb-jp/e3aka
W=/home/gyarados/AI/is2l-cloud/unc-gbjp/work/w1live-q15b/gen1/formA/roms
O=${1:?out dir}
CLEAN=${2:-$E/roms/aka_clean.gb}
export PATH=/home/gyarados/AI/is2l-cloud/scratch/v103-w11-builds/src/rgbds-0.6.1:/home/gyarados/.local/bin:$PATH
mkdir -p $O/up
cd $O
git -C /home/gyarados/AI/pret/pocketrgb-en archive 5ca726479830da61dc03b86513f7b4411756d848 data/wild/maps constants/pokemon_constants.asm | tar -x -C up
cp $E/roms/neither/aka.gb b13.gb
cp $W/level/aka.gb lvl13.gb
python3 -B -c "
import sys; sys.path.insert(0, '$C/gen1_rgb_jp/tools'); import patchlib as P
open('b13.ips', 'wb').write(P.ips_make(open('$CLEAN', 'rb').read(), open('b13.gb', 'rb').read()))"
python3 -B $C/gen1_rgb_jp/tools/wild_union.py _RED up/constants/pokemon_constants.asm up/data/wild/maps \
  $C/block-sources/gb-gen1/aka-midori-ao-english/pocketrgb-en/overlay/data/wild/maps $CLEAN b13.ips base.gb
python3 -B -c "
b = open('b13.gb', 'rb').read(); l = open('lvl13.gb', 'rb').read(); r = bytearray(open('base.gb', 'rb').read())
d = [i for i in range(len(b)) if b[i] != l[i] and i not in (0x14d, 0x14e, 0x14f)]
assert len(d) == 473 and all(b[i] == r[i] for i in d)
for i in d: r[i] = l[i]
s = (sum(r) - r[0x14e] - r[0x14f]) & 0xffff; r[0x14e] = s >> 8; r[0x14f] = s & 0xff
open('level.gb', 'wb').write(r)"
UNC_GYMTEAMS=1 python3 -B $B/formA-takeall/build_takeall.py $B/w1live-q15b/gen1/formA/unc_rematch_switch.asm aka level.gb take.gb $O/wk-take
python3 -B $B/ue1a12-pc-events/formA_pcevents.py aka take.gb pce.gb $O/wk-pce
python3 -B $B/formA-selftrade/formA_selftrade.py aka pce.gb st.gb $O/wk-st
sha1sum base.gb level.gb take.gb pce.gb st.gb
