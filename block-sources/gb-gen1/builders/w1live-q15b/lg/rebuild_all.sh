#!/bin/bash
# w1live-q15b: every Gen 1-2 LIVE build on rematch/livegen-q15 (move-value cache + species-pool cache), then packaging.
# Run through results-logs/slot2.sh. Logs in ../logs/.
W=/home/gyarados/AI/is2l-cloud/unc-gbjp/work/w1live-q15b
O=/home/gyarados/AI/is2l-cloud/unc-gbjp/work/oak
L=$W/logs
mkdir -p $L
export PATH=/home/gyarados/AI/is2l-cloud/scratch/v103-w11-builds/src/rgbds-0.6.1:/home/gyarados/.local/bin:$PATH
G=$W/gsc/c7blocks
python3 -B $W/lg/mk_lg_inst.py LGR 'sec:SECTION UNION "Overworld Map", WRAM0' $G/pokecrystal/engine/unc/livegen_lgr.inc > $L/mk_inst.txt
python3 -B $W/lg/mk_lg_inst.py LGR 'sec:SECTION UNION "Overworld Map", WRAM0' $G/pokegold/engine/unc/livegen_lgr.inc >> $L/mk_inst.txt
python3 -B $W/lg/mk_lg_inst.py LGF 'sec:SECTION "UNC LGF WRAM", WRAMX, BANK[2]' $G/pokecrystal/engine/unc/livegen_lgf.inc >> $L/mk_inst.txt
for V in default all_optin rulings_off togepi_egg bills_grandpa phone_gifts kurt_lure_ball elm_everstone metal_coat nugget_bridge; do
  for t in pokecrystal pokegold; do cp $G/$t/engine/unc/livegen_lgr.inc $W/gsc/c7variants/$V/$t/engine/unc/; done
  cp $G/pokecrystal/engine/unc/livegen_lgf.inc $W/gsc/c7variants/$V/pokecrystal/engine/unc/
done
: > $L/build_rc.txt
(cd $W/gen1/c7tools && python3 -B c7build.py cfg_rgb.py > $L/c7build_rgb.out 2>&1; echo "rgb rc=$?" >> $L/build_rc.txt) &
(bash $W/gen1/formA/build.sh > $L/formA_build.out 2>&1; echo "formA rc=$?" >> $L/build_rc.txt) &
(cd $W/gen1/c7tools && python3 -B c7build.py cfg_yjp.py > $L/c7build_yjp.out 2>&1; echo "yjp rc=$?" >> $L/build_rc.txt) &
(cd $W/gen1/c7tools && python3 -B c7build.py cfg_en.py > $L/c7build_en.out 2>&1; echo "en rc=$?" >> $L/build_rc.txt) &
( : > $G/build.log; bash $G/build.sh n L R F H LR RF FH LRFH RP HP LRP RFP FHP LRFHP RPC LRPC RFPC LRFHPC > $L/c7blocks_build.out 2>&1
  echo "c7blocks rc=$? $(grep -c 'exit 0' $G/build.log) ok $(grep 'exit' $G/build.log | grep -vc 'exit 0') failed" >> $L/build_rc.txt ) &
(bash $W/gsc/c7variants/tools/build_all.sh > $L/variants_build.out 2>&1; echo "variants rc=$?" >> $L/build_rc.txt) &
wait
C=$W/gen1/c7tools
python3 -B $C/w1pkg.py $O/en-rby/c7rematch/pkg.json --roms $W/gen1/en-rby --out $W/gen1/en-rby/out > $L/pkg_en.txt 2>&1; echo "en $?" >> $L/build_rc.txt
python3 -B $C/w1pkg.py $O/rgb-jp/c7rematch/pkg.json --roms $W/gen1/rgb-en --out $W/gen1/rgb-en/out > $L/pkg_rgb.txt 2>&1; echo "rgb $?" >> $L/build_rc.txt
python3 -B $C/w1pkg.py $O/yellow-jp/c7rematch/pkg.json --roms $W/gen1/yellow-jp --out $W/gen1/yellow-jp/out > $L/pkg_yjp.txt 2>&1; echo "yjp $?" >> $L/build_rc.txt
python3 -B $C/w1pkg.py $O/rgb-jp/c7rematch/formA/pkg.json $O/rgb-jp/e3aka/pkg.json --roms $W/gen1/formA --out $W/gen1/formA/out --formA-work $W/gen1/formA/work > $L/pkg_formA.txt 2>&1; echo "formA $?" >> $L/build_rc.txt
python3 -B $G/tools/pkg_w1.py > $L/pkg_c7blocks.txt 2>&1; echo "c7blocks pkg rc=$?" >> $L/build_rc.txt
bash $W/gsc/c7variants/tools/pkg_all.sh > $L/pkg_variants.txt 2>&1; echo "variants pkg rc=$?" >> $L/build_rc.txt
echo done >> $L/build_rc.txt
