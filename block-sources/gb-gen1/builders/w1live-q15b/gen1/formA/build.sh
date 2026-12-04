#!/bin/bash
# Lane W1 (quant9): REMATCH LIVE (default) and POOL for the Japanese-text Aka, Midori and Ao (form A byte
# patches) over the round 7 base and LEVEL255 builds (D1 formA, E3 e3aka). The switch file is
# unc_rematch_switch.asm (LIVE on); sw_pool.asm is the same with the LIVE line commented out.
set -e
F=/home/gyarados/AI/is2l-cloud/unc-gbjp/work/w1live-q15b/gen1/formA
T=/home/gyarados/AI/is2l-cloud/unc-gbjp/work/w1live-q15b/gen1/c7tools
D1=/home/gyarados/AI/is2l-cloud/unc-gbjp/work/oak/rgb-jp/c7rematch/formA
E3=/home/gyarados/AI/is2l-cloud/unc-gbjp/work/oak/rgb-jp/e3aka
export PATH=/home/gyarados/AI/is2l-cloud/scratch/v103-w11-builds/src/rgbds-0.6.1:/home/gyarados/.local/bin:$PATH
cd $F
mkdir -p roms/neither roms/level roms/rematch roms/both roms/live roms/bothlive work
sed 's/^DEF UNC_REMATCH_LIVE EQU 1/;DEF UNC_REMATCH_LIVE EQU 1/' unc_rematch_switch.asm > sw_pool.asm
for k in midori ao aka; do
  S=$D1; [ $k = aka ] && S=$E3
  cp $S/roms/neither/$k.gb roms/neither/$k.gb
  cp $S/roms/level/$k.gb roms/level/$k.gb
  python3 -B $T/formA_rematch.py sw_pool.asm $k roms/neither/$k.gb roms/rematch/$k.gb work/$k-pool
  python3 -B $T/formA_rematch.py sw_pool.asm $k roms/level/$k.gb roms/both/$k.gb work/$k-pool-both
  python3 -B $T/formA_rematch.py unc_rematch_switch.asm $k roms/neither/$k.gb roms/live/$k.gb work/$k
  python3 -B $T/formA_rematch.py unc_rematch_switch.asm $k roms/level/$k.gb roms/bothlive/$k.gb work/$k-both
  for v in rematch both; do
    a=$(sha1sum < roms/$v/$k.gb); b=$(sha1sum < $S/roms/$v/$k.gb)
    [ "$a" = "$b" ] || { echo "POOL $v $k differs from round 7"; exit 1; }
  done
done
sha1sum roms/*/*.gb
